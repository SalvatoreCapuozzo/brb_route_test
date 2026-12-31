"""A test of Streamlit Community Cloud: do routes for programs work there? It stores nothing and knows nothing about any project."""
import asyncio
import os
import time
import uuid

import streamlit as st
from starlette.responses import JSONResponse
from starlette.routing import Route

START, STARTED, COUNT = uuid.uuid4().hex[:8], time.time(), {}


def state(request, **more):
    return JSONResponse({"start": START, "up_seconds": round(time.time() - STARTED), "streamlit": st.__version__, "headers": sorted(request.headers.keys()), **more})


async def ping(request):
    return state(request)


async def step(request):
    """Counts the steps of a session. The same step number twice gets the same answer and is counted once."""
    body = await request.json()
    session, number = str(body.get("session", ""))[:40], int(body.get("step", 0))
    if len(COUNT) > 1000:
        COUNT.clear()
    seen = COUNT.setdefault(session, set())
    if len(seen) < 5000:
        seen.add(number)
    return state(request, step=number, steps_seen=len(seen), size=len(str(body.get("text", ""))))


async def slow(request):
    """Answers late, up to five minutes."""
    seconds = min(300, max(0, int((await request.json()).get("seconds", 1))))
    await asyncio.sleep(seconds)
    return state(request, waited=seconds)


async def refuse(request):
    """Answers with an error number, to see whether the cloud passes it on."""
    return JSONResponse({"asked_for": 429}, status_code=429)


async def disk(request):
    """Writes a small file at the first call. Later calls show whether it is still there."""
    path, there = "probe-file.txt", os.path.exists("probe-file.txt")
    if not there:
        with open(path, "w", encoding="utf-8") as f:
            f.write(START)
    with open(path, encoding="utf-8") as f:
        return state(request, file_was_there=there, written_by_start=f.read())


app = st.App("page.py", routes=[
    Route("/api/ping", ping, methods=["GET"]),
    Route("/api/step", step, methods=["POST"]),
    Route("/api/slow", slow, methods=["POST"]),
    Route("/api/refuse", refuse, methods=["POST"]),
    Route("/api/disk", disk, methods=["POST"]),
])
