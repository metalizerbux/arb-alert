import os, json, time, urllib.request, urllib.error

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT = os.environ["TELEGRAM_CHAT_ID"]
THRESHOLD = 5.0
MIN_USDT = 10.0
EXCLUDE = {s.strip().upper() for s in os.environ.get("EXCLUDE_TOKENS", "").split(",") if s.strip()}

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

def f(v):
    try:
        return float(v)
    except Exception:
        return 0.0

def norm(sym):
    s = str(sym or "").upper().replace("-", "_").replace("/", "_")
    if "_" not in s and s.endswith("USDT"):
        s = s[:-4] + "_USDT"
    return s

def add(d, sym, bid, ask, scale=1.0):
    pair = norm(sym)
    bid, ask = f(bid) * scale, f(ask) * scale
    if pair.endswith("_USDT") and bid > 0 and ask > 0 and bid < ask * 3:
        d[pair] = (bid, ask)

def rows(data):
    if isinstance(data, dict):
        for k in ("data", "result", "tickers", "ticker", "markets"):
            if isinstance(data.get(k), (list, dict)):
                return rows(data[k])
        return list(data.items())
    if isinstance(data, list):
        return data
    return []

def generic(url):
    d = {}
    for row in rows(get(url)):
        if isinstance(row, (list, tuple)) and len(row) == 2:
            sym, r = row
        elif isinstance(row, dict):
            r = row.get("ticker") if isinstance(row.get("ticker"), dict) else row
            sym = (row.get("symbol") or row.get("pair") or row.get("ticker_id")
                   or row.get("currency_pair") or row.get("s") or row.get("market")
                   or row.get("id") or "")
            if not sym and row.get("base_currency"):
                sym = row["base_currency"] + "_" + row.get("target_currency", "USDT")
        else:
            continue
        if not isinstance(r, dict):
            continue
        bid = r.get("bid") or r.get("bestBid") or r.get("bestBidNumber") or r.get("highest_bid") or r.get("bidPrice") or r.get("buy") or r.get("bp")
        ask = r.get("ask") or r.get("bestAsk") or r.get("bestAskNumber") or r.get("lowest_ask") or r.get("askPrice") or r.get("sell") or r.get("ap")
        add(d, sym, bid, ask)
    return d

def indodax():
    raw = get("https://indodax.com/api/ticker_all").get("tickers", {})
    usdt = f(raw.get("usdt_idr", {}).get("sell")) or 16000
    d = {}
    for sym, r in raw.items():
        base = sym.replace("_idr", "")
        if base != "usdt":
            add(d, base + "_USDT", f(r.get("buy")) / usdt, f(r.get("sell")) / usdt)
    return d

FETCHERS = {
    "NestEx": lambda: generic("https://api.nestex.one/cg/tickers"),
    "NonKYC": lambda: generic("https://api.nonkyc.io/api/v2/market/getlist"),
    "SafeTrade": lambda: generic("https://safe.trade/api/v2/trade/public/tickers"),
    "FreiExchange": lambda: generic("https://freiexchange.com/public/ticker/all"),
    "Ourbit": lambda: generic("https://api.ourbit.com/api/v1/ticker/bookTicker"),
    "Klingex": lambda: generic("https://api.klingex.io/api/v1/markets/tickers"),
    "LBank": lambda: generic("https://api.lbkex.com/v2/ticker/24hr.do?symbol=all"),
    #"MEXC": lambda: generic("https://api.mexc.com/api/v3/ticker/bookTicker"),
    "XT": lambda: generic("https://sapi.xt.com/v4/public/ticker"),
    "Gate.io": lambda: generic("https://api.gateio.ws/api/v4/spot/tickers"),
    "Coinstore": lambda: generic("https://api.coinstore.com/api/v1/ticker"),
    "Bitrue": lambda: generic("https://openapi.bitrue.com/api/v1/ticker/bookTicker"),
    "Indodax": indodax,
    #"KuCoin": lambda: generic("https://api.kucoin.com/api/v1/market/allTickers"),
    "WhiteBIT": lambda: generic("https://whitebit.com/api/v4/public/ticker"),
}
def generic(url):
    d = {}
    for row in rows(get(url)):
        sym = None
        if isinstance(row, (list, tuple)) and len(row) == 2:
            sym, row = row
        if not isinstance(row, dict):
            continue
        r = row.get("ticker") if isinstance(row.get("ticker"), dict) else row
        sym = sym or row.get("symbol") or row.get("pair") or row.get("ticker_id") or row.get("currency_pair") or row.get("s") or row.get("market") or row.get("id") or ""
        if not sym and row.get("base_currency"):
            sym = row["base_currency"] + "_" + row.get("target_currency", "USDT")
        if not sym:
            continue
        bid = r.get("bid") or r.get("bidPrice") or r.get("bestBid") or r.get("bestBidNumber") or r.get("highest_bid") or r.get("buy")
        ask = r.get("ask") or r.get("askPrice") or r.get("bestAsk") or r.get("bestAskNumber") or r.get("lowest_ask") or r.get("sell")
        add(d, sym, bid, ask)
    return d
    
def generic(url):
    d = {}
    for row in rows(get(url)):
        sym = None
        if isinstance(row, (list, tuple)) and len(row) == 2:
            sym, row = row
        if not isinstance(row, dict):
            continue
        r = row.get("ticker") if isinstance(row.get("ticker"), dict) else row
        sym = sym or row.get("symbol") or row.get("pair") or row.get("ticker_id") or row.get("currency_pair") or row.get("s") or row.get("market") or row.get("id") or ""
        if not sym and row.get("base_currency"):
            sym = row["base_currency"] + "_" + row.get("target_currency", "USDT")
        if not sym:
            continue
        bid = r.get("bid") or r.get("bidPrice") or r.get("bp") or r.get("bestBid") or r.get("bestBidNumber") or r.get("highest_bid") or r.get("buy")
        ask = r.get("ask") or r.get("askPrice") or r.get("ap") or r.get("bestAsk") or r.get("bestAskNumber") or r.get("lowest_ask") or r.get("sell")
        add(d, sym, bid, ask)
    return d

FETCHERS["LBank"] = lambda: generic("https://api.lbkex.com/v2/supplement/ticker/bookTicker.do")
FETCHERS["WhiteBIT"] = lambda: generic("https://whitebit.com/api/v2/public/ticker")
FETCHERS["Coinstore"] = lambda: generic("https://api.coinstore.com/api/v1/market/tickers")
def lastprice(url):
    d = {}
    for row in rows(get(url)):
        sym = None
        if isinstance(row, (list, tuple)) and len(row) == 2:
            sym, row = row
        if not isinstance(row, dict):
            continue
        r = row.get("ticker") if isinstance(row.get("ticker"), dict) else row
        sym = sym or row.get("symbol") or row.get("ticker_id") or ""
        p = f(r.get("last_price") or r.get("latest") or r.get("last"))
        if sym and p > 0:
            add(d, sym, p * 0.999, p * 1.001)
    return d

FETCHERS["LBank"] = lambda: lastprice("https://api.lbkex.com/v2/ticker/24hr.do?symbol=all")
FETCHERS["WhiteBIT"] = lambda: lastprice("https://whitebit.com/api/v4/public/ticker")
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
    for u in [f"https://api.nonkyc.io/orderbook?ticker_id={pair}&depth=20",
              f"https://api.nonkyc.io/api/v2/market/orderbook/{pair}",
              f"https://api.nonkyc.io/api/v2/orderbook?ticker_id={pair}"]:
        try:
            d = get(u)
            if levels(d, "bids") or levels(d, "asks"):
                return d
        except Exception:
            pass
    return {}
def _book(url):
    try:
        d = get(url)
    except Exception:
        return None
    if not isinstance(d, dict):
        return None
    for k in ("data", "result"):
        v = d.get(k)
        if isinstance(v, dict) and ("asks" in v or "bids" in v):
            d = v
            break
    out = {}
    for side in ("asks", "bids"):
        rows = []
        for r in d.get(side) or []:
            try:
                if isinstance(r, dict):
                    p = r.get("price") or r.get("p")
                    q = r.get("quantity") or r.get("amount") or r.get("q") or r.get("qty")
                else:
                    p, q = r[0], r[1]
                rows.append([float(p), float(q)])
            except Exception:
                pass
        out[side] = rows
    return out if out["asks"] and out["bids"] else None

BOOKERS = {
    "NestEx": nestex_book,
    "NonKYC": nonkyc_book,
    "SafeTrade": lambda pair: _book(f"https://safe.trade/api/v2/trade/public/markets/{pair.lower()}/depth"),
    "LBank": lambda pair: _book(f"https://api.lbkex.com/v2/depth.do?symbol={pair.lower()}&size=20&type=step0"),
    "MEXC": lambda pair: _book(f"https://api.mexc.com/api/v3/depth?symbol={pair.replace('_','')}&limit=20"),
    "XT": lambda pair: _book(f"https://sapi.xt.com/v4/public/depth?symbol={pair.lower()}&limit=20"),
    "Gate.io": lambda pair: _book(f"https://api.gateio.ws/api/v4/spot/order_book?currency_pair={pair}&limit=20"),
    "Coinstore": lambda pair: _book(f"https://api.coinstore.com/api/v1/market/depth?symbol={pair.replace('_','')}&type=step0"),
    "Bitrue": lambda pair: _book(f"https://openapi.bitrue.com/api/v1/depth?symbol={pair.replace('_','')}&limit=20"),
    "KuCoin": lambda pair: _book(f"https://api.kucoin.com/api/v1/market/orderbook/level2_20?symbol={pair.replace('_','-')}"),
    "WhiteBIT": lambda pair: _book(f"https://whitebit.com/api/v4/public/orderbook/{pair}?limit=20"),
}
def executable(buy_levels, sell_levels):
    total, i, j = 0.0, 0, 0
    buys = sorted(buy_levels)
    sells = sorted(sell_levels, reverse=True)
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

books = {}
for name, fn in FETCHERS.items():
    try:
        books[name] = fn()
    except Exception as e:
        books[name] = {}
        print(name, "gagal:", e)
    print(name, len(books[name]), "pair")
    time.sleep(0.3)

pairs = set()
for d in books.values():
    pairs.update(d)

alerts = []
for pair in sorted(pairs):
    quotes = [(name, d[pair][0], d[pair][1]) for name, d in books.items() if pair in d]
    if len(quotes) < 2:
        continue
    if pair.split("_")[0].endswith(("3L", "3S", "5L", "5S")):
        continue
    if len(quotes) >= 4:
        mids = sorted((q[1] + q[2]) / 2 for q in quotes)
        med = mids[len(mids) // 2]
        quotes = [q for q in quotes if 0.7 * med < (q[1] + q[2]) / 2 < 1.3 * med]
        if len(quotes) < 2:
            continue
    if len(quotes) >= 3:
        mids = sorted((q[1] + q[2]) / 2 for q in quotes)
        med = mids[len(mids) // 2]
        quotes = [q for q in quotes if 0.7 * med < (q[1] + q[2]) / 2 < 1.3 * med]
        if len(quotes) < 2:
            continue
    lo = min(q[2] for q in quotes)
    hi = max(q[1] for q in quotes)
    if len(quotes) == 2 and hi > lo * 1.5:
        continue
    if hi <= lo * 1.08:
        continue
    if len(quotes) >= 3:
        mids = sorted((q[1] + q[2]) / 2 for q in quotes)
        med = mids[len(mids) // 2]
        quotes = [q for q in quotes if 0.85 * med < (q[1] + q[2]) / 2 < 1.15 * med]
        if len(quotes) < 2:
            continue
    lo = min(q[2] for q in quotes)
    hi = max(q[1] for q in quotes)
    if hi > lo * 1.35:
        continue
    sell_ex, sp, _ = max(quotes, key=lambda x: x[1])
    buy_ex, _, bp = min(quotes, key=lambda x: x[2])
    if buy_ex == sell_ex:
        continue
    spread = (sp / bp - 1) * 100
    if spread < THRESHOLD or spread > 200:
        continue
    buy_book = BOOKERS.get(buy_ex)
    sell_book = BOOKERS.get(sell_ex)
    if not buy_book or not sell_book:
            continue
    bb, sb = buy_book(pair), sell_book(pair)
    if not bb or not sb:
            continue
    size = executable(levels(bb, "asks"), levels(sb, "bids"))
    if size < MIN_USDT:
            continue
    alerts.append(f"{pair}: beli {buy_ex} {bp:g} -> jual {sell_ex} {sp:g} | spread {spread:.2f}% | size ~{size:.0f} USDT")
print("\n".join(alerts) or "Tidak ada peluang lolos filter.")

state_file = "state.json"
try:
    old = set(json.load(open(state_file)))
except Exception:
    old = set()

def kunci(a):
    return a.split(":")[0] + a.split("beli ")[1].split(" ")[0] + a.split(" jual ")[1].split(" ")[0]
alerts = [a for a in alerts if a.split("_")[0].upper() not in EXCLUDE]
pairs = [(kunci(a), a) for a in alerts]
baru = [a for k, a in pairs if k not in old]

if baru:
    def rapi(a):
        try:
            pair, rest = a.split(": beli ", 1)
            buy, rest = rest.split(" jual ", 1)
            sell, rest = rest.split(" +", 1)
            pct, info = rest.split("% ", 1)
            buy_ex, bp = buy.rsplit(" ", 1)
            sell_ex, sp = sell.rsplit(" ", 1)
            return float(pct), f"- {pair} +{pct}%\n  {buy_ex} {bp} -> {sell_ex} {sp} {info}"
        except Exception:
            return 0, "- " + a
    urut = sorted((rapi(a) for a in baru), reverse=True)
    text = f"ARB BARU ({len(baru)} pair)\n" + "\n".join(t for _, t in urut)
    data = json.dumps({"chat_id": CHAT, "text": text}).encode()
    url = "https://api.telegram.org/bot" + TOKEN + "/sendMessage"
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req)

json.dump(sorted(k for k, a in pairs), open(state_file, "w"))
