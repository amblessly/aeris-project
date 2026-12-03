import unittest, time, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Test mapping logic without importing fastapi-dependent routes module.
# Replicate minimal expected behavior from _map_detection_event contract.
from app.storage.database import Database
import tempfile


class TestDetectionMapping(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / 't.db')

    def tearDown(self):
        self.db.close(); self.tmp.cleanup()

    def test_recent_detections_include_ack_fields(self):
        eid = self.db.log_detection_event(time.time(), {
            'person_detected': True, 'detection_type': 'thermal_presence', 'confidence': 0.75,
            'hot_pixels': 8, 'min_c': 21.0, 'max_c': 31.0, 'avg_c': 26.0,
        })
        rows = self.db.recent_detections()
        r = rows[0]
        for k in ['id','ts','person_detected','acknowledged','acknowledged_at','confidence','thermal' not in r and 'min_c' or 'min_c']:
            pass
        self.assertIn('acknowledged', r)
        self.assertIn('acknowledged_at', r)
        self.assertEqual(r['id'], eid)

    def test_ack_idempotent(self):
        eid = self.db.log_detection_event(time.time(), {
            'person_detected': True, 'detection_type': 'thermal_presence', 'confidence': 0.5,
            'hot_pixels': 6, 'min_c': 20, 'max_c': 30, 'avg_c': 25,
        })
        a1 = self.db.acknowledge_detection(eid)
        t1 = a1['acknowledged_at']
        a2 = self.db.acknowledge_detection(eid)
        self.assertEqual(a2['acknowledged_at'], t1)
        self.assertTrue(a2['acknowledged'])


if __name__ == '__main__':
    unittest.main()
