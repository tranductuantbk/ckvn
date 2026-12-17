"""VN Quant Desk - phiên bản Streamlit.

Chạy trên máy:   streamlit run streamlit_app.py
Streamlit Cloud: chọn repo, Main file path = streamlit_app.py

Dùng chung phần dữ liệu & mô hình với bản FastAPI (thư mục app/).
"""
import os
import time
from datetime import datetime

import streamlit as st

# ---- Cấu hình trước khi nạp app.config ------------------------------------
try:  # cho phép đặt VQD_DEMO / VQD_HISTORY_YEARS trong Secrets của Streamlit Cloud
    for _k in ("VQD_DEMO", "VQD_HISTORY_YEARS", "FRED_API_KEY", "VQD_SNAPSHOT_URL"):
        if _k in st.secrets:
            os.environ.setdefault(_k, str(st.secrets[_k]))
except Exception:
    pass
os.environ.setdefault("VQD_HISTORY_YEARS", "3")  # nhẹ hơn cho máy chủ miễn phí

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
from plotly.subplots import make_subplots  # noqa: E402

from app import config, market_clock  # noqa: E402
from app.sources import vndirect as vnd  # noqa: E402

st.set_page_config(page_title="VN Quant Desk", page_icon="📈", layout="wide", initial_sidebar_state="expanded")

# ============================================================================
#  Giao diện: màu sắc & CSS
# ============================================================================
C = {"accent": "#38bdf8", "orange": "#f59e0b", "purple": "#a78bfa", "good": "#22c55e", "bad": "#f43f5e",
     "warn": "#f59e0b", "muted": "#7f8ca6", "grid": "rgba(36,52,90,.45)", "gray": "#94a3b8", "gold": "#fbbf24"}

st.markdown("""
<style>
:root { --mono: Consolas, "JetBrains Mono", "Cascadia Mono", monospace; }
.block-container { padding-top: 1.2rem; padding-bottom: 2rem; max-width: 100%; }
[data-testid="stSidebar"] { background: #0a1020; border-right: 1px solid #1b2742; }
h1, h2, h3 { letter-spacing: .2px; }
.vq-brand { display:flex; gap:10px; align-items:center; margin-bottom: 6px; }
.vq-logo { width:36px; height:36px; border-radius:9px; display:grid; place-items:center; font-weight:800; font-size:13px; color:#fff;
  background: linear-gradient(135deg,#0ea5e9,#6366f1); box-shadow:0 0 18px rgba(56,189,248,.35); }
.vq-name { font-weight:700; font-size:16px; }
.vq-sub { font-family:var(--mono); font-size:9.5px; color:#7f8ca6; letter-spacing:1.2px; }
.vq-grid { display:grid; gap:12px; grid-template-columns: repeat(3, minmax(0,1fr)); margin-bottom: 8px; }
.vq-grid.g4 { grid-template-columns: repeat(4, minmax(0,1fr)); }
.vq-grid.g5 { grid-template-columns: repeat(5, minmax(0,1fr)); }
@media (max-width: 1100px) { .vq-grid, .vq-grid.g4, .vq-grid.g5 { grid-template-columns: repeat(2, minmax(0,1fr)); } }
@media (max-width: 640px) { .vq-grid, .vq-grid.g4, .vq-grid.g5 { grid-template-columns: 1fr; } }
.vq-card { background:#0d1426; border:1px solid #1b2742; border-radius:12px; padding:12px 14px; position:relative; overflow:hidden; }
.vq-card::before { content:""; position:absolute; left:0; top:0; bottom:0; width:3px; background:#24345a; }
.vq-card.good::before { background:#22c55e; } .vq-card.bad::before { background:#f43f5e; }
.vq-card.warning::before { background:#f59e0b; } .vq-card.accent::before { background:#38bdf8; }
.vq-head { display:flex; justify-content:space-between; gap:8px; align-items:flex-start; }
.vq-title { font-family:var(--mono); font-size:11px; color:#7f8ca6; font-weight:700; letter-spacing:.5px; text-transform:uppercase; }
.vq-badge { font-family:var(--mono); font-size:10px; font-weight:700; padding:2px 7px; border-radius:5px; border:1px solid #24345a; color:#7f8ca6; white-space:nowrap; }
.vq-badge.good { color:#22c55e; border-color:rgba(34,197,94,.45); background:rgba(34,197,94,.08); }
.vq-badge.bad { color:#f43f5e; border-color:rgba(244,63,94,.45); background:rgba(244,63,94,.08); }
.vq-badge.warning { color:#f59e0b; border-color:rgba(245,158,11,.45); background:rgba(245,158,11,.08); }
.vq-badge.accent { color:#38bdf8; border-color:rgba(56,189,248,.45); background:rgba(56,189,248,.08); }
.vq-value { font-family:var(--mono); font-size:23px; font-weight:700; margin:8px 0 3px; color:#d8e1ef; }
.vq-value small { font-size:12px; color:#7f8ca6; font-weight:500; margin-left:4px; }
.vq-line { font-family:var(--mono); font-size:11px; color:#7f8ca6; margin-top:3px; }
.vq-line b { color:#d8e1ef; font-weight:600; }
.vq-stance { background:#0d1426; border:1px solid #1b2742; border-radius:12px; padding:14px 16px; margin-bottom:14px; }
.vq-stance-top { display:flex; gap:12px; flex-wrap:wrap; align-items:center; margin-bottom:8px; }
.vq-ptitle { font-family:var(--mono); font-size:12.5px; font-weight:700; letter-spacing:.6px; text-transform:uppercase; }
.vq-slabel { font-family:var(--mono); font-weight:800; font-size:13px; padding:5px 12px; border-radius:7px; border:1px solid; }
.vq-slabel.good { color:#22c55e; border-color:rgba(34,197,94,.5); background:rgba(34,197,94,.1); }
.vq-slabel.warning { color:#fbbf24; border-color:rgba(251,191,36,.5); background:rgba(251,191,36,.1); }
.vq-slabel.bad { color:#f43f5e; border-color:rgba(244,63,94,.5); background:rgba(244,63,94,.1); }
.vq-meta { font-family:var(--mono); font-size:12.5px; color:#7f8ca6; display:flex; gap:16px; flex-wrap:wrap; margin-bottom:8px; }
.vq-meta b { color:#d8e1ef; }
.vq-chips { display:flex; gap:8px; flex-wrap:wrap; }
.vq-chip { font-family:var(--mono); font-size:11px; padding:4px 9px; border-radius:6px; border:1px solid #24345a; background:#111b31; color:#d8e1ef; }
.vq-chip.good { color:#22c55e; border-color:rgba(34,197,94,.35); } .vq-chip.bad { color:#f43f5e; border-color:rgba(244,63,94,.35); }
.vq-chip.warning { color:#f59e0b; border-color:rgba(245,158,11,.35); }
.vq-section { font-family:var(--mono); font-size:12px; font-weight:700; letter-spacing:.8px; color:#38bdf8; text-transform:uppercase;
  margin:18px 0 10px; display:flex; gap:10px; align-items:center; }
.vq-section::after { content:""; flex:1; height:1px; background:linear-gradient(90deg,#24345a,transparent); }
.vq-mini-grid { display:grid; grid-template-columns: repeat(auto-fill, minmax(150px,1fr)); gap:8px; }
.vq-mini { background:#111b31; border:1px solid #1b2742; border-radius:9px; padding:8px 10px; }
.vq-mini .t { display:flex; justify-content:space-between; font-family:var(--mono); font-weight:700; }
.vq-mini .s { font-size:10.5px; color:#7f8ca6; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.vq-mini .b { display:flex; justify-content:space-between; font-family:var(--mono); font-size:11px; color:#7f8ca6; margin-top:5px; }
.vq-good { color:#22c55e !important; } .vq-bad { color:#f43f5e !important; } .vq-warn { color:#f59e0b !important; } .vq-acc { color:#38bdf8 !important; }
.vq-phase { font-family:var(--mono); font-size:12px; padding:5px 10px; border-radius:7px; border:1px solid; display:inline-block; font-weight:600; }
.vq-phase.live { color:#22c55e; border-color:rgba(34,197,94,.45); background:rgba(34,197,94,.08); }
.vq-phase.warning { color:#fbbf24; border-color:rgba(251,191,36,.45); background:rgba(251,191,36,.08); }
.vq-phase.muted { color:#7f8ca6; border-color:#24345a; }
.vq-widget { background:#0d1426; border:1px solid #1b2742; border-radius:10px; padding:10px; margin-top:8px; }
.vq-widget.alert { border-color:rgba(244,63,94,.45); }
.vq-bar { height:6px; border-radius:4px; background:#1b2742; overflow:hidden; display:flex; margin:8px 0 6px; }
.vq-bar span { display:block; height:100%; }
.vq-note { font-size:11.5px; color:#56627b; margin-top:14px; line-height:1.6; }
.vq-demo { background:rgba(245,158,11,.1); border:1px solid rgba(245,158,11,.4); color:#f59e0b; border-radius:10px; padding:8px 12px; font-size:12.5px; margin-bottom:12px; }
.vq-err { background:rgba(244,63,94,.08); border:1px solid rgba(244,63,94,.35); color:#fda4af; border-radius:10px; padding:8px 12px; font-size:12px; margin-bottom:12px; }
</style>
""", unsafe_allow_html=True)


# ============================================================================
#  Định dạng
# ============================================================================
def isnum(v):
    return v is not None and not (isinstance(v, float) and (np.isnan(v) or np.isinf(v)))


def fnum(v, d=2):
    return f"{v:,.{d}f}" if isnum(v) else "—"


def fpct(v, d=2):
    return f"{v * 100:,.{d}f}%" if isnum(v) else "—"


def fspct(v, d=2):
    return (("+" if v > 0 else "") + f"{v * 100:,.{d}f}%") if isnum(v) else "—"


def fsnum(v, d=2):
    return (("+" if v > 0 else "") + f"{v:,.{d}f}") if isnum(v) else "—"


def fbig(v):
    if not isnum(v):
        return "—"
    a = abs(v)
    if a >= 1e9:
        return f"{v / 1e9:,.2f}B"
    if a >= 1e6:
        return f"{v / 1e6:,.2f}M"
    if a >= 1e3:
        return f"{v / 1e3:,.1f}K"
    return f"{v:,.0f}"


def tcls(v):
    return "vq-good" if isnum(v) and v > 0 else ("vq-bad" if isnum(v) and v < 0 else "")


def tone(t):
    return t if t in ("good", "bad", "warning", "accent") else ""


def esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def card(title, value, unit="", lines=(), badge=None, badge_tone="muted", tn=""):
    b = f'<span class="vq-badge {badge_tone}">{esc(badge)}</span>' if badge else ""
    ls = "".join(f'<div class="vq-line">{x}</div>' for x in lines if x)
    u = f"<small>{esc(unit)}</small>" if unit else ""
    return (f'<div class="vq-card {tone(tn)}"><div class="vq-head"><div class="vq-title">{esc(title)}</div>{b}</div>'
            f'<div class="vq-value">{value}{u}</div>{ls}</div>')


def grid(cards, cols=3):
    cls = {3: "", 4: "g4", 5: "g5"}.get(cols, "")
    st.markdown(f'<div class="vq-grid {cls}">{"".join(c for c in cards if c)}</div>', unsafe_allow_html=True)


def section(text):
    st.markdown(f'<div class="vq-section">{esc(text)}</div>', unsafe_allow_html=True)


# ============================================================================
#  Biểu đồ (Plotly, giao diện tối)
# ============================================================================
def pts(points, scale=1.0):
    if not points:
        return pd.Series(dtype=float)
    return pd.Series([p["value"] * scale if p["value"] is not None else np.nan for p in points],
                     index=pd.to_datetime([p["time"] for p in points]))


def layout(fig, height=380, y2=False, legend=True, ranges=True, default_range="1Y", x_last=None, pct_axis=False):
    fig.update_layout(
        template="plotly_dark", height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=8, r=8, t=36 if ranges else 10, b=8), hovermode="x unified",
        font=dict(family="Consolas, monospace", size=11, color="#9aa7bf"),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0.0, bgcolor="rgba(0,0,0,0)") if legend else None,
        showlegend=legend,
    )
    fig.update_xaxes(gridcolor=C["grid"], showspikes=True, spikecolor="#56627b", spikethickness=1)
    fig.update_yaxes(gridcolor=C["grid"], zeroline=False)
    if pct_axis:
        fig.update_yaxes(ticksuffix="%")
    if ranges:
        fig.update_xaxes(rangeselector=dict(
            buttons=[dict(count=3, label="3M", step="month", stepmode="backward"),
                     dict(count=6, label="6M", step="month", stepmode="backward"),
                     dict(count=1, label="1Y", step="year", stepmode="backward"),
                     dict(count=3, label="3Y", step="year", stepmode="backward"),
                     dict(step="all", label="ALL")],
            bgcolor="#111b31", activecolor="#1e3a5f", font=dict(color="#d8e1ef", size=11), x=1, xanchor="right", y=1.08))
        if x_last is not None and default_range:
            days = {"3M": 92, "6M": 183, "1Y": 366, "3Y": 1096}.get(default_range)
            if days:
                fig.update_xaxes(range=[x_last - pd.Timedelta(days=days), x_last + pd.Timedelta(days=3)])
    return fig


def ts_chart(defs, height=380, ranges=True, default_range="3Y", pct_axis=False, hlines=(), key=None):
    """defs: [{name, s (pd.Series), color, right(bool), area, dash, width, bar}]"""
    has_right = any(d.get("right") for d in defs)
    fig = make_subplots(specs=[[{"secondary_y": has_right}]])
    x_last = None
    for d in defs:
        s = d["s"].dropna()
        if s.empty:
            continue
        x_last = s.index[-1] if x_last is None else max(x_last, s.index[-1])
        if d.get("bar"):
            colors = d.get("colors") or [C["good"] if v >= 0 else C["bad"] for v in s.values]
            tr = go.Bar(x=s.index, y=s.values, name=d["name"], marker_color=colors, opacity=0.6)
        else:
            tr = go.Scatter(x=s.index, y=s.values, name=d["name"], mode="lines",
                            line=dict(color=d.get("color"), width=d.get("width", 1.8), dash=d.get("dash")),
                            fill="tozeroy" if d.get("area") else None,
                            fillcolor=(d.get("color", "#38bdf8") + "30") if d.get("area") else None)
        if has_right:
            fig.add_trace(tr, secondary_y=bool(d.get("right")))
        else:
            fig.add_trace(tr)
    for h in hlines:
        fig.add_hline(y=h["y"], line=dict(color=h.get("color", C["orange"]), dash="dash", width=1),
                      annotation_text=h.get("text", ""), annotation_font_color=h.get("color", C["orange"]))
    layout(fig, height, ranges=ranges, default_range=default_range, x_last=x_last, pct_axis=pct_axis)
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False}, key=key)


def candle_chart(bars, intraday=False, height=520, key=None):
    df = pd.DataFrame(bars)
    if intraday:
        df["t"] = pd.to_datetime(df["time"], unit="s")
    else:
        df["t"] = pd.to_datetime(df["time"])
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.78, 0.22], vertical_spacing=0.02)
    fig.add_trace(go.Candlestick(x=df["t"], open=df["open"], high=df["high"], low=df["low"], close=df["close"], name="Giá",
                                 increasing_line_color=C["good"], decreasing_line_color=C["bad"],
                                 increasing_fillcolor=C["good"], decreasing_fillcolor=C["bad"]), row=1, col=1)
    for n, col in ((20, C["orange"]), (50, C["accent"]), (200, C["purple"])):
        if intraday and n > 20:
            continue
        if len(df) > n:
            fig.add_trace(go.Scatter(x=df["t"], y=df["close"].rolling(n).mean(), name=f"MA{n}",
                                     line=dict(color=col, width=1.2)), row=1, col=1)
    vcol = np.where(df["close"] >= df["open"], "rgba(34,197,94,.45)", "rgba(244,63,94,.45)")
    fig.add_trace(go.Bar(x=df["t"], y=df["volume"], name="KL", marker_color=vcol, showlegend=False), row=2, col=1)
    layout(fig, height, ranges=not intraday, default_range="1Y", x_last=df["t"].iloc[-1] if not intraday else None)
    fig.update_layout(xaxis_rangeslider_visible=False)
    if not intraday:
        fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
    else:
        fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"]), dict(bounds=[15, 9], pattern="hour")])
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False}, key=key)


# ============================================================================
#  Máy chạy nền (dùng chung Engine với bản FastAPI)
# ============================================================================
@st.cache_resource(show_spinner=False)
def get_engine():
    from app.engine import Engine
    eng = Engine()
    eng.start()
    return eng


@st.cache_data(ttl=20, show_spinner=False)
def intraday(symbol, tf):
    res = {"1m": "1", "5m": "5", "15m": "15", "1h": "60"}[tf]
    days = {"1m": 3, "5m": 10, "15m": 25, "1h": 90}[tf]
    now = int(time.time())
    df = vnd.chart(symbol, res, start=now - days * 86400, end=now + 3600)
    return [{"time": int(r.time) + 7 * 3600, "open": r.open, "high": r.high, "low": r.low, "close": r.close,
             "volume": r.volume} for r in df.itertuples()]


@st.cache_data(ttl=300, show_spinner=False)
def daily_any(code):
    df = vnd.chart(code, "D")
    return [{"time": pd.Timestamp(t, unit="s").strftime("%Y-%m-%d"), "open": o, "high": h, "low": lo, "close": c,
             "volume": v} for t, o, h, lo, c, v in zip(df.time, df.open, df.high, df.low, df.close, df.volume)]


engine = get_engine()


def go_stock(code):
    st.session_state["stock_code"] = code
    st.session_state["nav_target"] = "Chi tiết mã"
    st.session_state["sel_ver"] = st.session_state.get("sel_ver", 0) + 1  # xoá lựa chọn cũ của bảng/ô chọn


def banners():
    if config.DEMO:
        st.markdown('<div class="vq-demo">⚠ Đang chạy với <b>DỮ LIỆU MẪU</b> (ngẫu nhiên, không phải thị trường thật).</div>',
                    unsafe_allow_html=True)
    errs = list(engine.state["errors"].keys())
    if errs:
        st.markdown(f'<div class="vq-err">Một số nguồn dữ liệu đang lỗi: {esc(", ".join(errs))} — xem trang Dữ liệu & hệ thống.</div>',
                    unsafe_allow_html=True)


# ============================================================================
#  Thanh bên
# ============================================================================
PAGES = ["Tổng quan", "Vĩ mô", "Chế độ thị trường", "PCA & RMT", "Bộ lọc cổ phiếu", "Chi tiết mã", "Dữ liệu & hệ thống"]
ICONS = {"Tổng quan": "▦", "Vĩ mô": "◎", "Chế độ thị trường": "⛨", "PCA & RMT": "∿", "Bộ lọc cổ phiếu": "☰",
         "Chi tiết mã": "◈", "Dữ liệu & hệ thống": "⛁"}
if "nav_target" in st.session_state:
    st.session_state["page"] = st.session_state.pop("nav_target")

with st.sidebar:
    st.markdown('<div class="vq-brand"><div class="vq-logo">VQ</div><div><div class="vq-name">VN Quant Desk</div>'
                '<div class="vq-sub">VĨ MÔ · CHẾ ĐỘ · DUCKDB</div></div></div>', unsafe_allow_html=True)
    page = st.radio("Điều hướng", PAGES, key="page", label_visibility="collapsed", format_func=lambda p: f"{ICONS[p]}  {p}")
    code_in = st.text_input("Tìm mã", placeholder="VCB, HPG, FPT...", key="search_box")
    if code_in and code_in.strip().upper() != st.session_state.get("_last_search"):
        st.session_state["_last_search"] = code_in.strip().upper()
        go_stock(code_in.strip().upper())
        st.rerun()
    auto = st.toggle("Tự làm mới (60 giây)", value=True, help="Trong giờ giao dịch, giá cập nhật khoảng 1 phút/lần")
    mk = market_clock.status()
    st.markdown(f'<span class="vq-phase {mk["tone"]}">{esc(mk["label"])}</span>'
                f'<div class="vq-line" style="margin-top:6px"><b>{mk["time_vn"]}</b> ICT · {esc(mk["weekday"])} · '
                f'{esc(mk["next_event_label"])}: <b class="vq-warn">{mk["countdown"]}</b></div>', unsafe_allow_html=True)
    a = engine.analytics
    if a:
        c = a["cockpit"]
        v = c["vn30_today"]
        weak = v["down"] > v["up"]
        up_pct = v["up"] / v["total"] * 100 if v["total"] else 0
        dn_pct = v["down"] / v["total"] * 100 if v["total"] else 0
        chips = "".join(f'<span class="vq-chip good">{x["code"]} {fspct(x["chg"], 1)}</span>' for x in v["top_up"]) + \
            "".join(f'<span class="vq-chip bad">{x["code"]} {fspct(x["chg"], 1)}</span>' for x in v["top_down"])
        rg = c["regime"]
        st.markdown(f"""
        <div class="vq-widget {'alert' if weak else ''}">
          <div class="vq-head"><div class="vq-title">● VN30 hôm nay</div><span class="vq-badge {'bad' if weak else 'good'}">{'BÊN BÁN' if weak else 'BÊN MUA'}</span></div>
          <div class="vq-value {'vq-bad' if weak else 'vq-good'}">{v['up']}/{v['total']}<small>mã tăng · {esc(v['date'])}</small></div>
          <div class="vq-bar"><span style="width:{up_pct}%;background:#22c55e"></span><span style="width:{100 - up_pct - dn_pct}%;background:#475569"></span><span style="width:{dn_pct}%;background:#f43f5e"></span></div>
          <div class="vq-chips">{chips}</div>
        </div>
        <div class="vq-widget">
          <div class="vq-head"><div class="vq-title">◎ Chế độ thị trường</div><span class="vq-badge {rg['tone']}">{esc(rg['code'])}</span></div>
          <div class="vq-line" style="margin-top:6px">P(Stress) <b>{fpct(rg['p'], 0)}</b> · F&G <b>{fnum(c['fg']['value'], 0)}</b> · Độ rộng <b>{fnum(c['breadth']['score'], 0)}</b></div>
          <div class="vq-line">Trần cổ phiếu gợi ý: <b class="vq-acc">{fpct(c['stance']['ceiling'], 0)}</b></div>
          <div class="vq-line">Dữ liệu đến: <b>{esc(c['data_date'])}</b></div>
        </div>""", unsafe_allow_html=True)


# ============================================================================
#  Chờ dữ liệu lần đầu
# ============================================================================
if not engine.analytics:
    st.markdown("### ⏳ Đang tải dữ liệu lần đầu...")
    st.info("Đang nạp dữ liệu (thường vài giây nhờ dữ liệu dựng sẵn; nếu chưa có thì tải đầy đủ mất 1–3 phút). Trang sẽ tự hiển thị khi xong.")
    step = engine.state.get("sync_step") or ("Đang tính mô hình..." if engine.state.get("computing") else "Đang khởi động...")
    st.caption(step)
    for k, v in engine.state["errors"].items():
        st.markdown(f'<div class="vq-err"><b>{esc(k)}</b>: {esc(v)}</div>', unsafe_allow_html=True)
    time.sleep(3)
    st.rerun()


# ============================================================================
#  Các trang
# ============================================================================
def page_cockpit():
    a = engine.analytics
    c = a["cockpit"]
    h, s, rg, fg, br = c["headline"], c["stance"], c["regime"], c["fg"], c["breadth"]
    tl, pc = c.get("tail") or {}, c.get("pca") or {}
    m, lq, val, gs = c.get("macro_cards") or {}, c.get("liquidity") or {}, c.get("valuation") or {}, c.get("global_stress")
    db = engine.store.stats()

    def chip(t, tn):
        return f'<span class="vq-chip {tone(tn)}">{t}</span>'
    chips = "".join([
        chip(f"Stress {rg['code']} · P={fpct(rg['p'], 0)}", rg["tone"]),
        chip(f"Toàn cầu {gs['code']}", gs["tone"]) if gs else "",
        chip(f"Độ rộng {br['code']} ({fnum(br['score'], 1)}/100)", br["tone"]),
        chip(f"Fear & Greed {fg['code']} ({fnum(fg['value'], 1)})", fg["tone"]),
        chip(f"Đuôi {tl.get('code')} · ξ={fnum(tl.get('xi'), 2)}", tl.get("tone")) if tl.get("code") else "",
        chip(f"PCA {pc.get('code')}", pc.get("tone")) if pc.get("code") else "",
    ])
    st.markdown(f"""
    <div class="vq-stance">
      <div class="vq-stance-top"><span class="vq-ptitle">Tư thế thị trường định lượng <span style="color:#7f8ca6">(quy tắc cố định, không dùng AI)</span></span>
      <span class="vq-slabel {tone(s['tone'])}">{esc(s['label']).upper()}</span></div>
      <div class="vq-meta"><span>Trần tỷ trọng cổ phiếu gợi ý: <b class="vq-acc">{fpct(s['ceiling'], 0)}</b></span>
      <span>Điểm: <b>{fnum(s['score'], 2)}</b></span>
      <span>VN-Index: <b>{fnum(h['vnindex'])}</b> <span class="{tcls(h['vnindex_pct'])}">({fspct(h['vnindex_pct'])})</span></span>
      <span>VN30: <b>{fnum(h['vn30'])}</b> <span class="{tcls(h['vn30_pct'])}">({fspct(h['vn30_pct'])})</span></span>
      <span>Dữ liệu đến: <b>{esc(c['data_date'])}</b></span>
      <span>DuckDB: <b>{len(db['tables'])} bảng</b> ({fnum(db['size_mb'], 1)} MB)</span></div>
      <div class="vq-chips">{chips}</div>
    </div>""", unsafe_allow_html=True)

    # Biểu đồ chỉ số
    head_l, head_r = st.columns([3, 2])
    head_l.markdown('<div class="vq-ptitle" style="margin-top:6px">VN-Index & VN30 — bối cảnh thị trường</div>', unsafe_allow_html=True)
    tf = head_r.segmented_control("Khung", ["1m", "5m", "15m", "1D"], default="1D", key="idx_tf", label_visibility="collapsed")
    tf = tf or "1D"
    if tf == "1D":
        ts_chart([{"name": "VN-Index", "s": pts(a["regime"]["vnindex"]), "color": C["accent"], "width": 2},
                  {"name": "VN30 (trục phải)", "s": pts(a["regime"]["vn30"]), "color": C["orange"], "right": True}],
                 height=430, default_range="1Y", key="idx")
    elif config.DEMO:
        st.info("Không có dữ liệu trong phiên ở chế độ mẫu.")
    else:
        try:
            b1, b2 = intraday("VNINDEX", tf), intraday("VN30", tf)
            s1 = pd.Series([x["close"] for x in b1], index=pd.to_datetime([x["time"] for x in b1], unit="s"))
            s2 = pd.Series([x["close"] for x in b2], index=pd.to_datetime([x["time"] for x in b2], unit="s"))
            ts_chart([{"name": "VN-Index", "s": s1, "color": C["accent"], "width": 2},
                      {"name": "VN30 (trục phải)", "s": s2, "color": C["orange"], "right": True}], height=430, ranges=False, key="idx_i")
        except Exception as e:
            st.warning(f"Không tải được dữ liệu trong phiên: {e}")

    section("Trụ cột 1 · Vĩ mô & thanh khoản")
    cards = []
    if m.get("netliq"):
        x = m["netliq"]
        up = (x["chg"] or 0) >= 0
        cards.append(card("Thanh khoản ròng Fed", f"${fnum(x['value'], 2)}T", badge="BƠM RÒNG" if up else "HÚT RÒNG",
                          badge_tone="good" if up else "bad", tn="good" if up else "bad",
                          lines=[f"Z-score 52 tuần: <b>{fnum(x['z_1y'], 2)}</b> · Δ tuần: <b>{fsnum((x['chg'] or 0) * 1000, 0)} tỷ</b>",
                                 f"Tài sản Fed − TGA − Reverse Repo · {esc(x['date'])}"]))
    if m.get("vix"):
        cards.append(card("Điều kiện toàn cầu", fnum(gs["pct"] if gs else None, 0), "/100 phân vị",
                          badge=gs["label"].upper() if gs else None, badge_tone=gs["tone"] if gs else "muted", tn=gs["tone"] if gs else "",
                          lines=[f"VIX <b>{fnum(m['vix']['value'], 1)}</b> (P{fnum(m['vix']['pct_1y'], 0)}) · HY <b>{fnum((m.get('hy') or {}).get('value'), 2)}%</b>",
                                 f"US10Y <b>{fnum((m.get('us10y') or {}).get('value'), 2)}%</b> · DXY <b>{fnum((m.get('dxy') or {}).get('value'), 1)}</b>"]))
    if m.get("usdvnd"):
        x = m["usdvnd"]
        cards.append(card("Tỷ giá USD/VND", fnum(x["value"], 0), "VND", badge=f"P{fnum(x['pct_1y'], 0)} 1 năm",
                          badge_tone="bad" if (x["pct_1y"] or 0) > 85 else "muted", tn="accent",
                          lines=[f"Thay đổi: <b>{fsnum(x['chg'], 0)}</b> · Z 1 năm: <b>{fnum(x['z_1y'], 2)}</b>", f"Nguồn Yahoo · {esc(x['date'])}"]))
    pe = val.get("pe")
    cards.append(card("Định giá VN-Index", f"{fnum(pe, 1)}x" if pe else "—", "P/E",
                      badge=("RẺ" if pe < 11 else ("ĐẮT" if pe > 16 else "HỢP LÝ")) if pe else "N/A",
                      badge_tone=("good" if pe < 11 else ("bad" if pe > 16 else "warning")) if pe else "muted", tn="accent",
                      lines=[f"P/B: <b>{fnum(val.get('pb'), 2)}x</b>", "Nguồn VNDirect"]))
    hv = lq.get("hose_value") or {}
    if hv.get("last"):
        cards.append(card("Giá trị khớp lệnh HOSE", fnum(hv["last"], 0), "tỷ VND", badge=f"P{fnum(hv['pct_1y'], 0)}",
                          tn="good" if hv["pct_1y"] > 60 else ("bad" if hv["pct_1y"] < 25 else "warning"),
                          lines=[f"MA20: <b>{fnum(hv['ma20'], 0)} tỷ</b> (P{fnum(hv['ma20_pct_1y'], 0)})", f"So với MA20: <b>{fnum(hv['ratio_ma20'], 2)}x</b>"]))
    v3 = lq.get("vn30") or {}
    if v3.get("last"):
        cards.append(card("Thanh khoản VN30", fbig(v3["last"]), "CP", badge=f"VOL P{fnum(v3['pct_1y'], 0)}",
                          tn="good" if v3["pct_1y"] > 60 else ("bad" if v3["pct_1y"] < 25 else "warning"),
                          lines=[f"MA20: <b>{fbig(v3['ma20'])}</b> (P{fnum(v3['ma20_pct_1y'], 0)})", f"So với MA20: <b>{fnum(v3['ratio_ma20'], 2)}x</b>"]))
    grid(cards)

    section("Trụ cột 2 · Chế độ thị trường & rủi ro")
    grid([
        card("Căng thẳng hệ thống (HMM)", fpct(rg["p"], 1), "P(Stress)", badge=rg["code"], badge_tone=rg["tone"], tn=rg["tone"],
             lines=[f"SSI: <b>{fnum(rg['ssi'], 3)}</b> · Ngưỡng HMM: <b>{fnum(rg['boundary'], 3)}</b>", f"{esc(rg['label'])} · EVR {fpct(rg['evr'], 0)}"]),
        card("Fear & Greed", fnum(fg["value"], 1), "/100", badge=fg["code"], badge_tone=fg["tone"], tn=fg["tone"],
             lines=[f"{esc(fg['label'])} · Đồng thuận: <b>{fpct(fg['agree'], 0)}</b>", "7 thành phần: động lượng, độ rộng, biến động, VIX..."]),
        card("Độ rộng thị trường", fnum(br["score"], 1), "/100", badge=br["code"], badge_tone=br["tone"], tn=br["tone"],
             lines=[f">MA50: <b>{fpct(br['above50'], 1)}</b> · >MA200: <b>{fpct(br['above200'], 1)}</b>",
                    f"Tăng {br['adv']} · Giảm {br['dec']} · NH-NL {fspct(br['nhnl'])}"]),
        card("Rủi ro đuôi (EVT)", fpct(tl.get("es99"), 2), "ES 99%", badge=tl.get("code") or "N/A", badge_tone=tl.get("tone", "muted"), tn=tl.get("tone", ""),
             lines=[f"VaR99: <b>{fpct(tl.get('var99'), 2)}</b> · ξ = <b>{fnum(tl.get('xi'), 2)}</b>", f"Biến động ngày (20p): <b>{fpct(tl.get('vol20'), 2)}</b>"]),
        card("Cấu trúc tương quan VN30", fpct(pc.get("lambda1_share"), 1), "λ₁ / N", badge=pc.get("code") or "N/A", badge_tone=pc.get("tone", "muted"), tn=pc.get("tone", ""),
             lines=[f"Absorption ratio: <b>{fpct(pc.get('ar_now'), 1)}</b> (z {fnum(pc.get('ar_z'), 2)})", f"{pc.get('n_signal', '—')} yếu tố vượt ngưỡng Marchenko-Pastur"]),
        card("Lớp phủ rủi ro", fpct(s["ceiling"], 0), "trần cổ phiếu", badge=s["code"], badge_tone=s["tone"], tn=s["tone"],
             lines=["40% (1−P Stress) + 30% Độ rộng + 30% F&G", f"Điểm: <b>{fnum(s['score'], 2)}</b> · {esc(s['label'])}"]),
    ])

    def minis(items, empty):
        if not items:
            return f'<div class="vq-line">{empty}</div>'
        return '<div class="vq-mini-grid">' + "".join(
            f'<div class="vq-mini"><div class="t"><span>{esc(x["code"])}</span><span class="{"vq-bad" if x["s"] < 0 else "vq-good"}">{fsnum(x["s"], 2)}σ</span></div>'
            f'<div class="s">{esc(x.get("sector") or "—")}</div><div class="b"><span>t½ {fnum(x["half_life"], 1)}p</span>'
            f'<span class="{tcls(x.get("ret1d"))}">{fspct(x.get("ret1d"))}</span></div></div>' for x in items) + "</div>"
    col1, col2 = st.columns(2)
    with col1:
        section("Quá bán cục bộ (S-score ≤ −2σ)")
        st.markdown(minis(c["oversold"], "Không có mã nào ≤ −2σ hôm nay."), unsafe_allow_html=True)
    with col2:
        section("Quá mua cục bộ (S-score ≥ +2σ)")
        st.markdown(minis(c["overbought"], "Không có mã nào ≥ +2σ hôm nay."), unsafe_allow_html=True)
    codes = [x["code"] for x in c["oversold"] + c["overbought"]]
    if codes:
        pick = st.selectbox("Xem chi tiết mã", ["—"] + codes, key=f"pick_ss_{st.session_state.get('sel_ver', 0)}")
        if pick != "—":
            go_stock(pick)
            st.rerun()
    st.markdown(f'<div class="vq-note">Chỉ báo tính tự động từ dữ liệu công khai, chỉ phục vụ nghiên cứu cá nhân, không phải khuyến nghị đầu tư. '
                f'Cập nhật {esc(c["generated_at"])} · tính trong {fnum(c["compute_sec"], 1)}s.</div>', unsafe_allow_html=True)


def page_macro():
    d = engine.analytics["macro"]
    k = d["cards"]
    st.markdown("## Vĩ mô & thanh khoản toàn cầu")
    st.caption("Nguồn FRED (Fed St. Louis) và Yahoo Finance — miễn phí.")

    def mc(key, title, unit="", nd=2, invert=False, prefix=""):
        x = k.get(key)
        if not x:
            return ""
        up = (x["chg"] or 0) < 0 if invert else (x["chg"] or 0) > 0
        return card(title, prefix + fnum(x["value"], nd), unit, badge=f"P{fnum(x['pct_1y'], 0)} 1Y", tn="good" if up else "bad",
                    lines=[f"Thay đổi: <b class='{'vq-good' if up else 'vq-bad'}'>{fsnum(x['chg'], nd)}</b> · Z: <b>{fnum(x['z_1y'], 2)}</b>", f"Ngày {esc(x['date'])}"])
    grid([mc("netliq", "Thanh khoản ròng Fed", "nghìn tỷ USD", 3, prefix="$"), mc("vix", "VIX", invert=True),
          mc("hy", "HY spread", "%", invert=True), mc("us10y", "Lợi suất Mỹ 10Y", "%", invert=True),
          mc("us2y", "Lợi suất Mỹ 2Y", "%", invert=True), mc("usdvnd", "USD/VND", "VND", 0, invert=True),
          mc("dxy", "Chỉ số USD (DXY)", invert=True), mc("gold", "Vàng", "USD/oz", 1), mc("brent", "Dầu Brent", "USD"),
          mc("spx", "S&P 500", nd=1)], cols=5)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Thanh khoản ròng Fed vs S&P 500**")
        ts_chart([{"name": "Net Liquidity ($T)", "s": pts(d["netliq"]), "color": C["accent"], "width": 2},
                  {"name": "S&P 500 (phải)", "s": pts(d["spx"]), "color": C["orange"], "right": True}], height=340, key="m1")
        st.markdown("**Tỷ giá USD/VND & DXY**")
        ts_chart([{"name": "USD/VND", "s": pts(d["usdvnd"]), "color": C["accent"], "width": 2},
                  {"name": "DXY (phải)", "s": pts(d["dxy"]), "color": C["orange"], "right": True}], height=340, key="m3")
        st.markdown("**Vàng & dầu Brent**")
        ts_chart([{"name": "Vàng", "s": pts(d["gold"]), "color": C["gold"]},
                  {"name": "Brent (phải)", "s": pts(d["brent"]), "color": C["gray"], "right": True}], height=340, key="m5")
    with c2:
        st.markdown("**Căng thẳng toàn cầu: VIX & HY spread**")
        ts_chart([{"name": "VIX", "s": pts(d["vix"]), "color": C["bad"]},
                  {"name": "HY spread % (phải)", "s": pts(d["hy"]), "color": C["purple"], "right": True}], height=340, key="m2")
        st.markdown("**Lợi suất TPCP Mỹ 10Y – 2Y**")
        s10, s2 = pts(d["us10y"]), pts(d["us2y"])
        spread = (s10 - s2.reindex(s10.index)).dropna()
        ts_chart([{"name": "10Y %", "s": s10, "color": C["accent"]}, {"name": "2Y %", "s": s2, "color": C["orange"]},
                  {"name": "10Y−2Y (phải)", "s": spread, "bar": True, "right": True}], height=340, key="m4")
        st.markdown("**Thành phần thanh khoản Fed ($T)**")
        ts_chart([{"name": "Tài sản Fed", "s": pts(d["walcl"]), "color": C["accent"]},
                  {"name": "TGA (phải)", "s": pts(d["tga"]), "color": C["orange"], "right": True},
                  {"name": "ON RRP (phải)", "s": pts(d["rrp"]), "color": C["purple"], "right": True}], height=340, key="m6")


def page_regime():
    a = engine.analytics
    d, c = a["regime"], a["cockpit"]
    st.markdown("## Chế độ thị trường & rủi ro")
    st.caption("Mô hình định lượng chạy trên dữ liệu cuối ngày toàn sàn HOSE, VN-Index và rổ VN30.")
    t1, t2, t3, t4 = st.tabs(["Căng thẳng hệ thống (HMM)", "Fear & Greed", "Độ rộng thị trường", "Rủi ro đuôi (EVT)"])
    rg, hm = c["regime"], d.get("hmm") or {}
    with t1:
        dur = hm.get("duration") or [None, None]
        mu = hm.get("mu") or [None, None]
        grid([
            card("Chế độ hiện tại", esc(rg["label"]), badge=rg["code"], badge_tone=rg["tone"], tn=rg["tone"],
                 lines=[f"HMM hội tụ: <b>{'Có' if hm.get('converged') else 'Không'}</b> · Tách cụm <b>{fnum(hm.get('separation'), 2)}σ</b>"]),
            card("P(Stress | dữ liệu đến hôm nay)", fpct(rg["p"], 1), tn="bad" if (rg["p"] or 0) > .6 else ("warning" if (rg["p"] or 0) > .4 else "good"),
                 lines=["Bộ lọc tiến Hamilton – không dùng dữ liệu tương lai"]),
            card("Chỉ số căng thẳng SSI", fnum(rg["ssi"], 3), "(0–1)", tn="accent",
                 lines=[f"Ngưỡng chuyển chế độ: <b>{fnum(hm.get('boundary'), 3)}</b>", f"EVR: <b>{fpct(rg['evr'], 0)}</b>"]),
            card("Độ bền trạng thái", fnum(dur[1], 0), "phiên (Stress)",
                 lines=[f"Êm: <b>{fnum(dur[0], 0)} phiên</b>", f"μ Êm {fnum(mu[0], 3)} · μ Stress {fnum(mu[1], 3)}"]),
        ], cols=4)
        st.markdown("**SSI (4 trụ đồng pha) vs VN30 & MA200** — đường đứt vàng: ngưỡng HMM · đỏ: vùng khủng hoảng 0.80")
        hl = [{"y": 0.8, "color": C["bad"], "text": "Khủng hoảng"}]
        if hm.get("boundary"):
            hl.append({"y": hm["boundary"], "color": C["gold"], "text": "HMM"})
        ts_chart([{"name": "SSI", "s": pts(d["ssi"]), "color": C["bad"]},
                  {"name": "VN30 (phải)", "s": pts(d["vn30"]), "color": C["accent"], "right": True},
                  {"name": "MA200 (phải)", "s": pts(d["ma200"]), "color": C["gray"], "right": True, "dash": "dot", "width": 1}],
                 height=400, default_range="ALL", hlines=hl, key="ssi")
        a1, a2 = st.columns(2)
        with a1:
            st.markdown("**Xác suất P(Stress) theo thời gian**")
            ts_chart([{"name": "P(Stress) %", "s": pts(d["p_stress"], 100), "color": C["bad"], "area": True}],
                     height=300, default_range="ALL", pct_axis=True, key="pst")
        with a2:
            st.markdown("**4 thành phần SSI hiện tại (phân vị)**")
            cn, names = d.get("components_now") or {}, d.get("component_names") or {}
            ks = [k for k in cn if cn[k] is not None]
            fig = go.Figure(go.Bar(x=[cn[k] * 100 for k in ks], y=[names.get(k, k) for k in ks], orientation="h",
                                   marker_color=[C["bad"] if cn[k] > .8 else (C["orange"] if cn[k] > .5 else C["good"]) for k in ks],
                                   text=[f"{cn[k] * 100:.0f}%" for k in ks], textposition="outside"))
            layout(fig, 300, legend=False, ranges=False)
            fig.update_xaxes(range=[0, 110], ticksuffix="%")
            st.plotly_chart(fig, width="stretch", key="comp")
        b1, b2 = st.columns(2)
        with b1:
            st.markdown("**Các giai đoạn căng thẳng đã phát hiện**")
            per = pd.DataFrame(d.get("periods") or [])
            if len(per):
                per["index_change"] = per["index_change"] * 100
                per["ongoing"] = per["ongoing"].map({True: "Đang diễn ra", False: "Đã kết thúc"})
                st.dataframe(per, hide_index=True, width="stretch", column_config={
                    "start": "Bắt đầu", "end": "Kết thúc", "days": "Số phiên",
                    "ssi_max": st.column_config.NumberColumn("SSI max", format="%.3f"),
                    "index_change": st.column_config.NumberColumn("VN30 trong kỳ", format="%+.2f%%"), "ongoing": "Trạng thái"})
        with b2:
            st.markdown("**Lợi suất VN30 tương lai theo vùng P(Stress)**")
            fw = pd.DataFrame(d.get("forward") or [])
            if len(fw):
                for col in ("share", "f21_mean", "f21_p10", "f63_mean", "f63_win"):
                    fw[col] = pd.to_numeric(fw[col], errors="coerce") * 100
                st.dataframe(fw.drop(columns=["n"]), hide_index=True, width="stretch", column_config={
                    "bucket": "Vùng P(Stress)", "share": st.column_config.NumberColumn("Tỷ trọng", format="%.1f%%"),
                    "f21_mean": st.column_config.NumberColumn("TB 21 phiên", format="%+.2f%%"),
                    "f21_p10": st.column_config.NumberColumn("P10 21 phiên", format="%+.2f%%"),
                    "f63_mean": st.column_config.NumberColumn("TB 63 phiên", format="%+.2f%%"),
                    "f63_win": st.column_config.NumberColumn("Tỷ lệ thắng 63p", format="%.0f%%")})
            st.caption("Thống kê quá khứ, không đảm bảo lặp lại.")
    with t2:
        fg = c["fg"]
        g1, g2 = st.columns(2)
        with g1:
            fig = go.Figure(go.Indicator(mode="gauge+number", value=fg["value"] or 0, number=dict(suffix=f"  {fg['label']}", font=dict(size=26)),
                                         gauge=dict(axis=dict(range=[0, 100]), bar=dict(color="#d8e1ef", thickness=0.25),
                                                    steps=[dict(range=[0, 25], color="#f43f5e"), dict(range=[25, 45], color="#fb923c"),
                                                           dict(range=[45, 55], color="#94a3b8"), dict(range=[55, 75], color="#4ade80"),
                                                           dict(range=[75, 100], color="#22c55e")])))
            layout(fig, 320, legend=False, ranges=False)
            st.plotly_chart(fig, width="stretch", key="gauge")
        with g2:
            comp, names = fg.get("components") or {}, d.get("fg_names") or {}
            ks = [k for k in comp if comp[k] is not None]
            fig = go.Figure(go.Bar(x=[comp[k] for k in ks], y=[names.get(k, k) for k in ks], orientation="h",
                                   marker_color=[C["bad"] if comp[k] < 45 else (C["good"] if comp[k] > 55 else C["gray"]) for k in ks],
                                   text=[f"{comp[k]:.0f}" for k in ks], textposition="outside"))
            fig.add_vline(x=50, line=dict(color=C["orange"], dash="dash"))
            layout(fig, 320, legend=False, ranges=False)
            fig.update_xaxes(range=[0, 110])
            st.plotly_chart(fig, width="stretch", key="fgc")
        st.markdown("**Lịch sử Fear & Greed vs VN-Index** — dưới 25: cực kỳ sợ hãi · trên 75: cực kỳ tham lam")
        ts_chart([{"name": "Fear & Greed", "s": pts(d["fg"]), "color": C["purple"]},
                  {"name": "VN-Index (phải)", "s": pts(d["vnindex"]), "color": C["accent"], "right": True}],
                 height=400, hlines=[{"y": 25, "color": C["bad"], "text": "Sợ hãi"}, {"y": 75, "color": C["good"], "text": "Tham lam"}], key="fgh")
    with t3:
        br = c["breadth"]
        grid([
            card("Điểm độ rộng", fnum(br["score"], 1), "/100", badge=br["code"], badge_tone=br["tone"], tn=br["tone"],
                 lines=[esc(br["label"]), f"{br['n']} mã đủ thanh khoản (≥1 tỷ/phiên)"]),
            card("Trên MA50", fpct(br["above50"], 1), tn="good" if (br["above50"] or 0) > .5 else "bad", lines=["Xu hướng ngắn – trung hạn"]),
            card("Trên MA200", fpct(br["above200"], 1), tn="good" if (br["above200"] or 0) > .5 else "bad", lines=["Xu hướng dài hạn"]),
            card("Tăng / Giảm hôm nay", f"{br['adv']} / {br['dec']}", tn="good" if br["adv"] >= br["dec"] else "bad",
                 lines=[f"Đứng giá: {br['unch']} · NH−NL 52 tuần: <b>{fspct(br['nhnl'])}</b>"]),
        ], cols=4)
        b = d["breadth"]
        st.markdown("**Tỷ lệ cổ phiếu trên MA50 / MA200 (%)**")
        ts_chart([{"name": "% > MA50", "s": pts(b["above50"], 100), "color": C["accent"]},
                  {"name": "% > MA200", "s": pts(b["above200"], 100), "color": C["orange"]},
                  {"name": "Điểm độ rộng", "s": pts(b["score"]), "color": C["purple"], "dash": "dot", "width": 1}],
                 height=380, hlines=[{"y": 50, "color": C["gray"], "text": "50%"}], key="br")
        b1, b2 = st.columns(2)
        with b1:
            st.markdown("**Đường Tăng − Giảm (A/D line) vs VN-Index**")
            ts_chart([{"name": "A/D line", "s": pts(b["ad_line"]), "color": C["good"]},
                      {"name": "VN-Index (phải)", "s": pts(d["vnindex"]), "color": C["accent"], "right": True}], height=320, key="ad")
        with b2:
            st.markdown("**Đỉnh mới − Đáy mới 52 tuần (% số mã)**")
            ts_chart([{"name": "NH − NL %", "s": pts(b["nhnl"], 100), "bar": True}], height=320, key="nh")
    with t4:
        t = d.get("tail") or {}
        grid([
            card("VaR 99% (GPD)", fpct(t.get("var99"), 2), badge=t.get("code") or "N/A", badge_tone=t.get("tone", "muted"), tn=t.get("tone", ""),
                 lines=["Lỗ 1 ngày chỉ bị vượt 1% số phiên", f"Lịch sử: <b>{fpct(t.get('hist_var99'), 2)}</b>"]),
            card("Expected Shortfall 99%", fpct(t.get("es99"), 2), tn="bad", lines=["Lỗ trung bình khi đã vượt VaR", f"Lịch sử: <b>{fpct(t.get('hist_es99'), 2)}</b>"]),
            card("Chỉ số đuôi ξ", fnum(t.get("xi"), 3), tn=t.get("tone", ""), lines=[esc(t.get("label", "")), f"β = {fnum(t.get('beta'), 4)} · {t.get('n_exceed', 0)}/{t.get('n', 0)} phiên vượt ngưỡng"]),
            card("Biến động ngày (20 phiên)", fpct(t.get("vol20"), 2), tn="accent", lines=[f"Năm hoá: <b>{fpct((t.get('vol20') or 0) * np.sqrt(252), 1)}</b>"]),
        ], cols=4)
        e1, e2 = st.columns(2)
        with e1:
            st.markdown("**Phân phối lợi suất VN-Index (3 năm) vs phân phối chuẩn**")
            if t.get("hist"):
                x = [v * 100 for v in t["hist"]["x"]]
                fig = go.Figure([go.Bar(x=x, y=t["hist"]["count"], name="Thực tế", marker_color="rgba(56,189,248,.65)"),
                                 go.Scatter(x=x, y=t["hist"]["normal"], name="Chuẩn", line=dict(color=C["orange"]))])
                layout(fig, 320, ranges=False)
                fig.update_xaxes(ticksuffix="%")
                st.plotly_chart(fig, width="stretch", key="hist")
        with e2:
            st.markdown("**Mức sụt giảm từ đỉnh 1 năm**")
            ts_chart([{"name": "Drawdown %", "s": pts(d["drawdown"], 100), "color": C["bad"], "area": True}], height=320, pct_axis=True, key="dd")
        st.markdown("**10 phiên giảm mạnh nhất:** " + " · ".join(fpct(w, 2) for w in t.get("worst_days") or []))
        st.caption("EVT (Peaks-Over-Threshold): khớp phân phối Pareto tổng quát cho các phiên lỗ vượt ngưỡng 95%. ξ > 0.3: rủi ro sập mạnh cao hơn giả định phân phối chuẩn.")


def page_pca():
    p = engine.analytics["pca"]
    st.markdown("## PCA & Lý thuyết ma trận ngẫu nhiên (RMT)")
    if not p:
        st.info("Chưa đủ dữ liệu cho PCA.")
        return
    st.caption(f"Cấu trúc tương quan {p['n']} cổ phiếu VN30 trong {p['window']} phiên gần nhất. Giá trị riêng vượt ngưỡng Marchenko-Pastur là tín hiệu, còn lại là nhiễu.")
    grid([
        card("Yếu tố thị trường λ₁ / N", fpct(p["lambda1_share"], 1), badge=p["code"], badge_tone=p["tone"], tn=p["tone"], lines=[esc(p["label"])]),
        card("Absorption ratio (3 PC)", fpct(p["ar_now"], 1), tn="accent", lines=[f"Z-score: <b>{fnum(p['ar_z'], 2)}</b> · Δ 5 điểm: <b>{fspct(p['ar_delta5'])}</b>"]),
        card("Số yếu tố có ý nghĩa", str(p["n_signal"]), f"/ {p['n']}", lines=[f"Ngưỡng MP λ₊ = <b>{fnum(p['mp_max'], 2)}</b> (q = {fnum(p['n'] / p['t'], 2)})"]),
        card("Giá trị riêng lớn nhất", fnum(p["eigen"][0], 2), lines=[f"λ₂ = <b>{fnum(p['eigen'][1], 2)}</b> · λ₃ = <b>{fnum(p['eigen'][2], 2)}</b>"]),
    ], cols=4)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Phổ giá trị riêng vs ngưỡng Marchenko-Pastur**")
        fig = go.Figure(go.Bar(x=[f"λ{i + 1}" for i in range(len(p["eigen"]))], y=p["eigen"],
                               marker_color=[C["accent"] if v > p["mp_max"] else "#334155" for v in p["eigen"]]))
        fig.add_hline(y=p["mp_max"], line=dict(color=C["orange"], dash="dash"), annotation_text=f"MP λ₊ {p['mp_max']:.2f}",
                      annotation_font_color=C["orange"])
        layout(fig, 340, legend=False, ranges=False)
        st.plotly_chart(fig, width="stretch", key="eig")
        st.markdown("**Tải trọng PC1 (yếu tố thị trường) & PC2**")
        L = sorted(p["loadings"], key=lambda x: x["pc1"])
        fig = go.Figure([go.Bar(y=[x["code"] for x in L], x=[x["pc1"] for x in L], orientation="h", name="PC1", marker_color=C["accent"]),
                         go.Bar(y=[x["code"] for x in L], x=[x["pc2"] for x in L], orientation="h", name="PC2", marker_color=C["orange"])])
        layout(fig, 640, ranges=False)
        fig.update_layout(barmode="group", hovermode="y unified")
        st.plotly_chart(fig, width="stretch", key="load")
    with c2:
        st.markdown("**Absorption ratio theo thời gian** — tăng = cổ phiếu đồng pha hơn, thị trường mong manh hơn")
        ts_chart([{"name": "Absorption ratio %", "s": pts(p["ar_series"], 100), "color": C["accent"], "area": True},
                  {"name": "λ₁/N %", "s": pts(p["l1_series"], 100), "color": C["orange"]}], height=340, ranges=False, pct_axis=True, key="ar")
        st.markdown("**Ma trận tương quan VN30**")
        cm = p["corr"]
        fig = go.Figure(go.Heatmap(z=cm["matrix"], x=cm["codes"], y=cm["codes"], zmin=-0.2, zmax=1,
                                   colorscale=[[0, "#1e3a8a"], [0.2, "#0d1426"], [0.6, "#f59e0b"], [1, "#f43f5e"]]))
        layout(fig, 640, legend=False, ranges=False)
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(fig, width="stretch", key="heat")


def page_screener():
    d = engine.analytics["screener"]
    st.markdown("## Bộ lọc cổ phiếu")
    st.caption(f"{len(d['rows'])} cổ phiếu HOSE có GTGD TB 20 phiên ≥ {d['min_value_bn']:.0f} tỷ. Điểm = 30% động lượng 3 tháng + 20% 1 tháng "
               "+ 20% vị trí so với MA200 + 15% thanh khoản + 15% biến động thấp. **Bấm vào một dòng để xem chi tiết mã.**")
    df = pd.DataFrame(d["rows"])
    if df.empty:
        st.info("Chưa có dữ liệu.")
        return
    f1, f2, f3, f4 = st.columns([2, 2, 1, 1])
    q = f1.text_input("Lọc theo mã / tên", key="scr_q")
    sec = f2.selectbox("Ngành", ["Tất cả ngành"] + d["sectors"], key="scr_sec")
    only30 = f3.checkbox("Chỉ VN30", key="scr_30")
    minval = f4.number_input("GTGD tối thiểu (tỷ)", min_value=0.0, value=3.0, step=1.0, key="scr_val")
    if q:
        qq = q.strip().upper()
        df = df[df["code"].str.contains(qq) | df["name"].fillna("").str.upper().str.contains(qq)]
    if sec != "Tất cả ngành":
        df = df[df["sector"] == sec]
    if only30:
        df = df[df["vn30"]]
    df = df[df["value_ma20"] >= minval].sort_values("score", ascending=False)
    pct_cols = ["chg1d", "chg1w", "chg1m", "chg3m", "chg1y", "dist_ma50", "dist_ma200", "from_high52", "vol20"]
    show = df.copy()
    for col in pct_cols:
        show[col] = show[col] * 100
    cols = ["code", "vn30", "sector", "price", "chg1d", "chg1w", "chg1m", "chg3m", "chg1y", "rsi14", "dist_ma200", "from_high52",
            "vol20", "beta", "value_ma20", "vol_ratio", "s_score", "score"]
    P = st.column_config.NumberColumn
    event = st.dataframe(
        show[cols], hide_index=True, width="stretch", height=620, on_select="rerun", selection_mode="single-row", key=f"scr_tbl_{st.session_state.get('sel_ver', 0)}",
        column_config={
            "code": st.column_config.TextColumn("Mã", pinned=True), "vn30": st.column_config.CheckboxColumn("VN30"),
            "sector": "Ngành", "price": P("Giá", format="%.2f"),
            "chg1d": P("%1 phiên", format="%+.2f%%"), "chg1w": P("%1 tuần", format="%+.2f%%"), "chg1m": P("%1 tháng", format="%+.2f%%"),
            "chg3m": P("%3 tháng", format="%+.2f%%"), "chg1y": P("%1 năm", format="%+.2f%%"), "rsi14": P("RSI14", format="%.0f"),
            "dist_ma200": P("vs MA200", format="%+.1f%%"), "from_high52": P("Từ đỉnh 52T", format="%+.1f%%"),
            "vol20": P("Biến động", format="%.0f%%"), "beta": P("Beta", format="%.2f"), "value_ma20": P("GTGD (tỷ)", format="%.1f"),
            "vol_ratio": P("KL 5/20", format="%.2f"), "s_score": P("S-score", format="%+.2f"),
            "score": st.column_config.ProgressColumn("Điểm", format="%.0f", min_value=0, max_value=100),
        })
    st.caption(f"{len(df)} mã")
    rows = event.selection.rows if event and event.selection else []
    if rows:
        go_stock(show.iloc[rows[0]]["code"])
        st.rerun()


def page_stock():
    code = (st.session_state.get("stock_code") or "FPT").upper()
    a = engine.analytics
    if st.session_state.get("_stock_synced") != code:  # đồng bộ ô nhập khi đến từ trang khác
        st.session_state["stock_input"] = code
        st.session_state["_stock_synced"] = code
    c1, c2 = st.columns([1, 3])
    new = (c1.text_input("Mã cổ phiếu", key="stock_input") or "").strip().upper()
    if new and new != code:
        code = new
        st.session_state["stock_code"] = code
        st.session_state["_stock_synced"] = code
    tf = c2.segmented_control("Khung thời gian", ["5m", "15m", "1h", "1D"], default="1D", key="stock_tf") or "1D"
    info = engine.store.query("SELECT code, name, sector, floor FROM symbols WHERE code=?", [code])
    meta = info.iloc[0].to_dict() if len(info) else {"code": code, "name": "", "sector": "", "floor": ""}
    metrics = next((r for r in a["screener"]["rows"] if r["code"] == code), None)
    try:
        if tf != "1D" and not config.DEMO:
            bars, intra = intraday(code, tf), True
        else:
            intra = False
            df = engine.store.query("SELECT date, open, high, low, close, volume FROM prices WHERE code=? ORDER BY date", [code])
            bars = [{"time": pd.Timestamp(r.date).strftime("%Y-%m-%d"), "open": r.open, "high": r.high, "low": r.low,
                     "close": r.close, "volume": r.volume} for r in df.itertuples()]
            if not bars and not config.DEMO:
                bars = daily_any(code)
    except Exception as e:
        st.error(f"Không tải được dữ liệu {code}: {e}")
        return
    if not bars:
        st.warning(f"Không tìm thấy dữ liệu cho mã {code}.")
        return
    last, prev = bars[-1], bars[-2] if len(bars) > 1 else bars[-1]
    chg = last["close"] / prev["close"] - 1 if prev["close"] else 0
    st.markdown(f'<div class="vq-stance"><div class="vq-stance-top"><span style="font-family:var(--mono);font-size:24px;font-weight:800" class="vq-acc">{esc(code)}</span>'
                f'<span>{esc(meta.get("name", ""))}</span>'
                + (f'<span class="vq-badge">{esc(meta["sector"])}</span>' if meta.get("sector") else "")
                + (f'<span class="vq-badge accent">{esc(meta["floor"])}</span>' if meta.get("floor") else "")
                + f'<span style="margin-left:auto;font-family:var(--mono);font-size:22px;font-weight:700">{fnum(last["close"], 2)}</span>'
                f'<span class="{tcls(chg)}" style="font-family:var(--mono)">{fsnum(last["close"] - prev["close"], 2)} ({fspct(chg)})</span></div>'
                f'<div class="vq-line">Giá điều chỉnh (nghìn đồng) · nguồn VNDirect</div></div>', unsafe_allow_html=True)
    candle_chart(bars, intraday=intra, key=f"c_{code}_{tf}")
    if metrics:
        m = metrics
        grid([
            card("Hiệu suất", fspct(m["chg1m"]), "1 tháng", tn="good" if (m["chg1m"] or 0) > 0 else "bad",
                 lines=[f"1 tuần <b>{fspct(m['chg1w'])}</b> · 3 tháng <b>{fspct(m['chg3m'])}</b>", f"1 năm <b>{fspct(m['chg1y'])}</b>"]),
            card("Xu hướng", fspct(m["dist_ma200"]), "so với MA200", tn="good" if (m["dist_ma200"] or 0) > 0 else "bad",
                 lines=[f"So với MA50 <b>{fspct(m['dist_ma50'])}</b>", f"Từ đỉnh 52 tuần <b>{fspct(m['from_high52'])}</b>"]),
            card("Động lượng & rủi ro", fnum(m["rsi14"], 1), "RSI14", tn="warning" if (m["rsi14"] or 50) > 70 or (m["rsi14"] or 50) < 30 else "",
                 lines=[f"Biến động năm hoá <b>{fpct(m['vol20'], 1)}</b> · Beta <b>{fnum(m['beta'], 2)}</b>"]),
            card("Thanh khoản & điểm", fnum(m["score"], 0), "/100", tn="accent",
                 lines=[f"GTGD TB20 <b>{fnum(m['value_ma20'], 1)} tỷ</b> · KL 5/20 <b>{fnum(m['vol_ratio'], 2)}</b>", f"S-score <b>{fsnum(m['s_score'], 2)}</b>"]),
        ], cols=4)
    else:
        st.caption("Mã này chưa nằm trong bộ lọc (thanh khoản thấp hoặc không thuộc HOSE) nên chỉ hiển thị biểu đồ.")


def page_system():
    s = engine.state
    st.markdown("## Dữ liệu & hệ thống")
    db = engine.store.stats()
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Trạng thái**")
        st.markdown(f"""
| | |
|---|---|
| Phiên bản | {config.APP_VERSION}{' · DỮ LIỆU MẪU' if config.DEMO else ''} |
| Dữ liệu đến ngày | {engine.analytics['cockpit']['data_date']} |
| Đồng bộ đầy đủ | {s.get('last_full_sync') or '—'} |
| Cập nhật trong phiên | {s.get('last_live_sync') or '—'} |
| Tính mô hình | {s.get('last_compute') or '—'} |
| Đang đồng bộ | {s.get('sync_step') or 'Không'} |
""")
        last = st.session_state.get("_last_refresh", 0)
        if st.button("↻ Tải lại toàn bộ dữ liệu", type="primary"):
            if time.time() - last < 300:
                st.warning("Vừa làm mới gần đây, thử lại sau ít phút.")
            else:
                st.session_state["_last_refresh"] = time.time()
                engine.request_refresh()
                st.success("Đã yêu cầu đồng bộ lại. Dữ liệu sẽ cập nhật sau 1–2 phút.")
    with c2:
        st.markdown(f"**DuckDB · {db['size_mb']:.1f} MB**")
        st.dataframe(pd.DataFrame([{"Bảng": k, "Số dòng": v} for k, v in db["tables"].items()]), hide_index=True, width="stretch")
    with c3:
        st.markdown("**Lỗi gần nhất**")
        if s["errors"]:
            for k, v in s["errors"].items():
                st.markdown(f'<div class="vq-err"><b>{esc(k)}</b><br>{esc(v)}</div>', unsafe_allow_html=True)
        else:
            st.success("Không có lỗi.")
    st.markdown("**Nguồn dữ liệu miễn phí**")
    st.dataframe(pd.DataFrame([
        {"Nguồn": "VNDirect dchart API", "Dữ liệu": "Nến VN-Index, VN30, HNX, UPCOM, cổ phiếu (ngày & phút)", "Tần suất": "Trong phiên ~1 phút"},
        {"Nguồn": "VNDirect finfo API", "Dữ liệu": "Giá điều chỉnh toàn sàn HOSE, danh sách mã, ngành, VN30, P/E–P/B", "Tần suất": "Trong phiên ~1 phút / cuối ngày"},
        {"Nguồn": "FRED (Fed St. Louis)", "Dữ liệu": "Tài sản Fed, TGA, ON RRP, VIX, HY spread, lợi suất 2Y/10Y", "Tần suất": "Ngày / tuần"},
        {"Nguồn": "Yahoo Finance", "Dữ liệu": "USD/VND, DXY, vàng, dầu Brent, S&P 500", "Tần suất": "Ngày"},
    ]), hide_index=True, width="stretch")
    st.caption("API công khai, không chính thức, có thể thay đổi hoặc giới hạn bất cứ lúc nào. Một nguồn lỗi thì các phần khác vẫn chạy.")


RENDER = {"Tổng quan": page_cockpit, "Vĩ mô": page_macro, "Chế độ thị trường": page_regime, "PCA & RMT": page_pca,
          "Bộ lọc cổ phiếu": page_screener, "Chi tiết mã": page_stock, "Dữ liệu & hệ thống": page_system}

banners()
# Trang Tổng quan tự làm mới trong phiên; các trang khác giữ nguyên để không mất thao tác của bạn
if auto and page == "Tổng quan" and not config.DEMO:
    st.fragment(run_every=60)(RENDER[page])()
else:
    RENDER[page]()
st.markdown(f'<div class="vq-note">VN Quant Desk {config.APP_VERSION} · {datetime.now(config.VN_TZ):%H:%M:%S} ICT · '
            'Biểu đồ: Plotly · Dữ liệu: VNDirect, FRED, Yahoo Finance</div>', unsafe_allow_html=True)
