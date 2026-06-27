"""比赛背景分析: 小组积分/战意/伤停/阵容调整

三层信息来源:
1. 完全自动: 小组积分→出线形势→战意分类 (基于已有R1+R2赛果)
2. 半自动: 关键伤停名单 (injury_watch.json, 通过WebSearch定期更新)
3. 手动确认: 首发阵容 (赛前1小时公布, 需人工确认)

调整逻辑:
- 已出线+可轮换 → 球队实力×0.85 (轮换风险)
- 已出局 → 球队实力×0.80 (缺乏战意)
- 必须赢 → 球队实力×1.00 (全主力, 基准)
- 核心球员缺席 → 实力分-5~15 (取决于球员重要性)
"""

import json
import os
from worldcup2026_data import R1_RESULTS, R2_RESULTS, R3_RESULTS, TEAMS, GROUP_DRAW_ORDER

INJURY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "injury_watch.json")

# ═══════════════════════════════════════════════════════════
# Part 1: 小组积分计算
# ═══════════════════════════════════════════════════════════

def build_standings():
    """从R1+R2赛果计算12组积分榜

    Returns:
        {group: [{team, P, W, D, L, GF, GA, GD, pts, played}, ...], 按积分/GD排序}
    """
    # 初始化
    standings = {}
    for group, teams in GROUP_DRAW_ORDER.items():
        standings[group] = {}
        for team in teams:
            standings[group][team] = {"P": 0, "W": 0, "D": 0, "L": 0,
                                       "GF": 0, "GA": 0, "GD": 0, "pts": 0}

    # 填入赛果
    for label, results in [("R1", R1_RESULTS), ("R2", R2_RESULTS), ("R3", R3_RESULTS)]:
        for group, matches in results.items():
            for t1, t2, g1, g2 in matches:
                if group not in standings:
                    continue
                for team, gf, ga in [(t1, g1, g2), (t2, g2, g1)]:
                    if team not in standings[group]:
                        continue
                    s = standings[group][team]
                    s["P"] += 1
                    s["GF"] += gf
                    s["GA"] += ga
                    if gf > ga:
                        s["W"] += 1
                        s["pts"] += 3
                    elif gf == ga:
                        s["D"] += 1
                        s["pts"] += 1
                    else:
                        s["L"] += 1

    # 算GD, 排位
    result = {}
    for group, teams in standings.items():
        for t, s in teams.items():
            s["GD"] = s["GF"] - s["GA"]
            s["played"] = s["P"]
        sorted_teams = sorted(teams.items(),
                             key=lambda x: (-x[1]["pts"], -x[1]["GD"], -x[1]["GF"]))
        result[group] = [{"team": t, **s} for t, s in sorted_teams]

    return result


# ═══════════════════════════════════════════════════════════
# Part 2: 战意分类
# ═══════════════════════════════════════════════════════════

def classify_motivation(team_name, standings, match_number):
    """判断一场比赛中某队的战意等级

    R1(第1场): 所有队都是"正常", 战意无差异
    R2(第2场): 大部分正常, 极少情况已确定出线/出局
    R3(第3场): 战意差异最大 — 已出线轮换 vs 生死战 vs 荣誉战

    返回:
        "MUST_WIN"    — 必须赢才能出线
        "CAN_CLINCH"  — 赢球可确保出线
        "NORMAL"      — 正常出战, 无特殊情况
        "QUALIFIED"   — 已确保出线, 可能轮换
        "ELIMINATED"  — 已出局, 战意存疑
    """
    if match_number not in (2, 3):
        return "NORMAL"

    group = TEAMS.get(team_name, {}).get("group")
    if not group:
        return "NORMAL"

    group_table = standings.get(group, [])
    if len(group_table) < 4:
        return "NORMAL"

    # 找到该队在积分榜的位置
    team_pos = None
    for i, row in enumerate(group_table):
        if row["team"] == team_name:
            team_pos = i
            break
    if team_pos is None:
        return "NORMAL"

    pts = group_table[team_pos]["pts"]
    played = group_table[team_pos]["played"]
    gd = group_table[team_pos]["GD"]

    # 同组其他三队
    others = [row for row in group_table if row["team"] != team_name]

    if match_number == 2:
        # R2: 基本正常, 除非极端情况
        # 第1的队R2赢球可能提前出线 (如果其他结果配合), 但通常R2后才知道
        return "NORMAL"

    elif match_number == 3:
        # R3: 复杂战意计算
        # 48队赛制: 小组前2 + 8/12最佳第3 → 32强
        # ELIMINATED = 数学上不可能晋级 (既追不上第2, 第3出线也无望)
        if len(others) < 2:
            return "NORMAL"

        max_pts = pts + 3  # 赢球后的积分

        # 已确保出线: 积分已无法被第3名超越
        third_max_pts = others[1]["pts"] + 3  # 第3名目前积分+赢球
        if pts > third_max_pts:
            return "QUALIFIED"

        # 确保第1且积分>第2最大可能+1
        if team_pos == 0:
            second_max_pts = others[0]["pts"] + 3
            if pts > second_max_pts:
                return "QUALIFIED"

        # 能否追上前2?
        second_pts = others[0]["pts"] if team_pos <= 1 else others[1]["pts"]
        can_reach_top2 = max_pts > second_pts

        # 能否以第3名出线? (12选8, 通常4分+尚可GD就够, 3分需运气)
        # 保守估计: max_pts >= 4 视为有第3出线希望
        can_qualify_third = max_pts >= 4

        # 已出局: 追不上第2 AND 第3出线也无望 (max_pts < 3 → 基本淘汰)
        if not can_reach_top2 and max_pts < 3:
            return "ELIMINATED"

        # 必须赢: 输球=出局, 赢球=有希望(前2或第3)
        if team_pos >= 2 and can_reach_top2:
            return "MUST_WIN"
        if team_pos == 2 and not can_reach_top2 and can_qualify_third:
            # 追不上第2, 但赢球有望争最佳第3
            return "MUST_WIN"

        # 可以锁定: 赢球稳出线 (确保前2)
        if team_pos <= 1 and max_pts > others[1]["pts"] + 3:
            return "CAN_CLINCH"

        return "NORMAL"

    return "NORMAL"


# ═══════════════════════════════════════════════════════════
# Part 2.5: R32淘汰赛路径 (出线后对手强度 → 战意影响)
# ═══════════════════════════════════════════════════════════

# 基于FIFA官方R32对阵表 (monte_carlo.py R32_TEMPLATE)
# {group: {position: (opponent_spec, match_desc)}}
# position: 1=winner, 2=runner-up, 3=third-place
# opponent_spec: ("W","X")=group X winner, ("R","X")=runner-up, ("3","...")=3rd
R32_PATH = {
    "A": {1: (("3", "CEFHI"), "3rd(CEFHI)"), 2: (("R", "B"), "R-B")},
    "B": {1: (("3", "EFGIJ"), "3rd(EFGIJ)"), 2: (("R", "A"), "R-A")},
    "C": {1: (("R", "F"), "R-F"),           2: (("W", "F"), "W-F")},
    "D": {1: (("3", "BEFIJ"), "3rd(BEFIJ)"), 2: (("R", "G"), "R-G")},
    "E": {1: (("3", "ABCDF"), "3rd(ABCDF)"), 2: (("R", "I"), "R-I")},
    "F": {1: (("R", "C"), "R-C"),           2: (("W", "C"), "W-C")},
    "G": {1: (("3", "AEHIJ"), "3rd(AEHIJ)"), 2: (("R", "D"), "R-D")},
    "H": {1: (("R", "J"), "R-J"),           2: (("W", "J"), "W-J")},
    "I": {1: (("3", "CDFGH"), "3rd(CDFGH)"), 2: (("R", "E"), "R-E")},
    "J": {1: (("R", "H"), "R-H"),           2: (("W", "H"), "W-H")},
    "K": {1: (("3", "DEIJL"), "3rd(DEIJL)"), 2: (("R", "L"), "R-L")},
    "L": {1: (("3", "EHIJK"), "3rd(EHIJK)"), 2: (("R", "K"), "R-K")},
}

# 已知的R32锁定对阵 (基于已完赛的R3赛果): (home, away)
CONFIRMED_R32 = {
    # Cape Verde(H2) vs Argentina(J1) — confirmed
    ("佛得角", "阿根廷"),
    # Paraguay(R-D or similar) vs Germany — confirmed from search results
    ("巴拉圭", "德国"),
    # Australia vs Egypt — confirmed
    ("澳大利亚", "埃及"),
}

# 3rd place slot → R32 opponent group winner
# From R32_TEMPLATE: each 3rd("XYZ") slot faces a specific group winner
THIRD_SLOT_OPPONENT = {
    "CEFHI": "A",   # 3rd(C/E/F/H/I) faces W-A
    "EFGIJ": "B",   # 3rd(E/F/G/I/J) faces W-B
    "BEFIJ": "D",   # 3rd(B/E/F/I/J) faces W-D
    "ABCDF": "E",   # 3rd(A/B/C/D/F) faces W-E
    "AEHIJ": "G",   # 3rd(A/E/H/I/J) faces W-G
    "CDFGH": "I",   # 3rd(C/D/F/G/H) faces W-I
    "DEIJL": "K",   # 3rd(D/E/I/J/L) faces W-K
    "EHIJK": "L",   # 3rd(E/H/I/J/K) faces W-L
}


def _get_third_place_path_strength(team, group, standings, scores):
    """Estimate R32 opponent if `team` qualifies from `group` as 3rd place.

    A 3rd place team goes to one of 8 slots, each facing a specific group winner.
    The exact slot depends on constraint satisfaction (MRV), so we average all
    possible opponents.

    Returns:
        (opponent_desc, avg_strength, is_certain)
        opponent_desc=None if can't determine
    """
    if scores is None:
        from scoring_model import calc_all_scores
        scores = calc_all_scores()

    # Find eligible 3rd place slots for this group
    eligible_slots = [slot for slot in THIRD_SLOT_OPPONENT if group in slot]
    if not eligible_slots:
        return (None, 0, False)

    # Map slots to opponent group winners and get their strength
    opp_strengths = []
    opp_names = []
    for slot in eligible_slots:
        opp_group = THIRD_SLOT_OPPONENT[slot]
        og_table = standings.get(opp_group, [])
        if og_table:
            winner = og_table[0]["team"]
            sc = scores.get(winner, {}).get("复合分", 50)
            opp_strengths.append(sc)
            opp_names.append(f"W-{opp_group}({winner})")

    if not opp_strengths:
        return (None, 0, False)

    avg_strength = sum(opp_strengths) / len(opp_strengths)
    desc = f"3rd→{', '.join(opp_names[:3])}" + (
        f" +{len(opp_names)-3}组" if len(opp_names) > 3 else "")
    return (desc, round(avg_strength, 1), False)


def _resolve_path_opponent(spec, standings, scores=None):
    """解析R32对手: spec → (队名, 复合分, is_certain)

    spec类型:
      ("W","X") → Group X的第1名
      ("R","X") → Group X的第2名
      ("3","...") → 3rd-place, 确定但对手未定

    Returns:
      (opponent_name, composite_score, is_certain)
      opponent_name=None → 未确定
    """
    if scores is None:
        from scoring_model import calc_all_scores
        scores = calc_all_scores()

    kind, grp = spec

    if kind == "W":
        group_table = standings.get(grp, [])
        if not group_table:
            return (None, 0, False)
        team = group_table[0]["team"]
        sc = scores.get(team, {}).get("复合分", 50)
        return (team, sc, True)
    elif kind == "R":
        group_table = standings.get(grp, [])
        if not group_table:
            return (None, 0, False)
        team = group_table[1]["team"]
        sc = scores.get(team, {}).get("复合分", 50)
        return (team, sc, True)
    elif kind == "3":
        # 第3名: 对手来自eligible groups的8/12选1, 无法确定具体队伍
        # 用eligible groups中第3名的平均复合分做粗略估计
        # Note: grp here is the slot key string (e.g. "DEIJL"), not a group name
        eligible = list(grp)
        third_scores = []
        for g in eligible:
            tbl = standings.get(g, [])
            if len(tbl) >= 3:
                t = tbl[2]["team"]
                sc = scores.get(t, {}).get("复合分", 50)
                third_scores.append(sc)
        if third_scores:
            avg = sum(third_scores) / len(third_scores)
            return ("3rd-place pool", round(avg, 1), False)
        return (None, 0, False)
    return (None, 0, False)


def _classify_bracket_motivation(team, standings, match_number, scores=None):
    """分析淘汰赛路径对球队战意的影响。

    核心问题: 球队会不会因为R32对手强弱而"不想赢"?

    仅对R3生效。比较:
      - 赢球后的排名 → R32对手
      - 输球/平球后的排名 → R32对手
    如果更差排名对应更弱对手 → 标记"可能策略性放弃"。

    Returns:
      (adj_factor, note_string)
      adj_factor: 1.0=无影响, <1=负面(可能不想赢), >1=正面(动力增强)
      note_string: 人话说明, 无影响时为空
    """
    if match_number != 3:
        return 1.0, ""

    group = TEAMS.get(team, {}).get("group")
    if not group:
        return 1.0, ""

    group_table = standings.get(group, [])
    if len(group_table) < 4:
        return 1.0, ""

    # 球队当前排名和积分
    team_pos = None
    team_pts = 0
    for i, row in enumerate(group_table):
        if row["team"] == team:
            team_pos = i
            team_pts = row["pts"]
            break
    if team_pos is None:
        return 1.0, ""

    # Only evaluate if the team can realistically change position
    # (top-2 or close to it)
    if team_pos >= 3 and team_pts + 3 < group_table[1]["pts"]:
        return 1.0, ""  # can't advance regardless

    # Simulate: 赢球 → best possible position, 输球 → worst possible position
    # For each scenario, what's the R32 opponent?

    path_info = R32_PATH.get(group, {})
    if not path_info:
        return 1.0, ""

    # Determine "better" and "worse" outcomes
    # Win → move up at least 1 position
    # Loss → may drop 1 position, but position 3 (index 2) is the last qualifying spot
    # Position 4 means elimination, handled by classify_motivation
    better_pos = max(0, team_pos - 1)  # win scenario
    worse_pos = min(2, team_pos + 1)   # loss scenario: cap at position 3

    if better_pos == worse_pos:
        return 1.0, ""

    better_spec = path_info.get(better_pos + 1)  # position is 1-indexed
    worse_spec = path_info.get(worse_pos + 1)

    # If neither spec is available, can't compare
    if not better_spec and not worse_spec:
        return 1.0, ""

    # Resolve better position opponent (may be position 3 for teams currently 3rd)
    if better_spec:
        better_opp, better_strength, better_certain = _resolve_path_opponent(
            better_spec[0], standings)
    else:
        better_opp, better_strength, better_certain = _get_third_place_path_strength(
            team, group, standings, scores)

    # Resolve worse position opponent (may be position 3 for teams currently 2nd)
    if worse_spec:
        worse_opp, worse_strength, worse_certain = _resolve_path_opponent(
            worse_spec[0], standings)
    else:
        worse_opp, worse_strength, worse_certain = _get_third_place_path_strength(
            team, group, standings, scores)

    if better_opp is None or worse_opp is None:
        return 1.0, ""

    # Compare: is losing actually better?
    strength_gap = better_strength - worse_strength
    abs_gap = abs(strength_gap)
    # positive gap = better position means harder opponent (bad incentive)
    # negative gap = better position means easier opponent (good incentive)
    confidence = (1 if better_certain else 0) + (1 if worse_certain else 0)
    # 2 = both certain, 1 = one certain, 0 = both estimated

    if abs_gap > 15 and confidence >= 1:
        # Very large gap with some certainty → strong adjustment
        if strength_gap > 0:
            return 0.90, (f"淘汰赛路径: {better_pos+1}位→打{better_opp}"
                          f"({better_strength:.0f}分,强), {worse_pos+1}位→打{worse_opp}"
                          f"({worse_strength:.0f}分,弱), 可能策略性选择(对手差距≥15分)")
        else:
            return 1.05, (f"淘汰赛路径: {better_pos+1}位→打{better_opp}"
                          f"({better_strength:.0f}分,弱), {worse_pos+1}位→打{worse_opp}"
                          f"({worse_strength:.0f}分,强), 赢球动力极强(对手差距≥15分)")
    elif abs_gap > 8 and confidence >= 2:
        # Both paths certain, strong adjustment
        if strength_gap > 0:
            return 0.88, (f"淘汰赛路径: {better_pos+1}位→打{better_opp}"
                          f"({better_strength:.0f}分,强), {worse_pos+1}位→打{worse_opp}"
                          f"({worse_strength:.0f}分,弱), 可能策略性选择")
        else:
            return 1.06, (f"淘汰赛路径: {better_pos+1}位→打{better_opp}"
                          f"({better_strength:.0f}分,弱), {worse_pos+1}位→打{worse_opp}"
                          f"({worse_strength:.0f}分,强), 赢球动力极强")
    elif abs_gap > 8 and confidence >= 1:
        # Large gap with partial certainty
        if strength_gap > 0:
            return 0.92, (f"淘汰赛路径: {better_pos+1}位→打{better_opp}"
                          f"({better_strength:.0f}分,强), {worse_pos+1}位→打{worse_opp}"
                          f"({worse_strength:.0f}分,弱), 可能策略性选择(路径未锁定)")
        else:
            return 1.04, (f"淘汰赛路径: {better_pos+1}位→打{better_opp}"
                          f"({better_strength:.0f}分,弱), {worse_pos+1}位→打{worse_opp}"
                          f"({worse_strength:.0f}分,强), 赢球动力强(路径未锁定)")
    elif abs_gap > 5:
        # Moderate gap
        if strength_gap > 0:
            return 0.94, (f"淘汰赛路径: {better_pos+1}位→打{better_opp}"
                          f"({better_strength:.0f}分), {worse_pos+1}位→打{worse_opp}"
                          f"({worse_strength:.0f}分)")
        else:
            return 1.03, (f"淘汰赛路径: {better_pos+1}位→打{better_opp}"
                          f"({better_strength:.0f}分), {worse_pos+1}位→打{worse_opp}"
                          f"({worse_strength:.0f}分)")

    return 1.0, ""


# ═══════════════════════════════════════════════════════════
# Part 3: 伤停管理
# ═══════════════════════════════════════════════════════════

def load_injuries():
    """加载伤停名单"""
    if os.path.exists(INJURY_FILE):
        with open(INJURY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_injuries(data):
    with open(INJURY_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_team_absences(team_name):
    """获取某队当前关键缺席球员

    Returns:
        [{"player": "Kevin De Bruyne", "status": "injured", "importance": "core",
          "source": "ESPN", "updated": "2026-06-21"}, ...]
    """
    injuries = load_injuries()
    return injuries.get(team_name, [])


def get_absence_penalty(team_name):
    """计算缺席对球队实力的扣分

    核心球员缺席: -10~-15
    主力缺席: -5~-8
    轮换球员缺席: 0~-3

    Returns:
        penalty (0-20), detail string
    """
    absences = get_team_absences(team_name)
    if not absences:
        return 0, ""

    total_penalty = 0
    details = []
    for a in absences:
        imp = a.get("importance", "starter")
        if imp == "core":
            p = 12
        elif imp == "starter":
            p = 6
        else:
            p = 2
        total_penalty += p
        details.append(f"{a['player']}({a.get('status','?')},-{p})")

    total_penalty = min(total_penalty, 25)  # 上限25分
    return total_penalty, ", ".join(details)


# ═══════════════════════════════════════════════════════════
# Part 3.5: 场外因素 (队内矛盾/奖金纠纷/住宿饮食等)
# ═══════════════════════════════════════════════════════════

NEWS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "team_news.json")


def load_team_news():
    if os.path.exists(NEWS_FILE):
        with open(NEWS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def get_news_penalty(team_name):
    """查询某队场外因素惩罚分。无新闻返回0。"""
    news = load_team_news()
    entries = news.get(team_name, [])
    if not entries:
        return 0, ""

    total = 0
    details = []
    for e in entries:
        p = e.get("penalty", 0)
        total += p
        details.append(f"{e['issue']}(-{p})")

    total = min(total, 20)  # 场外因素上限20分
    return total, "; ".join(details)


# ═══════════════════════════════════════════════════════════
# Part 4: 综合调整因子
# ═══════════════════════════════════════════════════════════

def _get_depth_discount(elite_core_score):
    """阵容深度折扣: 豪门核心越高, 伤停影响越小

    豪门核心90 → 折扣0.40 (伤停罚分打4折, 板凳够深)
    豪门核心70 → 折扣0.60
    豪门核心50 → 折扣0.80
    豪门核心30 → 折扣1.00 (弱队无深度, 全额罚分)

    Formula: max(0.4, 1.0 - (elite_core - 30) * 0.01)
    """
    return min(1.0, max(0.40, 1.0 - (elite_core_score - 30) * 0.01))


def get_match_adjustment(team1, team2, match_number, scores=None):
    """返回比赛双方的实力调整因子

    使用方法:
        adj1, adj2, notes = get_match_adjustment("比利时", "伊朗", 2)
        # adj1=0.85 表示比利时因轮换风险实力打85折
        # 在predict_match前应用: team1_score *= adj1

    Returns:
        (adj1, adj2, notes_dict)
        adj1/adj2: float, 1.0=无调整, <1=削弱, >1=增强
        notes: {"team1": [reasons], "team2": [reasons]}
    """
    standings = build_standings()
    notes = {"team1": [], "team2": []}
    adj1, adj2 = 1.0, 1.0

    # 延迟导入, 避免循环引用
    if scores is None:
        from scoring_model import calc_all_scores
        scores = calc_all_scores()

    for team, adj_ref, note_key in [(team1, [adj1], "team1"), (team2, [adj2], "team2")]:
        adj = 1.0

        # 战意调整
        mot = classify_motivation(team, standings, match_number)
        if mot == "QUALIFIED":
            adj *= 0.85
            notes[note_key].append(f"已确保出线, 轮换风险(-15%)")
        elif mot == "ELIMINATED":
            adj *= 0.80
            notes[note_key].append(f"已出局, 战意存疑(-20%)")
        elif mot == "MUST_WIN":
            # 必须赢可能在进攻端更积极, 但也可能紧张
            adj *= 1.00  # 不做调整, 但标记
            notes[note_key].append("必须赢, 全主力出战")
        elif mot == "CAN_CLINCH":
            adj *= 1.05  # 赢球锁定出线, 动力十足
            notes[note_key].append("赢球可锁定出线, 动力增强(+5%)")

        # 淘汰赛路径分析 (R3 only, 比较R32对手强度)
        bracket_adj, bracket_note = _classify_bracket_motivation(team, standings, match_number, scores)
        if bracket_adj != 1.0:
            adj *= bracket_adj
            notes[note_key].append(bracket_note)

        # 伤停调整 (含阵容深度折扣)
        penalty, detail = get_absence_penalty(team)
        if penalty > 0:
            elite_core = scores.get(team, {}).get("豪门核心占比", 50)
            depth_factor = _get_depth_discount(elite_core)
            effective_penalty = penalty * depth_factor
            adj *= (1 - effective_penalty * 0.005)
            if depth_factor < 0.95:
                notes[note_key].append(
                    f"关键缺席: {detail} "
                    f"(原始-{penalty*0.5:.0f}% 深度折扣×{depth_factor:.2f}→ -{effective_penalty*0.5:.1f}%)")
            else:
                notes[note_key].append(f"关键缺席: {detail} (总计-{penalty*0.5:.0f}%)")

        # 场外因素调整 (队内矛盾/奖金纠纷等, 不受深度折扣影响)
        news_penalty, news_detail = get_news_penalty(team)
        if news_penalty > 0:
            adj *= (1 - news_penalty * 0.005)
            notes[note_key].append(f"场外因素: {news_detail} (总计-{news_penalty*0.5:.0f}%)")

        # 应用
        if note_key == "team1":
            adj1 = round(adj, 3)
        else:
            adj2 = round(adj, 3)

    return adj1, adj2, notes


# ═══════════════════════════════════════════════════════════
# Part 5: 便捷展示
# ═══════════════════════════════════════════════════════════

def print_group_table(group=None):
    """打印小组积分榜"""
    standings = build_standings()
    groups_to_show = [group] if group else sorted(standings.keys())

    for g in groups_to_show:
        table = standings.get(g, [])
        print(f"\n{'='*50}")
        print(f"  Group {g}")
        print(f"  {'Team':<12} {'P':>2} {'W':>2} {'D':>2} {'L':>2} {'GF':>3} {'GA':>3} {'GD':>4} {'Pts':>4}")
        print(f"  {'-'*40}")
        for row in table:
            mot = classify_motivation(row["team"], standings, 3)
            mot_flag = {"MUST_WIN": "[生死战]", "QUALIFIED": "[已出线]",
                        "ELIMINATED": "[已出局]", "CAN_CLINCH": "[可锁定]",
                        "NORMAL": ""}.get(mot, "")
            print(f"  {row['team']:<12} {row['P']:>2} {row['W']:>2} {row['D']:>2} "
                  f"{row['L']:>2} {row['GF']:>3} {row['GA']:>3} {row['GD']:>4} "
                  f"{row['pts']:>4}  {mot_flag}")


def print_match_context(team1, team2, match_number):
    """打印单场背景分析"""
    adj1, adj2, notes = get_match_adjustment(team1, team2, match_number)
    print(f"\n--- {team1} vs {team2} (R{match_number}) ---")
    print(f"  {team1}: adj={adj1:.2f}")
    for n in notes["team1"]:
        try: print(f"    {n}")
        except UnicodeEncodeError: print(f"    {n.encode('ascii','replace').decode()}")
    print(f"  {team2}: adj={adj2:.2f}")
    for n in notes["team2"]:
        try: print(f"    {n}")
        except UnicodeEncodeError: print(f"    {n.encode('ascii','replace').decode()}")
    if adj1 == 1.0 and adj2 == 1.0:
        print("  双方均无特殊调整因素")


# ═══════════════════════════════════════════════════════════
# Part 6: 伤停数据新鲜度检查
# ═══════════════════════════════════════════════════════════

def check_injury_freshness(max_age_hours=24):
    """检查injury_watch.json是否过期

    Returns:
        (is_fresh, age_hours, teams_to_check, search_prompt)
        teams_to_check: 48队中无伤停记录的队伍列表(可能是数据缺失而非真的无伤停)
        search_prompt: 如果过期, 一段可直接用于WebSearch的查询语句
    """
    now = None
    try:
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
    except ImportError:
        from datetime import datetime
        now = datetime.utcnow()

    if not os.path.exists(INJURY_FILE):
        return False, float('inf'), list(TEAMS.keys()), "World Cup 2026 injuries key players missing June 2026"

    injuries = load_injuries()
    updated_str = injuries.get("_updated", "")
    if not updated_str:
        return False, float('inf'), [], "World Cup 2026 injuries suspensions latest update"

    try:
        updated = datetime.strptime(updated_str, "%Y-%m-%d")
        # 如果更新时间不是今天, 视为过期
        age_days = (now.date() - updated.date()).days
        is_fresh = age_days < 1
    except ValueError:
        is_fresh = False
        age_days = 999

    # 检查哪些球队完全没有伤停记录 (可能是数据缺失)
    existing = set(k for k in injuries.keys() if not k.startswith("_"))
    all_teams = set(TEAMS.keys())
    missing = list(all_teams - existing)
    # 只列出TOP30球队中缺失的 (弱队伤停影响小)
    from worldcup2026_data import FIFA_RANKING as FIFA_WC_RANKING
    top30 = set(k for k, v in sorted(FIFA_WC_RANKING.items(), key=lambda x: x[1])[:30])
    missing_top = [t for t in missing if t in top30]

    # 为Claude生成搜索prompt
    match_date = now.strftime("%Y-%m-%d")
    search_prompt = f"World Cup 2026 injuries suspensions key players missing {match_date}"

    if missing_top:
        search_prompt += " " + " ".join(missing_top[:5])

    return is_fresh, age_days * 24 if age_days else 0, missing_top, search_prompt


def check_news_freshness(teams, max_age_hours=24):
    """检查涉及球队的场外新闻是否已排查

    Args:
        teams: 需要检查的球队名列表
        max_age_hours: 新闻新鲜度阈值 (默认24h)

    Returns:
        (is_fresh, unchecked_teams, search_queries)
        unchecked_teams: 未在team_news.json中出现的球队 (可能漏查)
        search_queries: 可直接用于WebSearch的查询列表
    """
    now = None
    try:
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
    except ImportError:
        from datetime import datetime
        now = datetime.utcnow()

    news = load_team_news()
    updated_str = news.get("_updated", "")
    is_recent = False
    if updated_str:
        try:
            updated = datetime.strptime(updated_str, "%Y-%m-%d")
            age_days = (now.date() - updated.date()).days
            is_recent = age_days < 1
        except ValueError:
            pass

    # 哪些球队在news中有记录 (排除_元数据key)
    covered = set(k for k in news.keys() if not k.startswith("_"))
    unchecked = [t for t in teams if t not in covered]

    # 生成搜索查询
    queries = []
    if unchecked:
        match_date = now.strftime("%Y-%m-%d")
        for t in unchecked:
            queries.append(f"{t} national team internal problems conflict bonus dispute 2026 World Cup June")

    return is_recent, unchecked, queries


# ═══════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "table":
        print_group_table()
    elif len(sys.argv) >= 3:
        t1, t2 = sys.argv[1], sys.argv[2]
        mn = int(sys.argv[3]) if len(sys.argv) > 3 else 2
        print_match_context(t1, t2, mn)
    else:
        # 默认: 显示所有小组 + 今日比赛背景
        print_group_table()
        print("\n" + "=" * 60)
        print("  今日4场 (R2):")
        print("=" * 60)
        for t1, t2 in [("比利时", "伊朗"), ("新西兰", "埃及"),
                        ("西班牙", "沙特"), ("乌拉圭", "佛得角")]:
            print_match_context(t1, t2, 2)
