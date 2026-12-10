#!/usr/bin/env bash
# Reproducible commands used for the real_hardware_audit_20261210 evidence capture.
# Run on the target Raspberry Pi in the aeris-project repo. Review before running.
set -u

OUT="docs/test_evidence/real_hardware_audit_20261210"
mkdir -p "$OUT"

date -Iseconds | tee "$OUT/_run_timestamp.txt"
uname -a | tee "$OUT/_uname.txt"
cat /etc/os-release > "$OUT/_os_release.txt"
lscpu > "$OUT/_lscpu.txt"
free -h > "$OUT/_free_h.txt"
df -h > "$OUT/_df_h.txt"
vcgencmd measure_temp > "$OUT/_vcgencmd_temp.txt" 2>&1 || true
vcgencmd get_throttled > "$OUT/_vcgencmd_throttled.txt" 2>&1 || true

i2cdetect -y 1 > "$OUT/_i2cdetect_1.txt" 2>&1 || true
lsusb > "$OUT/_lsusb.txt" 2>&1 || true
lsusb -t > "$OUT/_lsusb_t.txt" 2>&1 || true
ip -br link > "$OUT/_ip_link.txt" 2>&1 || true
ip -br addr > "$OUT/_ip_addr.txt" 2>&1 || true
iw dev > "$OUT/_iw_dev.txt" 2>&1 || true
nmcli -t -f DEVICE,TYPE,STATE,CONNECTION dev status > "$OUT/_nmcli_dev.txt" 2>&1 || true
ethtool -i wlan1 > "$OUT/_ethtool_wlan1.txt" 2>&1 || true
ls -la /dev/serial/by-id/ > "$OUT/_serial_by_id.txt" 2>&1 || true

systemctl status aeris --no-pager -l > "$OUT/_service_aeris.txt" 2>&1 || true
systemctl status aeris-network-monitor --no-pager -l > "$OUT/_service_monitor.txt" 2>&1 || true
ss -ltnp > "$OUT/_ss_ltnp.txt" 2>&1 || true

for ep in /api/status /api/thermal/latest /api/system /api/network /api/detections /api/location/local /api/gps/wireless; do
  name=$(echo "$ep" | tr '/?' '__' | sed 's/^_//')
  curl -s "http://127.0.0.1:5000$ep" > "$OUT/${name}.json"
done

python3 -m unittest discover -s tests -p 'test_*.py' > "$OUT/unittest_output.txt" 2>&1 || true

echo "DONE"
