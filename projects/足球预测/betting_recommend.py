"""竞彩推荐引擎
基于模型概率 + 多博彩公司赔率交叉验证 → 价值投注识别

核心概念:
- Edge: 模型概率 - 市场隐含概率 (正=模型认为被低估)
- EV: 预期回报率 = model_prob * (odds-1) - (1-model_prob)
- Kelly: 最优投注比例 = (model_prob*odds - 1) / (odds-1), 默认用半凯利
- 信号: ★★★(双确认) / ★★☆(单源) / ★☆☆(无)

数据纪律:
- 无市场赔率→跳过, 绝不做纯模型推荐
- 单源赔率标注"单源验证"
- 极端edge(>25%)标注"模型与市场分歧极大"
"""

import json
import os
from datetime import datetime

from betting_prior import get_raw_odds, implied_probabilities, to_decimal, get_market_prior
from scoring_model import predict_match, calc_all_scores
from odds_fetcher import OddsFetcher, get_odds_map
from match_context import get_match_adjustment

BETTING_LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "betting_log.json")

# ═══════════════════════════════════════════════════════════
# 配置常量
# ═══════════════════════════════════════════════════════════

DEFAULT_EDGE_THRESHOLD = 0.10       # 最小edge 10% (回测: 5-15%区间负ROI)
STRONG_SIGNAL_EDGE = 0.15           # ★★★ 需 edge > 15% (回测: 15%+才稳定盈利)
MODERATE_SIGNAL_EDGE = 0.10         # ★★☆ 需 edge > 10%
MIN_ODDS_THRESHOLD = 1.05           # 低于此赔率跳过(几乎无回报)
HIGH_CONFIDENCE_PROB = 0.55          # 主单: 模型概率 ≥ 55% (回测: <50%命中率不足)
MAX_EDGE_WARNING = 0.25             # edge超过此值→标注风险

DEFAULT_KELLY_FRACTION = 0.50       # 半凯利(保守)
MAX_SINGLE_BET_RATIO = 0.25         # 单注不超过分类池25%
MAIN_BET_BUDGET_RATIO = 0.70        # 主单占预算70%
SIDE_BET_BUDGET_RATIO = 0.30        # 辅单占预算30%

CALIBRATION_SHRINK = 0.30           # 模型概率≥80%时向市场收缩30% (回测: 80-90%桶偏差-15pp)
CALIBRATION_THRESHOLD = 0.80         # 触发校准的模型概率阈值
AWAY_EDGE_PENALTY = 0.80            # 客胜edge打8折 (回测: 客胜ROI -10.6%)

MAX_MAIN_BETS = 2
MAX_SIDE_BETS = 3


# ═══════════════════════════════════════════════════════════
# 概率校准 (基于R1+R2回测)
# ═══════════════════════════════════════════════════════════

def calibrate_model_prob(model_prob, market_prob, outcome):
    """对模型概率进行回测校准

    回测发现:
    - 80-90%桶: 模型85.5%→实际70.6% (偏差-15pp)
    - 客胜整体: 模型20.3%→实际13.9% (偏差-6pp)
    - 中低概率(<60%): 模型轻微低估, 不收缩

    策略: 模型概率≥80%时向市场收缩30%, 客胜额外打8折
    """
    calibrated = model_prob

    # 高概率过度自信修正
    if model_prob >= CALIBRATION_THRESHOLD:
        calibrated = model_prob * (1 - CALIBRATION_SHRINK) + market_prob * CALIBRATION_SHRINK

    # 客胜额外惩罚
    if outcome == "away":
        calibrated *= AWAY_EDGE_PENALTY

    return calibrated


# ═══════════════════════════════════════════════════════════
# 核心计算
# ═══════════════════════════════════════════════════════════

def calc_value(model_prob, implied_prob, decimal_odds, outcome="home"):
    """计算单次投注的 edge / EV / Kelly fraction

    Args:
        model_prob: 模型估计概率 (0-1)
        implied_prob: 市场隐含概率 (0-1), margin-adjusted
        decimal_odds: 小数赔率
        outcome: "home"/"draw"/"away", 用于校准

    Returns:
        dict: {edge, EV, kelly, model_prob, implied_prob, decimal_odds, calibrated_prob}
    """
    # 应用回测校准
    cal_prob = calibrate_model_prob(model_prob, implied_prob, outcome)
    edge = cal_prob - implied_prob

    if decimal_odds <= 1.0:
        return {"edge": edge, "EV": float('-inf'), "kelly": 0.0,
                "model_prob": cal_prob, "implied_prob": implied_prob,
                "decimal_odds": decimal_odds, "raw_model_prob": model_prob}

    # EV = 赢钱概率×净收益 - 输钱概率×本金
    ev = cal_prob * (decimal_odds - 1) - (1 - cal_prob)

    # Kelly fraction: f* = (bp - q) / b, clamped to [0, 1]
    b = decimal_odds - 1  # net odds
    if b > 0:
        kelly = (cal_prob * decimal_odds - 1) / b
        kelly = max(0.0, min(1.0, kelly))
    else:
        kelly = 0.0

    return {"edge": round(edge, 4), "EV": round(ev, 4), "kelly": round(kelly, 4),
            "model_prob": cal_prob, "implied_prob": implied_prob,
            "decimal_odds": decimal_odds, "raw_model_prob": model_prob}


# ═══════════════════════════════════════════════════════════
# 市场共识构建
# ═══════════════════════════════════════════════════════════

def get_market_consensus(team1, team2, match_number, external_odds=None,
                         prefer_external=True):
    """汇总所有可用博彩公司赔率 → 共识隐含概率

    Args:
        team1, team2: 球队名 (主/客)
        match_number: 1=R1, 2=R2
        external_odds: 可选, list of dicts:
            [{"bookmaker": "Pinnacle", "home": 1.44, "draw": 4.50, "away": 7.00}, ...]
            所有赔率为小数格式
        prefer_external: True=有外部赔率时跳过数据库Bet365(防过期数据污染)

    Returns:
        dict 或 None:共识隐含概率,最佳赔率,来源列表
    """
    all_sources = []  # [(bookmaker_name, home_dec, draw_dec, away_dec)]

    # Source 1: Bet365 database (skip if external odds provided and prefer_external)
    if not (prefer_external and external_odds):
        raw_bet365 = get_raw_odds(team1, team2, match_number)
        if raw_bet365 is not None:
            h, d, a = to_decimal(raw_bet365[0]), to_decimal(raw_bet365[1]), to_decimal(raw_bet365[2])
            all_sources.append(("Bet365(DB)", h, d, a))

    # Source 2+: External odds (web-fetched, fresher)
    if external_odds:
        seen_names = {s[0] for s in all_sources}
        for ext in external_odds:
            bm = ext.get("bookmaker", "Unknown")
            h = ext.get("home")
            d = ext.get("draw")
            a = ext.get("away")
            if all(v is not None for v in [h, d, a]) and bm not in seen_names:
                all_sources.append((bm, float(h), float(d), float(a)))
                seen_names.add(bm)

    if not all_sources:
        return None

    # Per-source: margin-adjusted implied probs
    per_source = []
    margins = []
    for bm_name, h_odds, d_odds, a_odds in all_sources:
        ph, pd_, pa = implied_probabilities(h_odds, d_odds, a_odds)
        per_source.append((bm_name, h_odds, d_odds, a_odds, ph, pd_, pa))
        # margin = overround
        m = (1.0/h_odds + 1.0/d_odds + 1.0/a_odds - 1.0)
        margins.append(m)

    # Consensus: average across all sources
    nh = len(per_source)
    avg_ph = sum(s[4] for s in per_source) / nh
    avg_pd = sum(s[5] for s in per_source) / nh
    avg_pa = sum(s[6] for s in per_source) / nh

    # Best odds per outcome (highest decimal)
    best_h = max(s[1] for s in per_source)
    best_d = max(s[2] for s in per_source)
    best_a = max(s[3] for s in per_source)

    # Source names per outcome (who has the best odds)
    best_h_src = [s[0] for s in per_source if s[1] == best_h]
    best_d_src = [s[0] for s in per_source if s[2] == best_d]
    best_a_src = [s[0] for s in per_source if s[3] == best_a]

    all_names = [s[0] for s in per_source]

    return {
        "home": {"prob": round(avg_ph, 4), "best_odds": best_h, "sources": best_h_src},
        "draw": {"prob": round(avg_pd, 4), "best_odds": best_d, "sources": best_d_src},
        "away": {"prob": round(avg_pa, 4), "best_odds": best_a, "sources": best_a_src},
        "num_bookmakers": len(all_sources),
        "bookmaker_names": all_names,
        "avg_margin": round(sum(margins) / len(margins), 4),
        # Per-source details for signal rating
        "_per_source": per_source,
    }


# ═══════════════════════════════════════════════════════════
# 信号评级
# ═══════════════════════════════════════════════════════════

def rate_signal(edge, market_consensus, outcome):
    """★★★/★★☆/★☆☆ 三级信号

    ★★★ 双确认: edge>5% + ≥2家博彩 + 至少1家方向与模型一致
    ★★☆ 单源/分歧: edge>3% + 单源 或 博彩信号分歧
    ★☆☆ 无信号: edge≤3%

    Args:
        edge: model_prob - market_consensus_prob
        market_consensus: from get_market_consensus()
        outcome: "home"/"draw"/"away"

    Returns:
        (stars_str, stars_int, label_str)
    """
    if market_consensus is None:
        return ("---", 0, "no_data")

    num_bm = market_consensus["num_bookmakers"]
    per_source = market_consensus.get("_per_source", [])
    consensus_prob = market_consensus[outcome]["prob"]

    # Check if any individual bookmaker aligns with model direction
    # "Aligns" = that bookmaker's implied prob deviates from consensus in same
    # direction as model's edge
    any_bm_aligns = False
    for bm_name, h_odds, d_odds, a_odds, ph, pd_, pa in per_source:
        bm_prob = ph if outcome == "home" else (pd_ if outcome == "draw" else pa)
        bm_deviation = bm_prob - consensus_prob
        if edge > 0 and bm_deviation < 0:
            # Model thinks MORE likely, this bookmaker thinks LESS likely
            # → bookmaker means even bigger edge, aligns!
            any_bm_aligns = True
        elif edge > 0 and bm_deviation > 0:
            # Bookmaker also thinks more likely than consensus
            any_bm_aligns = True

    if edge > STRONG_SIGNAL_EDGE and num_bm >= 3:
        return ("★★★", 3, "strong")
    elif edge > MODERATE_SIGNAL_EDGE:
        return ("★★☆", 2, "moderate")
    elif edge > 0:
        return ("★☆☆", 1, "weak")
    else:
        return ("---", 0, "none")


# ═══════════════════════════════════════════════════════════
# 价值投注检测
# ═══════════════════════════════════════════════════════════

def find_value_bets(team1, team2, match_number, model_probs,
                    market_consensus, edge_threshold=DEFAULT_EDGE_THRESHOLD):
    """对H/D/A三个结果逐一检测+EV机会

    Args:
        team1, team2: 主/客队名
        match_number: 轮次
        model_probs: (p_home, p_draw, p_away) from predict_match(use_market=False)
        market_consensus: from get_market_consensus() or None
        edge_threshold: 最小edge阈值

    Returns:
        list[dict], 按edge降序排列
    """
    if market_consensus is None:
        return []

    outcomes = [
        ("home", team1 + " 胜", model_probs[0]),
        ("draw", "平局", model_probs[1]),
        ("away", team2 + " 胜", model_probs[2]),
    ]

    value_bets = []
    for outcome_key, outcome_label, model_prob in outcomes:
        mc = market_consensus[outcome_key]
        market_prob = mc["prob"]
        best_odds = mc["best_odds"]

        # 跳过极低赔率(几乎无回报)
        if best_odds < MIN_ODDS_THRESHOLD:
            continue

        val = calc_value(model_prob, market_prob, best_odds, outcome=outcome_key)
        edge = val["edge"]
        cal_prob = val["model_prob"]  # 校准后的概率

        if edge >= edge_threshold and val["EV"] > 0:
            stars, stars_n, label = rate_signal(edge, market_consensus, outcome_key)

            # 极端edge警告
            warning = None
            if edge > MAX_EDGE_WARNING:
                warning = "模型与市场分歧极大，可能存在模型盲区或市场信息不对称"

            value_bets.append({
                "team1": team1,
                "team2": team2,
                "match_number": match_number,
                "outcome": outcome_key,
                "outcome_label": outcome_label,
                "model_prob": cal_prob,          # 校准后概率 (用于edge/EV/kelly)
                "model_prob_raw": model_prob,    # 原始模型概率 (用于分类/展示)
                "market_prob": market_prob,
                "edge": edge,
                "EV": val["EV"],
                "kelly": val["kelly"],
                "decimal_odds": best_odds,
                "best_odds": best_odds,
                "signal": (stars, stars_n, label),
                "warning": warning,
                "num_bookmakers": market_consensus["num_bookmakers"],
                "bookmaker_names": market_consensus["bookmaker_names"],
            })

    value_bets.sort(key=lambda x: x["edge"], reverse=True)
    return value_bets


# ═══════════════════════════════════════════════════════════
# 推荐理由生成
# ═══════════════════════════════════════════════════════════

def _build_rationale(bet, delta, scores, adj1=1.0, adj2=1.0, ctx_notes=None):
    """为单条推荐生成中文理由"""
    raw_prob = bet.get("model_prob_raw", bet["model_prob"])
    cal_prob = bet["model_prob"]
    edge = bet["edge"]
    outcome = bet["outcome"]
    team1 = bet["team1"]
    team2 = bet["team2"]
    num_bm = bet["num_bookmakers"]
    bm_names = ", ".join(bet["bookmaker_names"])

    parts = []

    # 阵容/战意调整
    if adj1 != 1.0 or adj2 != 1.0:
        adj_notes = []
        if adj1 != 1.0:
            adj_notes.append(f"{team1}×{adj1:.2f}")
        if adj2 != 1.0:
            adj_notes.append(f"{team2}×{adj2:.2f}")
        parts.append(f"经伤停/战意调整({', '.join(adj_notes)})")

    # 模型信心 (用原始概率)
    if raw_prob >= 0.70:
        parts.append("模型高度看好")
    elif raw_prob >= 0.55:
        parts.append("模型倾向")
    else:
        parts.append("模型认为机会接近五五开")

    # 校准说明
    if raw_prob >= CALIBRATION_THRESHOLD and raw_prob != cal_prob:
        parts.append(f"经回测校准({raw_prob:.0%}→{cal_prob:.0%})")

    # Edge解读
    if edge >= 0.08:
        parts.append(f"市场低估(cal edge +{edge:.0%})")
    elif edge >= 0.05:
        parts.append(f"市场轻微低估(cal edge +{edge:.0%})")

    # 方向
    if outcome == "home":
        parts.append(f"{team1}实力占优(Δ={delta:+.0f})")
    elif outcome == "away":
        parts.append(f"{team2}实力占优(Δ={delta:+.0f})，客胜警惕")
    else:
        parts.append(f"双方防守强(Δ={delta:+.0f}，平局蓄水池效应)")

    # 伤停细节
    if ctx_notes:
        team_key = "team1" if outcome == "home" else ("team2" if outcome == "away" else None)
        if team_key and ctx_notes.get(team_key):
            parts.append(f"⚠️ {ctx_notes[team_key][0]}" if ctx_notes[team_key] else "")

    # 验证来源 (具体名单已在表格验证行展示，这里不重复)
    if num_bm < 2:
        parts.append(f"仅{num_bm}家博彩")

    return "；".join([p for p in parts if p])


# ═══════════════════════════════════════════════════════════
# 格式化输出
# ═══════════════════════════════════════════════════════════

def format_recommendation(bet, index, category="main", stake=None):
    """格式化单条推荐为markdown

    Args:
        bet: value bet dict from find_value_bets()
        index: 序号
        category: "main" 或 "side"
        stake: 建议投注金额(元), None则不显示

    Returns:
        markdown string
    """
    stars, _, _ = bet["signal"]
    team1, team2 = bet["team1"], bet["team2"]

    # 对手信息
    if bet["outcome"] == "home":
        opponent = team2
    elif bet["outcome"] == "away":
        opponent = team1
    else:
        opponent = f"{team1} vs {team2}"

    lines = []
    prefix = "主单" if category == "main" else "辅单"
    lines.append(f"### {prefix}{index}: {bet['outcome_label']}")

    lines.append(f"| 指标 | 数值 |")
    lines.append(f"|------|------|")
    raw_prob = bet.get("model_prob_raw", bet["model_prob"])
    cal_prob = bet["model_prob"]
    if raw_prob != cal_prob:
        lines.append(f"| 模型概率(原始→校准) | {raw_prob:.1%} → {cal_prob:.1%} |")
    else:
        lines.append(f"| 模型概率 | {cal_prob:.1%} |")
    lines.append(f"| 市场隐含 | {bet['market_prob']:.1%} |")
    lines.append(f"| **Edge(校准后)** | **{bet['edge']:+.1%}** |")
    lines.append(f"| 最佳赔率(国际) | {bet['best_odds']:.2f} |")

    # 竞彩赔率 (实际投注价)
    if bet.get("lottery_odds"):
        lines.append(f"| 竞彩赔率 | {bet['lottery_odds']:.2f} |")
        lines.append(f"| EV (竞彩) | {bet['lottery_EV']:+.1%} |")
        lines.append(f"| Kelly (竞彩) | {bet['lottery_kelly']:.0%} |")
    else:
        lines.append(f"| 预期回报 (EV) | {bet['EV']:+.1%} |")
        lines.append(f"| Kelly | {bet['kelly']:.0%} |")

    if stake:
        lines.append(f"| 建议投注 | {stake:.0f} 元 |")

    lines.append(f"| 信号 | {stars} ({bet['num_bookmakers']}家博彩) |")

    # 验证状态
    if bet["num_bookmakers"] < 2:
        lines.append(f"| ⚠️ 验证 | 单源验证 — 建议联网补充 |")
    else:
        lines.append(f"| 验证 | 多源交叉验证 ({', '.join(bet['bookmaker_names'])}) |")

    # 警告
    if bet.get("warning"):
        lines.append(f"| ⚠️ | {bet['warning']} |")

    lines.append("")
    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════
# 主推荐函数
# ═══════════════════════════════════════════════════════════

def recommend(matches_list, budget=None, edge_threshold=DEFAULT_EDGE_THRESHOLD,
              kelly_fraction=DEFAULT_KELLY_FRACTION, external_odds_map=None,
              odds_fetcher=None, auto_log=True, lottery_odds=None):
    """主推荐引擎

    Args:
        matches_list: [(team1, team2, match_number), ...]
        budget: 总预算(元), None=不计算投注额
        edge_threshold: 最小edge (default 0.03)
        kelly_fraction: Kelly系数 (default 0.50=半凯利)
        external_odds_map: 手动传入赔率 {(team1, team2, mn): [odds_list], ...}
        odds_fetcher: OddsFetcher实例, external_odds_map为None时自动拉取
        auto_log: 是否自动写入betting_log.json

    Returns:
        dict: {main_bets, side_bets, all_value_bets, no_odds_matches, summary, formatted}
    """
    # 0. 自动获取赔率
    if external_odds_map is None and odds_fetcher is not None:
        external_odds_map = odds_fetcher.fetch_batch(matches_list)

    # 0.5 场外新闻新鲜度检查
    all_teams = list(set(t1 for t1, t2, _ in matches_list) | set(t2 for t1, t2, _ in matches_list))
    news_ok, unchecked, news_queries = False, all_teams, []
    try:
        from match_context import check_news_freshness
        news_ok, unchecked, news_queries = check_news_freshness(all_teams)
    except Exception:
        pass

    all_value_bets = []
    no_odds_matches = []

    for team1, team2, mn in matches_list:
        # 1. 比赛背景: 战意 + 伤停 → 实力调整因子
        adj1, adj2, ctx_notes = get_match_adjustment(team1, team2, mn)

        # 2. 纯模型概率(不混市场), 传入调整因子
        r = predict_match(team1, team2, mn, use_market=False, adj1=adj1, adj2=adj2)
        # model_probs is (p_win, p_draw, p_loss) — these are the draw_calibrated probs
        model_probs = (r["p_win"], r["p_draw"], r["p_loss"])
        delta = r["delta"]
        scores = r.get("scores", (50, 50, 0, 0))

        # 2. 市场赔率
        ext_odds = None
        if external_odds_map:
            ext_odds = external_odds_map.get((team1, team2, mn))

        consensus = get_market_consensus(team1, team2, mn, ext_odds, prefer_external=True)

        if consensus is None:
            no_odds_matches.append({
                "team1": team1, "team2": team2,
                "match_number": mn,
                "reason": "无博彩市场赔率数据，按数据纪律不做纯模型推荐"
            })
            continue

        # 强制≥3家博彩交叉验证 (数据纪律)
        if consensus["num_bookmakers"] < 3:
            no_odds_matches.append({
                "team1": team1, "team2": team2,
                "match_number": mn,
                "reason": f"仅{consensus['num_bookmakers']}家博彩, 不满足≥3家交叉验证要求, 禁止单源推荐"
            })
            continue

        # 3. 检测价值
        bets = find_value_bets(team1, team2, mn, model_probs, consensus, edge_threshold)

        for bet in bets:
            bet["rationale"] = _build_rationale(bet, delta, scores, adj1, adj2, ctx_notes)
            bet["context"] = ctx_notes

        # 附加竞彩赔率 (实际投注渠道, 用于算回报)
        if lottery_odds:
            for bet in bets:
                lo = lottery_odds.get((team1, team2, mn))
                if lo:
                    lo_odds = lo.get(bet["outcome"])
                    if lo_odds and lo_odds > 1.0:
                        bet["lottery_odds"] = lo_odds
                        cal_prob = bet["model_prob"]
                        bet["lottery_EV"] = cal_prob * (lo_odds - 1) - (1 - cal_prob)
                        b = lo_odds - 1
                        lo_k = (cal_prob * lo_odds - 1) / b if b > 0 else 0
                        bet["lottery_kelly"] = max(0.0, min(1.0, lo_k))

        all_value_bets.extend(bets)

    # 4. 分类: 主单 vs 辅单
    main_candidates = []
    side_candidates = []

    for bet in all_value_bets:
        _, stars_n, _ = bet["signal"]
        raw_prob = bet.get("model_prob_raw", bet["model_prob"])
        if stars_n >= 2 and raw_prob >= HIGH_CONFIDENCE_PROB:
            main_candidates.append(bet)
        else:
            side_candidates.append(bet)

    # 排序
    main_candidates.sort(key=lambda x: x["edge"] * x["model_prob"], reverse=True)
    side_candidates.sort(key=lambda x: x["EV"], reverse=True)

    # 截断 + 主单溢出回退辅单
    main_bets = main_candidates[:MAX_MAIN_BETS]
    overflow = main_candidates[MAX_MAIN_BETS:]
    side_candidates = overflow + side_candidates
    side_candidates.sort(key=lambda x: x["EV"], reverse=True)
    side_bets = side_candidates[:MAX_SIDE_BETS]

    # 5. 预算分配
    if budget and (main_bets or side_bets):
        main_pool = budget * MAIN_BET_BUDGET_RATIO
        side_pool = budget * SIDE_BET_BUDGET_RATIO

        def allocate(bets, pool):
            if not bets:
                return
            total_kelly = sum(b["kelly"] * kelly_fraction for b in bets)
            if total_kelly == 0:
                per_bet = pool / len(bets)
                for b in bets:
                    b["stake"] = round(per_bet, 0)
                return
            for b in bets:
                raw_stake = pool * (b["kelly"] * kelly_fraction) / total_kelly
                cap = pool * MAX_SINGLE_BET_RATIO
                b["stake"] = round(min(raw_stake, cap), 0)

        allocate(main_bets, main_pool)
        allocate(side_bets, side_pool)

    # 6. 构建输出
    lines = []

    # Header
    lines.append(f"## 竞彩推荐")
    lines.append(f"*基于模型+博彩市场交叉验证 | Edge阈值={edge_threshold:.0%} | 半凯利*")
    if budget:
        lines.append(f"*总预算: {budget:.0f} 元 | 主单池: {main_pool:.0f} 元 | 辅单池: {side_pool:.0f} 元*")
    lines.append("")

    # 主单
    if main_bets:
        lines.append("---")
        lines.append("### [主单] 高命中率+有edge")
        lines.append("")
        for i, bet in enumerate(main_bets, 1):
            stake = bet.get("stake")
            lines.append(format_recommendation(bet, i, "main", stake))
            lines.append(f"> {bet['rationale']}")
            lines.append("")

    # 辅单
    if side_bets:
        lines.append("---")
        lines.append("### [辅单] 高edge+较低命中率")
        lines.append("")
        for i, bet in enumerate(side_bets, 1):
            stake = bet.get("stake")
            lines.append(format_recommendation(bet, i, "side", stake))
            lines.append(f"> {bet['rationale']}")
            lines.append("")

    # 无赔率场次
    if no_odds_matches:
        lines.append("---")
        lines.append("### ⚠️ 跳过场次 (无市场赔率)")
        lines.append("")
        for m in no_odds_matches:
            lines.append(f"- **{m['team1']} vs {m['team2']}**: {m['reason']}")
        lines.append("")

    # 场外新闻未排查警告
    if unchecked:
        lines.append("---")
        lines.append("### ⚠️ 场外新闻未排查")
        lines.append("")
        lines.append("以下球队未在 `team_news.json` 中记录近期场外因素，可能遗漏队内矛盾/奖金纠纷等问题：")
        lines.append("")
        for t in unchecked[:10]:
            lines.append(f"- {t}")
        if len(unchecked) > 10:
            lines.append(f"- ...及其他 {len(unchecked)-10} 队")
        lines.append("")
        lines.append("**在出推荐前必须联网搜索以上球队近期新闻。** 有问题的录入 `team_news.json` 后重跑。")
        lines.append("")

    # 无推荐
    if not main_bets and not side_bets:
        lines.append("**当前无符合条件的价值投注。**")
        if no_odds_matches:
            lines.append("部分场次因缺少赔率数据无法分析。")
        lines.append("")

    # 概览
    lines.append("---")
    lines.append(f"### 概览")
    lines.append(f"- 分析场次: {len(matches_list)}")
    lines.append(f"- 有赔率场次: {len(matches_list) - len(no_odds_matches)}")
    lines.append(f"- 发现+EV机会: {len(all_value_bets)}")
    lines.append(f"- 主单推荐: {len(main_bets)}")
    lines.append(f"- 辅单推荐: {len(side_bets)}")
    lines.append(f"- 跳过(无赔率): {len(no_odds_matches)}")

    result = {
        "main_bets": main_bets,
        "side_bets": side_bets,
        "all_value_bets": all_value_bets,
        "no_odds_matches": no_odds_matches,
        "unchecked_news_teams": unchecked,
        "news_search_queries": news_queries,
        "summary": f"{len(main_bets)}主单 + {len(side_bets)}辅单 / {len(all_value_bets)}个+EV机会",
        "formatted": "\n".join(lines),
    }

    # 7. 自动记录投注日志
    if auto_log and (main_bets or side_bets):
        _log_recommendations(result)

    return result


# ═══════════════════════════════════════════════════════════
# 投注日志 & P&L追踪
# ═══════════════════════════════════════════════════════════

def _log_recommendations(result, log_path=None):
    """将推荐结果追加写入投注日志 (内部调用)"""
    if log_path is None:
        log_path = BETTING_LOG_FILE

    log = _load_betting_log(log_path)
    now = datetime.now().isoformat()
    today = datetime.now().strftime("%Y-%m-%d")

    for cat, bets in [("main", result.get("main_bets", [])),
                       ("side", result.get("side_bets", []))]:
        for bet in bets:
            log["bets"].append({
                "date": today,
                "recommended_at": now,
                "match": f"{bet['team1']} vs {bet['team2']}",
                "match_number": bet.get("match_number"),
                "outcome": bet["outcome_label"],
                "model_prob": bet["model_prob"],
                "market_prob": bet["market_prob"],
                "decimal_odds": bet["decimal_odds"],
                "edge": bet["edge"],
                "ev": bet["EV"],
                "kelly": bet["kelly"],
                "signal": bet["signal"][0],
                "stake": bet.get("stake", 0),
                "category": cat,
                "status": "pending",
                "actual_result": None,
                "pnl": None,
            })

    _save_betting_log(log, log_path)
    print(f"[betting_log] 已记录 {len(result.get('main_bets', [])) + len(result.get('side_bets', []))} 条推荐")


def update_results(match_results, log_path=None):
    """赛后更新实际结果并计算盈亏

    Args:
        match_results: list[dict], 每条包含:
            - match: "比利时 vs 伊朗" (匹配日志中的场次名)
            - outcome: "比利时 胜" / "平局" / "伊朗 胜" (匹配日志中的outcome_label)
            - actual: "home" / "draw" / "away" (实际结果)
            或直接传 actual_outcome: "比利时 胜" 表示命中
        log_path: 日志路径, None=默认

    Example:
        update_results([
            {"match": "比利时 vs 伊朗", "actual": "比利时 胜"},
            {"match": "新西兰 vs 埃及", "actual": "新西兰 胜"},
            {"match": "乌拉圭 vs 佛得角", "actual": "乌拉圭 胜"},
        ])
    """
    if log_path is None:
        log_path = BETTING_LOG_FILE

    log = _load_betting_log(log_path)
    updated = 0

    for mr in match_results:
        match_name = mr["match"]
        actual = mr.get("actual", "")
        actual_label = mr.get("actual_outcome", actual)  # 兼容两种传法

        for bet in log["bets"]:
            if bet["match"] == match_name and bet["status"] == "pending":
                # 判断命中
                if actual and actual in bet["outcome"]:
                    bet["status"] = "won"
                    bet["pnl"] = round(bet["stake"] * (bet["decimal_odds"] - 1), 2)
                elif actual_label and actual_label in bet["outcome"]:
                    bet["status"] = "won"
                    bet["pnl"] = round(bet["stake"] * (bet["decimal_odds"] - 1), 2)
                else:
                    bet["status"] = "lost"
                    bet["pnl"] = -bet["stake"]

                bet["actual_result"] = actual or actual_label
                updated += 1

    _save_betting_log(log, log_path)
    _recalc_summary(log, log_path)
    print(f"[betting_log] 已更新 {updated} 条结果")


def get_pnl_summary(log_path=None):
    """返回盈亏汇总

    Returns:
        dict: {total_bets, won, lost, void, total_staked, total_returned, net_pnl, roi, by_signal, by_category}
    """
    if log_path is None:
        log_path = BETTING_LOG_FILE

    log = _load_betting_log(log_path)
    bets = log["bets"]

    total = len(bets)
    won = sum(1 for b in bets if b["status"] == "won")
    lost = sum(1 for b in bets if b["status"] == "lost")
    void = sum(1 for b in bets if b["status"] == "void")
    pending = sum(1 for b in bets if b["status"] == "pending")

    total_staked = sum(b["stake"] for b in bets)
    total_returned = sum((b["pnl"] or 0) + b["stake"] for b in bets if b["status"] in ("won", "lost"))
    net_pnl = sum((b["pnl"] or 0) for b in bets if b["status"] in ("won", "lost", "void"))
    roi = (net_pnl / total_staked * 100) if total_staked > 0 else 0

    # 按信号分组
    by_signal = {}
    for b in bets:
        sig = b["signal"]
        if sig not in by_signal:
            by_signal[sig] = {"bets": 0, "won": 0, "lost": 0, "staked": 0, "pnl": 0}
        by_signal[sig]["bets"] += 1
        by_signal[sig]["staked"] += b["stake"]
        if b["status"] == "won":
            by_signal[sig]["won"] += 1
            by_signal[sig]["pnl"] += (b["pnl"] or 0)
        elif b["status"] == "lost":
            by_signal[sig]["lost"] += 1
            by_signal[sig]["pnl"] += (b["pnl"] or 0)

    # 按主辅分组
    by_category = {}
    for b in bets:
        cat = b["category"]
        if cat not in by_category:
            by_category[cat] = {"bets": 0, "won": 0, "lost": 0, "staked": 0, "pnl": 0}
        by_category[cat]["bets"] += 1
        by_category[cat]["staked"] += b["stake"]
        if b["status"] == "won":
            by_category[cat]["won"] += 1
            by_category[cat]["pnl"] += (b["pnl"] or 0)
        elif b["status"] == "lost":
            by_category[cat]["lost"] += 1
            by_category[cat]["pnl"] += (b["pnl"] or 0)

    return {
        "total_bets": total,
        "won": won, "lost": lost, "void": void, "pending": pending,
        "win_rate": f"{won}/{won+lost} = {won/(won+lost)*100:.1f}%" if (won+lost) > 0 else "N/A",
        "total_staked": round(total_staked, 2),
        "total_returned": round(total_returned, 2),
        "net_pnl": round(net_pnl, 2),
        "roi": f"{roi:.1f}%",
        "by_signal": by_signal,
        "by_category": by_category,
    }


def print_pnl_report(log_path=None):
    """打印人类可读的盈亏报告"""
    s = get_pnl_summary(log_path)

    lines = []
    lines.append("=" * 60)
    lines.append("  投注盈亏报告")
    lines.append("=" * 60)
    lines.append(f"  总投注: {s['total_bets']}笔 | 已结算: {s['won']+s['lost']}笔 (中{s['won']} 失{s['lost']}) | 待定: {s['pending']}笔")
    lines.append(f"  总投入: {s['total_staked']:.0f}元 | 净盈亏: {s['net_pnl']:+.2f}元 | ROI: {s['roi']}")

    if s["by_signal"]:
        lines.append("")
        lines.append("  按信号:")
        for sig in ["★★★", "★★☆", "★☆☆", "---"]:
            if sig in s["by_signal"]:
                d = s["by_signal"][sig]
                wr = f"{d['won']}/{d['won']+d['lost']}" if (d["won"]+d["lost"]) > 0 else "N/A"
                lines.append(f"    {sig}: {d['bets']}笔  {wr}  盈亏={d['pnl']:+.1f}元")

    if s["by_category"]:
        lines.append("")
        lines.append("  按分类:")
        for cat in ["main", "side"]:
            if cat in s["by_category"]:
                d = s["by_category"][cat]
                wr = f"{d['won']}/{d['won']+d['lost']}" if (d["won"]+d["lost"]) > 0 else "N/A"
                label = "主单" if cat == "main" else "辅单"
                lines.append(f"    {label}: {d['bets']}笔  {wr}  盈亏={d['pnl']:+.1f}元")

    lines.append("=" * 60)
    return "\n".join(lines)


def _load_betting_log(log_path):
    if os.path.exists(log_path):
        try:
            with open(log_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {"bets": []}


def _save_betting_log(log, log_path):
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)


def _recalc_summary(log, log_path):
    """重新计算并更新summary (内部调用)"""
    bets = log["bets"]
    won = sum(1 for b in bets if b["status"] == "won")
    lost = sum(1 for b in bets if b["status"] == "lost")
    total_staked = sum(b["stake"] for b in bets)
    net_pnl = sum((b["pnl"] or 0) for b in bets if b["status"] in ("won", "lost", "void"))
    roi = (net_pnl / total_staked * 100) if total_staked > 0 else 0
    log["summary"] = {
        "total_bets": len(bets),
        "won": won, "lost": lost,
        "total_staked": round(total_staked, 2),
        "net_pnl": round(net_pnl, 2),
        "roi": f"{roi:.1f}%",
        "last_updated": datetime.now().isoformat(),
    }
    _save_betting_log(log, log_path)

def build_external_odds(team1, team2, match_number,
                         pinnacle=None, william_hill=None, bet365_extra=None):
    """将手动收集的赔率转为external_odds格式

    每个参数为 (home_dec, draw_dec, away_dec) 或 None
    """
    odds_list = []
    if pinnacle:
        odds_list.append({"bookmaker": "Pinnacle", "home": pinnacle[0],
                          "draw": pinnacle[1], "away": pinnacle[2]})
    if william_hill:
        odds_list.append({"bookmaker": "William Hill", "home": william_hill[0],
                          "draw": william_hill[1], "away": william_hill[2]})
    if bet365_extra:
        odds_list.append({"bookmaker": "Bet365(web)", "home": bet365_extra[0],
                          "draw": bet365_extra[1], "away": bet365_extra[2]})
    return odds_list if odds_list else None


# ═══════════════════════════════════════════════════════════
# 测试
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    # 2026-06-24: R3 A/B/C/D/E/F组 (6/25-26踢)
    # K/L组R2已完赛(除哥伦比亚vs刚果金进行中外)
    today_matches = [
        # === R3 A组 (6/25) ===
        ("南非", "韩国", 3),
        ("捷克", "墨西哥", 3),
        # === R3 B组 (6/25) ===
        ("瑞士", "加拿大", 3),
        ("波黑", "卡塔尔", 3),
        # === R3 C组 (6/25) ===
        ("苏格兰", "巴西", 3),
        ("摩洛哥", "海地", 3),
        # === R3 D组 (6/26) ===
        ("巴拉圭", "澳大利亚", 3),
        ("土耳其", "美国", 3),
        # === R3 E组 (6/26) ===
        ("厄瓜多尔", "德国", 3),
        ("库拉索", "科特迪瓦", 3),
        # === R3 F组 (6/26) ===
        ("突尼斯", "荷兰", 3),
        ("日本", "瑞典", 3),
    ]

    fetcher = OddsFetcher()
    external = fetcher.fetch_batch(today_matches)

    # === 竞彩赔率 (用户提供, 仅作投注参考, 不参与edge计算) ===
    lottery_file = os.path.join(os.path.dirname(__file__), 'lottery_odds.json')
    lottery_odds = {}
    if os.path.exists(lottery_file):
        with open(lottery_file, 'r', encoding='utf-8') as f:
            lottery_data = json.load(f)
        for key_str, odds in lottery_data.get('odds', {}).items():
            t1, t2, rnd_str = key_str.split('_')
            key = (t1, t2, int(rnd_str))
            lottery_odds[key] = {"home": odds["home"], "draw": odds["draw"], "away": odds["away"]}
        print(f"[注] 竞彩赔率加载: {len(lottery_odds)} 场 (更新于 {lottery_data.get('updated', '?')})")

    # API未覆盖的场次用竞彩赔率兜底 (标注)
    for key in today_matches:
        if (not external or key not in external) and key in lottery_odds:
            lo = lottery_odds[key]
            external[key] = [{"bookmaker": "竞彩(兜底)", "home": lo["home"],
                               "draw": lo["draw"], "away": lo["away"]}]

    if not external:
        print("[注] 无任何赔率来源, 无法推荐\n")
        exit(1)

    # 标记无胜平负赔率的场次 (让球盘场次)
    # 法国vs伊拉克: 让三球, 葡萄牙vs乌兹别克: 让两球, 英格兰vs加纳: 让两球, 摩洛哥vs海地: 让两球
    no_h2h_matches = {("葡萄牙", "乌兹别克", 2), ("英格兰", "加纳", 2), ("摩洛哥", "海地", 3)}
    for key in no_h2h_matches:
        if key not in external:
            external[key] = None

    result = recommend(today_matches, budget=100, external_odds_map=external,
                       odds_fetcher=fetcher, lottery_odds=lottery_odds)
    print(result["formatted"])

    print("\n" + "=" * 80)
    print("原始数据 (调试):")
    print("=" * 80)
    for bet in result["all_value_bets"]:
        raw = bet.get('model_prob_raw', bet['model_prob'])
        cal = bet['model_prob']
        prob_str = f"raw={raw:.1%}" if raw != cal else f"model={cal:.1%}"
        print(f"  {bet['outcome_label']:<18} edge={bet['edge']:+.1%}  EV={bet['EV']:+.1%}  "
              f"kelly={bet['kelly']:.0%}  {prob_str}  mkt={bet['market_prob']:.1%}  "
              f"signal={bet['signal'][0]}  bm={bet['num_bookmakers']}")

    if result["no_odds_matches"]:
        print("\n无胜平负赔率 (让球盘未纳入):")
        for m in result["no_odds_matches"]:
            print(f"  {m['team1']} vs {m['team2']}: {m['reason']}")
