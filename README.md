# FastAPI Uvicorn Workers Test

This test compares how different Uvicorn worker counts handle 10 concurrent requests when each request sleeps for a fixed delay. It demonstrates the difference between async-friendly waits and event-loop-blocking work.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Endpoints

- `/ping`: health check.
- `/slow`: synchronous endpoint (runs in FastAPI threadpool). Uses `time.sleep`.
- `/slow_blocking`: async endpoint that blocks the event loop with `time.sleep` (for demonstration).

## Run benchmark

```bash
python run_benchmark.py
```

The script spins up Uvicorn with 1, 3, and 5 workers in sequence, fires 10 concurrent requests to `/slow_blocking`, and prints JSON timing stats.

## Sample results (blocking endpoint)

Test settings: 10 concurrent requests, `delay=1.5s`.

```json
{
  "total_requests": 10,
  "delay_seconds": 1.5,
  "path": "/slow_blocking",
  "results": [
    {
      "workers": 1,
      "total_time": 15.0484,
      "avg_latency": 8.2795,
      "min_latency": 1.5136,
      "max_latency": 15.0440
    },
    {
      "workers": 3,
      "total_time": 7.5294,
      "avg_latency": 3.6173,
      "min_latency": 1.5115,
      "max_latency": 7.5274
    },
    {
      "workers": 5,
      "total_time": 6.0232,
      "avg_latency": 2.7142,
      "min_latency": 1.5101,
      "max_latency": 6.0212
    }
  ]
}
```

Notes:
- `/slow` uses `def` and runs in FastAPI's threadpool, so even with 1 worker it can handle multiple concurrent requests when the work is I/O wait.
- `/slow_blocking` blocks the event loop, so requests are queued per worker. Increasing worker count reduces total time.
