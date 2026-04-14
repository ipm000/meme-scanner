"""Telegram notification module for Meme Coin Scanner."""
import os
import httpx
import asyncio

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "8061695591")
API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

# Track already-notified pool addresses to avoid duplicates
_notified = set()
MAX_NOTIFIED = 500  # Prevent memory leak


async def notify_hot_token(token: dict):
    """Send Telegram alert for a hot token."""
    pool = token.get("pool_address", "")
    if pool in _notified:
        return
    _notified.add(pool)
    if len(_notified) > MAX_NOTIFIED:
        _notified.clear()

    chain = token.get("chain", "?").upper()
    name = token.get("name", "Unknown")
    score = token.get("risk_score", 0)
    label = token.get("risk_label", "")
    price = token.get("price_usd", 0)
    vol_h1 = token.get("volume_h1", 0)
    buys = token.get("buys_h1", 0)
    sells = token.get("sells_h1", 0)
    liq = token.get("liquidity_usd", 0)
    change = token.get("price_change_h1", 0)
    addr = token.get("token_address", pool)

    # Format price
    if price >= 0.01:
        price_str = f"${price:.4f}"
    elif price >= 0.000001:
        price_str = f"${price:.8f}"
    else:
        price_str = f"${price:.2e}"

    # Format volume/liquidity
    def fmt_usd(v):
        if v >= 1_000_000: return f"${v/1_000_000:.1f}M"
        if v >= 1_000: return f"${v/1_000:.1f}K"
        return f"${v:.0f}"

    # Chain explorer link
    explorers = {
        "SOLANA": f"https://dexscreener.com/solana/{addr}",
        "BASE": f"https://dexscreener.com/base/{addr}",
        "ETHEREUM": f"https://dexscreener.com/ethereum/{addr}",
        "BSC": f"https://dexscreener.com/bsc/{addr}",
    }
    link = explorers.get(chain, f"https://dexscreener.com")

    # Build message
    sign = "+" if change > 0 else ""
    msg = (
        f"🔥 <b>{name}</b>\n"
        f"━━━━━━━━━━━━━━━\n"
        f"⛓ Chain: {chain}\n"
        f"📊 Score: {score}/100 {label}\n"
        f"💰 Price: {price_str}\n"
        f"📈 Vol H1: {fmt_usd(vol_h1)}\n"
        f"🟢 Buys: {buys} | 🔴 Sells: {sells}\n"
        f"💧 Liquidity: {fmt_usd(liq)}\n"
        f"📉 Δ1H: {sign}{change:.1f}%\n"
        f"━━━━━━━━━━━━━━━\n"
        f'<a href="{link}">📊 View on DexScreener</a>'
    )

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(API_URL, json={
                "chat_id": CHAT_ID,
                "text": msg,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            })
            if resp.status_code != 200:
                print(f"[Notifier] Telegram error: {resp.text[:200]}")
    except Exception as e:
        print(f"[Notifier] Send failed: {e}")


async def notify_batch_summary(new_count: int, hot_count: int, chain: str):
    """Optional: send periodic summary."""
    if new_count == 0:
        return
    msg = f"📡 <b>{chain.upper()}</b> scan: {new_count} new tokens, {hot_count} 🔥 hot"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(API_URL, json={
                "chat_id": CHAT_ID,
                "text": msg,
                "parse_mode": "HTML",
            })
    except Exception:
        pass
