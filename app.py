from fastapi import FastAPI
import time

app = FastAPI()


@app.get("/ping")
async def ping() -> dict:
    return {"status": "ok"}


@app.get("/slow")
def slow(delay: float = 1.5) -> dict:
    time.sleep(delay)
    return {"delay": delay, "status": "done", "mode": "sync_threadpool"}


@app.get("/slow_blocking")
async def slow_blocking(delay: float = 1.5) -> dict:
    time.sleep(delay)
    return {"delay": delay, "status": "done", "mode": "blocking_event_loop"}
