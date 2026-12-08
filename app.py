
from fastapi import FastAPI
from datetime import datetime
from zoneinfo import ZoneInfo
import subprocess
import json

app = FastAPI(title="MYOP ISP Monitor")

SPEEDTEST = r"C:\Tools\Ookla\speedtest.exe"

@app.get("/")
def home():
    return {
        "system": "MYOP ISP Monitor",
        "status": "running"
    }

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/test")
def test():
    try:
        result = subprocess.run(
            [
                SPEEDTEST,
                "--accept-license",
                "--accept-gdpr",
                "--format=json"
            ],
            capture_output=True,
            text=True,
            timeout=180
        )

        if result.returncode != 0:
            return {
                "status": "failed",
                "error": result.stderr
            }

        data = json.loads(result.stdout)

        return {
            "status": "success",
            "wifi": "MYOP",
            "timestamp": datetime.now(
                ZoneInfo("Asia/Kolkata")
            ).isoformat(),
            "isp": data.get("isp"),
            "download_mbps": round(
                data["download"]["bandwidth"] * 8 / 1000000, 2
            ),
            "upload_mbps": round(
                data["upload"]["bandwidth"] * 8 / 1000000, 2
            ),
            "ping_ms": data["ping"]["latency"],
            "jitter_ms": data["ping"]["jitter"],
            "packet_loss": data.get("packetLoss")
        }

    except Exception as e:
        return {
            "status": "failed",
            "error": str(e)
        }
