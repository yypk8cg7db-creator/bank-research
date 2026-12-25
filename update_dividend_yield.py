# -*- coding: utf-8 -*-
"""每个交易日更新 9 家银行的股息率快照（GitHub Actions 调用）。

口径：主股息率 = 同花顺 F10「股票获利率」口径：最近年度（中报+年报，已实施）每股现金分红 ÷ 最新收盘价；
      另保留 near-12-month TTM 口径作为参考。
数据：ths_dividends.csv（同花顺 F10 分红送配表，主口径来源）+ dividends_history.csv（巨潮分红记录，TTM 参考）
      + 腾讯行情（失败时尝试新浪行情）。
可加 --refresh-dividends：尝试用 AKShare 重新抓取同花顺 F10 分红与巨潮分红记录（失败不阻断，继续用本地历史）。
"""
import argparse
import datetime as dt
import re
import sys
from pathlib import Path

import pandas as pd
import requests

BASE = Path(__file__).resolve().parent
SNAP = BASE / "dividend_yield_snapshot.csv"
HIST = BASE / "dividends_history.csv"
THS = BASE / "ths_dividends.csv"  # 同花顺 F10 分红送配（报告期 / 方案 / 进度 / 税前分红率）
CN_TZ = dt.timezone(dt.timedelta(hours=8))

BANKS = [("601398", "工商银行", "国有大型银行"), ("601288", "农业银行", "国有大型银行"),
         ("601988", "中国银行", "国有大型银行"), ("601939", "建设银行", "国有大型银行"),
         ("600036", "招商银行", "股份制银行"), ("002142", "宁波银行", "城市商业银行"),
         ("600919", "江苏银行", "城市商业银行"), ("601838", "成都银行", "城市商业银行"),
         ("600926", "杭州银行", "城市商业银行")]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}


def _qcode(code):
    return ("sh" if code.startswith("6") else "sz") + code


def fetch_prices_tencent(session):
    url = "https://qt.gtimg.cn/q=" + ",".join(_qcode(c) for c, _, _ in BANKS)
    r = session.get(url, headers={**UA, "Referer": "https://gu.qq.com/"}, timeout=30)
    r.encoding = "gbk"
    out = {}
    for line in r.text.strip().split(";"):
        if "~" not in line:
            continue
        p = line.split("~")
        code = p[2]
        out[code] = {"price": float(p[3]), "prev_close": float(p[4]), "price_time": p[30] if len(p) > 30 else ""}
    if len(out) != len(BANKS):
        raise RuntimeError("Tencent quote returned %d/%d banks" % (len(out), len(BANKS)))
    return out


def fetch_prices_sina(session):
    url = "https://hq.sinajs.cn/list=" + ",".join(_qcode(c) for c, _, _ in BANKS)
    r = session.get(url, headers={**UA, "Referer": "https://finance.sina.com.cn/"}, timeout=30)
    r.encoding = "gbk"
    out = {}
    for line in r.text.strip().split(";"):
        m = re.search(r'hq_str_(\w+)="(.*)"', line)
        if not m:
            continue
        code = m.group(1)[2:]
        f = m.group(2).split(",")
        if len(f) > 31:
            out[code] = {"price": float(f[3]), "prev_close": float(f[2]), "price_time": f[30].replace("-", "") + f[31].replace(":", "")}
    if len(out) != len(BANKS):
        raise RuntimeError("Sina quote returned %d/%d banks" % (len(out), len(BANKS)))
    return out


def fetch_prices():
    s = requests.Session()
    try:
        return fetch_prices_tencent(s), "tencent"
    except Exception as e:
        print("Tencent quotes failed:", e, "-> trying Sina")
        return fetch_prices_sina(s), "sina"


def refresh_dividends():
    """尝试用 AKShare 更新 dividends_history.csv；失败仅告警，不抛异常。"""
    try:
        import akshare as ak
    except Exception as e:
        print("akshare not available; skip dividend-history refresh:", e)
        return False
    cols = ["code", "name", "bank_type", "实施方案公告日期", "分红类型", "派息比例",
            "股权登记日", "除权日", "派息日", "报告时间", "实施方案分红说明"]
    try:
        old = pd.read_csv(HIST, dtype={"code": str})
        old["code"] = old["code"].str.zfill(6)
    except Exception:
        old = pd.DataFrame(columns=cols)
    changed = False
    for code, name, btype in BANKS:
        try:
            df = ak.stock_dividend_cninfo(symbol=code)
            if df is None or len(df) == 0:
                print("  refresh empty", code, name)
                continue
            df = df.copy()
            df["code"] = code
            df["name"] = name
            df["bank_type"] = btype
            for c in cols:
                if c not in df.columns:
                    df[c] = ""
            new = df[cols].copy()
            for c in ["股权登记日", "除权日", "派息日", "实施方案公告日期"]:
                new[c] = pd.to_datetime(new[c], errors="coerce").dt.strftime("%Y-%m-%d")
            old = old[old["code"] != code]
            old = pd.concat([old, new], ignore_index=True)
            changed = True
            print("  refresh", code, name, len(new), "records")
        except Exception as e:
            print("  refresh failed", code, name, type(e).__name__, str(e)[:120])
    if changed:
        old = old.drop_duplicates(subset=["code", "除权日", "分红类型", "派息比例"], keep="last")
        old = old.sort_values(["code", "除权日"])
        old.to_csv(HIST, index=False, encoding="utf-8-sig")
        print("dividends_history.csv updated;", len(old), "rows")
    return changed


def refresh_ths_dividends():
    """用 AKShare 刷新同花顺 F10 分红送配表（股票获利率口径的年度分红来源）；失败仅告警。"""
    try:
        import akshare as ak
    except Exception as e:
        print("akshare not available; skip THS refresh:", e)
        return False
    frames = []
    for code, name, btype in BANKS:
        try:
            df = ak.stock_fhps_detail_ths(symbol=code)
            if df is None or len(df) == 0:
                continue
            df = df.copy()
            df["code"] = code
            frames.append(df)
            print("  THS refresh", code, name, len(df), "records")
        except Exception as e:
            print("  THS refresh failed", code, name, type(e).__name__, str(e)[:120])
    if frames:
        new = pd.concat(frames, ignore_index=True)
        old_path = THS
        old = pd.read_csv(old_path, dtype={"code": str}) if old_path.exists() else pd.DataFrame()
        if len(old):
            names = [c for c in old.columns if c in new.columns]
            new = pd.concat([old[names], new[names]], ignore_index=True)
            new = new.drop_duplicates(subset=["code", "报告期"], keep="last")
        new.to_csv(old_path, index=False, encoding="utf-8-sig")
        print("ths_dividends.csv updated;", len(new), "rows")
        return True
    return False


def annual_dps_from_ths(ths, code):
    """同花顺口径「股票获利率」的分子：最近一个完整年度的现金分红（元/股）。
    取最近有年报分红方案的年度，汇总该年度的中报 + 年报已实施方案。"""
    t = ths[ths["code"].astype(str).str.zfill(6) == code].copy()
    if not len(t):
        return 0.0, None
    t["报告期"] = t["报告期"].astype(str)
    t["year"] = t["报告期"].str.extract(r"(\d{4})")[0]
    t["dps"] = pd.to_numeric(t["分红方案说明"].astype(str).str.extract(r"10派\s*([0-9.]+)\s*元")[0], errors="coerce").fillna(0) / 10.0
    annual_years = t.loc[t["报告期"].str.contains("年报") & (t["dps"] > 0), "year"].dropna()
    if annual_years.empty:
        return 0.0, None
    y = str(int(annual_years.astype(int).max()))
    sel = t[(t["year"] == y) & t["报告期"].str.contains("年报|中报") & (t["dps"] > 0)]
    progress = sel["方案进度"].astype(str)
    implemented = sel[progress.str.contains("实施")]
    if len(implemented):
        sel = implemented
    return float(sel["dps"].sum()), int(y)


def parse_price_time(raw):
    raw = str(raw or "")
    if len(raw) >= 14 and raw[:14].isdigit():
        return f"{raw[:4]}-{raw[4:6]}-{raw[6:8]} {raw[8:10]}:{raw[10:12]}:{raw[12:14]}"
    return raw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh-dividends", action="store_true", help="try to refresh dividend history via AKShare")
    args = ap.parse_args()
    if args.refresh_dividends:
        refresh_dividends()
        refresh_ths_dividends()

    today = dt.datetime.now(CN_TZ).date()
    hist = pd.read_csv(HIST, dtype={"code": str})
    hist["code"] = hist["code"].str.zfill(6)
    hist["exdate"] = pd.to_datetime(hist["除权日"], errors="coerce").dt.date
    hist["amount"] = pd.to_numeric(hist["派息比例"], errors="coerce").fillna(0)
    cutoff = today - dt.timedelta(days=365)
    ths = pd.read_csv(THS, dtype={"code": str}) if THS.exists() else pd.DataFrame()

    prices, source = fetch_prices()
    print("price source:", source)
    snap = pd.read_csv(SNAP, dtype={"code": str}) if SNAP.exists() else pd.DataFrame()
    prev_map = {str(r["code"]).zfill(6): r for _, r in snap.iterrows()} if len(snap) else {}
    rows = []
    for code, name, btype in BANKS:
        d = hist[(hist["code"] == code) & (hist["exdate"].notna()) & (hist["exdate"] > cutoff) & (hist["exdate"] <= today)]
        ttm = float(d["amount"].sum()) / 10.0
        payouts = " / ".join(f"{r['exdate']} 派{float(r['amount']):g}元/10股" for _, r in d.sort_values("exdate").iterrows())
        annual_dps, annual_year = annual_dps_from_ths(ths, code)
        pr = prices.get(code) or {}
        price = float(pr.get("price", 0))
        if price <= 0:
            raise RuntimeError("bad price for " + code)
        prevclose = float(pr.get("prev_close", prev_map.get(code, {}).get("prev_close", price)))
        rows.append({"code": code, "name": name, "bank_type": btype,
                     "annual_year": annual_year, "annual_dps": round(annual_dps, 4),
                     "ttm_dps": round(ttm, 4), "payouts": payouts,
                     "price": round(price, 2), "prev_close": round(prevclose, 2),
                     "price_time": parse_price_time(pr.get("price_time", "")),
                     "dividend_yield": round(annual_dps / price * 100, 2) if annual_dps else 0.0,
                     "ttm_dividend_yield": round(ttm / price * 100, 2) if ttm else 0.0,
                     "snapshot_date": today.isoformat()})
    df = pd.DataFrame(rows)
    df.to_csv(SNAP, index=False, encoding="utf-8-sig")
    print(df[["name", "annual_year", "annual_dps", "price", "dividend_yield", "ttm_dividend_yield", "snapshot_date"]].to_string(index=False))
    # 供 Actions 判断是否变化
    return 0


if __name__ == "__main__":
    sys.exit(main())
