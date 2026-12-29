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
    found, errors = [], 0
with ThreadPoolExecutor(max_workers=4) as ex:
    for out, err in ex.map(scan, symbols):
        found.extend(out)
        errors += err

found.sort(reverse=True)
print("Error DexScreener:", errors)
print("=== KANDIDAT VALID:", len(found), "===")
for _, sym, diff, liq, price, ref, main_liq, pair, addr in found[:30]:
    print(f"{sym} diff {diff:+.1f}% liq ${liq:.0f} poolutama ${main_liq:.0f} dex {price:.8g} cex {ref:.8g} pair {pair}")

try:
    state = json.load(open("dex_state.json"))
except Exception:
    state = {}

token = os.environ.get("TELEGRAM_TOKEN", "")
chat = os.environ.get("TELEGRAM_CHAT_ID", "")
for _, sym, diff, liq, price, ref, main_liq, pair, addr in found:
    if pair in state and abs(state[pair] - diff) < 15:
        continue
    state[pair] = diff
    arah = "Beli CEX, jual DEX" if diff > 0 else "Beli DEX, jual CEX"
    venues = ", ".join(f"{k} {v:.8g}" for k, v in cex[sym].items())
    msg = (f"DEX ARB {sym} {diff:+.1f}%\n{arah}\n"
           f"Liq pool ${liq:.0f} | pool utama ${main_liq:.0f}\n"
           f"Harga DEX {price:.8g}\nCEX: {venues}\n"
           f"https://dexscreener.com/bsc/{pair}\n"
           f"Token: {addr}")
    print("ALERT:", msg)
    if token and chat:
        try:
            data = urllib.parse.urlencode({"chat_id": chat, "text": msg}).encode()
            urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data=data, timeout=30)
        except Exception as e:
            print("Telegram error", e)

json.dump(state, open("dex_state.json", "w"))
print("Selesai.")
