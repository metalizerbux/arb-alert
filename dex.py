import json, urllib.request

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

# Harga CEX
cex = {}
try:
    for t in get("https://api.mexc.com/api/v3/ticker/24hr"):
        if t["symbol"].endswith("USDT"):
            cex.setdefault(t["symbol"][:-4], {})["MEXC"] = float(t["lastPrice"])
    print("MEXC ok")
except Exception as e: print("MEXC error", e)
try:
    for t in get("https://api.kucoin.com/api/v1/market/allTickers")["data"]["ticker"]:
        if t["symbol"].endswith("-USDT"):
            cex.setdefault(t["symbol"][:-5], {})["KuCoin"] = float(t["last"])
    print("KuCoin ok")
except Exception as e: print("KuCoin error", e)
try:
    for t in get("https://api.lbkex.com/v2/ticker/24hr.do?symbol=all")["data"]:
        s = t["symbol"].upper()
        if s.endswith("_USDT"):
            cex.setdefault(s[:-5], {})["LBank"] = float(t["ticker"]["latest"])
    print("LBank ok")
except Exception as e: print("LBank error", e)
try:
    d = get("https://api.coinstore.com/api/v1/market/tickers")
    print("Coinstore raw:", str(d)[:300])
except Exception as e: print("Coinstore error", e)

print("Total simbol CEX:", len(cex))

# Pool PancakeSwap BSC
for dex in ["pancakeswap-v2", "pancakeswap-v3"]:
    for page in [1, 5, 10]:
        try:
            d = get(f"https://api.geckoterminal.com/api/v2/networks/bsc/dexes/{dex}/pools?page={page}&include=base_token")
            pools = d["data"]
            liqs = [float(p["attributes"]["reserve_in_usd"] or 0) for p in pools]
            print(dex, "page", page, "pools", len(pools), "liq min", min(liqs), "max", max(liqs))
            if page == 1:
                print("Contoh:", pools[0]["attributes"]["name"], pools[0]["attributes"]["base_token_price_usd"])
        except Exception as e:
            print(dex, page, "error", e)
