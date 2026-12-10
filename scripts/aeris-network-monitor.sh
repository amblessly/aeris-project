#!/usr/bin/env bash
set -euo pipefail

# AERIS network monitor: keeps primary ALFA AP healthy and logs status.
# Runs as root (systemd). Does NOT switch wlan0 out of STA mode unless
# AERIS_WIFI_FAILOVER_ALLOW_SYSTEM_CHANGES=1 and a safe backup AP strategy is configured.

ENV_FILE="${AERIS_ENV_FILE:-/etc/aeris/aeris.env}"
if [[ -f "$ENV_FILE" ]]; then
  # shellcheck disable=SC1090
  set -a; source "$ENV_FILE"; set +a
fi

PRIMARY_IFACE="${AERIS_WIFI_PRIMARY_IFACE:-wlan1}"
BACKUP_IFACE="${AERIS_WIFI_BACKUP_IFACE:-wlan0}"
AP_CON="${AERIS_WIFI_AP_CON_NAME:-aeris-ap-alfa}"
BACKUP_CON="${AERIS_WIFI_BACKUP_AP_CON_NAME:-aeris-ap-backup}"
SSID="${AERIS_HOTSPOT_SSID:-AERIS-GroundStation}"
HOTSPOT_IP="${AERIS_HOTSPOT_IP:-192.168.4.1}"
BAND="${AERIS_WIFI_BAND:-a}"
CHANNEL="${AERIS_WIFI_CHANNEL:-36}"
ALLOW_CHANGES="${AERIS_WIFI_FAILOVER_ALLOW_SYSTEM_CHANGES:-0}"
LOG="${AERIS_NETWORK_LOG:-/var/log/aeris-network-monitor.log}"
STATE_DIR="/var/lib/aeris"
STATE_FILE="$STATE_DIR/network-state.json"
mkdir -p "$STATE_DIR" "$(dirname "$LOG")"

log() { printf '%s %s\n' "$(date -Is)" "$*" | tee -a "$LOG" >/dev/null; }

has_iface() { ip link show dev "$1" >/dev/null 2>&1; }
is_ap_up() {
  local iface="$1"
  iw dev "$iface" info 2>/dev/null | grep -q "type AP" || return 1
  ip -4 addr show dev "$iface" 2>/dev/null | grep -q "$HOTSPOT_IP" || return 1
  return 0
}

bring_up_primary() {
  if ! has_iface "$PRIMARY_IFACE"; then
    log "primary_missing iface=$PRIMARY_IFACE"
    return 1
  fi
  if nmcli -t -f NAME con show | grep -Fxq "$AP_CON"; then
    if ! is_ap_up "$PRIMARY_IFACE"; then
      log "primary_ap_down attempting_reconnect iface=$PRIMARY_IFACE con=$AP_CON"
      nmcli con up "$AP_CON" ifname "$PRIMARY_IFACE" >/dev/null 2>&1 || true
      sleep 2
    fi
  else
    log "primary_con_missing con=$AP_CON (run setup script)"
    return 1
  fi
  if is_ap_up "$PRIMARY_IFACE"; then
    log "primary_ap_ok iface=$PRIMARY_IFACE ssid=$SSID"
    return 0
  fi
  log "primary_ap_not_ready iface=$PRIMARY_IFACE"
  return 1
}

write_state() {
  local primary_ok="$1" backup_ok="$2" ap_iface="$3" reason="$4"
  python3 - "$STATE_FILE" "$primary_ok" "$backup_ok" "$ap_iface" "$reason" "$PRIMARY_IFACE" "$BACKUP_IFACE" <<'PY'
import json,sys,time,os
path,primary_ok,backup_ok,ap_iface,reason,primary,backup=sys.argv[1:8]
data={
  "timestamp": time.time(),
  "primary_interface": primary,
  "backup_interface": backup,
  "primary_ok": primary_ok=="1",
  "backup_ok": backup_ok=="1",
  "active_ap_interface": ap_iface or None,
  "reason": reason,
}
tmp=path+".tmp"
with open(tmp,"w") as f: json.dump(data,f)
os.replace(tmp,path)
PY
}

main_once() {
  local primary_ok=0 backup_ok=0 ap_iface="" reason=""
  if bring_up_primary; then
    primary_ok=1; ap_iface="$PRIMARY_IFACE"; reason="primary_active"
  else
    reason="primary_unhealthy"
  fi

  # Backup: report availability only. Do not disrupt an active STA management link.
  if has_iface "$BACKUP_IFACE"; then
    backup_ok=1
  fi

  if [[ $primary_ok -eq 0 ]]; then
    if [[ "$ALLOW_CHANGES" == "1" ]]; then
      log "failover_requested but automatic STA->AP failover on $BACKUP_IFACE is disabled by safety guard (would disrupt active management STA)."
      reason="primary_unhealthy_backup_not_switched_safety"
    else
      log "primary_unhealthy; failover disabled or unsafe"
    fi
  fi

  write_state "$primary_ok" "$backup_ok" "$ap_iface" "$reason"
}

log "aeris-network-monitor start primary=$PRIMARY_IFACE backup=$BACKUP_IFACE allow_changes=$ALLOW_CHANGES"
while true; do
  main_once || true
  sleep 10
done
