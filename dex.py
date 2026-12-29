import json, time, urllib.request

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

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
    for t in get("https://api.coinstore.com/api/v1/market/tickers")["data"]:
        if t["symbol"].endswith("USDT"):
            cex.setdefault(t["symbol"][:-4], {})["Coinstore"] = float(t["close"])
    print("Coinstore ok")
except Exception as e: print("Coinstore error", e)

print("Total simbol CEX:", len(cex))

for dex in ["pancakeswap_v2", "pancakeswap_v3"]:
    for page in [1, 5, 10]:
        try:
            d = get(f"https://api.geckoterminal.com/api/v2/networks/bsc/dexes/{dex}/pools?page={page}&include=base_token")
            pools = d["data"]
            liqs = [float(p["attributes"]["reserve_in_usd"] or 0) for p in pools]
            print(dex, "page", page, "pools", len(pools), "liq min", round(min(liqs)), "max", round(max(liqs)))
            if page == 1:
                print("Contoh:", pools[0]["attributes"]["name"], pools[0]["attributes"]["base_token_price_usd"])
        except Exception as e:
            print(dex, page, "error", e)
        time.sleep(3)
