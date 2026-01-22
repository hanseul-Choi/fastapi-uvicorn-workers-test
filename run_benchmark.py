import asyncio
import json
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from typing import List

import httpx


@dataclass
class Result:
    workers: int
    total_time: float
    per_request: List[float]


async def wait_for_server(base_url: str, timeout_s: float = 10.0) -> None:
    start = time.perf_counter()
    async with httpx.AsyncClient() as client:
        while True:
            try:
                resp = await client.get(f"{base_url}/ping", timeout=1.0)
                if resp.status_code == 200:
                    return
            except httpx.HTTPError:
                pass

            if time.perf_counter() - start > timeout_s:
                raise RuntimeError("Server did not start in time.")

            await asyncio.sleep(0.1)


async def run_requests(
    base_url: str, delay: float, total_requests: int, path: str
) -> Result:
    timeout = httpx.Timeout(connect=5.0, read=60.0, write=5.0, pool=60.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        start_all = time.perf_counter()

        async def one_request() -> float:
            start = time.perf_counter()
            await client.get(f"{base_url}{path}", params={"delay": delay})
            return time.perf_counter() - start

        per_request = await asyncio.gather(*[one_request() for _ in range(total_requests)])
        total_time = time.perf_counter() - start_all

    return Result(workers=0, total_time=total_time, per_request=per_request)


def start_server(port: int, workers: int) -> subprocess.Popen:
    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "app:app",
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
        "--workers",
        str(workers),
    ]
    return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def stop_server(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    proc.send_signal(signal.SIGTERM)
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


async def main() -> None:
    workers_list = [1, 3, 5]
    total_requests = 10
    delay = 1.5
    path = "/slow_blocking"
    base_port = 8001
    results: List[Result] = []

    for idx, workers in enumerate(workers_list):
        port = base_port + idx
        base_url = f"http://127.0.0.1:{port}"
        proc = start_server(port, workers)
        try:
            await wait_for_server(base_url)
            result = await run_requests(base_url, delay, total_requests, path)
            result.workers = workers
            results.append(result)
        finally:
            stop_server(proc)

    summary = {
        "total_requests": total_requests,
        "delay_seconds": delay,
        "path": path,
        "results": [
            {
                "workers": r.workers,
                "total_time": r.total_time,
                "avg_latency": sum(r.per_request) / len(r.per_request),
                "min_latency": min(r.per_request),
                "max_latency": max(r.per_request),
            }
            for r in results
        ],
    }

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
