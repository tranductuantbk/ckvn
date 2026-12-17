"""Hàm tiện ích dùng chung cho các mô hình."""
import math

import numpy as np
import pandas as pd


def returns(df):
    """Lợi suất ngày (không tự điền giá thiếu)."""
    return df / df.shift(1) - 1


def rolling_rank(s, window=500, min_periods=120):
    """Phân vị (0..1) của giá trị hiện tại so với `window` phiên trước đó."""
    return s.rolling(window, min_periods=min_periods).rank(pct=True)


def num(x, nd=4):
    """Số an toàn cho JSON (NaN/inf -> None)."""
    if x is None:
        return None
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    if math.isnan(f) or math.isinf(f):
        return None
    return round(f, nd)


def series_points(s, nd=4, tail=None):
    """pd.Series (index ngày) -> [{time:'YYYY-MM-DD', value}] cho biểu đồ."""
    s = s.dropna()
    if tail:
        s = s.iloc[-tail:]
    return [{"time": pd.Timestamp(i).strftime("%Y-%m-%d"), "value": num(v, nd)} for i, v in s.items()]


def clean(obj):
    """Đệ quy làm sạch dữ liệu trước khi trả JSON."""
    if isinstance(obj, dict):
        return {str(k): clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [clean(v) for v in obj]
    if isinstance(obj, (np.floating, float)):
        return num(obj, 6)
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, (pd.Timestamp,)):
        return obj.strftime("%Y-%m-%d")
    return obj


def last_valid(s):
    s = s.dropna()
    return s.iloc[-1] if len(s) else np.nan
