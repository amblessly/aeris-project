#!/usr/bin/env bash
set -euo pipefail

ENV_FILE="${AERIS_ENV_FILE:-/etc/aeris/aeris.env}"
if [[ -f "$ENV_FILE" ]]; then
  # shellcheck disable=SC1090
  set -a; source "$ENV_FILE"; set +a
fi

PRIMARY_IFACE="${AERIS_WIFI_PRIMARY_IFACE:-wlan1}"
AP_CON="${AERIS_WIFI_AP_CON_NAME:-aeris-ap-alfa}"
SSID="${AERIS_HOTSPOT_SSID:-AERIS-GroundStation}"

LOG="/var/log/aeris-alfa-hotplug.log"
mkdir -p "$(dirname "$LOG")"
log() { printf '%s %s\n' "$(date -Is)" "$*" | tee -a "$LOG" >/dev/null; }

log "hotplug_triggered iface=$PRIMARY_IFACE con=$AP_CON"

# Wait for interface to appear (up to 15s)
for i in $(seq 1 30); do
  if ip link show dev "$PRIMARY_IFACE" >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done

if ! ip link show dev "$PRIMARY_IFACE" >/dev/null 2>&1; then
  log "interface_not_found iface=$PRIMARY_IFACE"
  exit 0
fi

# Verify device is our ALFA (optional but safe): check driver/usb id
DRV=$(basename "$(readlink -f "/sys/class/net/${PRIMARY_IFACE}/device/driver" 2>/dev/null)" 2>/dev/null || true)
if [[ "$DRV" != "mt76x2u" ]]; then
  log "driver_mismatch iface=$PRIMARY_IFACE driver=$DRV (expected mt76x2u) — continuing anyway"
fi

# Ensure reg domain set
if command -v iw >/dev/null 2>&1; then
  iw reg set PH >/dev/null 2>&1 || true
fi

# Bring up NM connection
if nmcli -t -f NAME con show | grep -Fxq "$AP_CON"; then
  log "activating_nm_connection con=$AP_CON iface=$PRIMARY_IFACE"
  nmcli con up "$AP_CON" ifname "$PRIMARY_IFACE" >/dev/null 2>&1 || true
  sleep 2
  if iw dev "$PRIMARY_IFACE" info 2>/dev/null | grep -q "type AP"; then
    log "ap_active iface=$PRIMARY_IFACE ssid=$SSID"
  else
    log "ap_not_confirmed iface=$PRIMARY_IFACE"
  fi
else
  log "nm_connection_missing con=$AP_CON"
fi
