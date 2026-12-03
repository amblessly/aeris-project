import unittest, time, tempfile, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.storage.database import Database


class DetectionSessionTracker:
    """Mirrors DataManager rising-edge detection session logic for testing."""

    def __init__(self, db, cooldown_s=30.0):
        self.db = db
        self.cooldown_s = cooldown_s
        self.detection_active = False
        self.last_detection_event_ts = 0.0

    def handle(self, ts, detection):
        detected_now = bool(detection.get('available') and detection.get('person_detected'))
        logged = None
        if detected_now and not self.detection_active:
            if (ts - self.last_detection_event_ts) >= max(0.0, self.cooldown_s):
                eid = self.db.log_detection_event(ts, detection)
                self.last_detection_event_ts = ts
                logged = eid
            self.detection_active = True
        elif not detected_now:
            self.detection_active = False
        return logged


class TestDetectionSession(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / 't.db')
        self.tracker = DetectionSessionTracker(self.db, cooldown_s=30.0)

    def tearDown(self):
        self.db.close(); self.tmp.cleanup()

    def det(self, present=True, conf=0.8):
        return {'available': True, 'person_detected': present, 'detection_type': 'thermal_presence' if present else 'none', 'confidence': conf, 'hot_pixels': 8, 'min_c':20,'max_c':30,'avg_c':25}

    def test_rising_edge_logs_once(self):
        t = 1000.0
        e1 = self.tracker.handle(t, self.det(True))
        self.assertIsNotNone(e1)
        e2 = self.tracker.handle(t+1, self.det(True))
        e3 = self.tracker.handle(t+2, self.det(True))
        self.assertIsNone(e2)
        self.assertIsNone(e3)
        self.assertEqual(len(self.db.recent_detections()), 1)

    def test_new_session_after_gap_logs(self):
        t = 1000.0
        self.tracker.handle(t, self.det(True))
        self.tracker.handle(t+1, self.det(False))
        e2 = self.tracker.handle(t+40, self.det(True))
        self.assertIsNotNone(e2)
        self.assertEqual(len(self.db.recent_detections()), 2)

    def test_cooldown_blocks_rapid_retrigger(self):
        t = 1000.0
        self.tracker.handle(t, self.det(True))
        self.tracker.handle(t+1, self.det(False))
        e2 = self.tracker.handle(t+10, self.det(True))  # within 30s cooldown
        self.assertIsNone(e2)
        self.assertEqual(len(self.db.recent_detections()), 1)

    def test_no_log_when_unavailable(self):
        e = self.tracker.handle(1000.0, {'available': False, 'person_detected': False})
        self.assertIsNone(e)
        self.assertEqual(len(self.db.recent_detections()), 0)


if __name__ == '__main__':
    unittest.main()
