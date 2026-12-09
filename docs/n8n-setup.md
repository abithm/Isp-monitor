# n8n workflow setup

This project is designed to work with the existing n8n workflow.

## Suggested node sequence

1. **Schedule Trigger** — daily at 09:00, timezone `Asia/Kolkata`.
2. **HTTP Request (health, optional)** — `GET http://host.docker.internal:8000/health`.
3. **HTTP Request (speed test)** — `GET http://host.docker.internal:8000/test`.
4. **Gmail** — send the report using the JSON output of the speed-test node.

When n8n runs in Docker Desktop on the same Windows host, use `host.docker.internal` to reach the Windows agent. Do not use `localhost` in the container URL.

## Gmail template fields

Reference the speed-test node directly if another node (such as the health check) is also in the workflow. Replace `HTTP Request1` below with the exact name of your speed-test node if it differs.

- `$('HTTP Request1').item.json.timestamp`
- `$('HTTP Request1').item.json.wifi`
- `$('HTTP Request1').item.json.isp`
- `$('HTTP Request1').item.json.download_mbps`
- `$('HTTP Request1').item.json.upload_mbps`
- `$('HTTP Request1').item.json.ping_ms`
- `$('HTTP Request1').item.json.jitter_ms`
- `$('HTTP Request1').item.json.packet_loss`

## Important

- The speed-test endpoint runs a real Ookla test and may take up to three minutes.
- Every successful call to `/test` is saved in SQLite. Avoid executing it repeatedly just to refresh the dashboard.
- Keep the Windows PC awake and connected to the target Wi-Fi.
- Do not commit Gmail OAuth credentials, passwords, tokens, or exported credential data.
