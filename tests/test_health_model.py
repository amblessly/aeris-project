import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Ensure test import does not require real hardware initialization side effects.
os.environ.setdefault("AERIS_MLX90640_ENABLED", "1")
os.environ.setdefault("AERIS_LORA_ENABLED", "1")

from app.services.data_manager import DataManager  # noqa: E402


class DummySensor:
    enabled = True

    def read_frame(self):
        return None

    def status(self):
        return {"connected": False, "sensor": "MLX90640", "error": "Not initialized"}


class DummyLoRaTx:
    enabled = False

    def status(self):
        class S:
            def to_dict(self_inner):
                return {"enabled": False, "initialized": False, "last_error": None}

        return S()

    def init(self):
        return False

    def send_packet(self, payload):
        return False, {"ok": False}


class DummyLoRaRx:
    def status(self):
        class S:
            def to_dict(self_inner):
                return {"available": False, "initialized": False, "detail": "No receiver"}

        return S()


class TestHealthModel(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "t.db"
        with mock.patch("app.services.data_manager.MLX90640Sensor", return_value=DummySensor()), \
             mock.patch("app.services.data_manager.LoRaTransmitter", return_value=DummyLoRaTx()), \
             mock.patch("app.services.data_manager.LoRaReceiver", return_value=DummyLoRaRx()), \
             mock.patch("app.services.data_manager.Database") as db_cls:
            # Real SQLite DB for storage health check
            from app.storage.database import Database
            db_cls.return_value = Database(self.db_path)
            self.dm = DataManager()
            self.dm.db = db_cls.return_value

    def tearDown(self):
        try:
            self.dm.db.close()
        except Exception:
            pass
        self.tmp.cleanup()

    def test_sensor_disconnected_reports_disconnected(self):
        state = {
            "sensor": {"connected": False, "error": "No sensor"},
            "thermal": {"available": False},
            "detection": {"available": False},
            "lora": {"transmitter": {"enabled": False, "initialized": False}, "receiver": {"available": False}},
            "wifi": {"state": "connecting", "verified": True, "stale": False, "operation_mode": "development", "active": False},
            "gps": {"enabled": False, "available": False, "fresh": False, "fix": None, "reason": "disabled"},
        }
        health = self.dm._build_health(state, 1000.0)
        self.assertEqual(health["subsystems"]["sensor"]["status"], "disconnected")
        self.assertEqual(health["subsystems"]["thermal"]["status"], "disconnected")
        self.assertEqual(health["subsystems"]["detection"]["status"], "disconnected")

    def test_healthy_sensor_reports_healthy(self):
        state = {
            "sensor": {"connected": True},
            "thermal": {"available": True},
            "detection": {"available": True},
            "lora": {"transmitter": {"enabled": True, "initialized": True, "last_tx_ok": True, "packets_sent_ok": 1}, "receiver": {"available": False}},
            "wifi": {"state": "active", "verified": True, "stale": False, "operation_mode": "hotspot", "active": True},
            "gps": {"enabled": True, "available": True, "fresh": True, "fix": {"lat": 1.0, "lon": 2.0}, "reason": "ok"},
        }
        health = self.dm._build_health(state, 1000.0)
        self.assertEqual(health["subsystems"]["sensor"]["status"], "healthy")
        self.assertEqual(health["subsystems"]["thermal"]["status"], "healthy")
        self.assertEqual(health["subsystems"]["detection"]["status"], "healthy")
        self.assertEqual(health["subsystems"]["lora"]["status"], "healthy")
        self.assertEqual(health["subsystems"]["network"]["status"], "healthy")
        self.assertEqual(health["subsystems"]["gps"]["status"], "healthy")

    def test_wifi_stale_reports_stale(self):
        state = {
            "sensor": {"connected": False},
            "thermal": {"available": False},
            "detection": {"available": False},
            "lora": {"transmitter": {"enabled": False, "initialized": False}, "receiver": {}},
            "wifi": {"state": "active", "verified": False, "stale": True, "operation_mode": "hotspot", "active": True},
            "gps": {"enabled": False, "available": False, "fresh": False, "fix": None, "reason": "disabled"},
        }
        health = self.dm._build_health(state, 1000.0)
        self.assertEqual(health["subsystems"]["network"]["status"], "stale")
        self.assertTrue(health["subsystems"]["network"]["stale"])

    def test_gps_unavailable_reports_unavailable(self):
        state = {
            "sensor": {"connected": False},
            "thermal": {"available": False},
            "detection": {"available": False},
            "lora": {"transmitter": {"enabled": False, "initialized": False}, "receiver": {}},
            "wifi": {"state": "connecting", "verified": True, "stale": False, "operation_mode": "development", "active": False},
            "gps": {"enabled": True, "available": False, "fresh": False, "fix": None, "reason": "no_candidate_port"},
        }
        health = self.dm._build_health(state, 1000.0)
        self.assertEqual(health["subsystems"]["gps"]["status"], "unavailable")

    def test_lora_enabled_but_not_initialized_reports_disconnected(self):
        state = {
            "sensor": {"connected": False},
            "thermal": {"available": False},
            "detection": {"available": False},
            "lora": {"transmitter": {"enabled": True, "initialized": False, "last_error": "init failed"}, "receiver": {}},
            "wifi": {"state": "connecting", "verified": True, "stale": False, "operation_mode": "development", "active": False},
            "gps": {"enabled": False, "available": False, "fresh": False, "fix": None},
        }
        health = self.dm._build_health(state, 1000.0)
        self.assertEqual(health["subsystems"]["lora"]["status"], "disconnected")


if __name__ == "__main__":
    unittest.main()
