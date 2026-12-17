"""Dữ liệu vĩ mô miễn phí: FRED (không cần API key) và Yahoo Finance."""
import io
from urllib.parse import quote

import pandas as pd

from .http import get


def fred_series(series_id, start="2012-01-01"):
    """Một chuỗi FRED dạng CSV -> DataFrame(date, value)."""
    txt = get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={start}",
              as_json=False, timeout=45)
    df = pd.read_csv(io.StringIO(txt))
    df.columns = ["date", "value"]
    df["date"] = pd.to_datetime(df["date"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df.dropna()


def yahoo_series(symbol, rng="10y"):
    """Giá đóng cửa ngày từ Yahoo Finance -> DataFrame(date, value)."""
    j = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(symbol)}?range={rng}&interval=1d",
            timeout=30)
    res = (j.get("chart") or {}).get("result") or []
    if not res:
        return pd.DataFrame(columns=["date", "value"])
    r = res[0]
    ts = r.get("timestamp") or []
    close = ((r.get("indicators") or {}).get("quote") or [{}])[0].get("close") or []
    df = pd.DataFrame({"date": pd.to_datetime(ts, unit="s").normalize(), "value": close})
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df.dropna().drop_duplicates("date", keep="last")
