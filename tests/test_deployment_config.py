import os, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class TestDeploymentConfig(unittest.TestCase):
    def test_default_ssid_canonical(self):
        old = os.environ.pop('AERIS_HOTSPOT_SSID', None)
        try:
            import importlib, app.config as cfg
            importlib.reload(cfg)
            self.assertEqual(cfg.HOTSPOT_SSID, 'AERIS-GroundStation')
        finally:
            if old is not None:
                os.environ['AERIS_HOTSPOT_SSID'] = old
                import importlib, app.config as cfg
                importlib.reload(cfg)

    def test_env_example_has_canonical_ssid(self):
        text = (ROOT / 'config/aeris-groundstation.env.example').read_text()
        self.assertIn('AERIS_HOTSPOT_SSID=AERIS-GroundStation', text)
        self.assertNotIn('AERIS_HOTSPOT_PASSWORD=pi12345678', text)

    def test_hotspot_script_configurable_interface(self):
        text = (ROOT / 'scripts/setup_hotspot_nmcli.sh').read_text()
        self.assertIn('AERIS-GroundStation', text)
        self.assertIn('AERIS_HOTSPOT_IFNAME', text)
        self.assertIn('detect_wifi_ifname', text)
        self.assertIn('/sys/class/net/wl*', text)


if __name__ == '__main__':
    unittest.main()
