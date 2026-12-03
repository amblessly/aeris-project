import os, tempfile, time, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT))

from app.storage.database import Database


class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"
        self.db = Database(self.db_path)

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def _det(self, conf=0.8):
        return {
            "person_detected": True,
            "detection_type": "thermal_presence",
            "confidence": conf,
            "hot_pixels": 10,
            "min_c": 20.0,
            "max_c": 30.0,
            "avg_c": 25.0,
        }

    def test_detection_event_creation_and_history(self):
        ts = time.time()
        eid = self.db.log_detection_event(ts, self._det())
        self.assertIsInstance(eid, int)
        rows = self.db.recent_detections(limit=10)
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual(r["id"], eid)
        self.assertTrue(r["person_detected"])
        self.assertEqual(r["detection_type"], "thermal_presence")
        self.assertFalse(r["acknowledged"])
        self.assertIsNone(r["acknowledged_at"])

    def test_ack_persistence(self):
        eid = self.db.log_detection_event(time.time(), self._det())
        ack = self.db.acknowledge_detection(eid)
        self.assertIsNotNone(ack)
        self.assertTrue(ack["acknowledged"])
        self.assertIsNotNone(ack["acknowledged_at"])
        rows = self.db.recent_detections()
        self.assertTrue(rows[0]["acknowledged"])

    def test_ack_missing_returns_none(self):
        self.assertIsNone(self.db.acknowledge_detection(99999))

    def test_migration_compat_adds_ack_columns(self):
        # simulate old DB without ack columns
        import sqlite3
        old = Path(self.tmp.name) / "old.db"
        conn = sqlite3.connect(old)
        conn.execute("""CREATE TABLE detection_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, person_detected INTEGER,
            detection_type TEXT, confidence REAL, hot_pixels INTEGER, min_c REAL, max_c REAL, avg_c REAL, details_json TEXT
        )""")
        conn.execute("INSERT INTO detection_events (ts,person_detected,detection_type,confidence,hot_pixels,min_c,max_c,avg_c,details_json) VALUES (1,1,'thermal_presence',0.5,5,20,30,25,'{}')")
        conn.commit(); conn.close()
        db2 = Database(old)
        rows = db2.recent_detections()
        self.assertEqual(len(rows), 1)
        self.assertFalse(rows[0]["acknowledged"])
        db2.acknowledge_detection(rows[0]["id"])
        rows2 = db2.recent_detections()
        self.assertTrue(rows2[0]["acknowledged"])
        db2.close()


if __name__ == "__main__":
    unittest.main()
