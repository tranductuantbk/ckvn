"""Máy chủ web: API JSON tại /api/... và giao diện tại /."""
import logging
import time
from contextlib import asynccontextmanager

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import config, market_clock
from .engine import Engine
from .models.common import clean, num
from .sources import vndirect as vnd

log = logging.getLogger("vqd")
engine = Engine()


@asynccontextmanager
async def lifespan(app):
    engine.start()
    yield
    engine.stop()


app = FastAPI(title=config.APP_NAME, version=config.APP_VERSION, lifespan=lifespan)

_cache = {}


def cached(key, ttl, fn):
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < ttl:
        return hit[1]
    val = fn()
    _cache[key] = (time.time(), val)
    return val


def ok(data):
    return JSONResponse(clean({"data": data, "meta": {"as_of": market_clock.vn_now().isoformat(timespec="seconds"),
                                                       "demo": config.DEMO}}))


def need(section):
    a = engine.analytics
    if not a:
        raise HTTPException(503, "Dữ liệu đang được tải lần đầu, vui lòng đợi...")
    return a[section]


# ---------------------------------------------------------------------------
@app.get("/api/status")
def status():
    st = engine.state
    return ok({
        "app": config.APP_NAME, "version": config.APP_VERSION, "demo": config.DEMO,
        "market": market_clock.status(), "ready": st["ready"], "syncing": st["syncing"],
        "computing": st["computing"], "sync_step": st["sync_step"], "errors": st["errors"],
        "last_full_sync": st["last_full_sync"], "last_live_sync": st["last_live_sync"],
        "last_compute": st["last_compute"],
        "data_date": engine.analytics["cockpit"]["data_date"] if engine.analytics else None,
        "db": cached("dbstats", 60, engine.store.stats),
    })


_last_refresh = [0.0]


@app.post("/api/refresh")
def refresh():
    # Giới hạn 5 phút/lần để khi đưa lên mạng không ai bấm liên tục làm quá tải nguồn dữ liệu
    if time.time() - _last_refresh[0] < 300:
        return ok({"queued": False, "message": "Vừa làm mới gần đây, thử lại sau ít phút"})
    _last_refresh[0] = time.time()
    engine.request_refresh()
    return ok({"queued": True})


@app.get("/api/cockpit")
def cockpit():
    return ok(need("cockpit"))


@app.get("/api/regime")
def regime():
    return ok(need("regime"))


@app.get("/api/macro")
def macro():
    return ok(need("macro"))


@app.get("/api/pca")
def pca():
    return ok(need("pca"))


@app.get("/api/screener")
def screener():
    return ok(need("screener"))


# ---------------------------------------------------------------------------
RES = {"1m": "1", "5m": "5", "15m": "15", "30m": "30", "1h": "60"}


def _intraday(symbol, tf):
    days = {"1m": 3, "5m": 10, "15m": 25, "30m": 45, "1h": 90}[tf]
    now = int(time.time())
    df = vnd.chart(symbol, RES[tf], start=now - days * 86400, end=now + 3600)
    # Lightweight Charts hiển thị theo UTC -> cộng 7 giờ để thấy giờ Việt Nam
    return [{"time": int(r.time) + 7 * 3600, "open": r.open, "high": r.high, "low": r.low,
             "close": r.close, "volume": r.volume} for r in df.itertuples()]


def _daily_from_db(table, key_col, key):
    df = engine.store.query(
        f"SELECT date, open, high, low, close, volume FROM {table} WHERE {key_col}=? ORDER BY date", [key])
    return [{"time": pd.Timestamp(r.date).strftime("%Y-%m-%d"), "open": num(r.open), "high": num(r.high),
             "low": num(r.low), "close": num(r.close), "volume": num(r.volume, 0)} for r in df.itertuples()]


@app.get("/api/index/{symbol}")
def index_series(symbol: str, tf: str = Query("1D")):
    symbol = symbol.upper()
    if tf in RES:
        if config.DEMO:
            return ok({"symbol": symbol, "tf": tf, "bars": [], "note": "Không có dữ liệu trong phiên ở chế độ mẫu"})
        try:
            bars = cached(f"intra:{symbol}:{tf}", 20, lambda: _intraday(symbol, tf))
        except Exception as e:
            raise HTTPException(502, str(e))
        return ok({"symbol": symbol, "tf": tf, "bars": bars})
    return ok({"symbol": symbol, "tf": "1D", "bars": _daily_from_db("index_daily", "symbol", symbol)})


@app.get("/api/stock/{code}")
def stock(code: str, tf: str = Query("1D")):
    code = code.upper()
    info = engine.store.query("SELECT code, name, sector, floor FROM symbols WHERE code=?", [code])
    meta = info.iloc[0].to_dict() if len(info) else {"code": code, "name": "", "sector": "", "floor": ""}
    if tf in RES and not config.DEMO:
        bars = cached(f"intra:{code}:{tf}", 20, lambda: _intraday(code, tf))
    else:
        bars = _daily_from_db("prices", "code", code)
        if not bars and not config.DEMO:  # mã ngoài HOSE -> lấy trực tiếp
            def fetch():
                df = vnd.chart(code, "D")
                return [{"time": pd.Timestamp(t, unit="s").strftime("%Y-%m-%d"), "open": o, "high": h,
                         "low": lo, "close": c, "volume": v}
                        for t, o, h, lo, c, v in zip(df.time, df.open, df.high, df.low, df.close, df.volume)]
            try:
                bars = cached(f"daily:{code}", 300, fetch)
            except Exception as e:
                raise HTTPException(502, str(e))
    metrics = None
    if engine.analytics:
        for r in engine.analytics["screener"]["rows"]:
            if r["code"] == code:
                metrics = r
                break
    if not bars:
        raise HTTPException(404, f"Không tìm thấy dữ liệu cho mã {code}")
    return ok({"info": meta, "tf": tf, "bars": bars, "metrics": metrics})


@app.get("/api/search")
def search(q: str = Query("", min_length=0)):
    q = q.strip().upper()
    if not q:
        return ok([])
    df = engine.store.query(
        "SELECT code, name, sector, floor FROM symbols WHERE code LIKE ? OR upper(name) LIKE ? "
        "ORDER BY (code = ?) DESC, (code LIKE ?) DESC, length(code), code LIMIT 12",
        [f"%{q}%", f"%{q}%", q, f"{q}%"])
    return ok(df.to_dict("records"))


# Giao diện tĩnh (đặt cuối để không che các đường dẫn /api)
app.mount("/", StaticFiles(directory=str(config.WEB_DIR), html=True), name="web")
