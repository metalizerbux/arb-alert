import os, json, time, urllib.request, urllib.error

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT = os.environ["TELEGRAM_CHAT_ID"]
THRESHOLD = 12.0

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

def f(v):
    try:
        return float(v)
    except Exception:
        return 0.0

raw = get("https://api.nestex.one/cg/tickers")
rows = raw.values() if isinstance(raw, dict) else raw
nestex = {}
for row in rows:
    if not isinstance(row, dict):
        continue
    pair = row.get("ticker_id") or ""
    if not pair and row.get("base_currency"):
        pair = row["base_currency"] + "_" + row.get("target_currency", "")
    if pair.endswith("_USDT"):
        bid = f(row.get("bid") or row.get("highest_bid"))
        ask = f(row.get("ask") or row.get("lowest_ask"))
        if bid > 0 and ask > 0:
            nestex[pair] = (bid, ask)
print("Pair NestEx:", len(nestex))

alerts = []
for pair, (ne_bid, ne_ask) in sorted(nestex.items()):
    try:
        d = get(f"https://api.nonkyc.io/api/v2/market/getbysymbol/{pair}")
    except Exception:
        continue
    if isinstance(d, list):
        d = d[0] if d else {}
    nk_bid = f(d.get("bestBidNumber") or d.get("bestBid"))
    nk_ask = f(d.get("bestAskNumber") or d.get("bestAsk"))
    time.sleep(0.2)
    if nk_ask > 0:
        s = (ne_bid / nk_ask - 1) * 100
        if s >= THRESHOLD:
            alerts.append(f"{pair}: beli NonKYC {nk_ask:g} jual NestEx {ne_bid:g} (+{s:.1f}%)")
    if nk_bid > 0:
        s = (nk_bid / ne_ask - 1) * 100
        if s >= THRESHOLD:
            alerts.append(f"{pair}: beli NestEx {ne_ask:g} jual NonKYC {nk_bid:g} (+{s:.1f}%)")

print("\n".join(alerts) or "Tidak ada peluang di atas ambang.")

state_file = "state.json"
old = []
if os.path.exists(state_file):
    old = json.load(open(state_file))
keys = sorted(a.split(" (+")[0] for a in alerts)
if alerts and keys != old:
    text = "Peluang arbitrase:\n" + "\n".join(alerts[:20])
    data = json.dumps({"chat_id": CHAT, "text": text}).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data=data, headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=30)
        print("Telegram terkirim.")
    except urllib.error.HTTPError as e:
        print("Telegram menolak:", e.read().decode())
json.dump(keys, open(state_file, "w"))
