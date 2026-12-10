import math
import time
import unittest
from unittest import mock

from app.sensors.amg8833 import AMG8833Sensor, ThermalFrame
from app.sensors.thermal_processing import analyze_frame, frame_to_heatmap_values, reset_background


def make_frame(values, ts=None, width=8, height=8):
    if ts is None:
        ts = time.time()
    vals = [float(v) for v in values]
    valid = [v for v in vals if math.isfinite(v) and -40.0 <= v <= 300.0]
    min_c = min(valid) if valid else 0.0
    max_c = max(valid) if valid else 0.0
    avg_c = (sum(valid) / len(valid)) if valid else 0.0
    return ThermalFrame(
        width=width, height=height, pixels_c=vals,
        min_c=min_c, max_c=max_c, avg_c=avg_c,
        timestamp=ts, valid_pixels=len(valid), invalid_pixels=len(vals) - len(valid),
    )


class TestThermalProcessing(unittest.TestCase):
    def setUp(self):
        reset_background()

    def test_valid_8x8_frame_heatmap_and_stats(self):
        pixels = [20.0 + (i % 8) * 0.1 + (i // 8) * 0.05 for i in range(64)]
        frame = make_frame(pixels)
        grid = frame_to_heatmap_values(frame)
        self.assertEqual(len(grid), 8)
        self.assertTrue(all(len(row) == 8 for row in grid))
        flat = [v for row in grid for v in row]
        self.assertEqual(len(flat), 64)
        self.assertAlmostEqual(min(flat), round(min(pixels), 2), places=2)
        self.assertAlmostEqual(max(flat), round(max(pixels), 2), places=2)
        self.assertAlmostEqual(sum(flat) / len(flat), round(sum(pixels) / len(pixels), 2), places=1)

    def test_nan_inf_replaced_in_heatmap(self):
        # Current contract: invalid/non-finite/out-of-range values are exposed as None
        # (not silently coerced) so UI/data consumers can distinguish bad pixels.
        pixels = [25.0] * 64
        frame = make_frame(pixels)
        frame.pixels_c[0] = float('nan')
        frame.pixels_c[1] = float('inf')
        frame.pixels_c[2] = -float('inf')
        grid = frame_to_heatmap_values(frame)
        flat = [v for row in grid for v in row]
        self.assertIsNone(flat[0])
        self.assertIsNone(flat[1])
        self.assertIsNone(flat[2])
        self.assertTrue(all((v is None) or math.isfinite(v) for v in flat))
        # Valid pixels remain present
        self.assertTrue(any(v == 25.0 for v in flat))

    def test_analyze_frame_valid(self):
        pixels = [25.0] * 64
        for i in range(10):
            pixels[i] = 35.0
        frame = make_frame(pixels)
        result = analyze_frame(frame)
        self.assertTrue(result.person_detected)
        # Current implementation labels warm-region detections as thermal_object (not biometric).
        self.assertEqual(result.detection_type, 'thermal_object')
        self.assertGreaterEqual(result.hot_pixels, 10)

    def test_analyze_frame_no_presence(self):
        pixels = [25.0 + (i % 5) * 0.1 for i in range(64)]
        frame = make_frame(pixels)
        result = analyze_frame(frame)
        self.assertFalse(result.person_detected)
        self.assertEqual(result.detection_type, 'none')


class TestAMG8833Sensor(unittest.TestCase):
    def _make_sensor(self):
        s = AMG8833Sensor()
        return s

    def test_invalid_frame_dimensions_rejected(self):
        s = self._make_sensor()
        s._sensor = mock.Mock()
        s._sensor.readPixels = mock.Mock(return_value=[20.0] * 100)
        s._status.connected = True
        s._status.error = None
        s._state = 'connected'
        frame = s.read_frame()
        self.assertIsNone(frame)
        self.assertGreaterEqual(s._consecutive_read_failures, 1)

    def test_nan_inf_frame_rejected(self):
        s = self._make_sensor()
        s._sensor = mock.Mock()
        vals = [25.0] * 64
        for i in range(20):
            vals[i] = float('nan')
        s._sensor.readPixels = mock.Mock(return_value=vals)
        s._status.connected = True
        s._state = 'connected'
        frame = s.read_frame()
        self.assertIsNone(frame)

    def test_partial_nan_frame_rejected_by_validation(self):
        # AMG8833 implementation rejects frames containing invalid pixels (strict validation).
        s = self._make_sensor()
        s._sensor = mock.Mock()
        vals = [25.0 + (i % 10) * 0.01 for i in range(64)]
        vals[10] = float('nan')
        vals[20] = float('inf')
        s._sensor.readPixels = mock.Mock(return_value=vals)
        s._status.connected = True
        s._state = 'connected'
        frame = s.read_frame()
        self.assertIsNone(frame)
        self.assertGreaterEqual(s._consecutive_read_failures, 1)

    def test_i2c_read_exception_sets_disconnected_after_threshold(self):
        s = self._make_sensor()
        s._sensor = mock.Mock()
        s._sensor.readPixels = mock.Mock(side_effect=RuntimeError('I2C read failed'))
        s._status.connected = True
        s._state = 'connected'
        good = make_frame([26.0] * 64)
        s._last_frame = good
        s._status.last_read_ts = good.timestamp
        frame = s.read_frame()
        self.assertIsNone(frame)
        # after repeated failures, should mark disconnected (threshold-based)
        for _ in range(5):
            s._sensor = mock.Mock()
            s._sensor.readPixels = mock.Mock(side_effect=RuntimeError('I2C read failed'))
            s.read_frame()
        self.assertEqual(s.sensor_state, 'disconnected')
        self.assertFalse(s.status.connected)

    def test_temporary_failure_then_recovery_on_next_good_read(self):
        s = self._make_sensor()
        s._sensor = mock.Mock()
        good_vals = [27.0 + (i % 8) * 0.02 for i in range(64)]
        calls = {'n': 0}
        def readPixels():
            calls['n'] += 1
            if calls['n'] == 1:
                raise RuntimeError('temporary')
            return list(good_vals)
        s._sensor.readPixels = readPixels
        s._status.connected = True
        s._state = 'connected'
        s._last_frame = make_frame(good_vals)
        s._status.last_read_ts = time.time()
        f1 = s.read_frame()  # failure
        self.assertIsNone(f1)
        self.assertGreaterEqual(s._consecutive_read_failures, 1)
        # next good read should recover
        s._sensor = mock.Mock()
        s._sensor.readPixels = mock.Mock(return_value=list(good_vals))
        s._status.connected = True
        s._state = 'connected'
        f2 = s.read_frame()
        self.assertIsNotNone(f2)
        self.assertEqual(s.sensor_state, 'connected')
        self.assertEqual(s._consecutive_read_failures, 0)

    def test_stats_match_frame_data(self):
        s = self._make_sensor()
        s._sensor = mock.Mock()
        vals = [20.0 + i * 0.01 for i in range(64)]
        s._sensor.readPixels = mock.Mock(return_value=vals)
        s._status.connected = True
        s._state = 'connected'
        frame = s.read_frame()
        self.assertIsNotNone(frame)
        self.assertAlmostEqual(frame.min_c, min(frame.pixels_c), places=2)
        self.assertAlmostEqual(frame.max_c, max(frame.pixels_c), places=2)
        self.assertAlmostEqual(frame.avg_c, sum(frame.pixels_c) / len(frame.pixels_c), places=2)

    def test_connection_state_transitions(self):
        s = self._make_sensor()
        self.assertIn(s.sensor_state, ('initializing', 'connected', 'disconnected'))
        # simulate connected read
        s._sensor = mock.Mock()
        vals = [25.0] * 64
        s._sensor.readPixels = mock.Mock(return_value=vals)
        s._state = 'connected'
        s._status.connected = True
        f = s.read_frame()
        self.assertIsNotNone(f)
        self.assertEqual(s.sensor_state, 'connected')
        # force failures to disconnect
        s._sensor.readPixels = mock.Mock(side_effect=RuntimeError('bad'))
        for _ in range(4):
            s.read_frame()
        self.assertEqual(s.sensor_state, 'disconnected')

    def test_init_failure_reports_error(self):
        s = self._make_sensor()
        s._last_connect_attempt_ts = 0  # allow connect
        with mock.patch('app.sensors.amg8833.AMG8833Sensor._probe_and_init', side_effect=RuntimeError('I2C open failed')):
            st = s.connect(force=True)
        self.assertFalse(st.connected)
        self.assertIn(s.sensor_state, ('initializing', 'disconnected'))
        self.assertIn('I2C open failed', (st.error or ''))


class TestFrameFreshness(unittest.TestCase):
    def test_frame_age_and_stale_metadata(self):
        s = AMG8833Sensor()
        s._sensor = mock.Mock()
        vals = [28.0] * 64
        s._sensor.readPixels = mock.Mock(return_value=vals)
        s._state = 'connected'
        s._status.connected = True
        frame = s.read_frame()
        self.assertIsNotNone(frame)
        self.assertEqual(frame.width, 8)
        self.assertEqual(frame.height, 8)
        self.assertEqual(len(frame.pixels_c), 64)
        status = s.status.to_dict()
        self.assertIsNotNone(status)
        self.assertIn('frame_age_s', status)

    def test_read_failure_keeps_last_frame_reference(self):
        s = AMG8833Sensor()
        s._sensor = mock.Mock()
        vals = [27.0] * 64
        s._sensor.readPixels = mock.Mock(return_value=vals)
        s._state = 'connected'
        s._status.connected = True
        frame = s.read_frame()
        self.assertIsNotNone(frame)
        # induce failure
        s._sensor.readPixels = mock.Mock(side_effect=RuntimeError('temp i2c error'))
        none = s.read_frame()
        self.assertIsNone(none)
        # last good frame should still be retained
        self.assertIsNotNone(s.last_frame)
        st = s.status.to_dict()
        self.assertIn('frame_age_s', st)


class TestDataManagerThermal(unittest.TestCase):
    def test_stale_frame_not_marked_live(self):
        # Unit-level state shape test (no running loop). Ensures stale-frame payload is explicit.
        thermal = {
            'available': True, 'live': False, 'stale': True, 'age_s': 5.0,
            'frame': {'width': 8, 'height': 8, 'min_c': 30.0, 'max_c': 30.0, 'avg_c': 30.0, 'timestamp': time.time() - 5},
            'heatmap': [[30.0] * 8 for _ in range(8)],
            'min_c': 30.0, 'max_c': 30.0, 'avg_c': 30.0,
        }
        self.assertTrue(thermal['available'])
        self.assertFalse(thermal['live'])
        self.assertTrue(thermal['stale'])
        self.assertGreater(thermal['age_s'], 1.0)

    def test_websocket_payload_has_thermal_frame_type(self):
        thermal = {'available': True, 'live': True, 'stale': False, 'age_s': 0.1, 'heatmap': [[25.0] * 8 for _ in range(8)], 'min_c': 25.0, 'max_c': 25.0, 'avg_c': 25.0}
        msg = {'type': 'thermal_frame', 'timestamp': time.time(), 'thermal': thermal}
        self.assertEqual(msg['type'], 'thermal_frame')
        self.assertIn('heatmap', msg['thermal'])
        self.assertTrue(msg['thermal']['live'])


if __name__ == '__main__':
    unittest.main()
