# Architecture

## Components

1. **Windows monitoring PC** — remains connected to the MYOP Wi-Fi network.
2. **Ookla Speedtest CLI** — measures the internet connection available to that PC.
3. **FastAPI agent** — exposes health, test, history, and dashboard endpoints.
4. **SQLite** — stores each successful test in `myop_history.db` beside `app.py`.
5. **n8n** — schedules the test and passes the JSON response to Gmail.
6. **Browser dashboard** — reads history from the FastAPI `/history` endpoint and renders trend charts.

## Data flow

A scheduled n8n HTTP Request calls `GET /test`. The agent runs Ookla, normalizes bandwidth to Mbps, attaches an Asia/Kolkata timestamp, stores the result in SQLite, and returns the same JSON fields to n8n. n8n uses that response to build the Gmail report.

The dashboard calls `GET /history?days=N` and displays the stored records. It does not run a speed test by itself.

## API

| Endpoint | Purpose |
|---|---|
| `GET /` | Service information and useful endpoint paths |
| `GET /health` | Health check |
| `GET /test` | Run Ookla and save a successful result |
| `GET /history?days=30` | Return stored tests for the selected period |
| `GET /dashboard` | Serve the browser dashboard |

## Database

The SQLite table `speed_tests` stores:

- timestamp
- Wi-Fi name
- ISP
- download Mbps
- upload Mbps
- ping milliseconds
- jitter milliseconds
- packet loss percentage

The database is runtime data and should not be committed to Git.
