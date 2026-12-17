"""Chỉ số Căng thẳng Hệ thống (SSI) + mô hình Markov ẩn 2 trạng thái (HMM)."""
import numpy as np
import pandas as pd

from .common import returns, rolling_rank

SSI_COMPONENTS = {
    "vol": "Biến động thực 20 phiên VN-Index",
    "drawdown": "Mức sụt giảm từ đỉnh 1 năm",
    "breadth": "Tỷ lệ cổ phiếu dưới MA200",
    "corr": "Tương quan trung bình rổ VN30 (60 phiên)",
}


def avg_corr(ret, window=60):
    """Tương quan trung bình giữa các cặp cổ phiếu (cửa sổ trượt)."""
    arr = ret.values
    out = np.full(len(ret), np.nan)
    for i in range(window, len(ret) + 1):
        w = arr[i - window:i]
        cols = ~np.isnan(w).any(axis=0)
        if cols.sum() < 5:
            continue
        w = w[:, cols]
        sd = w.std(axis=0)
        w = w[:, sd > 0]
        n = w.shape[1]
        if n < 5:
            continue
        c = np.corrcoef(w.T)
        out[i - 1] = (c.sum() - n) / (n * (n - 1))
    return pd.Series(out, index=ret.index)


def stress_index(vn_close, br, vn30_ret):
    ret = returns(vn_close)
    comp = pd.DataFrame(index=vn_close.index)
    window = 750
    comp["vol"] = rolling_rank(ret.rolling(20, min_periods=15).std(), window)
    dd = vn_close / vn_close.rolling(252, min_periods=60).max() - 1
    comp["drawdown"] = rolling_rank(-dd, window)
    comp["breadth"] = rolling_rank(1 - br["above200"].reindex(vn_close.index), window)
    comp["corr"] = rolling_rank(avg_corr(vn30_ret.reindex(vn_close.index)), window)
    ssi = comp.mean(axis=1)
    ssi[comp.notna().sum(axis=1) < 3] = np.nan
    valid = comp.dropna()
    evr = None
    if len(valid) > 50:
        ev = np.linalg.eigvalsh(np.corrcoef(valid.values.T))
        evr = float(ev[-1] / ev.sum())
    return ssi, comp, dd, evr


def _norm_pdf(x, mu, sd):
    return np.exp(-0.5 * ((x - mu) / sd) ** 2) / (sd * np.sqrt(2 * np.pi))


def hmm2(x, iters=300, tol=1e-7):
    """HMM Gaussian 2 trạng thái (Baum-Welch). Trạng thái 1 = Stress (trung bình cao hơn).

    Trả về xác suất lọc tiến P(Stress | dữ liệu đến t) - không dùng dữ liệu tương lai.
    """
    x = np.asarray(x, dtype=float)
    T = len(x)
    mu = np.array([np.quantile(x, 0.3), np.quantile(x, 0.8)])
    sd = np.array([x.std() / 2, x.std() / 2]) + 1e-6
    A = np.array([[0.97, 0.03], [0.03, 0.97]])
    pi = np.array([0.5, 0.5])
    prev_ll = -np.inf
    converged = False
    for _ in range(iters):
        B = np.column_stack([_norm_pdf(x, mu[k], sd[k]) for k in range(2)]) + 1e-300
        alpha = np.zeros((T, 2))
        c = np.zeros(T)
        alpha[0] = pi * B[0]
        c[0] = alpha[0].sum()
        alpha[0] /= c[0]
        for t in range(1, T):
            alpha[t] = (alpha[t - 1] @ A) * B[t]
            c[t] = alpha[t].sum()
            alpha[t] /= c[t]
        beta = np.ones((T, 2))
        for t in range(T - 2, -1, -1):
            beta[t] = (A @ (B[t + 1] * beta[t + 1])) / c[t + 1]
        gamma = alpha * beta
        gamma /= gamma.sum(axis=1, keepdims=True)
        xi = (alpha[:-1, :, None] * A[None] * (B[1:] * beta[1:])[:, None, :]) / c[1:, None, None]
        pi = gamma[0]
        A = xi.sum(axis=0) / gamma[:-1].sum(axis=0)[:, None]
        A /= A.sum(axis=1, keepdims=True)
        w = gamma.sum(axis=0)
        mu = (gamma * x[:, None]).sum(axis=0) / w
        sd = np.sqrt((gamma * (x[:, None] - mu) ** 2).sum(axis=0) / w)
        sd = np.maximum(sd, 0.02)
        ll = np.log(c).sum()
        if abs(ll - prev_ll) < tol * abs(ll):
            converged = True
            break
        prev_ll = ll
    if mu[0] > mu[1]:  # đảm bảo trạng thái 1 là Stress
        order = [1, 0]
        mu, sd, A, alpha, gamma = mu[order], sd[order], A[np.ix_(order, order)], alpha[:, order], gamma[:, order]
    boundary = None
    grid = np.linspace(mu[0], mu[1], 400)
    diff = _norm_pdf(grid, mu[1], sd[1]) - _norm_pdf(grid, mu[0], sd[0])
    cross = np.where(np.diff(np.sign(diff)) != 0)[0]
    if len(cross):
        boundary = float(grid[cross[0]])
    return {
        "filtered": alpha[:, 1], "smoothed": gamma[:, 1],
        "mu": mu.tolist(), "sd": sd.tolist(), "A": A.tolist(),
        "duration": [float(1 / max(1 - A[0, 0], 1e-6)), float(1 / max(1 - A[1, 1], 1e-6))],
        "separation": float((mu[1] - mu[0]) / np.sqrt((sd[0] ** 2 + sd[1] ** 2) / 2)),
        "boundary": boundary, "converged": converged, "loglik": float(np.log(c).sum()),
    }


def regime_label(p, ssi, fg=None):
    if p is None or np.isnan(p):
        return "N/A", "Chưa đủ dữ liệu", "muted"
    if p >= 0.8 and ssi >= 0.8:
        return "CRISIS", "Khủng hoảng", "bad"
    if p >= 0.6:
        return "ACTIVE_STRESS", "Căng thẳng chủ động", "bad"
    if p >= 0.4:
        return "TRANSITION", "Chuyển tiếp", "warning"
    if fg is not None and not np.isnan(fg) and fg >= 75 and ssi < 0.3:
        return "EUPHORIC_RISK", "Hưng phấn – rủi ro đảo chiều", "warning"
    return "CALM", "Êm (bình thường)", "good"


def stress_periods(p, ssi, close, threshold=0.5, min_len=5):
    """Liệt kê các giai đoạn P(Stress) > ngưỡng."""
    flag = (p > threshold).astype(int)
    periods = []
    start = None
    idx = p.index
    for i, f in enumerate(flag.values):
        if f and start is None:
            start = i
        if (not f or i == len(flag) - 1) and start is not None:
            end = i if f else i - 1
            if end - start + 1 >= min_len:
                seg = close.iloc[start:end + 1]
                periods.append({
                    "start": idx[start].strftime("%Y-%m-%d"), "end": idx[end].strftime("%Y-%m-%d"),
                    "days": int(end - start + 1),
                    "ssi_max": float(ssi.iloc[start:end + 1].max()),
                    "index_change": float(seg.iloc[-1] / seg.iloc[0] - 1) if len(seg) > 1 else 0.0,
                    "ongoing": bool(f and i == len(flag) - 1),
                })
            start = None
    return periods[::-1]


def forward_by_regime(p, vn30_close):
    """Lợi suất VN30 tương lai 21/63 phiên theo vùng xác suất Stress."""
    df = pd.DataFrame({"p": p, "c": vn30_close.reindex(p.index)}).dropna()
    df["f21"] = df["c"].shift(-21) / df["c"] - 1
    df["f63"] = df["c"].shift(-63) / df["c"] - 1
    bins = [(-0.01, 0.2, "P < 20% (Êm)"), (0.2, 0.4, "20 – 40%"), (0.4, 0.6, "40 – 60% (Chuyển tiếp)"),
            (0.6, 0.8, "60 – 80%"), (0.8, 1.01, "P ≥ 80% (Stress)")]
    rows = []
    for lo, hi, name in bins:
        sub = df[(df["p"] > lo) & (df["p"] <= hi)]
        f21 = sub["f21"].dropna()
        f63 = sub["f63"].dropna()
        rows.append({
            "bucket": name, "share": float(len(sub) / len(df)) if len(df) else 0,
            "n": int(len(sub)),
            "f21_mean": float(f21.mean()) if len(f21) else None,
            "f21_p10": float(f21.quantile(0.1)) if len(f21) > 10 else None,
            "f63_mean": float(f63.mean()) if len(f63) else None,
            "f63_win": float((f63 > 0).mean()) if len(f63) else None,
        })
    return rows
