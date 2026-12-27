from __future__ import annotations

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import httpx

from oxii.core.config import AppEnv, get_settings


async def smoke() -> None:
    if get_settings().app_env is not AppEnv.DEVELOPMENT:
        raise RuntimeError("Smoke test requires the development environment")
    credentials_file = Path("/workspace/.oxii-demo-credentials")
    contents = await asyncio.to_thread(credentials_file.read_text, encoding="utf-8")
    credentials = dict(line.split("=", 1) for line in contents.splitlines())
    web_url = os.environ.get("OXII_SMOKE_WEB_URL", "http://web:3000")
    headers = {"Host": "127.0.0.1:3000", "Origin": "http://127.0.0.1:3000"}
    async with httpx.AsyncClient(base_url=web_url, headers=headers, timeout=15) as client:
        login = await client.post(
            "/api/auth/login",
            json={
                "email": credentials["OXII_DEMO_EMAIL"],
                "password": credentials["OXII_DEMO_PASSWORD"],
            },
        )
        login.raise_for_status()
        submitted = await client.post(
            "/api/jobs",
            json={"task": "Validate the OXII development workflow"},
            headers={"Idempotency-Key": f"smoke-{uuid4()}"},
        )
        submitted.raise_for_status()
        job_id = submitted.json()["data"]["job_id"]
        for _ in range(30):
            response = await client.get(f"/api/jobs/{job_id}")
            response.raise_for_status()
            status = response.json()["data"]["status"]
            if status == "completed":
                events = await client.get(f"/api/jobs/{job_id}/events")
                events.raise_for_status()
                if not events.json()["data"]["items"]:
                    raise RuntimeError("Completed job has no events")
                print("Smoke test passed: login, job completion, and events")
                return
            if status in {"failed", "dispatch_failed", "cancelled"}:
                raise RuntimeError(f"Job ended with status {status}")
            await asyncio.sleep(1)
    raise RuntimeError("Job did not complete within 30 seconds")


if __name__ == "__main__":
    asyncio.run(smoke())
