"""Rủi ro đuôi bằng Lý thuyết Giá trị Cực trị (EVT - Peaks Over Threshold, phân phối GPD)."""
import numpy as np
from scipy import stats


def evt(returns, q=0.99, threshold_q=0.95):
    r = np.asarray(returns.dropna(), dtype=float)
    if len(r) < 250:
        return None
    losses = -r
    n = len(losses)
    u = np.quantile(losses, threshold_q)
    exc = losses[losses > u] - u
    nu = len(exc)
    hist_var = float(np.quantile(losses, q))
    hist_es = float(losses[losses >= hist_var].mean())
    xi, _, beta = stats.genpareto.fit(exc, floc=0)
    if abs(xi) < 1e-6:
        var = u + beta * np.log(n / nu * (1 - q)) * -1
    else:
        var = u + beta / xi * (((n / nu) * (1 - q)) ** (-xi) - 1)
    es = (var + beta - xi * u) / (1 - xi) if xi < 1 else np.nan
    vol20 = float(np.std(r[-20:]))
    if xi > 0.3:
        label = ("HEAVY_TAIL_WATCH", "Đuôi dày – cần theo dõi", "bad")
    elif xi > 0.1:
        label = ("MODERATE_TAIL", "Đuôi dày vừa phải", "warning")
    else:
        label = ("THIN_TAIL", "Đuôi mỏng", "good")
    # Histogram lợi suất 250 phiên gần nhất
    recent = r[-750:]
    counts, edges = np.histogram(recent, bins=41)
    mu, sd = recent.mean(), recent.std()
    centers = (edges[:-1] + edges[1:]) / 2
    normal = stats.norm.pdf(centers, mu, sd) * len(recent) * (edges[1] - edges[0])
    worst = np.sort(r)[:10]
    return {
        "xi": float(xi), "beta": float(beta), "threshold": float(u), "n_exceed": int(nu), "n": int(n),
        "var99": float(-var), "es99": float(-es), "hist_var99": -hist_var, "hist_es99": -hist_es,
        "vol20": vol20, "code": label[0], "label": label[1], "tone": label[2],
        "hist": {"x": [float(c) for c in centers], "count": counts.tolist(), "normal": normal.tolist()},
        "worst_days": [float(w) for w in worst],
    }
