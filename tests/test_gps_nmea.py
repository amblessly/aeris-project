import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock


class TestNmeaParser(unittest.TestCase):
    def test_valid_gga_rmc_produces_fix(self):
        from app.services.nmea import NmeaTracker

        t = NmeaTracker()
        # Typical NEO-6M/NEO-6MV2 NMEA sentences (valid checksums)
        t.feed_line("$GPRMC,120001.000,A,1420.1234,N,12045.5678,E,0.52,120.00,280326,,,A*68")
        t.feed_line("$GPGGA,120001.000,1420.1234,N,12045.5678,E,1,08,0.9,45.2,M,39.0,M,,*6B")
        t.feed_line("$GPGSA,A,3,04,05,,09,12,,,24,,,,,2.5,0.9,2.3*30")

        snap = t.snapshot()
        self.assertIsNotNone(snap)
        self.assertAlmostEqual(snap.lat, 14.33539, places=4)
        self.assertAlmostEqual(snap.lng, 120.759463, places=4)
        self.assertAlmostEqual(snap.altitude_m, 45.2, places=1)
        self.assertEqual(snap.satellites, 8)
        self.assertEqual(snap.fix_quality, 1)
        self.assertEqual(snap.fix_mode, 3)
        self.assertIsNotNone(snap.speed_mps)
        self.assertGreaterEqual(snap.speed_mps, 0.0)
        self.assertAlmostEqual(snap.course_deg, 120.0, places=1)
        self.assertIsNotNone(snap.nmea_utc)
        self.assertGreater(snap.age_s(), -1.0)

    def test_invalid_rmc_status_marks_no_fix(self):
        from app.services.nmea import NmeaTracker

        t = NmeaTracker()
        t.feed_line("$GPGGA,120001.000,1420.1234,N,12045.5678,E,1,08,0.9,45.2,M,39.0,M,,*6B")
        self.assertIsNotNone(t.snapshot())
        t.feed_line("$GPRMC,120002.000,V,,,,,,,280326,,,N*41")
        self.assertIsNone(t.snapshot())

    def test_gga_quality_zero_clears_fix(self):
        from app.services.nmea import NmeaTracker

        t = NmeaTracker()
        t.feed_line("$GPGGA,120001.000,1420.1234,N,12045.5678,E,1,08,0.9,45.2,M,39.0,M,,*6B")
        self.assertIsNotNone(t.snapshot())
        t.feed_line("$GPGGA,120002.000,,,,,0,00,99.99,,,,,,*57")
        self.assertIsNone(t.snapshot())

    def test_null_island_rejected(self):
        from app.services.nmea import NmeaTracker

        t = NmeaTracker()
        t.feed_line("$GPGGA,120001.000,0000.0000,N,00000.0000,E,1,03,1.0,0.0,M,0.0,M,,*6C")
        self.assertIsNone(t.snapshot())

    def test_bad_checksum_rejected(self):
        from app.services.nmea import NmeaTracker

        t = NmeaTracker()
        t.feed_line("$GPGGA,120001.000,1420.1234,N,12045.5678,E,1,08,0.9,45.2,M,39.0,M,,*00")
        self.assertIsNone(t.snapshot())
        self.assertEqual(t.checksum_failures, 1)

    def test_incomplete_or_garbage_lines_ignored(self):
        from app.services.nmea import NmeaTracker

        t = NmeaTracker()
        for line in ["", "garbage", "$", "$GPGGA,1,2", b"\xff\xfe"]:
            if isinstance(line, bytes):
                t.feed(line)
            else:
                t.feed_line(line)
        self.assertIsNone(t.snapshot())

    def test_gsv_satellites_in_view_used_as_fallback(self):
        from app.services.nmea import NmeaTracker

        t = NmeaTracker()
        t.feed_line("$GPGGA,120001.000,1420.1234,N,12045.5678,E,1,,0.9,45.2,M,39.0,M,,*63")
        t.feed_line("$GPGSV,1,1,04,12,30,120,40,15,45,200,35,18,60,300,42,24,20,050,30*73")
        snap = t.snapshot()
        self.assertIsNotNone(snap)
        self.assertEqual(snap.satellites, 4)


class TestGpsSource(unittest.TestCase):
    def test_status_disabled(self):
        with mock.patch.dict(os.environ, {"AERIS_GPS_ENABLED": "off"}, clear=False):
            import importlib
            import app.services.gps_source as gs

            importlib.reload(gs)
            src = gs.GpsSource()
            st = src.status()
            self.assertFalse(st["enabled"])
            self.assertIsNone(st["fix"])
            self.assertEqual(st["reason"], "disabled")

    def test_missing_serial_reports_unavailable(self):
        with mock.patch.dict(
            os.environ,
            {"AERIS_GPS_ENABLED": "on", "AERIS_GPS_PORT": "/dev/does-not-exist-gps"},
            clear=False,
        ):
            import importlib
            import app.services.gps_source as gs

            importlib.reload(gs)
            src = gs.GpsSource()
            src._enabled = True
            src._started = True

            class FakeSerialExc(Exception):
                pass

            fake_serial = mock.Mock()
            fake_serial.Serial.side_effect = FakeSerialExc("no device")

            real_wait = src._stop.wait

            def wait_and_stop(timeout=0):
                src._stop.set()
                return real_wait(0)

            with mock.patch("os.path.exists", return_value=True):
                with mock.patch.dict("sys.modules", {"serial": fake_serial}):
                    with mock.patch.object(src._stop, "wait", side_effect=wait_and_stop):
                        src._run()

            st = src.status()
            self.assertTrue(st["enabled"])
            self.assertFalse(st["available"])
            self.assertIsNone(st["fix"])
            self.assertIsNotNone(st["reason"])
            self.assertIn("open_failed", st["reason"])
            self.assertEqual(st["state"], "GPS DISCONNECTED")

    def test_stale_fix_reported_not_fresh(self):
        import importlib
        import app.services.gps_source as gs

        importlib.reload(gs)
        src = gs.GpsSource()
        src._enabled = True
        src._port = "/dev/ttyUSB0"
        src._tracker.feed_line("$GPRMC,120001.000,A,1420.1234,N,12045.5678,E,0.52,120.00,280326,,,A*68")
        src._tracker.feed_line("$GPGGA,120001.000,1420.1234,N,12045.5678,E,1,08,0.9,45.2,M,39.0,M,,*6B")
        snap = src._tracker.snapshot()
        self.assertIsNotNone(snap)
        # Force stale age
        src._tracker._gga_mono = time.monotonic() - 120.0
        st = src.status()
        self.assertIsNotNone(st["fix"])
        self.assertFalse(st["fresh"])
        self.assertEqual(st["reason"], "stale_fix")
        self.assertEqual(st["state"], "GPS SIGNAL LOST")
        self.assertGreater(st["age_s"], 60.0)

    def test_active_fix_reports_gps_active(self):
        import importlib
        import app.services.gps_source as gs

        importlib.reload(gs)
        src = gs.GpsSource()
        src._enabled = True
        src._port = "/dev/ttyACM0"
        src._tracker.feed_line("$GPRMC,120001.000,A,1420.1234,N,12045.5678,E,0.52,120.00,280326,,,A*68")
        src._tracker.feed_line("$GPGGA,120001.000,1420.1234,N,12045.5678,E,1,08,0.9,45.2,M,39.0,M,,*6B")
        st = src.status()
        self.assertEqual(st["state"], "GPS ACTIVE")
        self.assertTrue(st["fresh"])
        self.assertTrue(st["connected"])
        self.assertIsNotNone(st["fix"])
        self.assertAlmostEqual(st["fix"]["lat"], 14.33539, places=4)
        self.assertAlmostEqual(st["fix"]["lng"], 120.759463, places=4)
        self.assertEqual(st["fix"]["satellites"], 8)
        self.assertEqual(st["fix"]["hdop"], 0.9)

    def test_signal_lost_after_previous_fix(self):
        import importlib
        import app.services.gps_source as gs

        importlib.reload(gs)
        src = gs.GpsSource()
        src._enabled = True
        src._port = "/dev/ttyACM0"
        src._had_fix = True
        src._last_fix_mono = time.monotonic() - 30
        # No current valid fix in tracker (e.g. RMC went void / GGA quality 0)
        st = src.status()
        self.assertEqual(st["state"], "GPS SIGNAL LOST")
        self.assertIsNone(st["fix"])
        self.assertTrue(st["connected"])

    def test_missing_serial_data_reports_waiting_for_fix(self):
        with mock.patch.dict(
            os.environ,
            {"AERIS_GPS_ENABLED": "on", "AERIS_GPS_PORT": "/dev/mock-gps"},
            clear=False,
        ):
            import importlib
            import app.services.gps_source as gs

            importlib.reload(gs)
            src = gs.GpsSource()
            src._enabled = True
            src._started = True
            observed = {}

            class FakeSerialObj:
                def __init__(self, *args, **kwargs):
                    self._reads = 0

                def read(self, n):
                    self._reads += 1
                    if self._reads == 1:
                        observed["status"] = src.status()
                    if self._reads > 2:
                        src._stop.set()
                    return b""

                def close(self):
                    return None

            fake_serial = mock.Mock()
            fake_serial.Serial.side_effect = FakeSerialObj

            with mock.patch("os.path.exists", return_value=True):
                with mock.patch.dict("sys.modules", {"serial": fake_serial}):
                    src._run()

            st = observed.get("status", {})
            self.assertTrue(st.get("enabled"))
            self.assertTrue(st.get("available"))
            self.assertTrue(st.get("connected"))
            self.assertIsNone(st.get("fix"))
            self.assertEqual(st.get("state"), "WAITING FOR GPS FIX")
            self.assertEqual(st.get("reason"), "waiting_for_fix")


class TestGpsTelemetryPipeline(unittest.TestCase):
    def test_gps_status_shape_for_api(self):
        """The /api/location/local contract returns the GPS status payload."""
        import importlib
        import app.services.gps_source as gs

        importlib.reload(gs)
        src = gs.GpsSource()
        src._enabled = True
        src._port = "/dev/ttyACM0"
        src._tracker.feed_line("$GPRMC,120001.000,A,1420.1234,N,12045.5678,E,0.52,120.00,280326,,,A*68")
        src._tracker.feed_line("$GPGGA,120001.000,1420.1234,N,12045.5678,E,1,08,0.9,45.2,M,39.0,M,,*6B")
        st = src.status()
        # Required by the frontend and by the AERIS GPS contract
        for key in ("state", "connected", "fix", "fresh", "port", "baud", "available"):
            self.assertIn(key, st)
        self.assertEqual(st["state"], "GPS ACTIVE")
        fix = st["fix"]
        for key in ("lat", "lng", "altitude_m", "satellites", "hdop", "accuracy_m", "source"):
            self.assertIn(key, fix)
        self.assertEqual(fix["source"], "usb-gnss-nmea")


if __name__ == "__main__":
    unittest.main()
