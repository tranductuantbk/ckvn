"""Dữ liệu chứng khoán Việt Nam từ API công khai của VNDirect.

- dchart: nến của chỉ số / cổ phiếu (ngày, phút)
- finfo: giá toàn sàn theo ngày, danh sách mã, rổ VN30, ngành, P/E-P/B
"""
import time

import pandas as pd

from .http import get

DCHART = "https://dchart-api.vndirect.com.vn/dchart/history"
FINFO = "https://api-finfo.vndirect.com.vn/v4"
REF = {"Origin": "https://dstock.vndirect.com.vn", "Referer": "https://dstock.vndirect.com.vn/"}

_COLS = ["time", "open", "high", "low", "close", "volume"]


def chart(symbol, resolution="D", start=None, end=None):
    """Nến OHLCV. resolution: 'D', '1', '5', '15', '30', '60'. time = epoch UTC (giây)."""
    end = int(end or time.time() + 86400)
    start = int(start or 946684800)
    j = get(f"{DCHART}?resolution={resolution}&symbol={symbol}&from={start}&to={end}", headers=REF)
    if not j or j.get("s") != "ok" or not j.get("t"):
        return pd.DataFrame(columns=_COLS)
    return pd.DataFrame({"time": j["t"], "open": j["o"], "high": j["h"], "low": j["l"],
                         "close": j["c"], "volume": j["v"]})


def bulk_prices(date_from, date_to=None, floor="HOSE", progress=None):
    """Giá điều chỉnh của toàn bộ cổ phiếu một sàn trong khoảng ngày (phân trang 20.000 dòng)."""
    q = f"date:gte:{date_from}" + (f"~date:lte:{date_to}" if date_to else "") + f"~floor:{floor}~type:STOCK"
    fields = "code,date,adOpen,adHigh,adLow,adClose,nmVolume,nmValue"
    rows, page, total_pages, total = [], 1, None, None
    while True:
        # Sắp xếp 2 khoá (ngày giảm dần, mã tăng dần) để phân trang ổn định, không trùng/thiếu dòng
        j = get(f"{FINFO}/stock_prices?sort=date:desc~code:asc&q={q}&size=20000&page={page}&fields={fields}",
                headers=REF, timeout=90)
        data = j.get("data") or []
        rows.extend(data)
        if total_pages is None:  # API chỉ trả totalPages/totalElements ở trang đầu
            total_pages = j.get("totalPages") or 1
            total = j.get("totalElements")
        if progress:
            progress(page, total_pages)
        if not data or page >= total_pages or (total and len(rows) >= total):
            break
        page += 1
    if not rows:
        return pd.DataFrame(columns=["code", "date", "open", "high", "low", "close", "volume", "value"])
    df = pd.DataFrame(rows).rename(columns={"adOpen": "open", "adHigh": "high", "adLow": "low",
                                            "adClose": "close", "nmVolume": "volume", "nmValue": "value"})
    df["date"] = pd.to_datetime(df["date"])
    return df[["code", "date", "open", "high", "low", "close", "volume", "value"]].drop_duplicates(["code", "date"])


def index_members(index_code="VN30"):
    j = get(f"{FINFO}/stocks?q=indexCode:{index_code}&size=200", headers=REF)
    return [d["code"] for d in j.get("data") or []]


def listed_symbols():
    j = get(f"{FINFO}/stocks?q=type:STOCK~status:listed&size=5000", headers=REF, timeout=60)
    out = []
    for d in j.get("data") or []:
        out.append({"code": d.get("code"), "floor": d.get("floor"),
                    "name": d.get("shortName") or d.get("companyName") or ""})
    return pd.DataFrame(out)


def industries():
    """Ngành ICB cấp 1 -> {mã: tên ngành}."""
    j = get(f"{FINFO}/industry_classification?q=industryLevel:1&size=100", headers=REF)
    mapping = {}
    for d in j.get("data") or []:
        name = (d.get("vietnameseName") or d.get("englishName") or "").strip()
        for code in (d.get("codeList") or "").split(","):
            if code:
                mapping[code.strip()] = name
    return mapping


def valuation(code="VNINDEX"):
    """P/E, P/B mới nhất của chỉ số."""
    j = get(f"{FINFO}/ratios/latest?filter=ratioCode:PRICE_TO_EARNINGS,PRICE_TO_BOOK"
            f"&where=code:{code}&order=reportDate&fields=ratioCode,value", headers=REF)
    out = {}
    for d in j.get("data") or []:
        if d.get("ratioCode") == "PRICE_TO_EARNINGS":
            out["pe"] = d.get("value")
        elif d.get("ratioCode") == "PRICE_TO_BOOK":
            out["pb"] = d.get("value")
    return out
