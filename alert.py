import os, json, urllib.request

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT = os.environ["TELEGRAM_CHAT_ID"]
THRESHOLD = 12.0  # persen

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

def f(v):
    try:
        return float(v)
    except Exception:
        return 0.0

# NonKYC
nonkyc = {}
for row in get("https://api.nonkyc.io/api/v2/summary"):
    pair = row.get("trading_pairs", "")
    if pair.endswith("_USDT"):
        nonkyc[pair] = (f(row.get("highest_bid")), f(row.get("lowest_ask")))

# NestEx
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
        nestex[pair] = (bid, ask)

alerts = []
for pair in sorted(set(nonkyc) & set(nestex)):
    nk_bid, nk_ask = nonkyc[pair]
    ne_bid, ne_ask = nestex[pair]
    if nk_ask > 0 and ne_bid > 0:
        s = (ne_bid / nk_ask - 1) * 100
        if s >= THRESHOLD:
            alerts.append(f"{pair}: beli NonKYC {nk_ask:g} jual NestEx {ne_bid:g} (+{s:.1f}%)")
    if ne_ask > 0 and nk_bid > 0:
        s = (nk_bid / ne_ask - 1) * 100
        if s >= THRESHOLD:
            alerts.append(f"{pair}: beli NestEx {ne_ask:g} jual NonKYC {nk_bid:g} (+{s:.1f}%)")

# anti spam: hanya kirim kalau daftar alert berubah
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
    urllib.request.urlopen(req, timeout=30)
json.dump(keys, open(state_file, "w"))
print("\n".join(alerts) or "Tidak ada peluang di atas ambang.")
