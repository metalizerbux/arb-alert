import json, time, urllib.request, urllib.parse

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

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

symbols = sorted(s for s, v in cex.items() if len(v) == 2)
print("Simbol di kedua CEX:", len(symbols))

found = []
for i, sym in enumerate(symbols):
    if i % 50 == 0:
        print("Progres", i, "/", len(symbols), "kandidat", len(found))
    try:
        d = get("https://api.dexscreener.com/latest/dex/search?q=" + urllib.parse.quote(sym))
    except Exception as e:
        print(sym, "error", e); time.sleep(2); continue
    ref = min(cex[sym].values())
    for p in d.get("pairs") or []:
        if p["chainId"] != "bsc" or p["dexId"] != "pancakeswap":
            continue
        if p["baseToken"]["symbol"].upper() != sym:
            continue
        if p["quoteToken"]["symbol"].upper() not in ("USDT", "WBNB", "BUSD"):
            continue
        liq = (p.get("liquidity") or {}).get("usd") or 0
        price = float(p.get("priceUsd") or 0)
        if not (10 <= liq <= 1000) or price <= 0 or ref <= 0:
            continue
        diff = (price / ref - 1) * 100
        if abs(diff) >= 10:
            found.append((abs(diff), sym, diff, liq, price, ref, p["pairAddress"]))
    time.sleep(0.3)

found.sort(reverse=True)
print("=== KANDIDAT:", len(found), "===")
for _, sym, diff, liq, price, ref, addr in found[:30]:
    print(f"{sym} diff {diff:+.1f}% liq ${liq:.0f} dex {price:.8g} cex {ref:.8g} {addr}")
