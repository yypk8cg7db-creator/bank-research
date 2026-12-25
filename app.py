# -*- coding: utf-8 -*-
"""银行财报研究台 · 本地 Streamlit 界面（2026 年三季报 · 9 家样本）
数据：2026Q3 财报指标（巨潮原文 + AKShare 财务摘要）、股息率快照、2026 分红/披露日历。
"""
import json
import calendar
from pathlib import Path
import html as _html
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

BASE = Path(__file__).resolve().parent
D = BASE / "data" / "processed"
if not (D / "ui_2026_banks.csv").exists():
    D = BASE  # 云端扁平部署：7 个 CSV 与 app.py 同目录

st.set_page_config(page_title="银行财报研究台 · 2026三季报", page_icon="🏦", layout="wide",
                   initial_sidebar_state="expanded")

INK, MUTED, TEAL, GOLD = "#152B2F", "#6F7E7C", "#0E4C4F", "#C2A25A"
TERRA, SAGE, PAPER, LINE = "#C26A4A", "#6E8B74", "#FFFDF9", "#E8DECF"
BANK_COLORS = {"601398": "#0E4C4F", "601288": "#1E6B5E", "601988": "#2C7F7A", "601939": "#3E5F6B",
               "600036": "#C2A25A", "002142": "#C26A4A", "600919": "#A9583A", "601838": "#7A8B4E", "600926": "#6E8B74"}
TYPE_TAG = {"国有大型银行": "teal", "股份制银行": "gold", "城市商业银行": "terra"}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@500;600;700&display=swap');
:root{--paper:#FFFDF9;--ink:#152B2F;--muted:#6F7E7C;--teal:#0E4C4F;--gold:#C2A25A;--line:#E8DECF;}
.stApp{background:#F4EFE6;color:var(--ink);}
.block-container{padding-top:1.2rem;padding-left:3rem;padding-right:3rem;padding-bottom:2.5rem;max-width:1600px;}
header[data-testid="stHeader"]{background:transparent;height:0;}
#MainMenu,footer,[data-testid="stToolbar"]{visibility:hidden;}
[data-testid="stDecoration"]{display:none;}
section[data-testid="stSidebar"]{background:#0E3337;}
section[data-testid="stSidebar"] > div{padding-top:1.3rem;}
section[data-testid="stSidebar"] *{color:#D9E6DF;}
section[data-testid="stSidebar"] .stRadio label{padding:7px 10px;border-radius:9px;font-size:15px;}
section[data-testid="stSidebar"] .stRadio label:hover{background:rgba(255,255,255,.06);}
.brand{font-family:'Noto Serif SC','STZhongsong','SimSun',serif;font-size:27px;font-weight:700;letter-spacing:3px;color:#F4EFE6;line-height:1.25;}
.brand-sub{font-size:10.5px;letter-spacing:2.4px;color:#9DB5AC;margin-top:6px;}
.brand-line{height:2px;width:34px;background:#C2A25A;margin:16px 0 14px 0;}
.side-note{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);border-radius:12px;padding:13px 14px;margin-top:14px;font-size:12.5px;line-height:1.75;color:#CCDCD4;}
.side-note b{color:#E9D6A6;font-size:13px;}
.side-foot{font-size:11px;color:#7E9A92;margin-top:16px;line-height:1.7;}
.hero{padding:4px 0 16px 0;border-bottom:1px solid var(--line);margin-bottom:20px;}
.hero-kicker{font-size:11.5px;letter-spacing:2.4px;color:#9C7A3C;font-weight:700;}
.hero h1{font-family:'Noto Serif SC','STZhongsong','SimSun',serif;font-size:38px;font-weight:600;color:#12292D;margin:8px 0 5px 0;line-height:1.28;}
.hero p{color:#6F7E7C;font-size:14.5px;margin:0;line-height:1.6;}
.kpi{background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:15px 18px 13px 18px;min-height:104px;}
.kpi-label{font-size:12px;letter-spacing:1.2px;color:#7A8785;}
.kpi-value{font-family:'Noto Serif SC','STZhongsong','SimSun',serif;font-size:30px;font-weight:700;color:#12333A;line-height:1.25;margin-top:3px;}
.kpi-value span{font-size:12.5px;color:#7A8785;font-family:'Microsoft YaHei',sans-serif;font-weight:400;margin-left:5px;}
.kpi-sub{font-size:11.5px;color:#8C9895;margin-top:2px;}
.kpi.dark{background:#0E3F43;border-color:#0E3F43;}
.kpi.dark .kpi-label{color:#9DBDB4;}
.kpi.dark .kpi-value{color:#F4EFE6;}
.kpi.dark .kpi-sub{color:#8FAFA6;}
.section-title{font-family:'Noto Serif SC','STZhongsong','SimSun',serif;font-size:19px;font-weight:600;color:#152B2F;margin:8px 0 2px 0;}
.section-sub{font-size:12px;color:#8C9895;margin-bottom:8px;}
.insight{background:#0E3F43;border-radius:14px;padding:20px 22px;color:#EAF1EC;min-height:300px;}
.insight h3{font-family:'Noto Serif SC','STZhongsong','SimSun',serif;font-size:17px;font-weight:600;color:#F1E3BC;margin:0 0 12px 0;}
.insight p{font-size:13.2px;line-height:1.85;margin:0 0 10px 0;color:#DCE8E2;}
.insight b{color:#F3E4B9;font-weight:600;}
.insight .small{font-size:11px;color:#93AFA6;margin-top:10px;}
table.tbl{width:100%;border-collapse:collapse;font-size:13px;background:var(--paper);border-radius:12px;overflow:hidden;}
table.tbl th{background:#F1EADF;color:#55605D;font-weight:600;font-size:11.5px;letter-spacing:.5px;padding:10px 10px;text-align:left;border-bottom:1px solid var(--line);white-space:nowrap;}
table.tbl td{padding:10px 10px;border-bottom:1px solid #F0E9DD;color:#263A3C;vertical-align:middle;white-space:nowrap;}
table.tbl tr:last-child td{border-bottom:none;}
table.tbl td.num,table.tbl th.num{text-align:right;font-variant-numeric:tabular-nums;}
table.tbl td.hot{background:#FBF3DE;font-weight:700;color:#0E3F43;}
.rk{display:inline-block;min-width:22px;height:22px;line-height:22px;text-align:center;border-radius:11px;background:#EDE4D3;color:#5A5142;font-size:11.5px;font-weight:700;}
.rk.top{background:#0E4C4F;color:#F4E7C3;}
.tag{display:inline-block;padding:2px 8px;border-radius:20px;background:#F1EADF;color:#6D604B;font-size:11px;white-space:nowrap;}
.tag.teal{background:#E3EEEA;color:#0E4C4F;}
.tag.terra{background:#F7E6DD;color:#A9533A;}
.tag.gold{background:#F8F0DA;color:#8C6A22;}
.pod{background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:14px 16px;}
.pod .no{font-family:'Noto Serif SC',serif;font-size:30px;color:#D9C9A5;font-weight:700;line-height:1;}
.pod .nm{font-size:15px;font-weight:700;margin-top:2px;}
.pod .vv{font-family:'Noto Serif SC',serif;font-size:23px;color:#0E4C4F;font-weight:700;}
.pod .lb{font-size:11px;color:#8C9895;}
.pod.first{background:#0E3F43;border-color:#0E3F43;}
.pod.first .no{color:#E3CD93;}
.pod.first .nm{color:#F3EFE5;}
.pod.first .vv{color:#F1E3BC;}
.pod.first .lb{color:#9DBDB4;}
.bankhead{background:linear-gradient(120deg,#0E3F43 0%,#13585A 100%);border-radius:16px;padding:24px 28px;color:#F2EFE6;}
.bankhead .nm{font-family:'Noto Serif SC',serif;font-size:32px;font-weight:600;letter-spacing:1px;}
.bankhead .code{font-size:13px;color:#A9C4BB;letter-spacing:1.5px;margin-left:10px;}
.bankhead .meta{font-size:12.5px;color:#B9CEC5;margin-top:9px;line-height:1.8;}
.bankhead .chip{display:inline-block;border:1px solid rgba(255,255,255,.22);border-radius:20px;padding:2px 10px;margin-right:8px;font-size:11.5px;color:#EADBB0;}
.empty{border:1px dashed #D8CBB5;border-radius:14px;padding:22px 24px;background:#FBF7EF;color:#7A857F;font-size:13px;line-height:1.85;}
.foot{font-size:11px;color:#99A29E;border-top:1px solid var(--line);padding-top:12px;margin-top:26px;line-height:1.7;}
.small-muted{font-size:11.5px;color:#8C9895;}
.cal{display:grid;grid-template-columns:repeat(7,1fr);gap:8px;margin-top:8px;}
.cal-dow{font-size:11px;letter-spacing:1px;color:#8C958F;text-align:center;padding:2px 0 5px 0;}
.calcell{background:#FFFDF9;border:1px solid #EBE3D6;border-radius:11px;min-height:104px;padding:6px 7px 5px 7px;overflow:hidden;}
.calcell.empty{background:transparent;border:none;}
.calcell.today{border:1.5px solid #C2A25A;}
.calnum{font-size:13.5px;font-weight:700;color:#384B4D;}
.calnum.today{color:#A9533A;}
.calnum small{font-weight:400;color:#9AA39E;font-size:10px;margin-left:3px;}
.ev{display:block;font-size:10.5px;line-height:1.55;margin-top:3px;padding:1px 5px;border-radius:5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.ev-report{background:#EDF0EA;color:#56675E;}
.ev-reg{background:#F7F0DC;color:#8C6A22;}
.ev-ex{background:#F8E6DE;color:#A9533A;}
.ev-pay{background:#E3EEEA;color:#0E4C4F;}
.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:11.5px;color:#6F7E7C;margin:6px 0 2px 0;}
.legend i{display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:5px;}
.evdetail{background:var(--paper);border:1px solid var(--line);border-radius:11px;padding:10px 14px;margin-bottom:8px;font-size:12.5px;color:#344A4C;line-height:1.6;}
.evdetail b{color:#0E4C4F;}
[data-testid="stSelectbox"] label p,[data-testid="stMultiSelect"] label p{font-size:12px;color:#7A8785;}
[data-testid="stDownloadButton"] button{border-radius:10px;border:1px solid #CBD5D0;background:#FFFDF9;color:#0E4C4F;font-size:13px;padding:7px 16px;}
[data-testid="stDownloadButton"] button:hover{border-color:#0E4C4F;background:#F2F7F5;}
.cal.compact .calcell{min-height:78px;padding:4px 5px;border-radius:9px;}
.cal.compact .calnum{font-size:12px;}
.cal.compact .ev{font-size:9.5px;line-height:1.5;margin-top:2px;padding:0 4px;border-radius:4px;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

banks = pd.read_csv(D / "ui_2026_banks.csv", dtype={"code": str})
met = pd.read_csv(D / "ui_2026_metrics.csv", dtype={"code": str})
trend = pd.read_csv(D / "ui_2026_trend.csv", dtype={"code": str})
div = pd.read_csv(D / "dividend_yield_snapshot.csv", dtype={"code": str})
div["code"] = div["code"].str.zfill(6)
cal = pd.read_csv(D / "ui_calendar_events.csv", dtype={"code": str})
cal["code"] = cal["code"].str.zfill(6)
dev = pd.read_csv(D / "dividend_events_2026.csv", dtype={"code": str})
dev["code"] = dev["code"].str.zfill(6)
ann = pd.read_csv(D / "ui_2026_announcements.csv", dtype={"code": str})

# 把股息率并入指标长表，成为第15个指标（主口径：同花顺「股票获利率」= 最近年度每股现金分红 ÷ 最新价）
for _, r in div.iterrows():
    met.loc[len(met)] = {"code": r["code"], "name": r["name"], "bank_type": r["bank_type"], "period": "2026Q3",
                         "indicator_key": "dividend_yield", "indicator_name": "股息率（股票获利率）", "dimension": "估值与回报",
                         "unit": "%", "direction": "up", "value": r["dividend_yield"], "note": "同花顺股票获利率口径：最新年度每股现金分红 ÷ 最新收盘价",
                         "source": "同花顺 F10 分红 + 腾讯行情", "report_date": ""}
ORDER = ["revenue", "revenue_yoy", "net_profit", "net_profit_yoy", "total_assets", "roe", "nim", "npl", "coverage",
         "cet1", "tier1", "car", "eps", "bps", "dividend_yield"]
IND = met.drop_duplicates("indicator_key").set_index("indicator_key").loc[ORDER].reset_index()
IDX = {r.indicator_key: r for r in IND.itertuples()}
PIV = met.pivot(index="code", columns="indicator_key", values="value").reindex(banks["code"])
DIV = div.set_index("code")
DIVINFO = div.set_index("name")
NAME2CODE = dict(zip(banks["name"], banks["code"]))
CODE2NAME = dict(zip(banks["code"], banks["name"]))
TYPE = dict(zip(banks["code"], banks["type"]))
SHORT = {"revenue": "营业收入", "revenue_yoy": "营收同比", "net_profit": "归母净利润", "net_profit_yoy": "净利同比",
         "total_assets": "总资产", "roe": "ROE", "nim": "净息差", "npl": "不良率", "coverage": "拨备覆盖率",
         "cet1": "核心一级", "tier1": "一级资本", "car": "资本充足率", "eps": "EPS", "bps": "每股净资产", "dividend_yield": "股息率"}
NIM_H1 = {"600919", "601838", "600926"}
DIM_MAP = {"盈利能力": ["roe", "nim", "eps"], "成长能力": ["revenue_yoy", "net_profit_yoy"],
           "资产质量": ["npl", "coverage"], "资本充足": ["cet1", "tier1", "car"], "股东回报": ["dividend_yield", "eps"]}


def fmt(v, key):
    u = IDX[key].unit
    if u == "%":
        return f"{v:.2f}%"
    if u == "亿元":
        return f"{v:,.2f}"
    return f"{v:.2f}"


def pct_rank(series, direction="up"):
    s = pd.Series(series, dtype=float)
    if direction == "down":
        s = -s
    return (s.rank(method="average", pct=True) * 100).round(1)


def dim_profile():
    out = {}
    for d, keys in DIM_MAP.items():
        arr = []
        for code in banks["code"]:
            vals = []
            for k in keys:
                row = IDX[k]
                vals.append(pct_rank(PIV[k], row.direction).loc[code])
            arr.append(sum(vals) / len(vals))
        out[d] = arr
    return pd.DataFrame(out, index=banks["code"])


DIM_PROFILE = dim_profile()
SNAP_DATE = div["snapshot_date"].iloc[0]
PRICE_TIME = div["price_time"].iloc[0][:16]


def masthead(kicker, title, sub):
    st.markdown(f"<div class='hero'><div class='hero-kicker'>{kicker}</div><h1>{title}</h1><p>{sub}</p></div>",
                unsafe_allow_html=True)


def kpi(label, value, unit="", sub="", dark=False):
    u = f"<span>{unit}</span>" if unit else ""
    st.markdown(f"<div class='kpi {'dark' if dark else ''}'><div class='kpi-label'>{label}</div>"
                f"<div class='kpi-value'>{value}{u}</div><div class='kpi-sub'>{sub}</div></div>", unsafe_allow_html=True)


def section(title, sub=""):
    s = f"<div class='section-sub'>{sub}</div>" if sub else ""
    st.markdown(f"<div class='section-title'>{title}</div>{s}", unsafe_allow_html=True)


def tag(text, cls=""):
    return f"<span class='tag {cls}'>{text}</span>"


def html_table(headers, rows, numeric_from=2, hot_col=None):
    ths = "".join(f"<th class='{'num' if i >= numeric_from else ''}'>{h}</th>" for i, h in enumerate(headers))
    body = []
    for r in rows:
        tds = []
        for ci, v in enumerate(r):
            cls = []
            if ci >= numeric_from:
                cls.append("num")
            if hot_col is not None and ci == hot_col:
                cls.append("hot")
            tds.append(f"<td class='{' '.join(cls)}'>{v}</td>")
        body.append("<tr>" + "".join(tds) + "</tr>")
    return f"<table class='tbl'><thead><tr>{ths}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def chart_layout(fig, height=330):
    fig.update_layout(height=height, margin=dict(l=10, r=14, t=34, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Microsoft YaHei", color="#384B4D", size=12))
    fig.update_xaxes(showgrid=False, linecolor="#E4DACA", tickfont=dict(size=11))
    fig.update_yaxes(gridcolor="#EFE8DB", zeroline=False, tickfont=dict(size=11))
    return fig


with st.sidebar:
    st.markdown("<div class='brand'>银行财报<br>研究台</div><div class='brand-sub'>BANK RESEARCH DESK</div>"
                "<div class='brand-line'></div>", unsafe_allow_html=True)
    page = st.radio("导航", ["银行总览", "银行排名", "单家银行", "横向对比", "分红日历", "季度报告"], label_visibility="collapsed")
    st.markdown("<div class='side-note'><b>2026 三季报</b><br>9 家样本银行<br>15 项指标 · 含股息率<br>行情日期 " + str(SNAP_DATE) + "<br>来源：巨潮 / 同花顺 / AKShare / 腾讯行情</div>"
                "<div class='side-foot'>全量银行与历史趋势仍在接入中。<br>页面为本地演示版。</div>", unsafe_allow_html=True)


def cal_grid_html(evd, y, m, compact=False):
    """生成月历 HTML；evd 为经过筛选的事件表。首页与「分红日历」页共用。"""
    cls_map = {"财报披露": ("ev-report", "披露"), "股权登记日": ("ev-reg", "登记"), "除权除息日": ("ev-ex", "除权"), "派息日": ("ev-pay", "派息")}
    by_day = {k: g for k, g in evd.groupby("date")}
    weeks = calendar.Calendar(firstweekday=0).monthdayscalendar(y, m)
    today = date(2026, 12, 25)
    cells = ["<div class='cal compact'>" if compact else "<div class='cal'>"]
    for wd in ["一", "二", "三", "四", "五", "六", "日"]:
        cells.append(f"<div class='cal-dow'>周{wd}</div>")
    for wk in weeks:
        for day in wk:
            if day == 0:
                cells.append("<div class='calcell empty'></div>")
                continue
            ds = f"{y}-{m:02d}-{day:02d}"
            ev_day = by_day.get(ds)
            is_today = (date(y, m, day) == today)
            cell = f"<div class='calcell {'today' if is_today else ''}'><div class='calnum {'today' if is_today else ''}'>{day}" + ("<small>今天</small>" if is_today else "") + "</div>"
            if ev_day is not None and len(ev_day):
                for etype, sub in ev_day.groupby("event"):
                    cname, short = cls_map.get(etype, ("ev-report", etype))
                    label = f"{short} · {sub.iloc[0]['name']}" if len(sub) == 1 else f"{short} × {len(sub)}"
                    cell += f"<span class='ev {cname}' title='{_html.escape(str(sub.iloc[0]['detail']))}'>{_html.escape(label)}</span>"
            cell += "</div>"
            cells.append(cell)
    cells.append("</div>")
    return "".join(cells)


# ═══════════════════ P1 总览
def page_overview():
    masthead("OVERVIEW · 银行总览", "九家银行，一张桌子",
             "2026 年三季报：把四大行、股份行与城商行放在同一张表上；同时看盈利、资产质量、资本和股息。")
    c = st.columns(4)
    with c[0]:
        kpi("样本银行", "9", "家", "国有大行 4 · 股份行 1 · 城商行 4")
    with c[1]:
        kpi("最新报告期", "2026", "三季报", "披露日 10-28 至 10-31")
    with c[2]:
        kpi("核心指标", "15", "项", "14 项财报指标 + 股息率")
    with c[3]:
        kpi("股息率快照", str(SNAP_DATE)[5:], "", "每日按最新收盘价重算", dark=True)

    st.write("")
    left, right = st.columns([1.55, 1])
    with left:
        section("增速的横向刻度", "2026 年 1–9 月：营业收入同比 vs 归母净利润同比（%）")
        d = banks[["code", "name"]].copy()
        d["rev"] = PIV["revenue_yoy"].values; d["np"] = PIV["net_profit_yoy"].values
        d = d.sort_values("rev", ascending=True)
        fig = go.Figure()
        fig.add_trace(go.Bar(y=d["name"], x=d["rev"], orientation="h", name="营业收入同比", marker_color="#0E4C4F", width=0.34,
                             text=[f"{v:.1f}" for v in d["rev"]], textposition="outside", textfont=dict(size=10.5)))
        fig.add_trace(go.Bar(y=d["name"], x=d["np"], orientation="h", name="归母净利润同比", marker_color="#C2A25A", width=0.34,
                             text=[f"{v:.1f}" for v in d["np"]], textposition="outside", textfont=dict(size=10.5)))
        fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.08)
        fig = chart_layout(fig, height=370)
        fig.update_xaxes(range=[0, max(d["rev"].max(), d["np"].max()) * 1.18], showticklabels=True)
        fig.update_yaxes(showgrid=False, tickfont=dict(size=12, color="#284043"))
        fig.update_layout(legend=dict(orientation="h", y=1.1, x=0, font=dict(size=11)))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    with right:
        ry = PIV["revenue_yoy"]; ny = PIV["net_profit_yoy"]
        st.markdown(f"""<div class='insight'><h3>本期读数</h3>
<p>营收增速：<b>{CODE2NAME[ry.idxmax()]}</b> 以 {ry.max():.2f}% 领先；<b>{CODE2NAME[ry.idxmin()]}</b> 最低（{ry.min():.2f}%）。</p>
<p>利润增速：<b>{CODE2NAME[ny.idxmax()]}</b> 的归母净利润同比 {ny.max():.2f}%，为样本最高；<b>{CODE2NAME[ny.idxmin()]}</b> 仅 {ny.min():.2f}%。</p>
<p>资产质量：<b>{CODE2NAME[PIV['npl'].idxmin()]}</b> 不良率最低（{PIV['npl'].min():.2f}%）；<b>{CODE2NAME[PIV['coverage'].idxmax()]}</b> 拨备覆盖率最高（{PIV['coverage'].max():.2f}%）。</p>
<p>股息率（同花顺股票获利率）：<b>{CODE2NAME[DIV['dividend_yield'].idxmax()]}</b> 最高，{DIV['dividend_yield'].max():.2f}%（{DIV.loc[DIV['dividend_yield'].idxmax(), 'annual_year']} 年度每股现金分红 {DIV.loc[DIV['dividend_yield'].idxmax(), 'annual_dps']:.3f} 元 ÷ 最新价 {DIV.loc[DIV['dividend_yield'].idxmax(), 'price']:.2f} 元）；其近12个月 TTM 口径为 {DIV.loc[DIV['dividend_yield'].idxmax(), 'ttm_dividend_yield']:.2f}%。</p>
<div class='small'>样本内比较，不代表全行业排名；数据日期 {SNAP_DATE}。</div></div>""", unsafe_allow_html=True)

    st.write("")
    section("股息率 · 同花顺股票获利率", "同花顺口径：最近年度每股现金分红 ÷ 最新收盘价 · 含税 · 每日更新；另列「近12个月 TTM」供参考")
    dd = div.sort_values("dividend_yield", ascending=False).reset_index(drop=True)
    # 最新财报披露日从 banks 取
    rdates = dict(zip(banks["name"], banks["report_date"]))
    rows = []
    for i, r in dd.iterrows():
        rows.append([f"<span class='rk {'top' if i < 3 else ''}'>{i + 1}</span>", f"<b>{r['name']}</b>",
                     tag(r["bank_type"], TYPE_TAG.get(r["bank_type"], "")), f"{r['price']:.2f} 元",
                     f"{r.get('annual_dps', 0):.3f} 元", f"<b>{r['dividend_yield']:.2f}%</b>",
                     f"{r.get('ttm_dividend_yield', 0):.2f}%", rdates.get(r["name"], "")])
    st.markdown(html_table(["#", "银行", "类型", "最新价", "年度每股分红", "股息率（股票获利率）", "近12个月（TTM）", "最新财报披露日"], rows, numeric_from=3),
                unsafe_allow_html=True)
    st.markdown("<div class='small-muted'>主口径＝同花顺「股票获利率」：最近年度（" + str(int(div["annual_year"].max())) + " 年度）每股现金分红 ÷ 最新价，含税；近12个月（TTM）为除权日滚动365天现金分红合计 ÷ 最新价。价格时间：" + str(PRICE_TIME) + "（腾讯行情）· 快照日期 " + str(SNAP_DATE) + " · 下方即 2026 年分红日历与财报披露日</div>", unsafe_allow_html=True)

    st.write("")
    section("分红日历 · 2026", "首页直接看：9 家银行的分红实施日（登记 / 除权 / 派息）与财报披露日；更完整的筛选与年度明细见左侧「分红日历」页")
    hmonths = [f"2026-{m:02d}" for m in range(1, 13)]
    if "home_month" not in st.session_state or st.session_state.home_month not in hmonths:
        st.session_state.home_month = "2026-12"

    def _hshift(delta):
        i = hmonths.index(st.session_state.home_month) + delta
        if 0 <= i < len(hmonths):
            st.session_state.home_month = hmonths[i]

    hb1, hb2, hb3, hb4, hb5 = st.columns([0.5, 0.5, 1.05, 1.75, 1.25])
    with hb1:
        st.button("◀", key="home_prev", on_click=_hshift, args=(-1,), use_container_width=True)
    with hb2:
        st.button("▶", key="home_next", on_click=_hshift, args=(1,), use_container_width=True)
    with hb3:
        hmonth = st.selectbox("月份", hmonths, key="home_month", label_visibility="collapsed")
    with hb4:
        hevt = st.multiselect("事件类型", ["财报披露", "股权登记日", "除权除息日", "派息日"],
                              default=["财报披露", "股权登记日", "除权除息日", "派息日"], key="home_evtypes", label_visibility="collapsed")
    with hb5:
        hbank = st.selectbox("银行", ["全部"] + list(NAME2CODE.keys()), key="home_bank", label_visibility="collapsed")
    hy, hm = int(hmonth[:4]), int(hmonth[5:7])
    hev = cal[cal["date"].str.startswith(hmonth)].copy()
    if hevt:
        hev = hev[hev["event"].isin(hevt)]
    if hbank != "全部":
        hev = hev[hev["name"] == hbank]
    st.markdown("<div class='legend'><span><i style='background:#EDF0EA;border:1px solid #C7D2C7'></i>财报披露</span><span><i style='background:#C2A25A'></i>股权登记日</span><span><i style='background:#C26A4A'></i>除权除息日</span><span><i style='background:#0E4C4F'></i>派息日</span></div>", unsafe_allow_html=True)
    st.markdown(cal_grid_html(hev, hy, hm, compact=True), unsafe_allow_html=True)
    hleft, hright = st.columns([1.25, 1])
    with hleft:
        hopts = sorted(hev["date"].unique().tolist())
        if hopts:
            hchosen = st.selectbox("点击查看某一天", hopts, key="home_day")
            for _, r in hev[hev["date"] == hchosen].iterrows():
                st.markdown(f"<div class='evdetail'><b>{r['name']}</b> · {r['event']} <span style='color:#8C9895'>（{r['date']}）</span><br>{r['detail']}</div>", unsafe_allow_html=True)
        else:
            st.markdown("<div class='empty'>当前筛选下这个月没有事件。可以切换月份、事件类型或银行。</div>", unsafe_allow_html=True)
    with hright:
        section("2026 三季报披露日", "9 家银行最新一期财报的公告日期")
        q3 = ann[ann["period"] == "2026Q3"].set_index("name")["announce_date"].to_dict()
        q3rows = [[f"<b>{nm}</b>", q3.get(nm, "—")] for nm in banks["name"]]
        st.markdown(html_table(["银行", "三季报披露日"], q3rows, numeric_from=99), unsafe_allow_html=True)

    st.write("")
    section("2026 财报披露日", "一季报 / 半年报 / 三季报公告日期（巨潮资讯）")
    pv = ann.pivot_table(index="name", columns="period", values="announce_date", aggfunc="first")
    pv_rows = []
    for nm in banks["name"]:
        if nm in pv.index:
            pv_rows.append([f"<b>{nm}</b>", pv.loc[nm].get("2026Q1", "—"), pv.loc[nm].get("2026H1", "—"), pv.loc[nm].get("2026Q3", "—")])
    st.markdown(html_table(["银行", "一季报披露日", "半年报披露日", "三季报披露日"], pv_rows, numeric_from=99), unsafe_allow_html=True)

    st.write("")
    left, right = st.columns([1.55, 1])
    with left:
        section("盈利与资产质量速览", "按 ROE 降序 · 2026 年三季报（ROE 为前三季度累计未年化）")
        d = banks[["code", "name", "type"]].copy()
        for k in ["roe", "nim", "npl", "coverage", "cet1"]:
            d[k] = PIV[k].values
        d = d.sort_values("roe", ascending=False)
        rows = []
        for _, r in d.iterrows():
            nimv = f"{r['nim']:.2f}%" + ("*" if r["code"] in NIM_H1 else "")
            rows.append([f"<b>{r['name']}</b>", tag(r["type"], TYPE_TAG.get(r["type"], "")), f"{r['roe']:.2f}%", nimv,
                         f"{r['npl']:.2f}%", f"{r['coverage']:.2f}%", f"{r['cet1']:.2f}%"])
        st.markdown(html_table(["银行", "类型", "ROE", "净息差", "不良率", "拨备覆盖率", "核心一级"], rows, numeric_from=2), unsafe_allow_html=True)
        st.markdown("<div class='small-muted'>净息差带 * 的为 2026 年半年报披露（三季报未披露）：江苏、成都、杭州。</div>", unsafe_allow_html=True)
    with right:
        section("最新披露", "2026 年三季报披露时间线")
        a = ann[ann["type"] == "第三季度报告"].sort_values("announce_date", ascending=False)
        items = []
        for _, r in a.iterrows():
            items.append(f"<div style='display:flex;gap:10px;padding:7px 0;border-bottom:1px solid #F0E9DD;'><div style='color:#9C7A3C;font-size:11.5px;white-space:nowrap;padding-top:2px'>{r['announce_date'][5:]}</div><div style='font-size:12.8px;color:#314548;line-height:1.5'><b>{r['name']}</b><span style='color:#8C9895;font-size:11px'> · 2026 三季报</span></div></div>")
        st.markdown("<div style='background:#FFFDF9;border:1px solid #E8DECF;border-radius:14px;padding:6px 16px;'>" + "".join(items) + "</div>", unsafe_allow_html=True)
    st.markdown("<div class='foot'>数据来自巨潮资讯 2026 年三季报原文、AKShare 财务摘要、腾讯行情与巨潮分红数据 · 仅供研究，不构成投资建议</div>", unsafe_allow_html=True)


# ═══════════════════ P2 排名
def page_ranking():
    masthead("RANKINGS · 银行排名", "同一把尺子，量出差异",
             "在 9 家样本里排序；可切换到单一银行类型看同类相对位置。综合评分将在阶段 3 接入。")
    c1, c2, c3 = st.columns([1, 1.15, 1.6])
    with c1:
        type_sel = st.selectbox("银行类型", ["全部", "国有大型银行", "股份制银行", "城市商业银行"])
    with c2:
        ind_key = st.selectbox("排序指标", ORDER, format_func=lambda k: IDX[k].indicator_name)
    with c3:
        st.write(""); st.write("")
        st.markdown("<div style='font-size:11.5px;color:#8C9895;padding-top:12px'>2026 三季报 · 9 家样本 · 单项指标排名</div>", unsafe_allow_html=True)
    key = ind_key
    row = IDX[key]
    d = banks.copy() if type_sel == "全部" else banks[banks["type"] == type_sel].copy()
    d["_v"] = PIV.loc[d["code"], key].values
    d = d.sort_values("_v", ascending=(row.direction == "down")).reset_index(drop=True)
    d["_rank"] = range(1, len(d) + 1)
    d["_tr"] = d.groupby("type")["_v"].rank(method="min", ascending=(row.direction == "down")).astype(int)

    pods = d.head(3).reset_index(drop=True)
    cols = st.columns(3)
    for i, r in pods.iterrows():
        cls = "pod first" if i == 0 else "pod"
        with cols[i]:
            vtxt = f"{r['_v']:.2f}%" if row.unit == "%" else f"{r['_v']:,.2f} {row.unit}"
            st.markdown(f"<div class='{cls}'><div class='no'>{i + 1:02d}</div><div class='nm'>{r['name']}</div>"
                        f"<div class='vv'>{vtxt}</div><div class='lb'>{row.indicator_name} · {r['type']}</div></div>", unsafe_allow_html=True)

    st.write("")
    section("样本排名明细", "排名随筛选与排序指标实时变化；* 表示净息差为 2026 半年报披露")
    show_keys = ["revenue_yoy", "net_profit_yoy", "roe", "nim", "npl", "coverage", "cet1", "dividend_yield"]
    if key not in show_keys:
        show_keys = [key] + show_keys
    heads = ["#", "银行", "类型", "同类"] + [SHORT[k] for k in show_keys]
    rows = []
    for _, r in d.iterrows():
        rr = [f"<span class='rk {'top' if r['_rank'] <= 3 else ''}'>{int(r['_rank'])}</span>", f"<b>{r['name']}</b>",
              tag(r["type"], TYPE_TAG.get(r["type"], "")), str(int(r["_tr"]))]
        for k in show_keys:
            vv = fmt(PIV.loc[r["code"], k], k)
            if k == "nim" and r["code"] in NIM_H1:
                vv += "*"
            rr.append(f"<b>{vv}</b>" if k == key else vv)
        rows.append(rr)
    st.markdown(html_table(heads, rows, numeric_from=4, hot_col=4 + show_keys.index(key)), unsafe_allow_html=True)
    st.markdown("<div style='font-size:11.5px;color:#8C9895;margin-top:10px'>说明：排名只在当前筛选后的样本内比较；同类排名在相同银行类型内比较。缺失值不参与排名、不计 0 分。净息差对江苏/成都/杭州采用 2026 半年报值（带 *），不宜与三季报值直接比较。</div>", unsafe_allow_html=True)
    st.write("")
    section("五大维度 · 待接入", "阶段 3 将输出 100 分综合评分：盈利能力 25 / 资产质量 25 / 成长能力 20 / 资本充足 15 / 估值与股东回报 15")
    st.markdown("<div class='empty'>本页的“综合评分”“五维排名”“排名变化”尚未启用：需要阶段 2 完成单季度还原与指标公式后再按 PRD 的百分位标准化、Winsorize、缺失规则实现。当前仅展示可核验的单项指标排名。</div>", unsafe_allow_html=True)
    st.markdown("<div class='foot'>数据来自巨潮资讯 2026 年三季报原文、AKShare 财务摘要、腾讯行情与巨潮分红数据 · 仅供研究，不构成投资建议</div>", unsafe_allow_html=True)


# ═══════════════════ P3 单家
def page_bank():
    masthead("BANK PROFILE · 单家银行", "把一家银行，读成一页体检表",
             "2026 年三季报的六个数字、三个季度的轨迹，以及它的分红。")
    c1, c2 = st.columns([1.3, 2.7])
    with c1:
        sel = st.selectbox("选择银行", list(NAME2CODE.keys()))
    code = NAME2CODE[sel]
    b = banks[banks["code"] == code].iloc[0]
    st.markdown(f"<div class='bankhead'><span class='nm'>{b['name']}</span><span class='code'>{b['code']} · {b['exchange']}</span>"
                f"<div class='meta'>{b['full_name']}<br><span class='chip'>{b['type']}</span><span class='chip'>上市 {b['listing']}</span>"
                f"<span class='chip'>2026 三季报 · 披露 {b['report_date']}</span><span class='chip'>15 项指标</span></div></div>", unsafe_allow_html=True)
    st.write("")
    kpis = [("roe", "ROE · 累计"), ("revenue_yoy", "营收同比"), ("net_profit_yoy", "归母净利同比"), ("nim", "净息差"), ("npl", "不良贷款率"), ("dividend_yield", "股息率")]
    cols = st.columns(6)
    for i, (k, lb) in enumerate(kpis):
        with cols[i]:
            v = PIV.loc[code, k]
            if k == "dividend_yield":
                kpi(lb, f"{v:.2f}", "%", f"同花顺口径 · 现价 {DIV.loc[code, 'price']:.2f}")
            elif k == "nim":
                kpi(lb, f"{v:.2f}", "%", "2026半年报（Q3未披露）" if code in NIM_H1 else "2026 三季报")
            else:
                kpi(lb, f"{v:.2f}", "%", "2026 三季报")

    st.write("")
    left, right = st.columns([1.05, 1.35])
    with left:
        section("2026 年三个季度的轨迹", "累计营业收入与归母净利润（亿元）")
        t = trend[trend["code"] == code].copy()
        t["lab"] = t["period"].map({"2026Q1": "2026Q1", "2026H1": "2026H1", "2026Q3": "2026Q3"})
        fig = go.Figure()
        fig.add_trace(go.Bar(x=t["lab"], y=t["revenue"], name="营业收入", marker_color="#0E4C4F", width=0.42))
        fig.add_trace(go.Bar(x=t["lab"], y=t["net_profit"], name="归母净利润", marker_color="#C2A25A", width=0.42))
        fig.update_layout(barmode="group", bargap=0.35)
        fig = chart_layout(fig, height=280)
        fig.update_layout(legend=dict(orientation="h", y=1.12, x=0, font=dict(size=11)))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.markdown("<div class='small-muted'>来源：AKShare 财务摘要（与三季报核对一致）。数值为年初至报告期末累计。</div>", unsafe_allow_html=True)
    with right:
        section("能力轮廓 · 样本内百分位", "演示性标准化（9 家样本），非正式评分")
        cats = list(DIM_MAP.keys()) + [list(DIM_MAP.keys())[0]]
        vals = list(DIM_PROFILE.loc[code]) + [DIM_PROFILE.loc[code].iloc[0]]
        fig = go.Figure(go.Scatterpolar(r=vals, theta=cats, fill="toself", name=b["name"], line=dict(color=BANK_COLORS.get(code, "#0E4C4F"), width=2.2),
                                        fillcolor=BANK_COLORS.get(code, "#0E4C4F"), opacity=0.25))
        fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 100], tickvals=[25, 50, 75, 100], tickfont=dict(size=9), gridcolor="#E5DAC7", linecolor="#E5DAC7"),
                                      angularaxis=dict(tickfont=dict(size=12), gridcolor="#E5DAC7", linecolor="#E5DAC7")),
                          height=300, margin=dict(l=45, r=45, t=36, b=20), paper_bgcolor="rgba(0,0,0,0)", font=dict(family="Microsoft YaHei", color="#384B4D"))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.markdown("<div class='small-muted'>各维度内指标按方向取样本百分位后等权平均；仅界面演示，不代表阶段 3 正式评分。</div>", unsafe_allow_html=True)

    st.write("")
    section("2026 三季报 · 指标与口径", "全部数值来自 2026 年三季报（净息差带 * 者为半年报）")
    rows = []
    for _, rr in IND.iterrows():
        k = rr["indicator_key"]
        v = PIV.loc[code, k]
        vv = fmt(v, k) + (" *" if k == "nim" and code in NIM_H1 else "")
        rows.append([rr["dimension"], rr["indicator_name"], f"<b>{vv}</b>", rr["note"]])
    st.markdown(html_table(["维度", "指标", "数值", "口径说明"], rows, numeric_from=2), unsafe_allow_html=True)

    st.write("")
    section("股东回报 · 最近两次分红", "按除权除息日；含税")
    dr = div[div["code"] == code].iloc[0]
    st.markdown(f"<div class='evdetail' style='font-size:13px'>最新价 <b>{dr['price']:.2f} 元</b>（{dr['price_time']}）　·　{dr.get('annual_year', '')} 年度每股分红 <b>{dr.get('annual_dps', 0):.3f} 元</b>　·　股息率（同花顺股票获利率）<b>{dr['dividend_yield']:.2f}%</b>　·　近12个月 <b>{dr.get('ttm_dividend_yield', 0):.2f}%</b><br>{dr['payouts']}</div>", unsafe_allow_html=True)
    st.markdown("<div class='foot'>数据来自巨潮资讯、AKShare、腾讯行情 · 仅供研究，不构成投资建议</div>", unsafe_allow_html=True)


# ═══════════════════ P4 对比
def page_compare():
    masthead("COMPARE · 横向对比", "几家银行，放在一排看",
             "选银行、选指标：先比一个数，再看它们各自的长板与短板。")
    c1, c2 = st.columns([2.6, 1.2])
    with c1:
        sel_names = st.multiselect("选择银行（2–5 家）", list(NAME2CODE.keys()),
                                   default=["工商银行", "招商银行", "宁波银行", "成都银行", "杭州银行"])
    with c2:
        ind_key = st.selectbox("对比指标", ORDER, index=ORDER.index("roe"), format_func=lambda k: IDX[k].indicator_name)
    if len(sel_names) < 2:
        st.markdown("<div class='empty'>请至少选择 2 家银行进行对比。</div>", unsafe_allow_html=True)
        return
    codes = [NAME2CODE[n] for n in sel_names]
    row = IDX[ind_key]
    left, right = st.columns([1.45, 1])
    with left:
        section("一个指标的横向刻度", f"{row.indicator_name}（{row.unit}）· 2026 年三季报")
        vals = PIV.loc[codes, ind_key].astype(float)
        order = vals.sort_values(ascending=(row.direction == "down")).index
        txt = [fmt(vals[c], ind_key) + ("*" if ind_key == "nim" and c in NIM_H1 else "") for c in order]
        fig = go.Figure(go.Bar(x=[CODE2NAME[c] for c in order], y=vals[order], marker_color=[BANK_COLORS.get(c, "#0E4C4F") for c in order],
                               text=txt, textposition="outside", textfont=dict(size=12), width=0.5))
        fig = chart_layout(fig, height=320)
        fig.update_yaxes(showticklabels=False, range=[0, float(vals.max()) * 1.2])
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    with right:
        section("样本内百分位 · 热力", "每列=一家银行；越深=越靠前（已按正/负向调整）")
        heat_keys = ["roe", "nim", "npl", "coverage", "cet1", "car", "dividend_yield", "revenue_yoy"]
        z, text = [], []
        for k in heat_keys:
            rr = IDX[k]
            pr = pct_rank(PIV.loc[codes, k], rr.direction)
            z.append([pr[c] for c in codes]); text.append([f"{pr[c]:.0f}" for c in codes])
        fig2 = go.Figure(go.Heatmap(z=z, x=[CODE2NAME[c] for c in codes], y=[SHORT[k] for k in heat_keys], text=text, texttemplate="%{text}",
                                    colorscale=[[0, "#F1E8D6"], [0.5, "#E8D9B8"], [1, "#0E4C4F"]], zmin=0, zmax=100, showscale=False, xgap=3, ygap=3))
        fig2.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Microsoft YaHei", color="#384B4D", size=11))
        st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})

    st.write("")
    section("全指标对照表", "15 项指标 · 2026 三季报 / 股息率按最新收盘价")
    rows = []
    for k in ORDER:
        rr = IDX[k]
        vals = PIV.loc[codes, k].astype(float)
        best = vals.min() if rr.direction == "down" else vals.max()
        cells = [rr.dimension, rr.indicator_name, rr.unit]
        for c in codes:
            mk = " <span style='color:#9C7A3C'>★</span>" if vals[c] == best and len(codes) > 1 else ""
            vtxt = fmt(vals[c], k) + ("*" if k == "nim" and c in NIM_H1 else "")
            cells.append(vtxt + mk)
        rows.append(cells)
    st.markdown(html_table(["维度", "指标", "单位"] + sel_names, rows, numeric_from=3), unsafe_allow_html=True)
    st.markdown("<div class='small-muted'>★ 为该指标在所选银行中最优（按方向判断）。* 净息差为 2026 半年报披露值。百分位样本仅 9 家，不具统计代表性，仅作界面演示。</div>", unsafe_allow_html=True)
    st.markdown("<div class='foot'>数据来自巨潮资讯、AKShare、腾讯行情 · 仅供研究，不构成投资建议</div>", unsafe_allow_html=True)


# ═══════════════════ P5 分红日历
def page_calendar():
    masthead("DIVIDEND CALENDAR · 分红日历", "钱，什么时候到账？",
             "把 2026 年 9 家银行的分红实施日（股权登记、除权除息、派息）和财报披露日，摊开成一张日历。")
    n_dist = dev.groupby(["code", "name", "detail"]).ngroups
    last_ev = dev[dev["event"] == "派息日"].sort_values("date").iloc[-1]
    c = st.columns(4)
    with c[0]:
        kpi("2026 年分红实施", str(n_dist), "次", "9 家银行 · 含中期与年度")
    with c[1]:
        kpi("最近一次派息", last_ev["date"][5:], "", f"{last_ev['name']} · 2026 年")
    with c[2]:
        kpi("最高股息率", f"{div['dividend_yield'].max():.2f}", "%", f"{div.loc[div['dividend_yield'].idxmax(), 'name']} · 同花顺股票获利率")
    with c[3]:
        kpi("股息率快照", str(SNAP_DATE)[5:], "", "每日按最新收盘价重算", dark=True)

    st.write("")
    months = [f"2026-{m:02d}" for m in range(1, 13)]
    if "cal_month" not in st.session_state:
        st.session_state.cal_month = "2026-12"
    if st.session_state.cal_month not in months:
        st.session_state.cal_month = "2026-12"

    def _shift(delta):
        i = months.index(st.session_state.cal_month) + delta
        if 0 <= i < len(months):
            st.session_state.cal_month = months[i]

    b1, b2, b3, b4, b5 = st.columns([0.5, 0.5, 1.05, 1.6, 1.25])
    with b1:
        st.button("◀", on_click=_shift, args=(-1,), use_container_width=True)
    with b2:
        st.button("▶", on_click=_shift, args=(1,), use_container_width=True)
    with b3:
        month = st.selectbox("月份", months, key="cal_month", label_visibility="collapsed")
    with b4:
        evtypes = st.multiselect("事件类型", ["财报披露", "股权登记日", "除权除息日", "派息日"],
                                 default=["财报披露", "股权登记日", "除权除息日", "派息日"], label_visibility="collapsed")
    with b5:
        bank_sel = st.selectbox("银行", ["全部"] + list(NAME2CODE.keys()), label_visibility="collapsed")

    y, m = int(month[:4]), int(month[5:7])
    ev = cal[cal["date"].str.startswith(month)].copy()
    if evtypes:
        ev = ev[ev["event"].isin(evtypes)]
    if bank_sel != "全部":
        ev = ev[ev["name"] == bank_sel]
    st.markdown("<div class='legend'><span><i style='background:#EDF0EA;border:1px solid #C7D2C7'></i>财报披露</span><span><i style='background:#C2A25A'></i>股权登记日</span><span><i style='background:#C26A4A'></i>除权除息日</span><span><i style='background:#0E4C4F'></i>派息日</span></div>", unsafe_allow_html=True)

    st.markdown(cal_grid_html(ev, y, m), unsafe_allow_html=True)

    st.write("")
    left, right = st.columns([1.4, 1])
    with left:
        section("点击查看某一天", "选择一个有事件的日期，查看当天全部银行与明细")
        opts = sorted(ev["date"].unique().tolist())
        if opts:
            chosen = st.selectbox("日期", opts, label_visibility="collapsed")
            dayev = ev[ev["date"] == chosen]
            for _, r in dayev.iterrows():
                st.markdown(f"<div class='evdetail'><b>{r['name']}</b> · {r['event']} <span style='color:#8C9895'>（{r['date']}）</span><br>{r['detail']}</div>", unsafe_allow_html=True)
        else:
            st.markdown("<div class='empty'>当前筛选下这个月没有事件。可以切换月份、事件类型或银行。</div>", unsafe_allow_html=True)
    with right:
        section("股息率速览", "同花顺股票获利率（最新年度分红÷最新价）｜近12个月 TTM 参考 · 含税")
        dd = div.sort_values("dividend_yield", ascending=False)
        rows = []
        for _, r in dd.iterrows():
            rows.append([f"<b>{r['name']}</b>", f"{r['price']:.2f}", f"{r.get('annual_dps', 0):.3f}",
                         f"<b>{r['dividend_yield']:.2f}%</b>", f"{r.get('ttm_dividend_yield', 0):.2f}%"])
        st.markdown(html_table(["银行", "最新价", "年度每股分红", "股息率", "近12个月"], rows, numeric_from=1), unsafe_allow_html=True)
        st.markdown(f"<div class='small-muted'>快照日期 {SNAP_DATE} · 价格时间 {PRICE_TIME} · 每日收盘后自动重算并追加快照</div>", unsafe_allow_html=True)

    st.write("")
    section("2026 年度分红明细", "按除权除息日倒序 · 含税 · 数据来自巨潮资讯")
    rowsdf = []
    for (code, name, detail), g in dev.groupby(["code", "name", "detail"]):
        dmap = dict(zip(g["event"], g["date"]))
        rowsdf.append((dmap.get("除权除息日", ""), name, detail, dmap.get("股权登记日", "—"), dmap.get("除权除息日", "—"), dmap.get("派息日", "—")))
    rowsdf.sort(reverse=True)
    rows = [[f"<b>{r[1]}</b>", r[2], r[3], r[4], r[5]] for r in rowsdf]
    st.markdown(html_table(["银行", "分红方案（报告期）", "股权登记日", "除权除息日", "派息日"], rows, numeric_from=2), unsafe_allow_html=True)
    st.markdown("<div class='small-muted'>口径：主股息率＝同花顺「股票获利率」：最近年度（2025 年度）现金分红（中报+年报，已实施、含税）÷ 最新收盘价，与同花顺默认股息率一致（如成都银行 0.921 元 ÷ 21.20 元 = 4.34%）；「近12个月」为除权日滚动 365 天的现金分红 ÷ 最新价，口径更宽（成都银行 1.41 元 ÷ 21.20 元 = 6.65%），仅作参考。日历展示 2026 年已实施的 18 次分红（每次含登记/除权/派息三个日期）。</div>", unsafe_allow_html=True)
    st.markdown("<div class='foot'>数据来自巨潮资讯、腾讯行情 · 仅供研究，不构成投资建议</div>", unsafe_allow_html=True)


# ═══════════════════ P6 报告
def build_report(code=None):
    if code is None:
        L = ["# 9 家 A 股上市银行 · 2026 年三季报速览", "",
             "> 2026 年三季报（1–9 月累计）｜ 样本：国有大行 4 家、股份行 1 家、城商行 4 家 ｜ 仅供研究，不构成投资建议", "",
             "## 一、核心结论（由 Python 按已核验数字生成）", ""]
        ry, ny = PIV["revenue_yoy"], PIV["net_profit_yoy"]
        L.append(f"- 营收增速：{CODE2NAME[ry.idxmax()]} 最高（{ry.max():.2f}%），{CODE2NAME[ry.idxmin()]} 最低（{ry.min():.2f}%）。")
        L.append(f"- 归母净利润增速：{CODE2NAME[ny.idxmax()]} 最高（{ny.max():.2f}%），{CODE2NAME[ny.idxmin()]} 最低（{ny.min():.2f}%）。")
        L.append(f"- 资产质量：不良率最低的是 {CODE2NAME[PIV['npl'].idxmin()]}（{PIV['npl'].min():.2f}%）；拨备覆盖率最高的是 {CODE2NAME[PIV['coverage'].idxmax()]}（{PIV['coverage'].max():.2f}%）。")
        L.append(f"- 股息率（同花顺股票获利率口径）最高为 {CODE2NAME[DIV['dividend_yield'].idxmax()]} {DIV['dividend_yield'].max():.2f}%；最低为 {CODE2NAME[DIV['dividend_yield'].idxmin()]} {DIV['dividend_yield'].min():.2f}%。")
        L += ["", "## 二、主要指标（2026 年三季报）", "",
              "| 银行 | 类型 | 营业收入(亿) | 营收同比 | 归母净利(亿) | 净利同比 | ROE | 净息差 | 不良率 | 拨备覆盖率 | 核心一级 | 股息率 | 财报披露日 |",
              "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for _, b in banks.iterrows():
            c = b["code"]; v = PIV.loc[c]
            nim = f"{v['nim']:.2f}%" + ("*" if c in NIM_H1 else "")
            L.append(f"| {b['name']} | {b['type']} | {v['revenue']:.2f} | {v['revenue_yoy']:.2f}% | {v['net_profit']:.2f} | {v['net_profit_yoy']:.2f}% | {v['roe']:.2f}% | {nim} | {v['npl']:.2f}% | {v['coverage']:.2f}% | {v['cet1']:.2f}% | {v['dividend_yield']:.2f}% | {b['report_date']} |")
        L += ["", "注：ROE 为前三季度累计、未年化（AKShare 财务摘要口径）；净息差带 * 者为 2026 年半年报披露（江苏、成都、杭州三季报未披露）；股息率主口径为同花顺「股票获利率」= 2025 年度每股现金分红 ÷ " + str(SNAP_DATE) + " 最新收盘价，近12个月 TTM 股息率见 CSV 的 ttm_dividend_yield 列。"]
        return "\n".join(L)
    b = banks[banks["code"] == code].iloc[0]
    v = PIV.loc[code]
    L = [f"# {b['name']}（{b['code']}）· 2026 年三季报核心指标速览", "",
         f"> 2026 年 1–9 月累计 ｜ 最新财报披露日：{b['report_date']} ｜ 数据：巨潮资讯原文 + AKShare 财务摘要 + 腾讯行情 ｜ 仅供研究，不构成投资建议", "",
         "## 一、核心数字", ""]
    L.append(f"- 营业收入 {v['revenue']:.2f} 亿元，同比 {v['revenue_yoy']:+.2f}%；归母净利润 {v['net_profit']:.2f} 亿元，同比 {v['net_profit_yoy']:+.2f}%。")
    L.append(f"- ROE {v['roe']:.2f}%（前三季度累计，未年化）；基本每股收益 {v['eps']:.2f} 元；每股净资产 {v['bps']:.2f} 元。")
    nim_note = "（2026 年半年报披露，三季报未披露）" if code in NIM_H1 else "（2026 年三季报）"
    L.append(f"- 净息差 {v['nim']:.2f}%{nim_note}。")
    L.append(f"- 不良贷款率 {v['npl']:.2f}%；拨备覆盖率 {v['coverage']:.2f}%。")
    L.append(f"- 核心一级资本充足率 {v['cet1']:.2f}%，一级资本充足率 {v['tier1']:.2f}%，资本充足率 {v['car']:.2f}%。")
    L.append(f"- 股息率 {v['dividend_yield']:.2f}%（同花顺股票获利率口径：{DIV.loc[code, 'annual_year']} 年度每股现金分红 {DIV.loc[code, 'annual_dps']:.3f} 元 ÷ 最新价 {DIV.loc[code, 'price']:.2f} 元，快照 {SNAP_DATE}）；近12个月 TTM 口径为 {DIV.loc[code, 'ttm_dividend_yield']:.2f}%。")
    L += ["", "## 二、2026 年三个季度的累计轨迹（亿元）", "", "| 报告期 | 营业收入 | 归母净利润 | ROE(%) | 基本EPS(元) |", "|---|---:|---:|---:|---:|"]
    for _, t in trend[trend["code"] == code].iterrows():
        L.append(f"| {t['period']} | {t['revenue']:.2f} | {t['net_profit']:.2f} | {t['roe']:.2f} | {t['eps']:.2f} |")
    L += ["", "## 三、口径与说明", "",
          "- 营业收入、归母净利润、ROE、EPS、每股净资产来自 AKShare 财务摘要，已与 2026 年三季报核对一致。",
          "- 不良率、拨备覆盖率、资本充足率来自 2026 年三季报原文（集团并表口径）；招商银行资本充足率为高级法。",
          "- 净息差为各行 2026 年三季报披露值；江苏、成都、杭州三季报未披露，采用 2026 年半年报值并标注。",
          "- 股息率主口径为同花顺「股票获利率」= 最近年度每股现金分红 ÷ " + str(SNAP_DATE) + " 最新收盘价，含税；另有近12个月 TTM 参考。分红日期见分红日历。"]
    return "\n".join(L)


def page_report():
    masthead("RESEARCH REPORT · 季度报告", "一键生成一页“能读懂”的财报摘要",
             "文字只描述 Python 已核对过的数字；没有输入的数字不写，没有的数据明确写“待接入”。")
    c1, c2 = st.columns([1.2, 1.6])
    with c1:
        sel = st.selectbox("生成对象", ["全部样本"] + list(NAME2CODE.keys()))
    with c2:
        st.write(""); st.markdown("<div style='font-size:12px;color:#8C9895;padding-top:30px'>当前模板：2026 年三季报 · 数字来自已核验数据，不调用大模型</div>", unsafe_allow_html=True)
    md = build_report(None if sel == "全部样本" else NAME2CODE[sel])
    st.markdown(md)
    st.write("")
    dcols = st.columns(4)
    with dcols[0]:
        st.download_button("⇩ 导出 Markdown", data=md.encode("utf-8"), file_name="银行三季报摘要_2026Q3.md", mime="text/markdown", use_container_width=True)
    with dcols[1]:
        sub = met[met["code"] == NAME2CODE[sel]] if sel != "全部样本" else met[met["indicator_key"] != "dividend_yield"]
        st.download_button("⇩ 导出指标 CSV", data=sub.to_csv(index=False).encode("utf-8-sig"), file_name="银行三季报指标_2026Q3.csv", mime="text/csv", use_container_width=True)
    with dcols[2]:
        st.markdown("<div style='font-size:11.5px;color:#8C9895;padding-top:8px'>PDF 导出、DeepSeek 解读、历史版本对比<br>在阶段 4 接入</div>", unsafe_allow_html=True)
    with dcols[3]:
        st.markdown("<div style='font-size:11.5px;color:#8C9895;padding-top:8px'>当前为规则化文字，不调用大模型<br>数字均由 Python 计算/读取</div>", unsafe_allow_html=True)
    st.markdown("<div class='foot'>数据来自巨潮资讯、AKShare、腾讯行情 · 仅供研究，不构成投资建议</div>", unsafe_allow_html=True)


if page == "银行总览":
    page_overview()
elif page == "银行排名":
    page_ranking()
elif page == "单家银行":
    page_bank()
elif page == "横向对比":
    page_compare()
elif page == "分红日历":
    page_calendar()
else:
    page_report()
