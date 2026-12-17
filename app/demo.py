"""Sinh DỮ LIỆU MẪU (ngẫu nhiên) để chạy thử giao diện khi không có internet.

Không phải dữ liệu thật - chỉ để kiểm tra hệ thống.
"""
import numpy as np
import pandas as pd

VN30_DEMO = ["ACB", "BCM", "BID", "CTG", "FPT", "GAS", "GVR", "HDB", "HPG", "LPB", "MBB", "MSN", "MWG",
             "PLX", "SAB", "SHB", "SSB", "SSI", "STB", "TCB", "TPB", "VCB", "VHM", "VIB", "VIC", "VJC",
             "VNM", "VPB", "VRE", "BVH"]
SECTORS = ["Ngân hàng", "Bất động sản", "Nguyên vật liệu", "Công nghiệp", "Hàng Tiêu dùng",
           "Dịch vụ Tài chính", "Công nghệ Thông tin", "Tiện ích Cộng đồng", "Dầu Khí", "Dược phẩm và Y tế"]


def populate(store, n_stocks=260, years=5, seed=7):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=years * 252)
    T = len(dates)
    # Thị trường 2 chế độ (êm / căng thẳng)
    state = np.zeros(T, dtype=int)
    for t in range(1, T):
        p_stay = 0.985 if state[t - 1] == 0 else 0.96
        state[t] = state[t - 1] if rng.random() < p_stay else 1 - state[t - 1]
    mkt_vol = np.where(state == 1, 0.019, 0.008)
    mkt_mu = np.where(state == 1, -0.0012, 0.0007)
    mkt = mkt_mu + mkt_vol * rng.standard_t(4, T) / np.sqrt(2)

    letters = "ABCDEGHKLMNPQSTVX"
    codes = list(VN30_DEMO)
    while len(codes) < n_stocks:
        c = "".join(rng.choice(list(letters), 3))
        if c not in codes:
            codes.append(c)
    sector_of = {c: SECTORS[i % len(SECTORS)] for i, c in enumerate(codes)}
    sec_factor = {s: 0.006 * rng.standard_normal(T) for s in SECTORS}

    rows = []
    for i, c in enumerate(codes):
        beta = rng.uniform(0.6, 1.5)
        idio = rng.uniform(0.008, 0.025)
        r = beta * mkt + sec_factor[sector_of[c]] + idio * rng.standard_normal(T)
        # vài cổ phiếu có độ lệch ngắn hạn để S-score có tín hiệu
        if i % 17 == 0:
            r[-6:] -= 0.02
        if i % 19 == 0:
            r[-6:] += 0.02
        price = rng.uniform(8, 120) * np.exp(np.cumsum(r))
        base_val = (rng.lognormal(23.5, 1.2) if c in VN30_DEMO else rng.lognormal(21.5, 1.4))
        val = base_val * np.exp(0.4 * rng.standard_normal(T)) * (1 + 3 * np.abs(mkt) / 0.01 * 0.1)
        vol = val / (price * 1000)
        rows.append(pd.DataFrame({"code": c, "date": dates, "open": price * (1 - 0.003),
                                  "high": price * 1.01, "low": price * 0.99, "close": price,
                                  "volume": vol, "value": val}))
    prices = pd.concat(rows, ignore_index=True)
    store.upsert("prices", prices, ["code", "date", "open", "high", "low", "close", "volume", "value"])

    def index_df(sym, level, ret, vol_scale):
        c = level * np.exp(np.cumsum(ret))
        return pd.DataFrame({"symbol": sym, "date": dates, "open": c * 0.998, "high": c * 1.006,
                             "low": c * 0.993, "close": c,
                             "volume": vol_scale * np.exp(0.3 * rng.standard_normal(T)) * (1 + 20 * np.abs(ret))})
    idx = pd.concat([index_df("VNINDEX", 1000, mkt, 6e8), index_df("VN30", 1050, mkt * 1.05, 2.5e8),
                     index_df("HNX", 220, mkt * 1.2, 9e7), index_df("UPCOM", 85, mkt * 0.7, 6e7)])
    store.upsert("index_daily", idx, ["symbol", "date", "open", "high", "low", "close", "volume"])

    mrows = []
    wk = pd.date_range(dates[0], dates[-1], freq="W-WED")

    def walk(name, idx_dates, start, sd, floor=None):
        v = start + np.cumsum(sd * rng.standard_normal(len(idx_dates)))
        if floor is not None:
            v = np.maximum(v, floor)
        mrows.append(pd.DataFrame({"series": name, "date": idx_dates, "value": v}))
    walk("WALCL", wk, 7.2e6, 2e4)
    walk("WTREGEN", wk, 750, 25, 200)
    walk("RRPONTSYD", dates, 300, 15, 0)
    vix = 16 + 10 * state + np.cumsum(rng.standard_normal(T)) * 0.1
    mrows.append(pd.DataFrame({"series": "VIXCLS", "date": dates, "value": np.maximum(vix, 10)}))
    walk("BAMLH0A0HYM2", dates, 3.8, 0.03, 2.5)
    walk("DGS10", dates, 4.2, 0.03, 1)
    walk("DGS2", dates, 4.0, 0.03, 0.5)
    walk("VND=X", dates, 24000, 20)
    walk("DX-Y.NYB", dates, 102, 0.3)
    walk("GC=F", dates, 2000, 15)
    walk("BZ=F", dates, 80, 1)
    walk("^GSPC", dates, 4500, 30)
    store.upsert("macro", pd.concat(mrows, ignore_index=True), ["series", "date", "value"])

    sym = pd.DataFrame({"code": codes, "floor": "HOSE", "name": [f"Công ty mẫu {c}" for c in codes],
                        "sector": [sector_of[c] for c in codes]})
    store.upsert("symbols", sym, ["code", "floor", "name", "sector"])
    store.set_meta("vn30", VN30_DEMO)
    store.set_meta("valuation_vnindex", {"pe": 12.4, "pb": 1.65})
