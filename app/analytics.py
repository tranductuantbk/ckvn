"""Tính toàn bộ chỉ báo/mô hình từ dữ liệu trong DuckDB và đóng gói cho giao diện."""
import logging
import time

import numpy as np
import pandas as pd

from . import config
from .market_clock import vn_now
from .models import market, pca, regime, stocks, tail
from .models.common import clean, last_valid, num, returns, series_points

log = logging.getLogger("vqd")


def _pivot(df, col):
    return df.pivot(index="date", columns="code", values=col).sort_index()


def load(store):
    p = store.query("SELECT code, date, close, volume, value FROM prices ORDER BY date")
    if p.empty:
        return None
    p["date"] = pd.to_datetime(p["date"])
    idx = store.query("SELECT symbol, date, close, volume FROM index_daily ORDER BY date")
    idx["date"] = pd.to_datetime(idx["date"])
    mac = store.query("SELECT series, date, value FROM macro ORDER BY date")
    mac["date"] = pd.to_datetime(mac["date"])
    sym = store.query("SELECT code, name, sector, floor FROM symbols")
    return {
        "close": _pivot(p, "close"), "volume": _pivot(p, "volume"), "value": _pivot(p, "value"),
        "index": {s: g.set_index("date")[["close", "volume"]] for s, g in idx.groupby("symbol")},
        "macro": {s: g.set_index("date")["value"] for s, g in mac.groupby("series")},
        "names": dict(zip(sym["code"], sym["name"])), "sectors": dict(zip(sym["code"], sym["sector"])),
        "vn30": store.get_meta("vn30", []) or [],
        "valuation": store.get_meta("valuation_vnindex", {}) or {},
    }


def _macro_card(s, unit="", nd=2, weeks=52, freq_per_year=None):
    s = s.dropna()
    if s.empty:
        return None
    n = freq_per_year or (52 if (s.index[-1] - s.index[-2]).days >= 5 else 252)
    hist = s.iloc[-n:]
    z = (s.iloc[-1] - hist.mean()) / hist.std() if hist.std() > 0 else None
    prev = s.iloc[-2] if len(s) > 1 else np.nan
    return {"value": num(s.iloc[-1], nd), "date": s.index[-1].strftime("%Y-%m-%d"), "unit": unit,
            "chg": num(s.iloc[-1] - prev, nd), "pct_1y": num((hist < s.iloc[-1]).mean() * 100, 1),
            "z_1y": num(z, 2)}


def stance(p_stress, breadth_score, fg):
    """Quy tắc định lượng đơn giản -> tư thế thị trường & trần tỷ trọng cổ phiếu gợi ý."""
    parts, weights = [], []
    if p_stress is not None and not np.isnan(p_stress):
        parts.append(1 - p_stress)
        weights.append(0.4)
    if breadth_score is not None and not np.isnan(breadth_score):
        parts.append(breadth_score / 100)
        weights.append(0.3)
    if fg is not None and not np.isnan(fg):
        parts.append(fg / 100)
        weights.append(0.3)
    if not parts:
        return {"code": "N/A", "label": "Chưa đủ dữ liệu", "ceiling": None, "score": None, "tone": "muted"}
    score = float(np.dot(parts, weights) / sum(weights))
    if score >= 0.7:
        c, l, ceil, tone = "RISK_ON", "Tích cực – nắm giữ tỷ trọng cao", 0.9, "good"
    elif score >= 0.55:
        c, l, ceil, tone = "CONSTRUCTIVE", "Tích cực có chọn lọc", 0.7, "good"
    elif score >= 0.4:
        c, l, ceil, tone = "NEUTRAL", "Trung tính – cân bằng", 0.5, "warning"
    elif score >= 0.25:
        c, l, ceil, tone = "CAUTIOUS", "Thận trọng – chọn lọc", 0.3, "warning"
    else:
        c, l, ceil, tone = "DEFENSIVE", "Phòng thủ", 0.1, "bad"
    return {"code": c, "label": l, "ceiling": ceil, "score": score, "tone": tone}


def compute(store):
    t0 = time.time()
    d = load(store)
    if d is None or "VNINDEX" not in d["index"]:
        return None
    close, value, volume = d["close"], d["value"], d["volume"]
    vni = d["index"]["VNINDEX"]
    vn30i = d["index"].get("VN30", vni)
    vni_c = vni["close"]
    # chỉ dùng các ngày có cả giá cổ phiếu
    common = vni_c.index.intersection(close.index)
    vni_c = vni_c.reindex(common)
    vn30_c = vn30i["close"].reindex(common)
    close, value, volume = close.reindex(common), value.reindex(common), volume.reindex(common)

    vn30 = [c for c in d["vn30"] if c in close.columns] or list(value.iloc[-20:].mean().nlargest(30).index)
    vn30_ret = returns(close[vn30])
    mac = d["macro"]

    # ---- Độ rộng & tâm lý -----------------------------------------------
    br = market.breadth(close, value, config.LIQ_BREADTH)
    fg, fg_comp = market.fear_greed(vni_c, br, mac.get("VIXCLS"), mac.get("BAMLH0A0HYM2"))

    # ---- Căng thẳng hệ thống + HMM --------------------------------------
    ssi, ssi_comp, dd, evr = regime.stress_index(vni_c, br, vn30_ret)
    ssi_v = ssi.dropna()
    hm = regime.hmm2(ssi_v.values) if len(ssi_v) > 120 else None
    p_stress = pd.Series(hm["filtered"], index=ssi_v.index) if hm else pd.Series(dtype=float)
    p_now = float(p_stress.iloc[-1]) if len(p_stress) else np.nan
    ssi_now = float(ssi_v.iloc[-1]) if len(ssi_v) else np.nan
    fg_now = float(last_valid(fg))
    reg = regime.regime_label(p_now, ssi_now, fg_now)

    # ---- Rủi ro đuôi, PCA, S-score -------------------------------------
    ev = tail.evt(np.log(vni["close"]).diff())
    pc = pca.analyze(vn30_ret)
    ss = stocks.s_scores(close, value, vni_c, min_value=config.LIQ_SSCORE)
    scr = stocks.screener(close, value, volume, vni_c, d["sectors"], d["names"], set(vn30), ss,
                          min_value=config.LIQ_SCREENER)

    br_now = br.iloc[-1]
    br_score = float(br_now["score"]) if not np.isnan(br_now["score"]) else np.nan
    st = stance(p_now, br_score, fg_now)

    # ---- Thẻ vĩ mô ------------------------------------------------------
    netliq = None
    if all(k in mac for k in ("WALCL", "WTREGEN", "RRPONTSYD")):
        w = mac["WALCL"] / 1e6
        tga = mac["WTREGEN"].reindex(w.index, method="ffill") / 1e3
        rrp = mac["RRPONTSYD"].reindex(w.index, method="ffill") / 1e3
        netliq = (w - tga - rrp).dropna()
    macro_cards = {
        "netliq": _macro_card(netliq, "nghìn tỷ USD", 3, freq_per_year=52) if netliq is not None else None,
        "vix": _macro_card(mac["VIXCLS"]) if "VIXCLS" in mac else None,
        "hy": _macro_card(mac["BAMLH0A0HYM2"], "%") if "BAMLH0A0HYM2" in mac else None,
        "us10y": _macro_card(mac["DGS10"], "%") if "DGS10" in mac else None,
        "us2y": _macro_card(mac["DGS2"], "%") if "DGS2" in mac else None,
        "usdvnd": _macro_card(mac["VND=X"], "VND", 0) if "VND=X" in mac else None,
        "dxy": _macro_card(mac["DX-Y.NYB"]) if "DX-Y.NYB" in mac else None,
        "gold": _macro_card(mac["GC=F"], "USD", 1) if "GC=F" in mac else None,
        "brent": _macro_card(mac["BZ=F"], "USD") if "BZ=F" in mac else None,
        "spx": _macro_card(mac["^GSPC"], "", 1) if "^GSPC" in mac else None,
    }
    gstress = None
    if macro_cards["vix"]:  # dùng VIX + HY spread (nếu có)
        parts = [macro_cards["vix"]["pct_1y"]] + ([macro_cards["hy"]["pct_1y"]] if macro_cards["hy"] else [])
        g = np.nanmean([x if x is not None else 50 for x in parts])
        gstress = {"pct": float(g), "code": "STRESS" if g >= 75 else ("WATCH" if g >= 50 else "CALM"),
                   "label": "Căng thẳng" if g >= 75 else ("Cần theo dõi" if g >= 50 else "Ổn định"),
                   "tone": "bad" if g >= 75 else ("warning" if g >= 50 else "good")}

    # ---- Thanh khoản ----------------------------------------------------
    hose_value = value.sum(axis=1).replace(0, np.nan) / 1e9
    liq_cards = {
        "vnindex": market.liquidity(vni["volume"]),
        "vn30": market.liquidity(vn30i["volume"]),
        "hose_value": market.liquidity(hose_value),
    }

    # ---- Bảng VN30 trong phiên -----------------------------------------
    last_date = close.index[-1]
    r1 = returns(close[vn30]).iloc[-1].dropna()
    vn30_today = {
        "date": last_date.strftime("%Y-%m-%d"), "up": int((r1 > 0).sum()), "down": int((r1 < 0).sum()),
        "flat": int((r1 == 0).sum()), "total": int(len(r1)),
        "top_up": [{"code": c, "chg": float(v)} for c, v in r1.nlargest(3).items()],
        "top_down": [{"code": c, "chg": float(v)} for c, v in r1.nsmallest(3).items()],
    }

    def lists(df, asc):
        if df is None or not len(df):
            return []
        sub = df.sort_values("s", ascending=asc)
        sub = sub[sub["s"] <= -2] if asc else sub[sub["s"] >= 2]
        return [{"code": r.code, "sector": d["sectors"].get(r.code, ""), "s": r.s,
                 "half_life": r.half_life, "ret1d": r.ret1d} for r in sub.head(10).itertuples()]

    fg_lab = market.fg_label(fg_now)
    br_lab = market.breadth_label(br_score)
    fg_last = fg_comp.dropna(how="all").iloc[-1] if len(fg_comp.dropna(how="all")) else pd.Series(dtype=float)
    agree = None
    if len(fg_last.dropna()):
        side = fg_now >= 50
        agree = float(((fg_last.dropna() >= 50) == side).mean())

    vni_last = vni.iloc[-1]
    vni_prev = vni["close"].iloc[-2]
    vn30_last = vn30i["close"].iloc[-1]
    vn30_prev = vn30i["close"].iloc[-2]

    result = {
        "generated_at": vn_now().isoformat(timespec="seconds"),
        "compute_sec": None,
        "data_date": last_date.strftime("%Y-%m-%d"),
        "headline": {
            "vnindex": float(vni_last["close"]), "vnindex_chg": float(vni_last["close"] - vni_prev),
            "vnindex_pct": float(vni_last["close"] / vni_prev - 1),
            "vn30": float(vn30_last), "vn30_chg": float(vn30_last - vn30_prev),
            "vn30_pct": float(vn30_last / vn30_prev - 1),
            "index_date": vni.index[-1].strftime("%Y-%m-%d"),
        },
        "stance": st,
        "valuation": d["valuation"],
        "macro_cards": macro_cards, "global_stress": gstress, "liquidity": liq_cards,
        "regime": {"p": p_now, "ssi": ssi_now, "code": reg[0], "label": reg[1], "tone": reg[2],
                   "evr": evr, "boundary": hm["boundary"] if hm else None,
                   "duration": hm["duration"] if hm else None},
        "fg": {"value": fg_now, "code": fg_lab[0], "label": fg_lab[1], "tone": fg_lab[2], "agree": agree,
               "components": {k: num(fg_last.get(k), 1) for k in market.FG_COMPONENTS}},
        "breadth": {"score": br_score, "code": br_lab[0], "label": br_lab[1], "tone": br_lab[2],
                    "above50": float(br_now["above50"]), "above200": num(br_now["above200"]),
                    "nhnl": num(br_now["nhnl"]), "adv": int(br_now["adv"]), "dec": int(br_now["dec"]),
                    "unch": int(br_now["unch"]), "n": int(br_now["n_universe"])},
        "tail": {k: v for k, v in (ev or {}).items() if k not in ("hist", "worst_days")},
        "pca": {k: v for k, v in (pc or {}).items()
                if k not in ("ar_series", "l1_series", "loadings", "corr", "eigen")},
        "vn30_today": vn30_today,
        "oversold": lists(ss, True), "overbought": lists(ss, False),
    }

    # ---- Dữ liệu chi tiết cho các trang khác ---------------------------
    years = 6 * 252
    detail_regime = {
        "ssi": series_points(ssi, 4, years), "p_stress": series_points(p_stress, 4, years),
        "vn30": series_points(vn30_c, 2, years),
        "ma200": series_points(vn30_c.rolling(200).mean(), 2, years),
        "components": {k: series_points(ssi_comp[k], 3, years) for k in ssi_comp},
        "component_names": regime.SSI_COMPONENTS,
        "components_now": {k: num(last_valid(ssi_comp[k]), 3) for k in ssi_comp},
        "hmm": {k: v for k, v in (hm or {}).items() if k not in ("filtered", "smoothed")},
        "periods": regime.stress_periods(p_stress, ssi_v, vn30_c.reindex(p_stress.index)) if len(p_stress) else [],
        "forward": regime.forward_by_regime(p_stress, vn30_c) if len(p_stress) else [],
        "fg": series_points(fg, 2, years), "fg_components": {k: series_points(fg_comp[k], 1, years) for k in fg_comp},
        "fg_names": market.FG_COMPONENTS,
        "breadth": {k: series_points(br[k], 4, years) for k in ("above50", "above200", "nhnl", "ad_line", "score")},
        "drawdown": series_points(dd, 4, years),
        "vnindex": series_points(vni_c, 2, years),
        "tail": ev,
    }

    def m_points(key, scale=1.0, nd=3):
        s = mac.get(key)
        return series_points(s * scale, nd) if s is not None else []
    detail_macro = {
        "netliq": series_points(netliq, 3) if netliq is not None else [],
        "walcl": m_points("WALCL", 1e-6), "tga": m_points("WTREGEN", 1e-3), "rrp": m_points("RRPONTSYD", 1e-3),
        "vix": m_points("VIXCLS", 1, 2), "hy": m_points("BAMLH0A0HYM2", 1, 2), "us10y": m_points("DGS10", 1, 2),
        "us2y": m_points("DGS2", 1, 2), "usdvnd": m_points("VND=X", 1, 0), "dxy": m_points("DX-Y.NYB", 1, 2),
        "gold": m_points("GC=F", 1, 1), "brent": m_points("BZ=F", 1, 2), "spx": m_points("^GSPC", 1, 1),
        "names": {**config.FRED_SERIES, **config.YAHOO_SERIES},
        "cards": macro_cards,
    }
    screener_rows = scr.replace({np.nan: None}).to_dict("records") if len(scr) else []
    sectors = sorted({r["sector"] for r in screener_rows if r.get("sector")})

    out = {
        "cockpit": result,
        "regime": detail_regime,
        "macro": detail_macro,
        "pca": pc,
        "screener": {"rows": screener_rows, "sectors": sectors, "min_value_bn": config.LIQ_SCREENER / 1e9},
    }
    out["cockpit"]["compute_sec"] = round(time.time() - t0, 2)
    log.info("Tính mô hình xong trong %.1fs", time.time() - t0)
    return clean(out)
