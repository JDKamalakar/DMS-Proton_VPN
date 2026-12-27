# Changelog

## [1.2.7] - 2026-12-27

### Added
- Automatic Proton API app version resolution (`resolve_app_version.py`) defaulting to `5.5.0` and automatically probing newer versions when Proton rejects the current version with HTTP 422 / API error `5003`.

### Changed
- Updated `install_backend_headless.sh` to apply the auto-resolved `PVPN_APPVERSION` override even if the upstream `pVPN` installer fails or is rate-limited (HTTP 403).
- Updated `check_backend.py` to probe the currently configured `PVPN_APPVERSION` (or default) via `resolve_app_version.py` and report `app_version` and `suggested_app_version`.
- Updated `ProtonVPNSettings.qml` to show a clear "Proton API Version Override Needed" message instead of "Update Available" when `api_unsupported` is triggered on an already up-to-date backend.
- Replaced rotating refresh arrows in `ProtonVPNWidget.qml` with `DLoadingIndicator`.
- Hidden the Connection Details panel when disconnected and added smooth slide-in/slide-out animation when connecting/disconnecting so the Connect section uses the full available height in limited-space layouts like Control Center.
