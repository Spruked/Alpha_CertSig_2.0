# Development Log

## 2026-12-10

- Added `tree.txt`, a file-and-folder tree for the tracked project structure.
- Added `structure_tree.txt`, a folder-only project structure tree.
- Enabled the local `alphacertsig-site.service` user service for the FastAPI origin on `127.0.0.1:3700`.
- Configured automatic startup and crash recovery with systemd (`Restart=always`, 5-second retry).
- Confirmed user lingering is enabled for reboot persistence.
- Confirmed the existing Cloudflare Tunnel route serves `alphacertsig.com` to port 3700.
- Verified `https://alphacertsig.com/api/health` returns HTTP 200 after startup and crash recovery.
