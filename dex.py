import json, os, time, urllib.request, urllib.parse, urllib.error
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

def get(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:
                time.sleep(5)
                continue
            raise

cex = {}
try:
    for t in get("https://api.lbkex.com/v2/ticker/24hr.do?symbol=all")["data"]:
        s = t["symbol"].upper()
        if s.endswith("_USDT"):
            cex.setdefault(s[:-5], {})["LBank"] = float(t["ticker"]["latest"])
    print("LBank ok")
except Exception as e: print("LBank error", e)
try:
    for t in get("https://api.coinstore.com/api/v1/market/tickers")["data"]:
        if t["symbol"].endswith("USDT"):
            cex.setdefault(t["symbol"][:-4], {})["Coinstore"] = float(t["close"])
    print("Coinstore ok")
except Exception as e: print("Coinstore error", e)

symbols = sorted(s for s in cex if len(cex[s]) >= 2)
print("Simbol di kedua CEX:", len(symbols))

def scan(sym):
    out = []
    ref = min(cex[sym].values())
    if ref <= 0:
        return out, 0
    try:
        d = get("https://api.dexscreener.com/latest/dex/search?q=" + urllib.parse.quote(sym))
    except Exception:
        return out, 1
    by_token = defaultdict(list)
    for p in d.get("pairs") or []:
        if p["chainId"] != "bsc" or p["dexId"] != "pancakeswap":
            continue
        if p["baseToken"]["symbol"].upper() != sym:
            continue
        if p["quoteToken"]["symbol"].upper() not in ("USDT", "WBNB", "BUSD"):
            continue
        liq = (p.get("liquidity") or {}).get("usd") or 0
        price = float(p.get("priceUsd") or 0)
        if price > 0 and liq > 0:
            by_token[p["baseToken"]["address"]].append((liq, price, p["pairAddress"]))
    for addr, pools in by_token.items():
        main_liq, main_price, _ = max(pools)
        if main_liq < 2000 or abs(main_price / ref - 1) > 0.3:
            continue
        for liq, price, pair in pools:
            if 10 <= liq <= 1000:
                diff = (price / ref - 1) * 100
                if abs(diff) >= 10:
                    out.append((abs(diff), sym, diff, liq, price, ref, main_liq, pair, addr))
    return out, 0
