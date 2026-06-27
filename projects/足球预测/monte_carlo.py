"""2026世界杯 蒙特卡洛锦标赛模拟器
基于当前模型 (6维评分+有序logit+气候调整+陌生度溢价+状态随机)
模拟剩余比赛: R2未完成+R3全部+淘汰赛, 运行n次迭代统计各队夺冠/晋级概率

使用方式:
  python monte_carlo.py           # 10,000次迭代, 从当前状态开始
  python monte_carlo.py --full    # 从头模拟全部比赛(含R1)
  python monte_carlo.py -n 1000   # 自定义迭代次数
"""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np
import math
from collections import defaultdict
from scoring_model import calc_all_scores, apply_premium, three_way_probs, draw_calibrated_probs, calc_climate_delta

try:
    from betting_prior import get_market_prior, ensemble_probs
    _HAS_MARKET = True
except ImportError:
    _HAS_MARKET = False

MARKET_ALPHA = 0.45  # 市场先验权重

def _blend_with_market(t1, t2, mn, p_win, p_draw, p_loss, delta):
    """混合市场先验概率, 返回 (p_win, p_draw, p_loss)"""
    if not _HAS_MARKET:
        return p_win, p_draw, p_loss
    market = get_market_prior(t1, t2, mn)
    if market is None:
        return p_win, p_draw, p_loss
    # 自适应alpha: 模型自信时降低market权重
    confidence = min(abs(delta) / 18, 1.0)
    adaptive_a = MARKET_ALPHA * (1 - confidence * 0.6)
    return ensemble_probs(market, (p_win, p_draw, p_loss), adaptive_a)
from worldcup2026_data import R1_RESULTS, R2_RESULTS, TEAMS, WEIGHTS, GROUP_DRAW_ORDER

scores = calc_all_scores()
GROUPS = sorted(set(t["group"] for t in TEAMS.values()))

# ============================================================================
# 官方2026世界杯淘汰赛对阵模板 (FIFA公布)
# ============================================================================

# R32: 16场比赛, 按对阵表顺序 (M73-M88)
# spec: ("W","A")=Winner Group A, ("R","B")=Runner-up Group B, ("3","ABCDF")=3rd from eligible groups
R32_TEMPLATE = [
    (("R","A"), ("R","B")),          # M73  idx 0
    (("W","E"), ("3","ABCDF")),      # M74  idx 1
    (("W","F"), ("R","C")),          # M75  idx 2
    (("W","C"), ("R","F")),          # M76  idx 3
    (("W","I"), ("3","CDFGH")),      # M77  idx 4
    (("R","E"), ("R","I")),          # M78  idx 5
    (("W","A"), ("3","CEFHI")),      # M79  idx 6
    (("W","L"), ("3","EHIJK")),      # M80  idx 7
    (("W","D"), ("3","BEFIJ")),      # M81  idx 8
    (("W","G"), ("3","AEHIJ")),      # M82  idx 9
    (("R","K"), ("R","L")),          # M83  idx 10
    (("W","H"), ("R","J")),          # M84  idx 11
    (("W","B"), ("3","EFGIJ")),      # M85  idx 12
    (("W","J"), ("R","H")),          # M86  idx 13
    (("W","K"), ("3","DEIJL")),      # M87  idx 14
    (("R","D"), ("R","G")),          # M88  idx 15
]

# R16: R32 winner pairs (indices into R32 winners list)
# 编号对齐FIFA官方: M89-M96
R16_PAIRS = [
    (1,4), (0,2), (3,5), (6,7),         # M89(M74/M77) M90(M73/M75) M91(M76/M78) M92(M79/M80)
    (10,11), (8,9), (13,15), (12,14),   # M93(M83/M84) M94(M81/M82) M95(M86/M88) M96(M85/M87)
]

# QF: R16 winner pairs (indices into R16 winners list)
QF_PAIRS = [
    (0,1), (4,5), (2,3), (6,7),     # M97-M100
]

# SF: QF winner pairs
SF_PAIRS = [
    (0,1), (2,3),                    # M101-M102
]

# Final: SF winner pair
FINAL_PAIR = (0, 1)


def get_group_teams(group):
    """获取组内4队 (按FIFA官方抽签位序 Pos1-4)"""
    return list(GROUP_DRAW_ORDER[group])


def generate_group_matches(group):
    """生成小组全部6场比赛: [(t1, t2, round_num), ...]
    R1: t[0]-t[1], t[2]-t[3]  → 已完赛
    R2: t[0]-t[2], t[3]-t[1]  → 部分完赛
    R3: t[0]-t[3], t[1]-t[2]  → 未开始
    """
    t = get_group_teams(group)
    return [
        (t[0], t[1], 1), (t[2], t[3], 1),  # R1
        (t[0], t[2], 2), (t[3], t[1], 2),  # R2
        (t[0], t[3], 3), (t[1], t[2], 3),  # R3
    ]


def get_match_result(t1, t2, mn, known_results):
    """检查已知赛果, 返回 (g1, g2) 或 None"""
    for tt1, tt2, g1, g2 in known_results:
        if (tt1 == t1 and tt2 == t2) or (tt1 == t2 and tt2 == t1):
            if tt1 == t1 and tt2 == t2:
                return (g1, g2)
            else:
                return (g2, g1)
    return None


def apply_form(score):
    """比赛状态随机性: 50%好状态(+12%), 50%坏状态(-12%)
    模拟真实足球中球队状态的起伏"""
    return score * 1.12 if np.random.random() < 0.5 else score * 0.88


def compute_param_sigma():
    """每队参数不确定性: 预选赛场次越少, 评分越不可靠
    sigma = BASE / sqrt(P), P为预选赛场次
    东道主 P=6(相当于4场的信息量), 附加赛晋级球队额外+15%噪声

    Returns:
        {team_name: sigma}
    """
    BASE_SIGMA = 10.0  # 基础噪声: 18场队sigma≈2.4, 5场队sigma≈4.5
    HOST_EQUIV_P = 6   # 东道主等价预选赛场次

    sigmas = {}
    for name, team in TEAMS.items():
        q = team.get("qualifying", {})
        if "note" in q and "东道主" in q.get("note", ""):
            p_eff = HOST_EQUIV_P
        else:
            P = q.get("P", 8)
            # 附加赛晋级: 数据噪音更大(对手随机、场次维度不一致)
            note = q.get("note", "")
            p_eff = P * 0.85 if "附加赛" in note else P

        sigma = BASE_SIGMA / math.sqrt(max(p_eff, 3))
        sigmas[name] = round(sigma, 1)

    return sigmas


PARAM_SIGMAS = compute_param_sigma()


def sample_param_noise():
    """每次迭代采样一次参数噪声: {team: noise_added_to_composite}
    噪声独立同分布 N(0, sigma), 代表我们对球队真实实力的不确定性"""
    noise = {}
    for name, sigma in PARAM_SIGMAS.items():
        noise[name] = np.random.normal(0, sigma)
    return noise


def simulate_match(t1, t2, mn, param_noise=None):
    """模拟单场比赛: 用模型概率随机抽样结果
    返回 (g1, g2) — 进球比分 (1-0, 2-2, etc.)
    param_noise: {team: noise} 参数不确定性, None时不应用"""
    s1 = apply_form(scores[t1]['复合分'])
    s2 = apply_form(scores[t2]['复合分'])
    if param_noise:
        s1 += param_noise.get(t1, 0)
        s2 += param_noise.get(t2, 0)
    p1 = apply_premium(t1, mn, scores[t2]['复合分'])
    p2 = apply_premium(t2, mn, scores[t1]['复合分'])
    cl = calc_climate_delta(t1, t2, mn, "group")

    delta = (s1 + p1) - (s2 + p2) + cl
    p_win, p_draw, p_loss = draw_calibrated_probs(delta, scores[t1]['防守韧性'], scores[t2]['防守韧性'], mn)
    p_win, p_draw, p_loss = _blend_with_market(t1, t2, mn, p_win, p_draw, p_loss, delta)

    outcome = np.random.choice(["home", "draw", "away"], p=[p_win, p_draw, p_loss])

    base_goals = 1.25
    if outcome == "home":
        g1 = np.random.poisson(base_goals + 0.6 + delta * 0.02)
        g2 = np.random.poisson(base_goals - 0.3 - delta * 0.01)
    elif outcome == "away":
        g1 = np.random.poisson(base_goals - 0.3 + delta * 0.01)
        g2 = np.random.poisson(base_goals + 0.6 - delta * 0.02)
    else:
        g = np.random.poisson(base_goals)
        g1 = g2 = max(0, g)

    g1, g2 = max(0, g1), max(0, g2)
    if outcome == "draw" and g1 == g2:
        if np.random.random() < 0.3:
            g1 = g2 = np.random.choice([1, 1, 2])
    return (g1, g2)


def simulate_group_stage(full_sim=False, param_noise=None):
    """模拟全部小组赛, 使用已知赛果+模拟未知比赛
    full_sim=True: 从头模拟全部比赛(含R1)
    param_noise: {team: noise} 参数不确定性
    返回 standings: {group: [(team, pts, gf, ga, gd), ...]} 排序
    """
    all_known_r1 = []
    if not full_sim:
        for g, matches in R1_RESULTS.items():
            all_known_r1.extend([(t1, t2, g1, g2) for t1, t2, g1, g2 in matches])
    all_known_r2 = []
    if not full_sim:
        for g, matches in R2_RESULTS.items():
            all_known_r2.extend([(t1, t2, g1, g2) for t1, t2, g1, g2 in matches])

    group_records = {}

    for group in GROUPS:
        matches = generate_group_matches(group)
        records = {t: {"pts": 0, "gf": 0, "ga": 0} for t in get_group_teams(group)}

        for t1, t2, mn in matches:
            if mn == 1:
                result = get_match_result(t1, t2, mn, all_known_r1)
            elif mn == 2:
                result = get_match_result(t1, t2, mn, all_known_r2)
            else:
                result = None

            if result is None:
                result = simulate_match(t1, t2, mn, param_noise)

            g1, g2 = result
            records[t1]["gf"] += g1
            records[t1]["ga"] += g2
            records[t2]["gf"] += g2
            records[t2]["ga"] += g1

            if g1 > g2:
                records[t1]["pts"] += 3
            elif g1 < g2:
                records[t2]["pts"] += 3
            else:
                records[t1]["pts"] += 1
                records[t2]["pts"] += 1

        standings = []
        for team, rec in records.items():
            gd = rec["gf"] - rec["ga"]
            standings.append((team, rec["pts"], rec["gf"], rec["ga"], gd))
        standings.sort(key=lambda x: (x[1], x[4], x[2], np.random.random()), reverse=True)
        group_records[group] = standings

    return group_records


def select_third_place(group_records):
    """从12个小组第3中选出成绩最好的8队
    返回 {team_name: group_letter}"""
    thirds = []
    for group, standings in group_records.items():
        team, pts, gf, ga, gd = standings[2]
        thirds.append((team, pts, gd, gf, group))

    thirds.sort(key=lambda x: (x[1], x[2], x[3], np.random.random()), reverse=True)
    return {t[0]: t[4] for t in thirds[:8]}


def build_knockout_bracket(group_records, third_place_map):
    """按官方FIFA对阵模板构建R32对阵
    third_place_map: {team_name: group_letter}
    返回 r32_matches: [(t1, t2), ...] 16场按官方顺序
    """
    # 构建位置→球队映射
    group_winners = {}   # "A" → team_name
    group_runners = {}   # "A" → team_name
    for group, standings in group_records.items():
        group_winners[group] = standings[0][0]
        group_runners[group] = standings[1][0]

    # 分配第三名到8个slot
    third_slots = assign_third_slots(third_place_map, group_winners, group_runners)

    r32 = []
    for spec1, spec2 in R32_TEMPLATE:
        t1 = resolve_spec(spec1, group_winners, group_runners, third_slots)
        t2 = resolve_spec(spec2, group_winners, group_runners, third_slots)
        r32.append((t1, t2))

    return r32


def resolve_spec(spec, group_winners, group_runners, third_slots):
    """解析对阵规格: ("W","A") → 具体队名"""
    typ, val = spec
    if typ == "W":
        return group_winners[val]
    elif typ == "R":
        return group_runners[val]
    elif typ == "3":
        return third_slots[val]


def assign_third_slots(third_place_map, group_winners, group_runners):
    """将8支晋级第3名分配到8个slot (MRV约束满足)
    约束: slot允许的小组列表 + 不能与对手同组

    返回 {"ABCDF": team_name, ...}
    """
    third_teams = list(third_place_map.items())  # [(team, group), ...]
    third_teams.sort(key=lambda x: -scores[x[0]]['复合分'])

    # 8个唯一slot key
    slot_keys = []
    for spec1, spec2 in R32_TEMPLATE:
        for spec in (spec1, spec2):
            if spec[0] == "3" and spec[1] not in slot_keys:
                slot_keys.append(spec[1])

    eligible_map = {k: set(k) for k in slot_keys}

    # 每个slot的对手组
    opp_group = {}
    for spec1, spec2 in R32_TEMPLATE:
        for i, spec in enumerate((spec1, spec2)):
            if spec[0] == "3":
                opp_spec = spec2 if i == 0 else spec1
                opp_group[spec[1]] = opp_spec[1]

    assigned = {}
    used = set()
    remaining_slots = set(slot_keys)

    # MRV迭代: 每次选候选最少的slot
    safety = 0
    while remaining_slots and safety < 20:
        safety += 1
        best_slot = None
        best_candidates = []
        best_count = 999

        for sk in remaining_slots:
            candidates = []
            for team, tg in third_teams:
                if team in used:
                    continue
                if tg not in eligible_map[sk]:
                    continue
                if tg == opp_group.get(sk, ""):
                    continue
                candidates.append(team)
            if len(candidates) < best_count:
                best_count = len(candidates)
                best_slot = sk
                best_candidates = candidates

        if best_count == 0:
            # 无严格解: 放宽同组约束
            found = False
            for sk in remaining_slots:
                candidates = []
                for team, tg in third_teams:
                    if team in used:
                        continue
                    if tg in eligible_map[sk]:
                        candidates.append(team)
                if candidates:
                    assigned[sk] = candidates[0]
                    used.add(candidates[0])
                    remaining_slots.remove(sk)
                    found = True
                    break
            if not found:
                # 最终回退: 忽略所有约束
                for sk in remaining_slots:
                    for team, tg in third_teams:
                        if team not in used:
                            assigned[sk] = team
                            used.add(team)
                            remaining_slots.remove(sk)
                            break
                    if sk not in remaining_slots:
                        break
        else:
            assigned[best_slot] = best_candidates[0]
            used.add(best_candidates[0])
            remaining_slots.remove(best_slot)

    return assigned


def simulate_knockout_match(t1, t2, mn, is_third_place=False, param_noise=None):
    """模拟单场淘汰赛, 允许加时点球
    param_noise: {team: noise} 参数不确定性, None时不应用"""
    s1 = apply_form(scores[t1]['复合分'])
    s2 = apply_form(scores[t2]['复合分'])
    if param_noise:
        s1 += param_noise.get(t1, 0)
        s2 += param_noise.get(t2, 0)
    cl = calc_climate_delta(t1, t2, mn, "ko")

    delta = (s1 + apply_premium(t1, mn, scores[t2]['复合分'])) - (s2 + apply_premium(t2, mn, scores[t1]['复合分'])) + cl
    p_win, p_draw, p_loss = draw_calibrated_probs(delta, scores[t1]['防守韧性'], scores[t2]['防守韧性'], mn)
    p_win, p_draw, p_loss = _blend_with_market(t1, t2, mn, p_win, p_draw, p_loss, delta)

    # 淘汰赛平局概率略高
    p_draw_adj = p_draw * 1.15
    total = p_win + p_draw_adj + p_loss
    p_win, p_draw_adj, p_loss = p_win / total, p_draw_adj / total, p_loss / total

    outcome = np.random.choice(["home", "draw", "away"], p=[p_win, p_draw_adj, p_loss])

    if outcome == "draw":
        return t1 if np.random.random() < 0.5 else t2
    elif outcome == "home":
        return t1
    else:
        return t2


def simulate_knockout_bracket(r32_matches, param_noise=None):
    """按官方对阵树模拟淘汰赛: R32 → R16 → QF → SF → Final
    r32_matches: 16场R32对阵 (按官方顺序)
    param_noise: {team: noise} 参数不确定性
    返回 detailed results dict
    """
    results = {"R32": [], "R16": [], "QF": [], "SF": [], "Final": None, "3rd": None}

    # R32 — 16场
    r32_winners = []
    for idx, (t1, t2) in enumerate(r32_matches):
        winner = simulate_knockout_match(t1, t2, 4, param_noise=param_noise)
        loser = t2 if winner == t1 else t1
        results["R32"].append({"winner": winner, "loser": loser})
        r32_winners.append(winner)

    # R16 — 按R16_PAIRS配对
    r16_winners = []
    for a, b in R16_PAIRS:
        winner = simulate_knockout_match(r32_winners[a], r32_winners[b], 5, param_noise=param_noise)
        loser = r32_winners[b] if winner == r32_winners[a] else r32_winners[a]
        results["R16"].append({"winner": winner, "loser": loser})
        r16_winners.append(winner)

    # QF
    qf_winners = []
    for a, b in QF_PAIRS:
        winner = simulate_knockout_match(r16_winners[a], r16_winners[b], 6, param_noise=param_noise)
        loser = r16_winners[b] if winner == r16_winners[a] else r16_winners[a]
        results["QF"].append({"winner": winner, "loser": loser})
        qf_winners.append(winner)

    # SF
    sf_winners = []
    sf_losers = []
    for a, b in SF_PAIRS:
        winner = simulate_knockout_match(qf_winners[a], qf_winners[b], 7, param_noise=param_noise)
        loser = qf_winners[b] if winner == qf_winners[a] else qf_winners[a]
        results["SF"].append({"winner": winner, "loser": loser})
        sf_winners.append(winner)
        sf_losers.append(loser)

    # Final
    champion = simulate_knockout_match(sf_winners[0], sf_winners[1], 8, param_noise=param_noise)
    runner_up = sf_winners[1] if champion == sf_winners[0] else sf_winners[0]
    results["Final"] = {"winner": champion, "loser": runner_up}

    # 3rd place
    t3_winner = simulate_knockout_match(sf_losers[0], sf_losers[1], 9, is_third_place=True, param_noise=param_noise)
    results["3rd"] = t3_winner

    return results


if __name__ == "__main__":
    args = sys.argv[1:]
    n_iter = 10000
    full_sim = False

    if "--full" in args:
        full_sim = True
        print("模式: 全量模拟 (含R1)")
    else:
        print("模式: 从当前状态模拟 (R1+R2已知赛果锁定)")

    use_param_uncertainty = "--no-param-uncertainty" not in args
    for i, a in enumerate(args):
        if a == "-n" and i + 1 < len(args):
            n_iter = int(args[i + 1])

    print(f"迭代次数: {n_iter:,}")
    if use_param_uncertainty:
        print(f"参数不确定性: ON (预选赛场次越少噪声越大)")
    else:
        print(f"参数不确定性: OFF")
    print(f"模型: 6维加权 c=5.0 s=3.5 + P2气候 + P1心理 + 状态随机(±12%)")
    print(f"赛制: FIFA官方2026世界杯对阵模板 (M73-M88 R32 → M89-M96 R16 → M101-M102 Final)")

    w = [f"{v:.0%}" for v in WEIGHTS.values()]
    print(f"权重: {w}")
    print()

    # 显示当前小组形势
    print("=" * 80)
    print("当前小组形势 (R1完赛 + R2部分完赛)")
    print("=" * 80)
    for group in GROUPS:
        teams = get_group_teams(group)
        print(f"\nGroup {group}: {' | '.join(teams)}")
        r1_matches = R1_RESULTS.get(group, [])
        r2_matches = R2_RESULTS.get(group, [])
        for t1, t2, g1, g2 in r1_matches:
            print(f"  R1: {t1} {g1}-{g2} {t2}")
        for t1, t2, g1, g2 in r2_matches:
            print(f"  R2: {t1} {g1}-{g2} {t2}")

    print(f"\n{'=' * 80}")
    print(f"启动蒙特卡洛模拟 ({n_iter:,}次)...")
    print(f"{'=' * 80}")

    np.random.seed(42)

    detailed_stats = defaultdict(lambda: {
        "r32": 0, "r16": 0, "qf": 0, "sf": 0, "final": 0, "champion": 0,
    })

    for i in range(n_iter):
        if (i + 1) % 2000 == 0:
            print(f"  ... {i + 1:,}/{n_iter:,}")

        param_noise = sample_param_noise() if use_param_uncertainty else None

        group_records = simulate_group_stage(full_sim, param_noise)
        third_place_map = select_third_place(group_records)
        third_place_set = set(third_place_map.keys())
        r32 = build_knockout_bracket(group_records, third_place_map)

        # Track qualifiers
        for group, standings in group_records.items():
            detailed_stats[standings[0][0]]["r32"] += 1
            detailed_stats[standings[1][0]]["r32"] += 1
            team3 = standings[2][0]
            if team3 in third_place_set:
                detailed_stats[team3]["r32"] += 1

        result = simulate_knockout_bracket(r32, param_noise)

        # Track each round
        for match in result["R32"]:
            detailed_stats[match["winner"]]["r16"] += 1
        for match in result["R16"]:
            detailed_stats[match["winner"]]["qf"] += 1
        for match in result["QF"]:
            detailed_stats[match["winner"]]["sf"] += 1
        for match in result["SF"]:
            detailed_stats[match["winner"]]["final"] += 1
        detailed_stats[result["Final"]["winner"]]["champion"] += 1

    # 输出结果
    print(f"\n{'=' * 80}")
    print(f"模拟结果 ({n_iter:,}次迭代)")
    print(f"{'=' * 80}")

    ranked = []
    for team in TEAMS:
        s = detailed_stats.get(team, {})
        if s.get("r32", 0) > 0:
            ranked.append((
                team,
                s.get("r32", 0) / n_iter * 100,
                s.get("r16", 0) / n_iter * 100,
                s.get("qf", 0) / n_iter * 100,
                s.get("sf", 0) / n_iter * 100,
                s.get("final", 0) / n_iter * 100,
                s.get("champion", 0) / n_iter * 100,
                scores[team]['复合分'],
                scores[team]['group'],
            ))

    ranked.sort(key=lambda x: x[6], reverse=True)

    print(f"\n{'Team':<12} {'Comp':>6} {'Grp':>4} {'→R32':>7} {'→R16':>7} {'→QF':>7} {'→SF':>7} {'→Final':>8} {'🏆':>7}")
    print("-" * 80)

    for team, r32, r16, qf, sf, fin, champ, comp, grp in ranked[:24]:
        print(f"{team:<12} {comp:>6.1f} {grp:>4} {r32:>6.1f}% {r16:>6.1f}% {qf:>6.1f}% {sf:>6.1f}% {fin:>7.1f}% {champ:>6.1f}%")

    # 夺冠概率 Top 10
    print(f"\n--- 夺冠概率 Top 10 ---")
    for team, _, _, _, _, _, champ, comp, grp in ranked[:10]:
        print(f"  {team:<12} (Grp {grp}, comp={comp:.1f}): {champ:.1f}%")

    # 各组出线概率
    print(f"\n--- 各组出线概率 (→R32) ---")
    for group in GROUPS:
        g = [(t, r32) for t, r32, _, _, _, _, _, _, _ in ranked if scores[t]['group'] == group]
        if g:
            print(f"  Group {group}: " + " | ".join(f"{t} {r:.1f}%" for t, r in g))

    # 组内晋级分布 (第1/第2/第3晋级)
    print(f"\n--- 小组第1概率 ---")
    for group in GROUPS:
        first_team = max(
            [t for t in TEAMS if TEAMS[t]['group'] == group],
            key=lambda t: detailed_stats.get(t, {}).get('r32', 0)
        )
        count = detailed_stats.get(first_team, {}).get('r32', 0)
        print(f"  Group {group}: {first_team} ({count/n_iter*100:.1f}%)")

    # 参数不确定性报告
    if use_param_uncertainty:
        print(f"\n{'=' * 80}")
        print("参数不确定性 (Param σ)")
        print(f"{'=' * 80}")
        print("sigma = 10/sqrt(P): composite score += N(0,sigma) each iteration")
        print("larger sigma = less reliable rating = more dispersed probabilities")
        print()
        print(f"{'Team':<12} {'σ':>5} {'Qual':>6} {'Note'}")
        print("-" * 50)

        # 按σ从大到小排列, 显示极端案例
        sigma_items = sorted(PARAM_SIGMAS.items(), key=lambda x: -x[1])
        for name, sigma in sigma_items[:10]:
            team = TEAMS.get(name, {})
            q = team.get("qualifying", {})
            p = q.get("P", "host")
            note = q.get("note", "")
            if "东道主" in note:
                p_str = "host"
            elif "附加赛" in str(note):
                p_str = f"{p}*"
            else:
                p_str = str(p)
            print(f"{name:<12} {sigma:>5.1f}  P={p_str:<4} {note[:30] if note else ''}")

        print("..." )
        # 最小σ (最可靠)
        for name, sigma in sigma_items[-5:]:
            team = TEAMS.get(name, {})
            q = team.get("qualifying", {})
            p = q.get("P", "host")
            print(f"{name:<12} {sigma:>5.1f}  P={p:<4}")

        # 关键球队不确定性对夺冠概率的影响
        print(f"\n--- 参数不确定性对 Top 8 夺冠概率的冲击 ---")
        print(f"{'Team':<12} {'champ%':>8} {'comp±σ':>12}")
        print("-" * 36)
        for team, _, _, _, _, _, champ, comp, _ in ranked[:8]:
            sigma = PARAM_SIGMAS.get(team, 0)
            print(f"{team:<12} {champ:>7.1f}%  {comp:>5.1f} ±{sigma:>4.1f}")

    print(f"\nDone. ({n_iter:,} iterations)")
