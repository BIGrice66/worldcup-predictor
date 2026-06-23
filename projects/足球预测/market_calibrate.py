"""市场夺冠赔率全局校准模块

数据来源: BetMGM Sportsbook 2026-06-18 (赛后MD1)
48队美式赔率 → margin去除 → 隐含概率 → 分数量表映射

功能:
1. 存储全部48队赔率
2. 去除庄家margin得到真实隐含概率
3. log-odds映射: 概率 → 0-100分数量表 (均值锚定~50)
4. blend: (1-β)*model_score + β*market_score

集成: scoring_model.calc_all_scores() 中自动调用 blend_composite()
"""

import math

# ═══════════════════════════════════════════════════════════
# BetMGM 2026-06-18 全部48队夺冠赔率 (美式)
# ═══════════════════════════════════════════════════════════

BETMGM_ODDS = {
    # 单位: American odds (正数为+XXX, 负数为-XXX, 这里全部存为字符串方便解析)
    "法国": "+375",
    "西班牙": "+500",
    "英格兰": "+550",
    "阿根廷": "+800",
    "葡萄牙": "+800",
    "巴西": "+900",
    "德国": "+1200",
    "荷兰": "+2000",
    "挪威": "+2800",
    "摩洛哥": "+3300",
    "美国": "+3300",
    "比利时": "+4000",
    "哥伦比亚": "+4000",
    "瑞士": "+4000",
    "日本": "+5000",
    "墨西哥": "+6600",
    "乌拉圭": "+6600",
    "加拿大": "+8000",
    "瑞典": "+8000",
    "澳大利亚": "+10000",
    "奥地利": "+10000",
    "克罗地亚": "+10000",
    "厄瓜多尔": "+10000",
    "科特迪瓦": "+10000",
    "塞内加尔": "+10000",
    "土耳其": "+12500",
    "苏格兰": "+15000",
    "埃及": "+20000",
    "巴拉圭": "+20000",
    "韩国": "+20000",
    "捷克": "+30000",
    "加纳": "+30000",
    "刚果金": "+30000",
    "波黑": "+40000",
    "阿尔及利亚": "+50000",
    "伊朗": "+50000",
    "新西兰": "+50000",
    "沙特": "+75000",
    "突尼斯": "+75000",
    "佛得角": "+100000",
    "伊拉克": "+100000",
    "约旦": "+100000",
    "巴拿马": "+100000",
    "卡塔尔": "+100000",
    "南非": "+100000",
    "乌兹别克": "+100000",
    "库拉索": "+250000",
    "海地": "+250000",
}


# ═══════════════════════════════════════════════════════════
# 赔率→概率
# ═══════════════════════════════════════════════════════════

def american_to_implied(american):
    """美式赔率 → 原始隐含概率 (含margin)"""
    american = int(american)
    if american > 0:
        return 100.0 / (american + 100)
    else:
        return abs(american) / (abs(american) + 100)


def margin_adjusted_probabilities(odds_dict):
    """去除庄家margin: p_i = implied_i / Σ(implied)
    返回 {team: normalized_prob}
    """
    raw = {team: american_to_implied(odd) for team, odd in odds_dict.items()}
    total = sum(raw.values())
    return {team: p / total for team, p in raw.items()}


# ═══════════════════════════════════════════════════════════
# 概率→分数量表
# ═══════════════════════════════════════════════════════════

def prob_to_score(prob, n_teams=48):
    """隐含概率 → 0-100分数量表
    使用log-odds映射: score = 50 + scale * log10(prob / (1/n_teams))
    1/n_teams = 平均概率 = ~2.08%
    scale=12 → France(~15% prob) → ~82分, median(~0.7%) → ~43分
    """
    baseline = 1.0 / n_teams
    if prob <= 0:
        return 0.0
    return 50.0 + 12.0 * math.log10(prob / baseline)


def get_market_scores():
    """返回全部48队market-implied strength scores (0-100量表)"""
    probs = margin_adjusted_probabilities(BETMGM_ODDS)
    return {team: round(prob_to_score(p), 1) for team, p in probs.items()}


# ═══════════════════════════════════════════════════════════
# 融合
# ═══════════════════════════════════════════════════════════

def blend_composite(model_scores, beta=0.25):
    """贝叶斯融合: final = (1-β)*model_composite + β*market_score

    Args:
        model_scores: {team: {..., '复合分': score, ...}}  from calc_all_scores()
        beta: 市场权重 (0=纯模型, 1=纯市场)
    Returns:
        {team: adjusted_composite_score}
    """
    market_scores = get_market_scores()
    result = {}
    for team, dims in model_scores.items():
        model = dims['复合分']
        market = market_scores.get(team)
        if market is not None:
            blended = (1 - beta) * model + beta * market
        else:
            blended = model
        result[team] = round(blended, 1)
    return result


# ═══════════════════════════════════════════════════════════
# 校准: 扫描最优β
# ═══════════════════════════════════════════════════════════

def calibrate_beta(c=5.0, s=3.5):
    """在R1+R2上扫描最优market权重"""
    from scoring_model import calc_all_scores, apply_premium, three_way_probs
    from worldcup2026_data import R1_RESULTS, R2_RESULTS

    base_scores = calc_all_scores()

    best_beta = 0.0
    best_acc = 0
    results = []

    for beta in [i/20 for i in range(21)]:
        adjusted = blend_composite(base_scores, beta)

        correct = 0
        total = 0

        for matches, mn in [(R1_RESULTS, 1), (R2_RESULTS, 2)]:
            for group, lst in matches.items():
                for t1, t2, g1, g2 in lst:
                    s1 = adjusted.get(t1, base_scores.get(t1, {}).get('复合分', 50))
                    s2 = adjusted.get(t2, base_scores.get(t2, {}).get('复合分', 50))
                    delta = (s1 + apply_premium(t1, mn)) - (s2 + apply_premium(t2, mn))
                    p_win, p_draw, p_loss = three_way_probs(delta, c, s)
                    pred = "home" if p_win > max(p_draw, p_loss) else \
                           ("away" if p_loss > max(p_win, p_draw) else "draw")
                    actual = "home" if g1 > g2 else ("away" if g2 > g1 else "draw")
                    if pred == actual:
                        correct += 1
                    total += 1

        acc = correct / total if total > 0 else 0
        results.append((beta, acc, correct, total))
        if acc > best_acc:
            best_acc = acc
            best_beta = beta

    return best_beta, best_acc, results


# ═══════════════════════════════════════════════════════════
# 主入口
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 70)
    print("市场夺冠赔率校准")
    print("=" * 70)

    # 1. Market scores
    market = get_market_scores()
    ranked = sorted(market.items(), key=lambda x: x[1], reverse=True)
    print("\nMarket-implied team strength (0-100 scale):")
    print(f"  Top 10:")
    for team, score in ranked[:10]:
        print(f"    {team:<12} {score:.1f}")
    print(f"  ...")
    print(f"  Bottom 5:")
    for team, score in ranked[-5:]:
        print(f"    {team:<12} {score:.1f}")

    # 2. Beta scan
    print(f"\n{'='*70}")
    print("Beta calibration scan (c=5, s=3.5):")
    best_beta, best_acc, all_results = calibrate_beta()
    for beta, acc, correct, total in all_results:
        marker = " <-- BEST" if beta == best_beta else ""
        bar = "█" * int(acc * 50)
        print(f"  beta={beta:.2f}  acc={acc:.0%} ({correct}/{total}) {bar}{marker}")
    print(f"\nBest beta = {best_beta:.2f}, accuracy = {best_acc:.0%}")

    # 3. Model vs Market comparison
    from scoring_model import calc_all_scores
    model = calc_all_scores()
    blended = blend_composite(model, best_beta)

    print(f"\n{'='*70}")
    print(f"Top 10 comparison (beta={best_beta:.2f}):")
    print(f"  {'Team':<12} {'Model':>7} {'Market':>7} {'Blended':>7}")
    print(f"  {'-'*35}")
    model_ranked = sorted(model.items(), key=lambda x: x[1]['复合分'], reverse=True)
    for team, dims in model_ranked[:15]:
        ms = market.get(team, 0)
        bl = blended.get(team, 0)
        print(f"  {team:<12} {dims['复合分']:>7.1f} {ms:>7.1f} {bl:>7.1f}")
