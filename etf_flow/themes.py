# -*- coding: utf-8 -*-
"""宽基 ETF 分主题盘中观测与对数正态放量异动引擎（纯计算，不依赖 Flask/网络）。

设计要点（经 20 只宽基实盘分钟分布校准）：
1. 按 7 大核心宽基主题（沪深300 / 上证50 / 中证500 / 中证1000 / 科创50 / 创业板 / 中证A500）
   拆解 20 只观察篮子，同时保留「全部20只」总览，避免局部宽基放量被汇总柱子淹没；
2. 采用对数正态分布（Log-Normal）替代原始正态或固定短窗倍数：
   - 优先使用近 20 个交易日同一 5 分钟时点（前后各扩 1 个 5 分钟窗、不跨午休）的稳健对数均值与标准差；
   - 缺失历史基线时平滑退化为当日非开尾盘稳健对数正态，并结合倍数门槛与最低绝对成交额过滤噪声；
3. 屏蔽早盘前 5 分钟（09:30–09:34）与尾盘最后 5 分钟（14:56–15:00）的天然放量报警（柱子仍完整绘制）；
4. 卡片深红提醒态支持 5 个交易分钟防闪灭保持（跨午休按交易分钟连续计算），分钟图异动红标保留全天便于盘后复盘；
5. 输出价量配合（异动时点涨跌幅）、领放单只 ETF 与多宽基同窗共振信息，严守二级成交额≠申赎净流入的口径边界。
"""
from __future__ import annotations

import math
import statistics
from typing import Any, Dict, List, Optional, Sequence, Tuple

INDEX_SYMBOL = "sh000001"

# 开/尾盘屏蔽窗口（含端点）：天然竞价/尾盘放量不亮异动红灯，柱子照常画
EXCLUDED_OPEN_END = "09:34"
EXCLUDED_CLOSE_START = "14:56"

# 卡片深红提醒防闪灭保持时长（交易分钟）
ALERT_HOLD_MINUTES = 5

# 多宽基同步放量共振窗口（交易分钟）
RESONANCE_WINDOW_MINUTES = 5

# 校准后的对数正态异动门槛：兼顾不漏大柱与日均 ~1-2 次克制提醒
Z_THRESHOLD = 2.8
MULT_THRESHOLD = 3.0
# 5 分钟 bar 转 1 分钟口径的离散度放大系数与下限（单只 ETF 主题波动天然高于多只主题）
_SIGMA_5M_TO_1M_SCALE = 1.25
_SIGMA_FLOOR_SINGLE = 0.78
_SIGMA_FLOOR_MULTI = 0.55
_MIN_INTRADAY_SAMPLES = 20

# 7 大宽基主题（覆盖 20 只观察篮子中的 19 只核心宽基；510210 上证指数ETF 归入全部20只总览）
THEME_DEFS: Tuple[Dict[str, Any], ...] = (
    {
        "id": "hs300",
        "name": "沪深300",
        "codes": ("510310", "510300", "159919"),
        "broad_cats": ("沪深300",),
        "min_amt_yi": 0.35,
    },
    {
        "id": "sz50",
        "name": "上证50",
        "codes": ("510050",),
        "broad_cats": ("上证50",),
        "min_amt_yi": 0.20,
    },
    {
        "id": "zz500",
        "name": "中证500",
        "codes": ("510500",),
        "broad_cats": ("中证500",),
        "min_amt_yi": 0.25,
    },
    {
        "id": "zz1000",
        "name": "中证1000",
        "codes": ("512100", "159845", "159633", "560010"),
        "broad_cats": ("中证1000",),
        "min_amt_yi": 0.35,
    },
    {
        "id": "kc50",
        "name": "科创50",
        "codes": ("588000", "588080"),
        "broad_cats": ("科创50",),
        "min_amt_yi": 0.35,
    },
    {
        "id": "cyb",
        "name": "创业板",
        "codes": ("159915", "159952", "159949"),
        "broad_cats": ("创业板指", "创业板50"),
        "min_amt_yi": 0.35,
    },
    {
        "id": "a500",
        "name": "中证A500",
        "codes": ("563360", "159352", "159338", "159361", "512050"),
        "broad_cats": ("中证A500",),
        "min_amt_yi": 0.45,
    },
)

ALL_THEME_MIN_AMT_YI = 1.50

_CODE_TO_THEME: Dict[str, str] = {
    code: t["id"] for t in THEME_DEFS for code in t["codes"]
}


def _build_slot5_labels() -> List[str]:
    out: List[str] = []
    for h in range(9, 12):
        for m in range(0, 60, 5):
            t = "%02d:%02d" % (h, m)
            if "09:35" <= t <= "11:30":
                out.append(t)
    for h in range(13, 16):
        for m in range(0, 60, 5):
            t = "%02d:%02d" % (h, m)
            if "13:05" <= t <= "15:00":
                out.append(t)
    return out


SLOT5_LABELS: List[str] = _build_slot5_labels()
SLOT5_INDEX: Dict[str, int] = {t: i for i, t in enumerate(SLOT5_LABELS)}


def sym_of_code(code: str, secid: str = "") -> str:
    s = str(secid or "").strip()
    if "." in s:
        p = s.split(".", 1)
        return ("sh" if p[0] == "1" else "sz") + p[1]
    c = str(code or "").strip()
    if c.startswith(("sh", "sz")):
        return c
    return ("sz" if c.startswith("1") else "sh") + c


def theme_of_fund(code: str, name: str = "") -> Optional[str]:
    """将单只 ETF 归入 7 大宽基主题之一；不属于这 7 类时返回 None。"""
    c = str(code or "").strip()
    if c.startswith(("sh", "sz")):
        c = c[2:]
    elif "." in c:
        c = c.split(".")[-1]
    if c in _CODE_TO_THEME:
        return _CODE_TO_THEME[c]
    nm = str(name or "").strip()
    if not nm:
        return None
    if "沪深300" in nm or "300ETF" in nm:
        return "hs300"
    if "上证50" in nm:
        return "sz50"
    if "A500" in nm or "中证A500" in nm:
        return "a500"
    if "中证500" in nm or "500ETF" in nm:
        return "zz500"
    if "中证1000" in nm or "1000ETF" in nm:
        return "zz1000"
    if "科创50" in nm:
        return "kc50"
    if "创业板" in nm or "创业50" in nm:
        return "cyb"
    return None


def is_excluded_minute(hhmm: str) -> bool:
    """早盘前 5 分钟（09:30–09:34）与尾盘最后 5 分钟（14:56–15:00）不触发异动红灯。"""
    t = str(hhmm or "")[:5]
    if len(t) != 5 or ":" not in t:
        return True
    return t <= EXCLUDED_OPEN_END or t >= EXCLUDED_CLOSE_START


def trading_minute_index(hhmm: str) -> int:
    """将 HH:MM 映射为连续交易分钟序号（09:30=0..11:30=120, 13:01=121..15:00=240）。"""
    t = str(hhmm or "")[:5]
    if len(t) != 5 or ":" not in t:
        return -1
    try:
        hh = int(t[:2])
        mm = int(t[3:5])
    except ValueError:
        return -1
    mins = hh * 60 + mm
    if 9 * 60 + 30 <= mins <= 11 * 60 + 30:
        return mins - (9 * 60 + 30)
    if mins == 13 * 60:
        return 120
    if 13 * 60 + 1 <= mins <= 15 * 60:
        return 120 + (mins - 13 * 60)
    return -1


def trading_minute_diff(later_hhmm: str, earlier_hhmm: str) -> int:
    """两个时刻相隔的交易分钟数（跨午休连续，如 13:02 - 11:29 = 3）。"""
    i2 = trading_minute_index(later_hhmm)
    i1 = trading_minute_index(earlier_hhmm)
    if i1 < 0 or i2 < 0:
        return 9999
    return i2 - i1


def slot5_index_of(hhmm: str) -> int:
    """将分钟 HH:MM 映射到 48 个 5 分钟槽位下标（09:30..09:35 -> 0，14:56..15:00 -> 47）。"""
    t = str(hhmm or "")[:5]
    if len(t) != 5 or ":" not in t:
        return 0
    for i, label in enumerate(SLOT5_LABELS):
        if t <= label:
            return i
    return len(SLOT5_LABELS) - 1


def _upper_tail_prob(z: float) -> float:
    """标准正态上尾概率 P(Z >= z)。"""
    if not math.isfinite(z):
        return 1.0
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def compute_log_stats_from_5m(
    day_slot_amounts_cny: Dict[str, Dict[int, float]],
    days: Sequence[str],
    slot_to_5m: Dict[int, int],
) -> Optional[Dict[str, List[Optional[float]]]]:
    """从近 N 日 5 分钟 bar 金额（元）拟合 48 槽位对数正态参数 {mu, sigma}。

    口径说明：
    - 5 分钟金额除以 5 折算为 1 分钟等效成交额（亿元），取自然对数；
    - 每个 5 分钟槽位联合前后各 1 个同半日槽位（最多 20×3=60 样本）估计中心与尺度，
      既捕捉日内 U 型量能节律，又不因样本过少而抖动；
    - 中心用中位数、尺度用 MAD-sigma（抗极端放量日污染），避免历史大柱抬高阈值导致后续漏报。
    """
    if not days or not day_slot_amounts_cny:
        return None

    # 聚合为 {day: {slot5_idx: amount_yi}}
    by_day_5m: Dict[str, Dict[int, float]] = {}
    for d in days:
        slot_map = day_slot_amounts_cny.get(d) or {}
        if not slot_map:
            continue
        m5: Dict[int, float] = {}
        for slot241, amt_cny in slot_map.items():
            b = slot_to_5m.get(slot241)
            if b is None or not math.isfinite(amt_cny) or amt_cny <= 0:
                continue
            m5[b] = m5.get(b, 0.0) + amt_cny / 1e8
        if m5:
            by_day_5m[d] = m5

    if not by_day_5m:
        return None

    mus: List[Optional[float]] = []
    sigmas: List[Optional[float]] = []
    valid_slots = 0
    for b in range(len(SLOT5_LABELS)):
        lo = 0 if b < 24 else 24
        hi = 23 if b < 24 else 47
        logs: List[float] = []
        for m5 in by_day_5m.values():
            for nb in range(max(lo, b - 1), min(hi, b + 1) + 1):
                amt_5m = m5.get(nb, 0.0)
                if amt_5m > 0:
                    logs.append(math.log(amt_5m / 5.0))
        if len(logs) < 5:
            mus.append(None)
            sigmas.append(None)
            continue
        valid_slots += 1
        med = statistics.median(logs)
        mad = statistics.median([abs(x - med) for x in logs]) * 1.4826
        # 温和截尾（去顶 5%）的标准差与 MAD 取较大值，防止极端单日拖坏基线，同时避免零散数据 MAD 过小
        s_sorted = sorted(logs)
        trim_hi = max(3, int(len(s_sorted) * 0.95))
        trimmed = s_sorted[:trim_hi]
        trim_std = statistics.stdev(trimmed) if len(trimmed) >= 2 else 0.0
        sig = max(mad, trim_std * 0.85, 0.25)
        mus.append(round(med, 4))
        sigmas.append(round(sig, 4))

    if valid_slots < 24:
        return None
    return {"mu": mus, "sigma": sigmas}


def _slot_index_241(slots: Sequence[str], hhmm: str) -> int:
    best = 0
    for i, s in enumerate(slots):
        if s <= hhmm:
            best = i
        else:
            break
    return best


def _detect_series_anomalies(
    minute_entries: List[Tuple[str, float, Optional[float], Optional[Dict[str, Any]]]],
    *,
    log_stats: Optional[Dict[str, Any]],
    fund_count: int,
    min_amt_yi: float,
) -> Tuple[List[Dict[str, Any]], str]:
    """对单主题（或全部20只）的当日分钟成交额序列执行对数正态异动检测。

    minute_entries: 按时间升序的 [(hhmm, amt_yi, pct_at, lead_info), ...]
    返回 (anomalies, basis_str)。
    """
    sigma_floor = _SIGMA_FLOOR_SINGLE if fund_count <= 1 else _SIGMA_FLOOR_MULTI
    non_excl_logs = [
        math.log(amt)
        for t, amt, _, _ in minute_entries
        if not is_excluded_minute(t) and amt > 0 and math.isfinite(amt)
    ]

    intra_med: Optional[float] = None
    intra_mad: Optional[float] = None
    if len(non_excl_logs) >= _MIN_INTRADAY_SAMPLES:
        intra_med = statistics.median(non_excl_logs)
        intra_mad = statistics.median([abs(x - intra_med) for x in non_excl_logs]) * 1.4826

    hist_mu = (log_stats or {}).get("mu") if isinstance(log_stats, dict) else None
    hist_sigma = (log_stats or {}).get("sigma") if isinstance(log_stats, dict) else None
    has_hist = (
        isinstance(hist_mu, list)
        and isinstance(hist_sigma, list)
        and len(hist_mu) == len(SLOT5_LABELS)
        and len(hist_sigma) == len(SLOT5_LABELS)
    )

    basis = "20d_slot" if has_hist else "intraday"
    anomalies: List[Dict[str, Any]] = []

    for t, amt, pct_at, lead in minute_entries:
        if is_excluded_minute(t) or amt < min_amt_yi or not math.isfinite(amt):
            continue

        mu_eff: Optional[float] = None
        sigma_eff: Optional[float] = None

        if has_hist:
            b = slot5_index_of(t)
            m_b = hist_mu[b]
            s_b = hist_sigma[b]
            if m_b is not None and s_b is not None:
                mu_eff = float(m_b)
                sigma_eff = max(float(s_b) * _SIGMA_5M_TO_1M_SCALE, sigma_floor)
                if intra_mad is not None:
                    sigma_eff = max(sigma_eff, min(intra_mad, 1.15) * 0.85)

        if mu_eff is None or sigma_eff is None:
            if intra_med is None or intra_mad is None:
                continue
            mu_eff = intra_med
            sigma_eff = max(intra_mad, sigma_floor)

        base_yi = math.exp(mu_eff)
        if base_yi <= 0:
            continue
        mult = amt / base_yi
        z = (math.log(amt) - mu_eff) / sigma_eff
        if z < Z_THRESHOLD or mult < MULT_THRESHOLD:
            continue

        p_tail = _upper_tail_prob(z)
        item: Dict[str, Any] = {
            "time": t,
            "amount_yi": round(amt, 2),
            "base_yi": round(base_yi, 2),
            "mult": round(mult, 1),
            "z": round(z, 2),
            "p_tail": round(p_tail, 6),
        }
        if pct_at is not None and math.isfinite(pct_at):
            item["pct_at"] = round(pct_at, 2)
        if lead:
            item["lead_code"] = lead["code"]
            item["lead_name"] = lead["name"]
            item["lead_share"] = round(lead["share"], 1)
        anomalies.append(item)

    return anomalies, basis


def _detect_resonance_windows(theme_rows: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """识别 5 个交易分钟内 >=2 个细分宽基主题同步出现放量异动的共振窗口。"""
    events: List[Tuple[int, str, str, str]] = []
    for row in theme_rows:
        if row.get("id") == "all":
            continue
        tid = str(row["id"])
        tname = str(row["name"])
        for a in row.get("anomalies") or []:
            t = str(a.get("time") or "")
            idx = trading_minute_index(t)
            if idx >= 0:
                events.append((idx, t, tid, tname))

    if len(events) < 2:
        return []

    events.sort(key=lambda x: x[0])
    windows: List[Dict[str, Any]] = []
    cur_start_idx, cur_start_t, first_tid, first_name = events[0]
    cur_end_idx, cur_end_t = cur_start_idx, cur_start_t
    cur_themes: List[str] = [first_tid]
    cur_names: List[str] = [first_name]

    def _flush() -> None:
        if len(cur_themes) >= 2:
            windows.append({
                "start": cur_start_t,
                "end": cur_end_t,
                "themes": list(cur_themes),
                "names": list(cur_names),
            })

    for idx, t, tid, tname in events[1:]:
        if idx - cur_end_idx <= RESONANCE_WINDOW_MINUTES:
            cur_end_idx = idx
            cur_end_t = t
            if tid not in cur_themes:
                cur_themes.append(tid)
                cur_names.append(tname)
        else:
            _flush()
            cur_start_idx, cur_start_t = idx, t
            cur_end_idx, cur_end_t = idx, t
            cur_themes = [tid]
            cur_names = [tname]
    _flush()
    return windows


def compute_theme_watch(
    bundle: Optional[Dict[str, Any]],
    cum: Optional[Dict[str, Any]] = None,
    funds: Optional[Sequence[Dict[str, Any]]] = None,
) -> Optional[Dict[str, Any]]:
    """根据 bundle 实时分钟帧 + cum 20 日分主题基线，计算 7 大宽基盘中观测与异动摘要。

    纯函数、零网络调用；数据不足返回 None。
    """
    bundle = bundle or {}
    kline = bundle.get("kline") or {}
    if not kline:
        return None

    cum = cum or {}
    cum_slots = cum.get("slots") or []
    cum_themes = cum.get("themes") or {}

    # 实时快照：取代码 -> 名称 / 涨跌幅 / 昨收 / 当日成交额
    quotes: Dict[str, Dict[str, Any]] = {}
    for row in ((bundle.get("hq") or {}).get("data") or {}).get("diff") or []:
        if row and row.get("f12"):
            quotes[str(row["f12"])] = row

    name_by_code: Dict[str, str] = {}
    fund_codes_all: List[str] = []
    for f in funds or []:
        c = str(f.get("code") or "").strip()
        if not c:
            continue
        fund_codes_all.append(c)
        if f.get("name"):
            name_by_code[c] = str(f["name"])

    # 若未传入 funds，从 kline 键推导（排除 sh000001）
    if not fund_codes_all:
        for sym in kline:
            if sym != INDEX_SYMBOL and len(sym) >= 8:
                fund_codes_all.append(sym[2:])

    # 预解析每只 ETF 的分钟 map: {code: {hhmm: (amount_yi, close)}} 与 preClose
    etf_min_map: Dict[str, Dict[str, Tuple[float, Optional[float]]]] = {}
    etf_pre_close: Dict[str, float] = {}
    etf_total_yi: Dict[str, float] = {}
    etf_pct: Dict[str, float] = {}
    all_times_set = set()
    quote_date = ""

    for code in fund_codes_all:
        sym = sym_of_code(code)
        bars = kline.get(sym) or []
        if not bars:
            continue
        q = quotes.get(code) or {}
        if not name_by_code.get(code) and q.get("f14"):
            name_by_code[code] = str(q["f14"])
        pre = q.get("f18")
        try:
            pre_f = float(pre) if pre is not None and float(pre) > 0 else 0.0
        except (TypeError, ValueError):
            pre_f = 0.0
        if pre_f > 0:
            etf_pre_close[code] = pre_f

        mmap: Dict[str, Tuple[float, Optional[float]]] = {}
        tot = 0.0
        for b in bars:
            day_s = str(b.get("day") or "")
            if len(day_s) >= 16:
                if not quote_date:
                    quote_date = day_s[:10]
                t = day_s[11:16]
            else:
                continue
            try:
                amt_yi = float(b.get("amount") or 0.0) / 1e8
            except (TypeError, ValueError):
                amt_yi = 0.0
            try:
                cl = float(b.get("close")) if b.get("close") is not None else None
            except (TypeError, ValueError):
                cl = None
            if amt_yi < 0 or not math.isfinite(amt_yi):
                amt_yi = 0.0
            mmap[t] = (amt_yi, cl)
            tot += amt_yi
            all_times_set.add(t)

        if mmap:
            etf_min_map[code] = mmap
            etf_total_yi[code] = tot
            try:
                pct_v = float(q.get("f3")) if q.get("f3") is not None else None
            except (TypeError, ValueError):
                pct_v = None
            if pct_v is None and pre_f > 0:
                last_cl = mmap[sorted(mmap)[-1]][1]
                if last_cl is not None:
                    pct_v = (last_cl / pre_f - 1.0) * 100.0
            etf_pct[code] = pct_v if pct_v is not None and math.isfinite(pct_v) else 0.0

    # 补充指数时间轴以拿到最新分钟与日期
    idx_bars = kline.get(INDEX_SYMBOL) or []
    for b in idx_bars:
        day_s = str(b.get("day") or "")
        if len(day_s) >= 16:
            if not quote_date:
                quote_date = day_s[:10]
            all_times_set.add(day_s[11:16])

    if not all_times_set or not etf_min_map:
        return None

    sorted_times = sorted(all_times_set)
    latest_time = sorted_times[-1]

    # 构造 1 个总览 + 7 个细分主题
    theme_specs: List[Dict[str, Any]] = [
        {
            "id": "all",
            "name": "全部20只",
            "codes": tuple(fund_codes_all),
            "broad_cats": (),
            "min_amt_yi": ALL_THEME_MIN_AMT_YI,
        }
    ]
    for td in THEME_DEFS:
        # 优先取默认映射，也吸纳 funds 中按名称匹配的新成分
        codes = list(td["codes"])
        for f in funds or []:
            fc = str(f.get("code") or "").strip()
            if fc and fc not in codes and theme_of_fund(fc, str(f.get("name") or "")) == td["id"]:
                codes.append(fc)
        theme_specs.append(dict(td, codes=tuple(codes)))

    out_themes: List[Dict[str, Any]] = []
    used_hist_any = False

    for spec in theme_specs:
        tid = spec["id"]
        codes = [c for c in spec["codes"] if c in etf_min_map]
        if not codes:
            continue

        # 聚合逐分钟成交额 + 价格（成交额加权涨跌幅，缺权重时退化等权）+ 该分钟领放 ETF
        minute_entries: List[Tuple[str, float, Optional[float], Optional[Dict[str, Any]]]] = []
        last_close_by_code: Dict[str, float] = {}
        for t in sorted_times:
            amt_sum = 0.0
            lead_code = ""
            lead_amt = -1.0
            w_pct_num = 0.0
            w_pct_den = 0.0
            eq_pct_num = 0.0
            eq_pct_cnt = 0

            for c in codes:
                pt = etf_min_map[c].get(t)
                if pt is not None:
                    a_yi, cl = pt
                    amt_sum += a_yi
                    if a_yi > lead_amt:
                        lead_amt = a_yi
                        lead_code = c
                    if cl is not None and cl > 0:
                        last_close_by_code[c] = cl
                cl_now = last_close_by_code.get(c)
                pre_c = etf_pre_close.get(c)
                if cl_now and pre_c:
                    p = (cl_now / pre_c - 1.0) * 100.0
                    eq_pct_num += p
                    eq_pct_cnt += 1
                    w = etf_total_yi.get(c, 0.0)
                    if w > 0:
                        w_pct_num += w * p
                        w_pct_den += w

            pct_at = (w_pct_num / w_pct_den) if w_pct_den > 0 else (
                (eq_pct_num / eq_pct_cnt) if eq_pct_cnt > 0 else None
            )
            lead_info = None
            if lead_code and amt_sum > 0 and lead_amt > 0:
                lead_info = {
                    "code": lead_code,
                    "name": name_by_code.get(lead_code) or lead_code,
                    "share": (lead_amt / amt_sum) * 100.0,
                }
            minute_entries.append((t, amt_sum, pct_at, lead_info))

        # 主题累计成交额与成交额加权涨跌幅
        tot_yi = sum(etf_total_yi.get(c, 0.0) for c in codes)
        if tot_yi > 0:
            w_chg = sum(etf_total_yi.get(c, 0.0) * etf_pct.get(c, 0.0) for c in codes) / tot_yi
        else:
            w_chg = 0.0

        # 相对近 20 日同时点累计倍数
        cum_ratio: Optional[float] = None
        th_cum = cum_themes.get(tid) if isinstance(cum_themes, dict) else None
        avg20_curve = None
        if tid == "all":
            avg20_curve = cum.get("avg20")
        elif isinstance(th_cum, dict):
            avg20_curve = th_cum.get("avg20")
        if cum_slots and isinstance(avg20_curve, list) and len(avg20_curve) == len(cum_slots):
            s_idx = _slot_index_241(cum_slots, latest_time)
            base_cum = float(avg20_curve[s_idx] or 0.0)
            if base_cum > 0 and tot_yi > 0:
                cum_ratio = round(tot_yi / base_cum, 2)

        log_stats = th_cum.get("logStats") if isinstance(th_cum, dict) else None
        anomalies, basis = _detect_series_anomalies(
            minute_entries,
            log_stats=log_stats,
            fund_count=len(codes),
            min_amt_yi=float(spec["min_amt_yi"]),
        )
        if basis == "20d_slot":
            used_hist_any = True

        last_anom = anomalies[-1] if anomalies else None
        status = "calm"
        hold_left = 0
        if last_anom:
            diff_m = trading_minute_diff(latest_time, last_anom["time"])
            if latest_time < "15:00" and 0 <= diff_m <= ALERT_HOLD_MINUTES:
                status = "active"
                hold_left = ALERT_HOLD_MINUTES - diff_m
            else:
                status = "triggered"

        out_themes.append({
            "id": tid,
            "name": spec["name"],
            "codes": list(codes),
            "count": len(codes),
            "broad_cats": list(spec.get("broad_cats") or ()),
            "amount_yi": round(tot_yi, 2),
            "pct": round(w_chg, 2),
            "cum_ratio": cum_ratio,
            "status": status,
            "hold_left_min": hold_left,
            "anomaly_count": len(anomalies),
            "last_anomaly": last_anom,
            "anomalies": anomalies,
            "basis": basis,
        })

    if not out_themes:
        return None

    sub_themes = [t for t in out_themes if t["id"] != "all"]
    active_sub = [t for t in sub_themes if t["status"] == "active"]
    triggered_sub = [t for t in sub_themes if t["anomaly_count"] > 0]
    resonance_windows = _detect_resonance_windows(sub_themes)

    return {
        "date": quote_date,
        "as_of": latest_time,
        "hold_minutes": ALERT_HOLD_MINUTES,
        "excluded_windows": [
            "09:30-%s" % EXCLUDED_OPEN_END,
            "%s-15:00" % EXCLUDED_CLOSE_START,
        ],
        "model": "lognormal_slot20d" if used_hist_any else "lognormal_intraday",
        "active_count": len(active_sub),
        "triggered_count": len(triggered_sub),
        "active_resonance": len(active_sub) >= 2,
        "resonance_windows": resonance_windows,
        "themes": out_themes,
    }
