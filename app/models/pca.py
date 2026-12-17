"""PCA và Lý thuyết Ma trận Ngẫu nhiên (RMT) trên rổ VN30."""
import numpy as np
import pandas as pd


def _corr(window_ret):
    w = window_ret.dropna(axis=1, how="any")
    w = w.loc[:, w.std() > 0]
    return w.corr(), w.columns.tolist(), len(w)


def analyze(ret, window=120, top_k=3, step=5, history=500):
    ret = ret.dropna(how="all")
    if len(ret) < 70:  # quá ít phiên
        return None
    window = min(window, len(ret) - 10)  # dữ liệu còn ngắn -> thu nhỏ cửa sổ thay vì bỏ trống
    C, cols, T = _corr(ret.iloc[-window:])
    N = len(cols)
    vals, vecs = np.linalg.eigh(C.values)
    order = np.argsort(vals)[::-1]
    vals, vecs = vals[order], vecs[:, order]
    q = N / T
    lam_max = (1 + np.sqrt(q)) ** 2
    lam_min = (1 - np.sqrt(q)) ** 2
    n_signal = int((vals > lam_max).sum())
    pc1 = vecs[:, 0] * np.sign(vecs[:, 0].sum())
    pc2 = vecs[:, 1]
    # Absorption ratio theo thời gian
    ar_dates, ar_vals, l1_vals = [], [], []
    start = max(window, len(ret) - history)
    for i in range(start, len(ret) + 1, step):
        Ci, _, _ = _corr(ret.iloc[i - window:i])
        if Ci.shape[0] < 10:
            continue
        ev = np.sort(np.linalg.eigvalsh(Ci.values))[::-1]
        ar_dates.append(ret.index[i - 1].strftime("%Y-%m-%d"))
        ar_vals.append(float(ev[:top_k].sum() / ev.sum()))
        l1_vals.append(float(ev[0] / ev.sum()))
    ar = pd.Series(ar_vals)
    ar_z = float((ar.iloc[-1] - ar.mean()) / ar.std()) if len(ar) > 10 and ar.std() > 0 else None
    ar_delta = float(ar.iloc[-1] - ar.iloc[-min(5, len(ar))]) if len(ar) > 1 else 0.0
    if ar_z is not None and ar_z > 1:
        label = ("SYSTEMIC_COUPLING", "Đồng pha cao – hệ thống mong manh", "bad")
    elif ar_z is not None and ar_z < -0.5:
        label = ("ROTATION_HEALTHY", "Phân hoá – xoay vòng lành mạnh", "good")
    else:
        label = ("NORMAL_COUPLING", "Đồng pha bình thường", "warning")
    order_hm = list(np.argsort(-pc1))
    return {
        "n": N, "t": T, "window": window,
        "eigen": [float(v) for v in vals], "mp_max": float(lam_max), "mp_min": float(lam_min),
        "n_signal": n_signal, "lambda1_share": float(vals[0] / N), "ar_now": ar_vals[-1] if ar_vals else None,
        "ar_z": ar_z, "ar_delta5": ar_delta, "code": label[0], "label": label[1], "tone": label[2],
        "ar_series": [{"time": d, "value": v} for d, v in zip(ar_dates, ar_vals)],
        "l1_series": [{"time": d, "value": v} for d, v in zip(ar_dates, l1_vals)],
        "loadings": [{"code": cols[i], "pc1": float(pc1[i]), "pc2": float(pc2[i])} for i in range(N)],
        "corr": {"codes": [cols[i] for i in order_hm],
                 "matrix": [[float(C.values[i, j]) for j in order_hm] for i in order_hm]},
    }
