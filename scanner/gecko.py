"""Fetch new token pools from GeckoTerminal API (free, no key needed)."""
import httpx
import asyncio
from datetime import datetime

GECKO_API = "https://api.geckoterminal.com/api/v2"
SUPPORTED_CHAINS = ["solana", "base", "ethereum", "bsc"]

HEADERS = {
    "User-Agent": "MemeScanner/1.0",
    "Accept": "application/json",
}


async def fetch_new_pools(chain: str = "solana", page: int = 1) -> list[dict]:
    """Fetch new pools from a specific chain."""
    url = f"{GECKO_API}/networks/{chain}/new_pools"
    params = {"page": page}
    async with httpx.AsyncClient(headers=HEADERS, timeout=15) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

    pools = []
    for item in data.get("data", []):
        attrs = item.get("attributes", {})
        txns = attrs.get("transactions", {})
        vol = attrs.get("volume_usd", {})

        pool = {
            "chain": chain,
            "pool_address": attrs.get("address", ""),
            "token_address": _extract_token_address(attrs),
            "name": attrs.get("name", "Unknown"),
            "symbol": _extract_symbol(attrs),
            "price_usd": _safe_float(attrs.get("base_token_price_usd")),
            "fdv_usd": _safe_float(attrs.get("fdv_usd")),
            "volume_h1": _safe_float(vol.get("h1")),
            "volume_h24": _safe_float(vol.get("h24")),
            "buys_h1": txns.get("h1", {}).get("buys", 0),
            "sells_h1": txns.get("h1", {}).get("sells", 0),
            "buys_h24": txns.get("h24", {}).get("buys", 0),
            "sells_h24": txns.get("h24", {}).get("sells", 0),
            "price_change_h1": _safe_float(attrs.get("price_change_percentage", {}).get("h1")),
            "price_change_h24": _safe_float(attrs.get("price_change_percentage", {}).get("h24")),
            "liquidity_usd": _safe_float(attrs.get("reserve_in_usd")),
            "created_at": attrs.get("pool_created_at", ""),
            "social_links": "",
        }
        pools.append(pool)

    return pools


async def enrich_from_dexscreener(pools: list[dict]) -> list[dict]:
    """Enrich pool data with DexScreener info (social links, etc.)."""
    if not pools:
        return pools

    # Batch by chain + address
    async with httpx.AsyncClient(headers=HEADERS, timeout=15) as client:
        for pool in pools:
            addr = pool.get("token_address") or pool.get("pool_address", "")
            if not addr:
                continue
            try:
                url = f"https://api.dexscreener.com/tokens/v1/{pool['chain']}/{addr}"
                resp = await client.get(url)
                if resp.status_code == 200:
                    pairs = resp.json()
                    if pairs and isinstance(pairs, list):
                        best = max(pairs, key=lambda p: float(p.get("volume", {}).get("h24", 0) or 0))
                        # Extract social links
                        links = []
                        for link in best.get("info", {}).get("socials", []):
                            links.append(f"{link.get('type')}: {link.get('url')}")
                        for link in best.get("info", {}).get("websites", []):
                            links.append(f"web: {link.get('url')}")
                        pool["social_links"] = " | ".join(links) if links else ""
                        # Update liquidity if missing
                        if not pool["liquidity_usd"]:
                            pool["liquidity_usd"] = _safe_float(
                                best.get("liquidity", {}).get("usd")
                            )
            except Exception:
                pass
            await asyncio.sleep(0.3)  # Rate limit

    return pools


def _extract_token_address(attrs: dict) -> str:
    rel = attrs.get("relationships", {})
    base = rel.get("base_token", {}).get("data", {})
    tid = base.get("id", "")
    # Format: "solana_XXXX"
    if "_" in tid:
        return tid.split("_", 1)[1]
    return attrs.get("address", "")


def _extract_symbol(attrs: dict) -> str:
    name = attrs.get("name", "")
    # Format: "TOKEN / SOL"
    if "/" in name:
        return name.split("/")[0].strip()
    return name[:20]


def _safe_float(val) -> float:
    if val is None:
        return 0.0
    try:
        return float(val)
    except (ValueError, TypeError):
        return 0.0
