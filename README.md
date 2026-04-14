# 🔥 Meme Coin Scanner

Real-time new token discovery across Solana / Base / Ethereum / BSC.

## Features
- Auto-scans new token pools every 2 minutes
- Multi-dimensional scoring (volume, buy pressure, liquidity, momentum)
- Social link enrichment via DexScreener
- Filter by chain, sort by multiple metrics
- Star/bookmark tokens for tracking

## Quick Start

### Mac / Linux
```bash
git clone https://github.com/ipm000/meme-scanner.git
cd meme-scanner
chmod +x start.sh
./start.sh
```

### Windows
```bash
git clone https://github.com/ipm000/meme-scanner.git
cd meme-scanner
start.bat
```

Then open http://localhost:8888 in your browser.

## Data Sources
- [GeckoTerminal](https://geckoterminal.com) - New pool discovery
- [DexScreener](https://dexscreener.com) - Price, volume, social links

## Tech Stack
- Python 3.10+ / FastAPI / SQLite
- No API keys required for basic features
