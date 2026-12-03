import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("AERIS_MLX90640_ENABLED", "0")
os.environ.setdefault("AERIS_LORA_ENABLED", "0")

from app.services.data_manager import DataManager  # noqa: E402
from app.storage.database import Database  # noqa: E402


class DS:
    enabled = False
    def read_frame(self): return None
    def status(self): return {"connected": False, "sensor": "MLX90640", "error": "disabled"}


class DT:
    enabled = False
    def status(self):
        class S:
            def to_dict(self): return {"enabled": False, "initialized": False}
        return S()
    def init(self): return False
    def send_packet(self, p): return False, {}


class DR:
    def status(self):
        class S:
            def to_dict(self): return {"available": False, "initialized": False}
        return S()


def snap(iface, exists=True, connected=False, up=None, reason=None):
    if up is None:
        up = bool(connected)
    return {
        "interface": iface,
        "exists": exists,
        "up": up,
        "connected": connected,
        "ssid": "net" if connected else None,
        "signal_dbm": -50 if connected else None,
        "band": "5ghz" if connected else None,
        "ipv4": "192.168.1.2" if connected else None,
        "state": "connected" if connected else "disconnected",
        "reason": reason or ("connected" if connected else "interface_missing" if not exists else "down"),
    }


class TestWifiFailover(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        db = Database(Path(self.tmp.name) / "t.db")
        patches = [
            mock.patch("app.services.data_manager.MLX90640Sensor", return_value=DS()),
            mock.patch("app.services.data_manager.LoRaTransmitter", return_value=DT()),
            mock.patch("app.services.data_manager.LoRaReceiver", return_value=DR()),
            mock.patch("app.services.data_manager.Database", return_value=db),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.dm = DataManager()
        self.dm.db = db
        self.addCleanup(db.close)
        self.addCleanup(self.tmp.cleanup)

    def _cfg(self, enabled=True, primary="wlan1", backup="wlan0", hyst=2, rec=3, backoff=5, max_backoff=60, allow_changes=False):
        return {
            "WIFI_FAILOVER_ENABLED": enabled,
            "WIFI_PRIMARY_IFACE": primary,
            "WIFI_BACKUP_IFACE": backup,
            "WIFI_FAILOVER_HYSTERESIS": hyst,
            "WIFI_FAILOVER_RECOVERY_CHECKS": rec,
            "WIFI_RECONNECT_BACKOFF_S": backoff,
            "WIFI_FAILOVER_MAX_BACKOFF_S": max_backoff,
            "WIFI_FAILOVER_ALLOW_SYSTEM_CHANGES": allow_changes,
            "WIFI_PREFERRED_BAND": "5ghz",
        }

    def _eval(self, now, primary_ok, backup_ok, cfg=None, platform_name="Linux", which_map=None):
        cfg = cfg or self._cfg()
        if which_map is None:
            which_map = {"nmcli": "/usr/bin/nmcli", "iw": "/usr/sbin/iw", "ip": "/usr/sbin/ip"}

        def fake_which(cmd):
            return which_map.get(cmd)

        def fake_snap(iface):
            if iface == cfg["WIFI_PRIMARY_IFACE"]:
                return snap(iface, exists=True, connected=bool(primary_ok))
            if iface == cfg["WIFI_BACKUP_IFACE"]:
                return snap(iface, exists=True, connected=bool(backup_ok))
            return snap(iface, exists=False, connected=False)

        with mock.patch.multiple("app.services.data_manager", **cfg), \
             mock.patch("app.services.data_manager.platform.system", return_value=platform_name), \
             mock.patch("app.services.data_manager.shutil.which", side_effect=fake_which), \
             mock.patch.object(self.dm, "_wifi_iface_snapshot", side_effect=fake_snap):
            return self.dm._evaluate_wifi_failover(now)

    def test_disabled_by_default_config(self):
        st = self._eval(100.0, True, True, cfg=self._cfg(enabled=False))
        self.assertEqual(st["failover_state"], "disabled")
        self.assertEqual(st["failover_reason"], "disabled_by_config")

    def test_primary_healthy_selected(self):
        st = self._eval(100.0, True, True)
        self.assertEqual(st["active_interface"], "wlan1")
        self.assertIn(st["failover_state"], ("primary_active", "degraded"))

    def test_backup_takeover_on_primary_unhealthy(self):
        # initial primary healthy
        self._eval(100.0, True, True)
        # two unhealthy checks with hyst=2
        self._eval(105.0, False, True)
        st = self._eval(110.0, False, True)
        self.assertEqual(st["active_interface"], "wlan0")
        self.assertEqual(st["failover_state"], "backup_active")
        self.assertEqual(st["failover_reason"], "primary_unhealthy_backup_healthy")

    def test_primary_recovery_hysteresis(self):
        cfg = self._cfg(hyst=2, rec=3)
        self._eval(100.0, True, True, cfg=cfg)
        self._eval(105.0, False, True, cfg=cfg)
        self._eval(110.0, False, True, cfg=cfg)  # failover to backup
        # primary recovers but needs 3 checks
        self._eval(115.0, True, True, cfg=cfg)
        self._eval(120.0, True, True, cfg=cfg)
        st = self._eval(125.0, True, False, cfg=cfg)  # backup now bad, primary good 3rd
        self.assertEqual(st["active_interface"], "wlan1")
        self.assertEqual(st["failover_state"], "primary_active")

    def test_backoff_when_no_backup(self):
        cfg = self._cfg(hyst=1, backoff=5, max_backoff=10)
        self._eval(100.0, True, False, cfg=cfg)
        st1 = self._eval(105.0, False, False, cfg=cfg)
        self.assertEqual(st1["failover_state"], "degraded")
        self.assertGreater(float(st1.get("backoff_until_ts", 0)), 105.0)
        # within backoff window, no repeated switch spam; state remains degraded
        st2 = self._eval(106.0, False, True, cfg=cfg)
        self.assertEqual(st2["failover_state"], "degraded")
        self.assertEqual(st2["active_interface"], "wlan1")

    def test_missing_utilities(self):
        st = self._eval(100.0, True, True, which_map={})
        self.assertEqual(st["failover_state"], "unavailable")
        self.assertEqual(st["failover_reason"], "network_utilities_unavailable")

    def test_missing_interfaces_unconfigured(self):
        st = self._eval(100.0, True, True, cfg=self._cfg(primary="", backup="wlan0"))
        self.assertEqual(st["failover_state"], "unconfigured")

    def test_dev_protection_no_system_changes(self):
        cfg = self._cfg(allow_changes=True)  # allow flag on, but we still guard by platform/command; no nmcli connect effect tested
        with mock.patch("app.services.data_manager._run_cmd") as run_cmd:
            st = self._eval(100.0, False, True, cfg=cfg)
            self.assertFalse(st.get("system_changes_applied"))
            # should not have called nmcli dev connect in this controlled path because target becomes backup and is connected
            for c in run_cmd.call_args_list:
                self.assertNotIn("connect", c.args[0])


if __name__ == "__main__":
    unittest.main()
