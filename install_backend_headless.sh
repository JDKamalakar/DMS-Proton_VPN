#!/bin/bash
set -e

# Run the official installer (do not abort if GitHub rate-limits with 403)
if ! curl -fsSL https://raw.githubusercontent.com/YourDoritos/pVPN/main/install.sh | bash; then
    echo "Warning: pVPN installer failed or was rate-limited; continuing to apply compatibility settings..." >&2
fi

# Ensure pvpnctl & pvpnd do not require password when invoked
SUDOERS_FILE="/etc/sudoers.d/pvpn"
SUDO_RULE="%pvpn ALL=(ALL) NOPASSWD: /usr/local/bin/pvpnctl, /usr/local/bin/pvpnd, /usr/local/bin/pvpn"

if [ ! -f "$SUDOERS_FILE" ] || ! grep -q "NOPASSWD: /usr/local/bin/pvpnctl" "$SUDOERS_FILE"; then
    echo "$SUDO_RULE" > "$SUDOERS_FILE"
    chmod 0440 "$SUDOERS_FILE"
fi

# Ensure Proton API floor version compatibility override is in place
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_APP_VERSION="5.5.0"
APP_VERSION="$DEFAULT_APP_VERSION"
if [ -f "${SCRIPT_DIR}/resolve_app_version.py" ] && command -v python3 >/dev/null 2>&1; then
    RESOLVED="$(python3 "${SCRIPT_DIR}/resolve_app_version.py" 2>/dev/null || true)"
    if [[ "$RESOLVED" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
        APP_VERSION="$RESOLVED"
    fi
fi

OVERRIDE_DIR="/etc/systemd/system/pvpnd.service.d"
OVERRIDE_FILE="${OVERRIDE_DIR}/version.conf"
mkdir -p "$OVERRIDE_DIR"
cat << EOF > "$OVERRIDE_FILE"
[Service]
Environment=PVPN_APPVERSION=linux-vpn@${APP_VERSION}
Environment=PVPN_USERAGENT="ProtonVPN/${APP_VERSION} (Linux; go-pvpn)"
EOF

# Ensure invoking user is added to pvpn group
INVOKING_USER="${PKEXEC_UID:-$SUDO_USER}"
if [ -n "$INVOKING_USER" ]; then
    USERNAME=$(id -nu "$INVOKING_USER" 2>/dev/null || echo "")
    if [ -n "$USERNAME" ]; then
        usermod -aG pvpn "$USERNAME" 2>/dev/null || true
    fi
fi

systemctl daemon-reload 2>/dev/null || true
systemctl restart pvpnd 2>/dev/null || true
exit 0
