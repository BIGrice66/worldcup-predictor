"""博彩市场赔率 → 贝叶斯先验集成模块

功能:
1. 存储 Bet365 等博彩公司的单场 1X2 赔率 (R1 + R2)
2. 赔率格式转换 (分数/美式 → 小数)
3. 去除庄家margin, 得到真实隐含概率
4. 贝叶斯组合: posterior = α × market_prior + (1-α) × model_prob
5. 集成到 predict_match() 中

使用:
  from betting_prior import get_market_prior, ensemble_predict
  prior = get_market_prior("法国", "塞内加尔", 1)
  result = ensemble_predict("法国", "塞内加尔", 1, model_probs=(0.80, 0.13, 0.07))
"""

import json
import math
import os
import re


# ═══════════════════════════════════════════════════════════
# 赔率格式转换
# ═══════════════════════════════════════════════════════════

def fractional_to_decimal(frac):
    """分数赔率 → 小数赔率. '19/20' → 1.95, '4/1' → 5.00"""
    if isinstance(frac, (int, float)):
        return float(frac)
    num, den = frac.split('/')
    return 1.0 + int(num) / int(den)


def american_to_decimal(american):
    """美式赔率 → 小数赔率. -350 → 1.286, +450 → 5.50"""
    american = int(american)
    if american > 0:
        return 1.0 + american / 100.0
    else:
        return 1.0 + 100.0 / abs(american)


def to_decimal(odds):
    """统一转小数赔率. 支持分数字符串、美式整数、直接小数"""
    if isinstance(odds, str):
        if '/' in odds:
            return fractional_to_decimal(odds)
        if odds.startswith('+') or odds.startswith('-'):
            return american_to_decimal(odds)
        return float(odds)
    if isinstance(odds, (int, float)):
        if odds < 0 or (isinstance(odds, str) and odds.startswith(('+', '-'))):
            return american_to_decimal(str(odds))
        return float(odds)
    return float(odds)


# ═══════════════════════════════════════════════════════════
# 隐含概率 & Margin去除
# ═══════════════════════════════════════════════════════════

def implied_probabilities(home_odds, draw_odds, away_odds):
    """去除margin: p_i = (1/odds_i) / Σ(1/odds_j)
    返回 (p_home, p_draw, p_away), 和为1
    """
    h_dec = to_decimal(home_odds)
    d_dec = to_decimal(draw_odds)
    a_dec = to_decimal(away_odds)

    inv_h = 1.0 / h_dec
    inv_d = 1.0 / d_dec
    inv_a = 1.0 / a_dec
    total = inv_h + inv_d + inv_a

    return inv_h / total, inv_d / total, inv_a / total


def margin(home_odds, draw_odds, away_odds):
    """计算庄家margin百分比"""
    h_dec = to_decimal(home_odds)
    d_dec = to_decimal(draw_odds)
    a_dec = to_decimal(away_odds)
    return (1.0/h_dec + 1.0/d_dec + 1.0/a_dec - 1.0) * 100


# ═══════════════════════════════════════════════════════════
# R1 + R2 赔率数据库
# 赔率来源: Bet365, 采集日期 2026-06-18~19
# 格式: (team1, team2, round): (home_odds, draw_odds, away_odds)
# 注: team1是赛程表上的"主队"
# ═══════════════════════════════════════════════════════════

MATCH_ODDS = {}

# --- R1 (24场) ---
# 赔率格式: 小数或分数字符串

_r1_odds = {
    # Group A
    ("墨西哥", "南非", 1):      ("1/2", "3/1", "6/1"),
    ("韩国", "捷克", 1):        ("21/20", "23/10", "13/5"),
    # Group B
    ("加拿大", "波黑", 1):      ("1/1", "12/5", "14/5"),
    ("卡塔尔", "瑞士", 1):      ("9/1", "17/4", "1/4"),
    # Group C
    ("巴西", "摩洛哥", 1):      ("4/7", "3/1", "5/1"),
    ("海地", "苏格兰", 1):      ("11/2", "3/1", "4/9"),
    # Group D
    ("美国", "巴拉圭", 1):      ("4/11", "7/2", "8/1"),
    ("澳大利亚", "土耳其", 1):  ("3/1", "5/2", "10/11"),
    # Group E
    ("德国", "库拉索", 1):      ("1/10", "10/1", "25/1"),
    ("科特迪瓦", "厄瓜多尔", 1):("13/8", "21/10", "17/10"),
    # Group F
    ("荷兰", "日本", 1):        ("8/13", "3/1", "4/1"),
    ("瑞典", "突尼斯", 1):      ("10/11", "23/10", "3/1"),
    # Group G
    ("比利时", "埃及", 1):      ("4/9", "10/3", "6/1"),
    ("伊朗", "新西兰", 1):      ("4/5", "5/2", "7/2"),
    # Group H
    ("西班牙", "佛得角", 1):    ("1/7", "7/1", "18/1"),
    ("沙特", "乌拉圭", 1):      ("11/2", "3/1", "4/9"),
    # Group I
    ("法国", "塞内加尔", 1):    ("4/11", "4/1", "7/1"),
    ("伊拉克", "挪威", 1):      ("7/1", "4/1", "4/11"),
    # Group J
    ("阿根廷", "阿尔及利亚", 1):("2/9", "5/1", "10/1"),
    ("奥地利", "约旦", 1):      ("1/3", "19/4", "13/2"),
    # Group K
    ("葡萄牙", "刚果金", 1):    ("1/5", "11/2", "14/1"),
    ("乌兹别克", "哥伦比亚", 1):("15/2", "7/2", "2/5"),
    # Group L
    ("英格兰", "克罗地亚", 1):  ("8/11", "29/10", "17/4"),
    ("加纳", "巴拿马", 1):      ("8/13", "29/10", "17/4"),
}

for k, v in _r1_odds.items():
    MATCH_ODDS[k] = v

# --- R2 (截至2026-06-19) ---
_r2_odds = {
    # 已完赛
    ("捷克", "南非", 2):        ("19/20", "11/5", "3/1"),
    ("瑞士", "波黑", 2):        ("1/2", "3/1", "19/4"),
    ("加拿大", "卡塔尔", 2):    ("2/7", "9/2", "9/1"),
    ("墨西哥", "韩国", 2):      ("+105", "+230", "+300"),

    # 进行中/未赛
    ("巴西", "海地", 2):        ("1/18", "16/1", "25/1"),
    ("苏格兰", "摩洛哥", 2):    ("5/2", "21/10", "11/10"),
    ("美国", "澳大利亚", 2):    ("7/10", "5/2", "15/4"),
    ("土耳其", "巴拉圭", 2):    ("1/1", "31/10", "33/10"),  # Turkey=主
    ("德国", "科特迪瓦", 2):    ("11/20", "3/1", "17/4"),
    ("荷兰", "瑞典", 2):        ("8/13", "3/1", "15/4"),
    ("比利时", "伊朗", 2):      ("21/50", "10/3", "11/2"),
    ("西班牙", "沙特", 2):      ("1/10", "8/1", "25/1"),
    ("法国", "伊拉克", 2):      ("1/10", "8/1", "20/1"),
    ("挪威", "塞内加尔", 2):    ("1/1", "23/10", "27/10"),
    ("阿根廷", "奥地利", 2):    ("4/6", "27/10", "4/1"),
    ("葡萄牙", "乌兹别克", 2):  ("2/9", "5/1", "9/1"),
    ("哥伦比亚", "刚果金", 2):  ("12/25", "29/10", "11/2"),
    ("英格兰", "加纳", 2):      ("3/10", "4/1", "8/1"),
}

for k, v in _r2_odds.items():
    MATCH_ODDS[k] = v


# ═══════════════════════════════════════════════════════════
# 查询接口
# ═══════════════════════════════════════════════════════════

def get_raw_odds(team1, team2, match_number):
    """查询原始赔率 (H, D, A). 未收录返回 None"""
    key = (team1, team2, match_number)
    if key in MATCH_ODDS:
        return MATCH_ODDS[key]
    # 反向查找 (赛程可能把主客写反)
    rev_key = (team2, team1, match_number)
    if rev_key in MATCH_ODDS:
        h, d, a = MATCH_ODDS[rev_key]
        return (a, d, h)
    return None


def _get_lottery_odds(team1, team2, match_number):
    """Fallback: 从竞彩赔率数据库查询 (lottery_odds.json)。

    Returns (home, draw, away) decimal odds or None.
    """
    try:
        lot_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lottery_odds.json")
        with open(lot_file, encoding='utf-8') as f:
            lot_data = json.load(f)
        odds_dict = lot_data.get("odds", {})
        # Flatten grouped sections like "_R3_GroupJ"
        all_odds = {}
        for group, items in odds_dict.items():
            if isinstance(items, dict):
                all_odds.update(items)
        key = f"{team1}_{team2}_{match_number}"
        entry = all_odds.get(key)
        if entry and all(entry.get(k) is not None for k in ("home", "draw", "away")):
            return (float(entry["home"]), float(entry["draw"]), float(entry["away"]))
        # Reverse lookup
        rev_key = f"{team2}_{team1}_{match_number}"
        entry = all_odds.get(rev_key)
        if entry and all(entry.get(k) is not None for k in ("home", "draw", "away")):
            h, d, a = float(entry["home"]), float(entry["draw"]), float(entry["away"])
            return (a, d, h)
    except Exception:
        pass
    return None


def get_market_prior(team1, team2, match_number):
    """获取市场隐含概率 (H, D, A), margin-adjusted.

    Bet365数据库优先 → 竞彩赔率回退 → 无数据返回 None。
    """
    odds = get_raw_odds(team1, team2, match_number)
    if odds is None:
        odds = _get_lottery_odds(team1, team2, match_number)
    if odds is None:
        return None
    return implied_probabilities(*odds)


def has_odds(team1, team2, match_number):
    return get_raw_odds(team1, team2, match_number) is not None


# ═══════════════════════════════════════════════════════════
# 贝叶斯组合
# ═══════════════════════════════════════════════════════════

def ensemble_probs(market_prior, model_probs, alpha=0.45):
    """贝叶斯集成: posterior = α × market + (1-α) × model

    Args:
        market_prior: (p_h, p_d, p_a) from market-implied
        model_probs:  (p_h, p_d, p_a) from model three_way_probs
        alpha: market信任度 (0=纯模型, 1=纯市场)

    Returns:
        (p_h, p_d, p_a) posterior probabilities
    """
    p_h = alpha * market_prior[0] + (1 - alpha) * model_probs[0]
    p_d = alpha * market_prior[1] + (1 - alpha) * model_probs[1]
    p_a = alpha * market_prior[2] + (1 - alpha) * model_probs[2]

    # 归一化确保和为1
    total = p_h + p_d + p_a
    return p_h / total, p_d / total, p_a / total


def ensemble_result(team1, team2, match_number, model_probs, alpha=0.45):
    """集成预测结果. 有市场数据→贝叶斯组合, 无→退化为模型预测"""
    market = get_market_prior(team1, team2, match_number)
    if market is None:
        return model_probs

    return ensemble_probs(market, model_probs, alpha)


# ═══════════════════════════════════════════════════════════
# 完整集成预测 (配合 scoring_model)
# ═══════════════════════════════════════════════════════════

def ensemble_predict(team1, team2, match_number, match_round="group",
                     alpha=0.45, c=3.0, s=1.5):
    """完整预测: 模型Δ→概率 + 市场先验→贝叶斯后验→结果

    与 scoring_model.predict_match() 输出兼容, 增加 market_used 字段
    """
    from scoring_model import calc_all_scores, apply_premium, calc_climate_delta, three_way_probs

    scores = calc_all_scores()
    s1 = scores[team1]['复合分']
    s2 = scores[team2]['复合分']

    premium1 = apply_premium(team1, match_number)
    premium2 = apply_premium(team2, match_number)
    climate_delta = calc_climate_delta(team1, team2, match_number, match_round)
    delta = (s1 + premium1) - (s2 + premium2) + climate_delta

    model_probs = three_way_probs(delta, c, s)
    market = get_market_prior(team1, team2, match_number)

    if market is not None:
        posterior = ensemble_probs(market, model_probs, alpha)
        market_used = True
    else:
        posterior = model_probs
        market_used = False

    p_win, p_draw, p_loss = posterior
    if p_win > p_draw and p_win > p_loss:
        pred = "home"
    elif p_loss > p_draw and p_loss > p_win:
        pred = "away"
    else:
        pred = "draw"

    return {
        "prediction": pred,
        "delta": round(delta, 1),
        "base_delta": round((s1 + premium1) - (s2 + premium2), 1),
        "climate_delta": climate_delta,
        "p_win": p_win, "p_draw": p_draw, "p_loss": p_loss,
        "model_only": model_probs,
        "market_only": market,
        "alpha": alpha,
        "market_used": market_used,
        "scores": (s1, s2, premium1, premium2),
    }


# ═══════════════════════════════════════════════════════════
# 校准: 扫描最优 α
# ═══════════════════════════════════════════════════════════

def calibrate_alpha():
    """在R1已知结果上扫描α, 找最优market权重"""
    from scoring_model import predict_match
    from worldcup2026_data import R1_RESULTS, TEAMS

    best_alpha = 0.0
    best_acc = 0
    results = []

    for alpha in [i/20 for i in range(21)]:  # 0.00, 0.05, ..., 1.00
        correct = 0
        total = 0

        for group_letter, matches in R1_RESULTS.items():
            for t1, t2, g1, g2 in matches:
                total += 1

                model_result = predict_match(t1, t2, 1)
                model_probs = (model_result["p_win"], model_result["p_draw"], model_result["p_loss"])

                posterior = ensemble_result(t1, t2, 1, model_probs, alpha)
                p_h, p_d, p_a = posterior

                if p_h > p_d and p_h > p_a:
                    pred = "home"
                elif p_a > p_d and p_a > p_h:
                    pred = "away"
                else:
                    pred = "draw"

                actual = "home" if g1 > g2 else ("away" if g2 > g1 else "draw")
                if pred == actual:
                    correct += 1

        acc = correct / total if total > 0 else 0
        results.append((alpha, acc, correct, total))
        if acc > best_acc:
            best_acc = acc
            best_alpha = alpha

    return best_alpha, best_acc, results


if __name__ == "__main__":
    print("=" * 70)
    print("博彩市场先验校准: 扫描最优 α")
    print("=" * 70)

    best_alpha, best_acc, all_results = calibrate_alpha()

    for alpha, acc, correct, total in all_results:
        marker = " ← BEST" if alpha == best_alpha else ""
        bar = "█" * int(acc * 50)
        print(f"  α={alpha:.2f}  acc={acc:.1%} ({correct}/{total}) {bar}{marker}")

    print(f"\n最优 α = {best_alpha:.2f} (R1准确率 = {best_acc:.1%})")

    # 统计覆盖
    from worldcup2026_data import R1_RESULTS
    total = sum(len(v) for v in R1_RESULTS.values())
    covered = 0
    for group_letter, matches in R1_RESULTS.items():
        for t1, t2, g1, g2 in matches:
            if has_odds(t1, t2, 1):
                covered += 1
    print(f"\nR1赔率覆盖: {covered}/{total}")
