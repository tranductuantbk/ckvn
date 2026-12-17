"""Dữ liệu vĩ mô miễn phí: FRED (không cần API key) và Yahoo Finance."""
import io
from urllib.parse import quote

import pandas as pd

from .http import get


def fred_series(series_id, start="2012-01-01", api_key=None):
    """Một chuỗi FRED -> DataFrame(date, value).

    Có api_key (miễn phí tại fred.stlouisfed.org) thì dùng API chính thức, không thì tải file CSV.
    """
    if api_key:
        j = get(f"https://api.stlouisfed.org/fred/series/observations?series_id={series_id}"
                f"&api_key={api_key}&file_type=json&observation_start={start}", timeout=25, retries=2)
        df = pd.DataFrame([(o["date"], o["value"]) for o in j.get("observations", [])], columns=["date", "value"])
    else:
        txt = get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={start}",
                  as_json=False, timeout=25, retries=1)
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
