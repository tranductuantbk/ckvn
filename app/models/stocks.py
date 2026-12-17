"""S-score (Avellaneda-Lee) và bộ lọc cổ phiếu."""
import numpy as np
import pandas as pd

from .common import returns


def s_scores(close, value, market_close, window=60, min_value=5e9):
    """Độ lệch phần dư (sau khi loại yếu tố thị trường) theo mô hình Ornstein-Uhlenbeck.

    S <= -2: quá bán cục bộ, S >= +2: quá mua cục bộ.
    """
    liq = value.iloc[-20:].mean()
    codes = liq[liq >= min_value].index
    r = returns(close[codes]).iloc[-window:]
    m = returns(market_close).reindex(r.index)
    out = []
    mv = m.values
    for code in codes:
        y = r[code].values
        mask = ~np.isnan(y) & ~np.isnan(mv)
        if mask.sum() < window * 0.8:
            continue
        x, yy = mv[mask], y[mask]
        X = np.column_stack([np.ones_like(x), x])
        coef, *_ = np.linalg.lstsq(X, yy, rcond=None)
        resid = yy - X @ coef
        cum = np.cumsum(resid)
        a_x, a_y = cum[:-1], cum[1:]
        A = np.column_stack([np.ones_like(a_x), a_x])
        (a, b), *_ = np.linalg.lstsq(A, a_y, rcond=None)
        if not (0 < b < 1):
            continue
        eps = a_y - (a + b * a_x)
        sigma_eq = np.sqrt(eps.var() / (1 - b ** 2))
        if sigma_eq <= 0:
            continue
        mean = a / (1 - b)
        s = (cum[-1] - mean) / sigma_eq
        half_life = np.log(2) / -np.log(b)
        if half_life > 30:
            continue
        out.append({"code": code, "s": float(s), "half_life": float(half_life), "beta": float(coef[1]),
                    "ret1d": float(r[code].iloc[-1]) if not np.isnan(r[code].iloc[-1]) else None})
    return pd.DataFrame(out)


def rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    down = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    rs = up / down.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def screener(close, value, volume, market_close, sectors, names, vn30, sscore_df, min_value=3e9):
    liq = value.iloc[-20:].mean()
    codes = [c for c in liq[liq >= min_value].index]
    ret = returns(close[codes])
    m = returns(market_close).reindex(close.index)
    last = close[codes].ffill().iloc[-1]
    rows = []
    s_map = dict(zip(sscore_df["code"], sscore_df["s"])) if len(sscore_df) else {}
    var_m = m.iloc[-120:].var()
    for c in codes:
        s = close[c].dropna()
        if len(s) < 60:
            continue
        rr = ret[c].iloc[-120:]
        cov = pd.concat([rr, m.iloc[-120:]], axis=1).dropna()
        beta = float(cov.iloc[:, 0].cov(cov.iloc[:, 1]) / var_m) if len(cov) > 60 and var_m > 0 else None
        ma50 = s.rolling(50).mean().iloc[-1]
        ma200 = s.rolling(200).mean().iloc[-1] if len(s) >= 200 else np.nan
        vol20 = float(ret[c].iloc[-20:].std() * np.sqrt(252))
        v5 = volume[c].iloc[-5:].mean()
        v20 = volume[c].iloc[-20:].mean()

        def chg(n):
            return float(s.iloc[-1] / s.iloc[-1 - n] - 1) if len(s) > n else None
        hi52 = s.iloc[-252:].max()
        rows.append({
            "code": c, "name": names.get(c, ""), "sector": sectors.get(c, ""), "vn30": c in vn30,
            "price": float(last[c]), "chg1d": chg(1), "chg1w": chg(5), "chg1m": chg(21), "chg3m": chg(63),
            "chg1y": chg(252), "vol20": vol20, "beta": beta, "rsi14": float(rsi(s).iloc[-1]),
            "dist_ma50": float(s.iloc[-1] / ma50 - 1) if ma50 else None,
            "dist_ma200": float(s.iloc[-1] / ma200 - 1) if ma200 == ma200 else None,
            "from_high52": float(s.iloc[-1] / hi52 - 1),
            "value_ma20": float(liq[c] / 1e9), "vol_ratio": float(v5 / v20) if v20 else None,
            "s_score": s_map.get(c),
        })
    df = pd.DataFrame(rows)
    if len(df):
        # Điểm tổng hợp 0-100: xu hướng + động lượng + thanh khoản (xếp hạng phân vị)
        def pr(col, asc=True):
            return df[col].rank(pct=True, ascending=asc).fillna(0.5)
        df["score"] = 100 * (0.3 * pr("chg3m") + 0.2 * pr("chg1m") + 0.2 * pr("dist_ma200")
                             + 0.15 * pr("value_ma20") + 0.15 * pr("vol20", asc=False))
    return df
