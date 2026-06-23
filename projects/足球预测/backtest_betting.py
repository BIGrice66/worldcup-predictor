"""R1+R2 36场回测 + 模型偏误诊断
覆盖三个问题:
1. 投注策略历史盈亏 (如果有edge就投, 赚还是亏?)
2. 强队过度自信 (模型给85%的比赛, 实际赢了几场?)
3. 平局蓄水池偏误 (平局概率系统性偏高还是偏低?)
"""

from worldcup2026_data import R1_RESULTS, R2_RESULTS, TEAMS
from scoring_model import predict_match
from betting_prior import get_raw_odds, implied_probabilities, to_decimal
from betting_recommend import calc_value, rate_signal, find_value_bets, get_market_consensus

# ═══════════════════════════════════════════════════════════
# Step 1: 收集所有已完成比赛
# ═══════════════════════════════════════════════════════════

def collect_completed_matches():
    """从R1_RESULTS和R2_RESULTS提取所有已完赛对阵"""
    matches = []
    for label, results_dict in [("R1", R1_RESULTS), ("R2", R2_RESULTS)]:
        for group, match_list in results_dict.items():
            for t1, t2, g1, g2 in match_list:
                # 确定实际结果
                if g1 > g2:
                    actual = "home"
                elif g1 < g2:
                    actual = "away"
                else:
                    actual = "draw"
                matches.append({
                    "team1": t1, "team2": t2, "round": label,
                    "group": group, "g1": g1, "g2": g2,
                    "actual": actual,
                })
    return matches


# ═══════════════════════════════════════════════════════════
# Step 2: 逐场回放
# ═══════════════════════════════════════════════════════════

def backtest(matches, edge_threshold=0.03):
    """对每场已完成比赛模拟投注策略

    Returns:
        bets: 每笔虚拟投注的明细
        skipped: 因无赔率跳过的比赛
    """
    bets = []
    skipped = []

    for m in matches:
        team1, team2 = m["team1"], m["team2"]
        mn = 1 if m["round"] == "R1" else 2

        # 模型概率
        r = predict_match(team1, team2, mn, use_market=False)
        model_probs = (r["p_win"], r["p_draw"], r["p_loss"])
        delta = r["delta"]

        # 市场赔率 (Bet365 DB)
        raw = get_raw_odds(team1, team2, mn)
        if raw is None:
            skipped.append(m)
            continue

        h_dec, d_dec, a_dec = to_decimal(raw[0]), to_decimal(raw[1]), to_decimal(raw[2])

        # 使用 get_market_consensus 获取共识概率 (单源Bet365)
        consensus = get_market_consensus(team1, team2, mn, external_odds=None, prefer_external=False)
        if consensus is None:
            skipped.append(m)
            continue

        # 对H/D/A逐一检测价值
        value_bets = find_value_bets(team1, team2, mn, model_probs, consensus, edge_threshold)

        for bet in value_bets:
            actual = m["actual"]
            outcome = bet["outcome"]  # "home"/"draw"/"away"
            hit = (actual == outcome)

            stake = bet["kelly"] * 0.5  # 半凯利, 简化不设cap
            if hit:
                pnl = stake * (bet["decimal_odds"] - 1)
            else:
                pnl = -stake

            bets.append({
                "match": f"{team1} vs {team2}",
                "round": m["round"], "group": m["group"],
                "team1": team1, "team2": team2,
                "delta": delta,
                "outcome_bet": outcome,
                "actual": actual,
                "hit": hit,
                "model_prob": bet["model_prob"],
                "market_prob": bet["market_prob"],
                "edge": bet["edge"],
                "EV": bet["EV"],
                "kelly": bet["kelly"],
                "decimal_odds": bet["decimal_odds"],
                "stake": round(stake, 4),
                "pnl": round(pnl, 4),
                "signal": bet["signal"][0],
                "num_bm": bet["num_bookmakers"],
            })

    return bets, skipped


# ═══════════════════════════════════════════════════════════
# Step 3: 汇总统计
# ═══════════════════════════════════════════════════════════

def summarize(bets, skipped):
    """输出回测汇总报告"""
    total = len(bets)
    won = sum(1 for b in bets if b["hit"])
    lost = total - won
    total_stake = sum(b["stake"] for b in bets)
    total_pnl = sum(b["pnl"] for b in bets)
    roi = (total_pnl / total_stake * 100) if total_stake > 0 else 0

    print("=" * 70)
    print("  R1+R2 回测报告 — 投注策略模拟")
    print("=" * 70)
    print(f"  已完成比赛: {len(bets) + len(skipped)} 场")
    print(f"  有赔率场次: {len(bets) + len(skipped) - len(skipped)} 场, 跳过: {len(skipped)} 场")
    print(f"  投注笔数: {total} (中{won} 失{lost})")
    print(f"  命中率: {won}/{total} = {won/total*100:.1f}%" if total > 0 else "  N/A")
    print(f"  总投注额: {total_stake:.2f} 单位")
    print(f"  净盈亏: {total_pnl:+.4f} 单位")
    print(f"  ROI: {roi:+.1f}%")
    print()

    # 按信号分组
    by_signal = {}
    for b in bets:
        sig = b["signal"]
        if sig not in by_signal:
            by_signal[sig] = {"n": 0, "won": 0, "stake": 0, "pnl": 0}
        by_signal[sig]["n"] += 1
        by_signal[sig]["stake"] += b["stake"]
        by_signal[sig]["pnl"] += b["pnl"]
        if b["hit"]:
            by_signal[sig]["won"] += 1

    print("  按信号:")
    for sig in ["★★★", "★★☆", "★☆☆"]:
        d = by_signal.get(sig)
        if d:
            wr = f"{d['won']}/{d['n']}" if d['n'] > 0 else "N/A"
            r = f"{d['pnl']/d['stake']*100:+.1f}%" if d['stake'] > 0 else "N/A"
            print(f"    {sig}: {d['n']}笔  {wr}  盈亏={d['pnl']:+.3f}  ROI={r}")
    print()

    # 按投注类型
    by_outcome = {}
    for b in bets:
        o = b["outcome_bet"]
        if o not in by_outcome:
            by_outcome[o] = {"n": 0, "won": 0, "stake": 0, "pnl": 0}
        by_outcome[o]["n"] += 1
        by_outcome[o]["stake"] += b["stake"]
        by_outcome[o]["pnl"] += b["pnl"]
        if b["hit"]:
            by_outcome[o]["won"] += 1

    print("  按投注类型:")
    for o in ["home", "draw", "away"]:
        d = by_outcome.get(o)
        if d:
            wr = f"{d['won']}/{d['n']}" if d['n'] > 0 else "N/A"
            r = f"{d['pnl']/d['stake']*100:+.1f}%" if d['stake'] > 0 else "N/A"
            print(f"    {o}: {d['n']}笔  {wr}  盈亏={d['pnl']:+.3f}  ROI={r}")

    return by_signal, by_outcome, total_pnl, roi


# ═══════════════════════════════════════════════════════════
# Step 4: 校准曲线 (模型概率 vs 实际胜率)
# ═══════════════════════════════════════════════════════════

def calibration_curve(matches):
    """按模型预测概率分桶, 对比实际胜率 — 检测过度自信/不自信

    对每场比赛的三个结果(H/D/A)分别记录预测概率vs实际结果
    """
    buckets = [(0, 10), (10, 20), (20, 30), (30, 40), (40, 50),
               (50, 60), (60, 70), (70, 80), (80, 90), (90, 100)]

    # 收集所有预测点
    points = []
    for m in matches:
        team1, team2 = m["team1"], m["team2"]
        mn = 1 if m["round"] == "R1" else 2
        r = predict_match(team1, team2, mn, use_market=False)
        actual = m["actual"]

        for outcome, prob in [("home", r["p_win"]), ("draw", r["p_draw"]), ("away", r["p_loss"])]:
            prob_pct = prob * 100
            hit = (actual == outcome)
            points.append({"prob": prob_pct, "hit": hit, "outcome": outcome,
                           "match": f"{team1}vs{team2}", "actual": actual})

    print("=" * 70)
    print("  校准曲线: 模型概率 vs 实际频率")
    print("=" * 70)
    print(f"  {'概率区间':<14} {'预测点':>6} {'实际命中':>6} {'实际频率':>8} {'模型均值':>8} {'偏差':>8}")
    print("  " + "-" * 56)

    for lo, hi in buckets:
        bucket_pts = [p for p in points if lo <= p["prob"] < hi]
        if not bucket_pts:
            continue
        n = len(bucket_pts)
        actual_hits = sum(1 for p in bucket_pts if p["hit"])
        actual_rate = actual_hits / n * 100
        model_avg = sum(p["prob"] for p in bucket_pts) / n
        bias = actual_rate - model_avg
        bar = "█" * int(actual_rate / 5) if actual_rate > 0 else ""
        print(f"  {lo:>2}-{hi:>2}%        {n:>4}    {actual_hits:>4}      {actual_rate:>5.1f}%    {model_avg:>5.1f}%    {bias:>+6.1f}%  {bar}")

    # 按比赛结果类型分组
    print()
    print("  按结果类型:")
    for outcome in ["home", "draw", "away"]:
        pts = [p for p in points if p["outcome"] == outcome]
        if pts:
            hits = sum(1 for p in pts if p["hit"])
            avg_prob = sum(p["prob"] for p in pts) / len(pts)
            actual_rate = hits / len(pts) * 100
            print(f"    {outcome}: {len(pts)}点  模型均值={avg_prob:.1f}%  实际={actual_rate:.1f}%  偏差={actual_rate-avg_prob:+.1f}%")

    return points


# ═══════════════════════════════════════════════════════════
# Step 5: 强队过度自信诊断
# ═══════════════════════════════════════════════════════════

def strong_team_bias(bets, matches):
    """诊断: 模型高概率区间是否实际胜率偏低

    现象: 如果模型给85%的比赛实际只赢70%, edge可能是虚的
    """
    print()
    print("=" * 70)
    print("  强队过度自信诊断")
    print("=" * 70)

    # 按delta分组
    buckets = [(-50, -20), (-20, -10), (-10, -5), (-5, 0),
               (0, 5), (5, 10), (10, 20), (20, 50)]

    # 收集所有比赛的实际结果 vs 模型预测(仅限胜平负方向)
    match_records = []
    for m in matches:
        team1, team2 = m["team1"], m["team2"]
        mn = 1 if m["round"] == "R1" else 2
        r = predict_match(team1, team2, mn, use_market=False)
        actual = m["actual"]

        # 模型预测的胜者方向
        if r["p_win"] >= r["p_loss"]:
            model_favorite = team1
            fav_prob = r["p_win"]
        else:
            model_favorite = team2
            fav_prob = r["p_loss"]

        fav_won = (actual == "home" and model_favorite == team1) or \
                  (actual == "away" and model_favorite == team2)

        match_records.append({
            "match": f"{team1}vs{team2}",
            "delta": r["delta"],
            "fav": model_favorite,
            "fav_prob": fav_prob,
            "fav_won": fav_won,
            "actual": actual,
        })

    # 按delta桶
    print(f"  {'Delta区间':<14} {'场次':>5} {'热门胜':>5} {'胜率':>7} {'模型均值':>8} {'偏差':>8}")
    print("  " + "-" * 52)
    for lo, hi in buckets:
        bm = [m for m in match_records if lo <= m["delta"] < hi]
        if not bm:
            continue
        n = len(bm)
        won = sum(1 for m in bm if m["fav_won"])
        rate = won / n * 100
        avg_prob = sum(m["fav_prob"] for m in bm) / n * 100
        bias = rate - avg_prob
        print(f"  Δ={lo:+d}~{hi:+d}       {n:>4}    {won:>4}     {rate:>5.1f}%    {avg_prob:>5.1f}%    {bias:>+6.1f}%")

    # 按热门概率桶
    print()
    print(f"  {'模型概率':<14} {'场次':>5} {'热门胜':>5} {'胜率':>7} {'偏差':>8}")
    print("  " + "-" * 42)
    prob_buckets = [(0, 50), (50, 60), (60, 70), (70, 80), (80, 90), (90, 100)]
    for lo, hi in prob_buckets:
        bm = [m for m in match_records if lo <= m["fav_prob"] * 100 < hi]
        if not bm:
            continue
        n = len(bm)
        won = sum(1 for m in bm if m["fav_won"])
        rate = won / n * 100
        avg_prob = sum(m["fav_prob"] for m in bm) / n * 100
        bias = rate - avg_prob
        print(f"  {lo:>2}-{hi:>2}%        {n:>4}    {won:>4}     {rate:>5.1f}%    {bias:>+6.1f}%")

    return match_records


# ═══════════════════════════════════════════════════════════
# Step 6: 平局蓄水池诊断
# ═══════════════════════════════════════════════════════════

def draw_bias_check(matches):
    """诊断: 平局概率是否系统性偏高/偏低

    平局蓄水池 base=0.13 → 实际平局率 vs 模型预测平局率
    如果模型预测平局概率系统性偏高, 则所有平局edge都是虚的
    """
    print()
    print("=" * 70)
    print("  平局蓄水池偏误诊断")
    print("=" * 70)

    actual_draws = sum(1 for m in matches if m["actual"] == "draw")
    actual_draw_rate = actual_draws / len(matches) * 100

    model_draw_probs = []
    for m in matches:
        team1, team2 = m["team1"], m["team2"]
        mn = 1 if m["round"] == "R1" else 2
        r = predict_match(team1, team2, mn, use_market=False)
        model_draw_probs.append({
            "match": f"{team1}vs{team2}",
            "draw_prob": r["p_draw"] * 100,
            "actual": m["actual"],
            "is_draw": m["actual"] == "draw",
            "delta": abs(r["delta"]),
        })

    avg_model_draw = sum(p["draw_prob"] for p in model_draw_probs) / len(model_draw_probs)
    draw_bias = actual_draw_rate - avg_model_draw

    print(f"  总场次: {len(matches)}")
    print(f"  实际平局: {actual_draws}场 = {actual_draw_rate:.1f}%")
    print(f"  模型预测平局均值: {avg_model_draw:.1f}%")
    print(f"  偏差: {draw_bias:+.1f}%  {'← 模型高估平局' if draw_bias < -1 else '← 模型低估平局' if draw_bias > 1 else '≈ 校准良好'}")

    # 按模型预测平局概率分桶
    print()
    print(f"  {'模型平局概率':<16} {'场次':>5} {'实际平局':>6} {'频率':>7} {'模型均值':>8} {'偏差':>8}")
    print("  " + "-" * 56)
    buckets = [(0, 10), (10, 15), (15, 20), (20, 25), (25, 30), (30, 40), (40, 60)]
    for lo, hi in buckets:
        bm = [p for p in model_draw_probs if lo <= p["draw_prob"] < hi]
        if not bm:
            continue
        n = len(bm)
        draws = sum(1 for p in bm if p["is_draw"])
        rate = draws / n * 100
        avg_prob = sum(p["draw_prob"] for p in bm) / n
        bias = rate - avg_prob
        print(f"  {lo:>2}-{hi:>2}%           {n:>4}    {draws:>5}      {rate:>5.1f}%    {avg_prob:>5.1f}%    {bias:>+6.1f}%")

    # 按delta绝对值分桶 (平局更容易出现在实力接近的比赛)
    print()
    print(f"  {'|Delta|区间':<14} {'场次':>5} {'实际平局':>6} {'频率':>7} {'模型平局均值':>10}")
    print("  " + "-" * 56)
    delta_buckets = [(0, 5), (5, 10), (10, 15), (15, 20), (20, 50)]
    for lo, hi in delta_buckets:
        bm = [p for p in model_draw_probs if lo <= p["delta"] < hi]
        if not bm:
            continue
        n = len(bm)
        draws = sum(1 for p in bm if p["is_draw"])
        rate = draws / n * 100
        avg_prob = sum(p["draw_prob"] for p in bm) / n
        print(f"  {lo:>2}-{hi:>2}          {n:>4}    {draws:>5}      {rate:>5.1f}%    {avg_prob:>5.1f}%")

    return model_draw_probs, draw_bias


# ═══════════════════════════════════════════════════════════
# Step 7: Edge可靠性分析
# ═══════════════════════════════════════════════════════════

def edge_reliability(bets):
    """edge越大是否真的越容易命中?"""
    print()
    print("=" * 70)
    print("  Edge可靠性分析: 正向edge是否=正向回报?")
    print("=" * 70)

    buckets = [(0, 3), (3, 5), (5, 10), (10, 15), (15, 25)]
    print(f"  {'Edge区间':<14} {'投注':>5} {'命中':>5} {'命中率':>7} {'盈亏':>8} {'ROI':>7}")
    print("  " + "-" * 52)
    for lo, hi in buckets:
        bb = [b for b in bets if lo <= b["edge"] * 100 < hi]
        if not bb:
            continue
        n = len(bb)
        won = sum(1 for b in bb if b["hit"])
        rate = won / n * 100
        pnl = sum(b["pnl"] for b in bb)
        stake = sum(b["stake"] for b in bb)
        roi = pnl / stake * 100 if stake > 0 else 0
        print(f"  {lo:>2}-{hi:>2}%         {n:>4}    {won:>4}     {rate:>5.1f}%    {pnl:>+7.3f}  {roi:>+6.1f}%")

    # 按outcome分
    print()
    print("  按结果类型:")
    for outcome in ["home", "draw", "away"]:
        bb = [b for b in bets if b["outcome_bet"] == outcome]
        if not bb:
            continue
        n = len(bb)
        won = sum(1 for b in bb if b["hit"])
        rate = won / n * 100 if n > 0 else 0
        pnl = sum(b["pnl"] for b in bb)
        stake = sum(b["stake"] for b in bb)
        roi = pnl / stake * 100 if stake > 0 else 0
        avg_edge = sum(b["edge"] for b in bb) / n * 100
        print(f"    {outcome}: {n}笔  命中{won}/{n}={rate:.1f}%  平均edge={avg_edge:+.1f}%  盈亏={pnl:+.3f}  ROI={roi:+.1f}%")


# ═══════════════════════════════════════════════════════════
# 主入口
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    matches = collect_completed_matches()
    print(f"收集到 {len(matches)} 场已完成比赛\n")

    # 回测
    bets, skipped = backtest(matches)
    by_signal, by_outcome, total_pnl, roi = summarize(bets, skipped)

    # 校准
    points = calibration_curve(matches)

    # 强队偏误
    match_records = strong_team_bias(bets, matches)

    # 平局偏误
    model_draw_probs, draw_bias = draw_bias_check(matches)

    # Edge可靠性
    edge_reliability(bets)

    # 问题汇总
    print()
    print("=" * 70)
    print("  诊断结论")
    print("=" * 70)

    issues = []

    # 检查1: 强队过度自信
    high_prob_bets = [b for b in bets if b["model_prob"] >= 0.70 and b["outcome_bet"] in ("home", "away")]
    if high_prob_bets:
        won = sum(1 for b in high_prob_bets if b["hit"])
        actual_rate = won / len(high_prob_bets) * 100
        avg_prob = sum(b["model_prob"] for b in high_prob_bets) / len(high_prob_bets) * 100
        if actual_rate < avg_prob - 5:
            issues.append(f"[FAIL] 强队过度自信: 模型>=70%的投注实际命中{actual_rate:.0f}% vs 预测{avg_prob:.0f}%")
        else:
            issues.append(f"[OK] 强队概率校准良好: 模型>=70%的投注实际命中{actual_rate:.0f}% vs 预测{avg_prob:.0f}%")

    # 检查2: 平局偏误
    if abs(draw_bias) > 3:
        direction = "高估" if draw_bias < 0 else "低估"
        issues.append(f"[FAIL] 平局蓄水池偏误: 模型{direction}平局概率 {abs(draw_bias):.1f}个百分点")
    else:
        issues.append(f"[OK] 平局蓄水池校准良好: 偏差{draw_bias:+.1f}个百分点")

    # 检查3: 整体ROI
    if roi > 5:
        issues.append(f"[OK] 策略盈利: ROI={roi:+.1f}%")
    elif roi > 0:
        issues.append(f"[WARN] 策略微利: ROI={roi:+.1f}%, 扣除真实摩擦成本后可能亏损")
    else:
        issues.append(f"[FAIL] 策略亏损: ROI={roi:+.1f}%")

    # 检查4: Edge质量
    if by_signal.get("★★★", {}).get("pnl", 0) < 0:
        issues.append("[FAIL] ★★★信号不赚钱, 信号评级可能需要重新定义")
    else:
        issues.append("[OK] ★★★信号正向回报")

    for issue in issues:
        print(f"  {issue}")
