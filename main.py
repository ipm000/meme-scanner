"""Meme Coin Scanner - Main FastAPI Application."""
import asyncio
import os
import json
from contextlib import asynccontextmanager

# Load .env file if exists
_env_file = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(_env_file):
    with open(_env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

from fastapi import FastAPI, Request, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from scanner.gecko import fetch_new_pools, enrich_from_dexscreener, SUPPORTED_CHAINS
from scanner.screener import filter_worthy
from scanner.db import init_db, upsert_token, get_tokens, get_stats, toggle_flag
from scanner.notifier import notify_hot_token, notify_batch_summary

BASE_DIR = os.path.dirname(__file__)
SCAN_INTERVAL = 120  # seconds

scheduler = AsyncIOScheduler()


async def scan_all_chains():
    """Scan all chains for new tokens."""
    print("[Scanner] Starting scan...")
    for chain in SUPPORTED_CHAINS:
        try:
            pools = await fetch_new_pools(chain, page=1)
            if not pools:
                continue
            # Filter worthy ones
            worthy = filter_worthy(pools, min_score=10)  # Low threshold for storage
            # Enrich with DexScreener (only top ones to save time)
            top = worthy[:10]
            enriched = await enrich_from_dexscreener(top)
            # Save to DB and notify hot tokens
            hot_count = 0
            for pool in enriched:
                pool["risk_score"], pool["risk_label"] = _re_score(pool)
                await upsert_token(pool)
                # Notify if score >= 70
                if pool["risk_score"] >= 70:
                    await notify_hot_token(pool)
                    hot_count += 1
            print(f"[Scanner] {chain}: found {len(pools)} pools, saved {len(enriched)}, hot: {hot_count}")
            # Optional summary for chains with hot tokens
            if hot_count > 0:
                await notify_batch_summary(len(enriched), hot_count, chain)
        except Exception as e:
            print(f"[Scanner] Error scanning {chain}: {e}")
        await asyncio.sleep(1)  # Be nice to APIs


def _re_score(pool):
    from scanner.screener import score_token
    return score_token(pool)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    scheduler.add_job(scan_all_chains, "interval", seconds=SCAN_INTERVAL, id="scanner")
    scheduler.start()
    # Initial scan
    asyncio.create_task(scan_all_chains())
    yield
    # Shutdown
    scheduler.shutdown()


app = FastAPI(title="Meme Coin Scanner", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    stats = await get_stats()
    return templates.TemplateResponse(request=request, name="index.html", context={"stats": stats})


@app.get("/api/tokens")
async def api_tokens(
    chain: str = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    sort: str = Query("discovered_at"),
    flagged: bool = Query(False),
):
    tokens = await get_tokens(chain=chain, limit=limit, offset=offset, sort_by=sort, flagged_only=flagged)
    return JSONResponse(tokens)


@app.post("/api/flag/{pool_address}")
async def api_flag(pool_address: str, request: Request):
    body = await request.json()
    flagged = 1 if body.get("flagged", True) else 0
    await toggle_flag(pool_address, flagged)
    return {"ok": True}


@app.post("/api/scan")
async def api_scan():
    """Manual trigger scan."""
    asyncio.create_task(scan_all_chains())
    return {"status": "scan_started"}


@app.get("/api/stats")
async def api_stats():
    return await get_stats()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8888, reload=True)
