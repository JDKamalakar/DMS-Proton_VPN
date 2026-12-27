#!/usr/bin/env python3
"""Resolve a Proton VPN linux-vpn app version accepted by Proton's API.

The plugin ships with DEFAULT_APP_VERSION as the currently working version.
If Proton's API rejects it with HTTP 422 / Code 5003 (app version no longer
supported), this helper automatically probes newer versions and returns the
first one accepted by the API.
"""

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

DEFAULT_APP_VERSION = "5.5.0"
API_PROBE_URL = "https://vpn-api.proton.me/vpn/v2"
SYSTEMD_ENV_CMD = ["systemctl", "show", "pvpnd", "-p", "Environment", "--no-pager"]


def _parse_version(ver):
    parts = [int(x) for x in ver.lstrip("v").split(".") if x.isdigit()]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def get_configured_version():
    """Return the version configured in pvpnd's systemd Environment, or ''."""
    try:
        out = subprocess.check_output(
            SYSTEMD_ENV_CMD, stderr=subprocess.DEVNULL, timeout=3
        ).decode("utf-8", errors="ignore")
        m = re.search(r"PVPN_APPVERSION=linux-vpn@([0-9]+\.[0-9]+\.[0-9]+)", out)
        if m:
            return m.group(1)
    except Exception:
        pass
    return ""


def probe_version(ver, timeout=3):
    """Check whether Proton's API accepts linux-vpn@<ver>.

    Returns:
        True  - accepted (any response other than HTTP 422 with Code 5003)
        False - explicitly rejected as unsupported (HTTP 422 with Code 5003)
        None  - inconclusive (network error / timeout)
    """
    req = urllib.request.Request(
        API_PROBE_URL,
        headers={
            "User-Agent": f"ProtonVPN/{ver} (Linux; go-pvpn)",
            "x-pm-appversion": f"linux-vpn@{ver}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout):
            return True
    except urllib.error.HTTPError as e:
        if e.code == 422:
            body = e.read().decode("utf-8", errors="ignore")
            if "5003" in body:
                return False
        return True
    except Exception:
        return None


def _candidate_versions(start_ver):
    """Generate newer candidate versions to probe after start_ver is rejected."""
    major, minor, _ = _parse_version(start_ver)
    seen = set()
    candidates = []

    def add(v):
        if v not in seen and _parse_version(v) > _parse_version(start_ver):
            seen.add(v)
            candidates.append(v)

    # Step up minor versions in the current major release
    for m in (minor + 1, minor + 2, minor + 5, minor + 10, minor + 20):
        add(f"{major}.{m}.0")

    # Then step up major versions
    for maj in range(major + 1, major + 6):
        add(f"{maj}.0.0")
        add(f"{maj}.5.0")

    return candidates


def resolve_version(current=None):
    """Return (resolved_version, current_version, current_supported)."""
    cur = (current or get_configured_version() or DEFAULT_APP_VERSION).strip()
    cur_ok = probe_version(cur)

    # Accepted or offline/inconclusive: keep current (or default if none set)
    if cur_ok is not False:
        return cur, cur, cur_ok

    # Current version was rejected with 5003; try default if it is newer
    if _parse_version(DEFAULT_APP_VERSION) > _parse_version(cur):
        def_ok = probe_version(DEFAULT_APP_VERSION)
        if def_ok is True:
            return DEFAULT_APP_VERSION, cur, False

    # Otherwise search newer candidates
    base = (
        DEFAULT_APP_VERSION
        if _parse_version(DEFAULT_APP_VERSION) > _parse_version(cur)
        else cur
    )
    for cand in _candidate_versions(base):
        res = probe_version(cand)
        if res is True:
            return cand, cur, False
        if res is None:
            # Network became unreachable; stop probing
            break

    return cur, cur, False


def main():
    current_arg = os.environ.get("PVPN_CURRENT_VERSION", "").strip() or None
    resolved, current, supported = resolve_version(current_arg)
    if "--json" in sys.argv:
        print(
            json.dumps(
                {
                    "default_version": DEFAULT_APP_VERSION,
                    "current_version": current,
                    "resolved_version": resolved,
                    "supported": supported,
                }
            )
        )
    else:
        print(resolved)


if __name__ == "__main__":
    main()
