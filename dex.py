import json, time, urllib.request, urllib.parse

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

# Jalur 1: GeckoTerminal megafilter, pool kecil saja
try:
    u = "https://api.geckoterminal.com/api/v2/pools/megafilter?networks=bsc&dexes=pancakeswap_v2&reserve_usd_min=50&reserve_usd_max=1000&sort=volume_24h_usd_desc"
    d = get(u)
    pools = d.get("data", [])
    print("Megafilter pools:", len(pools))
    for p in pools[:5]:
        a = p["attributes"]
        print(" ", a["name"], "liq", round(float(a["reserve_in_usd"] or 0)))
except Exception as e:
    print("Megafilter error", e)

time.sleep(3)

# Jalur 2: DexScreener search per simbol
for sym in ["XEC", "PEPE", "DOGE"]:
    try:
        d = get("https://api.dexscreener.com/latest/dex/search?q=" + urllib.parse.quote(sym))
        pairs = [p for p in d.get("pairs") or [] if p["chainId"] == "bsc" and p["dexId"] == "pancakeswap"]
        print(sym, "pairs BSC Pancake:", len(pairs))
        for p in pairs[:3]:
            print(" ", p["baseToken"]["symbol"], "/", p["quoteToken"]["symbol"],
                  "liq", round((p.get("liquidity") or {}).get("usd") or 0),
                  "price", p.get("priceUsd"))
    except Exception as e:
        print(sym, "error", e)
    time.sleep(1)
