import os, json, time, urllib.request, urllib.error

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT = os.environ["TELEGRAM_CHAT_ID"]
THRESHOLD = 12.0
MIN_USDT = 20.0

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

def f(v):
    try:
        return float(v)
    except Exception:
        return 0.0

def levels(book, side):
    if not isinstance(book, dict):
        return []
    raw = book.get(side) or book.get(side.capitalize()) or []
    if isinstance(raw, dict):
        raw = sorted(raw.items(), key=lambda x: f(x[0]), reverse=(side == "bids"))
    out = []
    for e in raw:
        if isinstance(e, (list, tuple)) and len(e) >= 2:
            out.append((f(e[0]), f(e[1])))
        elif isinstance(e, dict):
            p = f(e.get("price") or e.get("rate"))
            q = f(e.get("quantity") or e.get("amount") or e.get("qty") or e.get("volume"))
            out.append((p, q))
    return [(p, q) for p, q in out if p > 0 and q > 0]

def nestex_book(pair):
    try:
        return get(f"https://api.nestex.one/cg/orderbook/{pair}?depth=100")
    except Exception:
        return {}

def nonkyc_book(pair):
    urls = [
        f"https://api.nonkyc.io/orderbook?ticker_id={pair}&depth=20",
        f"https://api.nonkyc.io/api/v2/market/orderbook/{pair}",
        f"https://api.nonkyc.io/api/v2/orderbook?ticker_id={pair}",
    ]
    for u in urls:
        try:
            d = get(u)
            if levels(d, "bids") or levels(d, "asks"):
                return d
        except Exception:
            pass
    return {}

def executable(buy_levels, sell_levels):
    # total USDT yang bisa dieksekusi selagi spread masih di atas ambang
    total = 0.0
    buys = sorted(buy_levels)
    sells = sorted(sell_levels, reverse=True)
    i = j = 0
    bq = buys[0][1] if buys else 0
    sq = sells[0][1] if sells else 0
    while i < len(buys) and j < len(sells):
        bp, sp = buys[i][0], sells[j][0]
        if (sp / bp - 1) * 100 < THRESHOLD:
            break
        q = min(bq, sq)
        total += q * bp
        bq -= q; sq -= q
        if bq <= 0:
            i += 1
            if i < len(buys):
                bq = buys[i][1]
        if sq <= 0:
            j += 1
            if j < len(sells):
                sq = sells[j][1]
    return total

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

    cand = []
    if nk_ask > 0 and (ne_bid / nk_ask - 1) * 100 >= THRESHOLD:
        cand.append(("NonKYC", "NestEx", nk_ask, ne_bid))
    if nk_bid > 0 and (nk_bid / ne_ask - 1) * 100 >= THRESHOLD:
        cand.append(("NestEx", "NonKYC", ne_ask, nk_bid))
    if not cand:
        continue

    nb = nestex_book(pair)
    kb = nonkyc_book(pair)
    books = {"NestEx": nb, "NonKYC": kb}
    print("DEBUG", pair, "NestEx", len(levels(nb, "bids")), len(levels(nb, "asks")), "NonKYC", len(levels(kb, "bids")), len(levels(kb, "asks")))
    for buy_ex, sell_ex, bp, sp in cand:
        s = (sp / bp - 1) * 100
        size = executable(levels(books[buy_ex], "asks"),
                          levels(books[sell_ex], "bids"))
        print(pair, buy_ex, "->", sell_ex, f"+{s:.1f}%", "size", round(size, 2))
        if size >= MIN_USDT:
            alerts.append(
                f"{pair}: beli {buy_ex} {bp:g} jual {sell_ex} {sp:g} "
                f"(+{s:.1f}%, size ~{size:.0f} USDT)")

print("\n".join(alerts) or "Tidak ada peluang lolos filter size.")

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
