# MYOP ISP Monitor

A lightweight internet-performance monitoring agent for the MYOP Wi-Fi network. It runs Ookla Speedtest from a Windows PC, exposes results through a FastAPI service, stores successful tests in SQLite, and provides a browser dashboard for historical trends. n8n can call the test endpoint on a schedule and send Gmail reports.

## Features

- Ookla Speedtest CLI integration on Windows.
- FastAPI endpoints for health checks and on-demand tests.
- SQLite history for download, upload, latency, jitter, and packet loss.
- Minimal browser dashboard with 7-, 30-, 90-, and 365-day filters.
- n8n and Gmail integration for scheduled reports and alerts.

## Architecture

```text
n8n Schedule Trigger
        |
        v
Windows FastAPI agent (/test)
        |
        +---- Ookla Speedtest CLI
        |
        +---- SQLite history (myop_history.db)
        |
        +---- Gmail report via n8n
                    ^
                    |
             /history API

Browser ---- /dashboard
```

## Requirements

- Windows 10/11 PC connected to the Wi-Fi network being monitored.
- Python 3.12 or later.
- Ookla Speedtest CLI installed at `C:\\Tools\\Ookla\\speedtest.exe` (or update `SPEEDTEST` in `app.py`).
- Git (optional, for development).
- n8n running on the same machine or a network location that can reach the agent.

## Local setup

Open PowerShell:

```powershell
cd C:\MYOP\ISP-Monitor
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks virtual-environment activation:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\venv\Scripts\Activate.ps1
```

Start the agent:

```powershell
python -m uvicorn app:app --host 0.0.0.0 --port 8000
```

Open:

- Health: http://localhost:8000/health
- Run a speed test: http://localhost:8000/test
- Dashboard: http://localhost:8000/dashboard
- History API: http://localhost:8000/history?days=30

The first successful test creates `myop_history.db` beside `app.py`. Each successful call to `/test` appends one record. Existing test results from before SQLite history was added are not backfilled.

## n8n integration

Use an HTTP Request node:

- Method: `GET`
- URL: `http://host.docker.internal:8000/test` when n8n runs in Docker Desktop on the same Windows host.
- Connect the Gmail node after the speed-test HTTP Request node.

The `/test` response retains the fields used by the existing Gmail template: `timestamp`, `wifi`, `isp`, `download_mbps`, `upload_mbps`, `ping_ms`, `jitter_ms`, and `packet_loss`.

## Important operational notes

- The dashboard shows only measurements collected after SQLite history was introduced.
- The dashboard is served by the same FastAPI process; no separate web server is required.
- The dashboard loads Chart.js from jsDelivr, so charts need internet access in the browser.
- Keep the Windows PC awake, connected to the monitored Wi-Fi, and running the Python agent and Docker/n8n at the scheduled time.
- The agent currently listens on all network interfaces and has no authentication. Do not expose port 8000 to the public internet. Restrict access with Windows Firewall and add authentication before wider deployment.
- A successful speed test means the test completed; it does not mean performance is within a desired threshold. Review packet loss and latency warnings separately.

## Project layout

```text
.
├── app.py
├── requirements.txt
├── .gitignore
└── docs/
    ├── architecture.md
    └── n8n-setup.md
```

## License

No license has been added yet. All rights remain with the repository owner unless a license is added.
