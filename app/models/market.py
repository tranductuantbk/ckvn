"""Độ rộng thị trường, thanh khoản và chỉ số Sợ hãi & Tham lam (Fear & Greed)."""
import numpy as np
import pandas as pd

from .common import returns, rolling_rank


def breadth(close, value, min_value=1e9):
    """Độ rộng thị trường trên các cổ phiếu đủ thanh khoản."""
    liq = value.rolling(20, min_periods=10).mean()
    elig = liq >= min_value
    ret = returns(close)
    ma50 = close.rolling(50, min_periods=50).mean()
    ma200 = close.rolling(200, min_periods=200).mean()
    hi = close.rolling(252, min_periods=200).max()
    lo = close.rolling(252, min_periods=200).min()

    v50 = elig & ma50.notna() & close.notna()
    v200 = elig & ma200.notna() & close.notna()
    vhl = elig & hi.notna() & close.notna()
    vr = elig & ret.notna()

    out = pd.DataFrame(index=close.index)
    out["above50"] = ((close > ma50) & v50).sum(axis=1) / v50.sum(axis=1).replace(0, np.nan)
    out["above200"] = ((close > ma200) & v200).sum(axis=1) / v200.sum(axis=1).replace(0, np.nan)
    nh = ((close >= hi) & vhl).sum(axis=1)
    nl = ((close <= lo) & vhl).sum(axis=1)
    out["nhnl"] = (nh - nl) / vhl.sum(axis=1).replace(0, np.nan)
    out["adv"] = ((ret > 0) & vr).sum(axis=1)
    out["dec"] = ((ret < 0) & vr).sum(axis=1)
    out["unch"] = ((ret == 0) & vr).sum(axis=1)
    out["ad_line"] = (out["adv"] - out["dec"]).cumsum()
    val_up = value.where((ret > 0) & vr).sum(axis=1)
    val_all = value.where(vr).sum(axis=1).replace(0, np.nan)
    out["up_value_share"] = (val_up / val_all).rolling(10, min_periods=5).mean()
    out["n_universe"] = vr.sum(axis=1)
    out["score"] = 100 * (0.4 * out["above50"] + 0.4 * out["above200"]
                          + 0.2 * rolling_rank(out["nhnl"]).fillna(0.5))
    return out


def breadth_label(score):
    if score is None or np.isnan(score):
        return "N/A", "Chưa đủ dữ liệu", "muted"
    if score >= 70:
        return "STRONG_BULL", "Lan toả mạnh", "good"
    if score >= 55:
        return "HEALTHY", "Lan toả tốt", "good"
    if score >= 40:
        return "MIXED", "Phân hoá", "warning"
    if score >= 25:
        return "WEAKENING", "Suy yếu", "warning"
    return "BEAR_EROSION", "Xói mòn diện rộng", "bad"


def liquidity(volume, window=252):
    """Thanh khoản: phân vị khối lượng so với 1 năm, so với MA20."""
    v = volume.dropna()
    if len(v) < 30:
        return {}
    last = v.iloc[-1]
    hist = v.iloc[-window:]
    ma20 = v.rolling(20).mean()
    return {
        "last": float(last),
        "pct_1y": float((hist < last).mean() * 100),
        "ma20": float(ma20.iloc[-1]),
        "ma20_pct_1y": float((ma20.iloc[-window:] < ma20.iloc[-1]).mean() * 100),
        "ratio_ma20": float(last / ma20.iloc[-1]) if ma20.iloc[-1] else None,
    }


FG_COMPONENTS = {
    "momentum": "Động lượng (VN-Index so với MA125)",
    "strength": "Đỉnh mới - Đáy mới 52 tuần",
    "breadth": "Tỷ lệ cổ phiếu trên MA50",
    "volatility": "Biến động thực 20 phiên (đảo chiều)",
    "volume": "Tỷ trọng GTGD của mã tăng giá (10 phiên)",
    "vix": "VIX toàn cầu (đảo chiều)",
    "junk": "Chênh lệch lợi suất High Yield (đảo chiều)",
}


def fear_greed(vnindex_close, br, vix=None, hy=None):
    """Chỉ số 0-100: trung bình phân vị của 7 thành phần."""
    idx = vnindex_close.index
    ret = returns(vnindex_close)
    comp = pd.DataFrame(index=idx)
    comp["momentum"] = rolling_rank(vnindex_close / vnindex_close.rolling(125, min_periods=100).mean() - 1)
    comp["strength"] = rolling_rank(br["nhnl"].reindex(idx))
    comp["breadth"] = rolling_rank(br["above50"].reindex(idx))
    comp["volatility"] = 1 - rolling_rank(ret.rolling(20, min_periods=15).std())
    comp["volume"] = rolling_rank(br["up_value_share"].reindex(idx))
    if vix is not None and len(vix):
        comp["vix"] = 1 - rolling_rank(vix.reindex(idx, method="ffill"))
    if hy is not None and len(hy):
        comp["junk"] = 1 - rolling_rank(hy.reindex(idx, method="ffill"))
    comp = comp * 100
    score = comp.mean(axis=1, skipna=True)
    score[comp.notna().sum(axis=1) < 4] = np.nan
    return score, comp


def fg_label(v):
    if v is None or np.isnan(v):
        return "N/A", "Chưa đủ dữ liệu", "muted"
    if v < 25:
        return "EXTREME_FEAR", "Cực kỳ sợ hãi", "bad"
    if v < 45:
        return "FEAR", "Sợ hãi", "bad"
    if v < 55:
        return "NEUTRAL", "Trung tính", "warning"
    if v < 75:
        return "GREED", "Tham lam", "good"
    return "EXTREME_GREED", "Cực kỳ tham lam", "good"
