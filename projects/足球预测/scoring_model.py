"""2026 世界杯 48 队五维评分计算模块
基于 worldcup2026_data.py 中的实际数据逐维度计算
"""

from worldcup2026_data import TEAMS, WEIGHTS, CONFEDERATION_DEFENSE_WEIGHT, DEFENSE_CONF_REALITY, CONFED_XG_MULTIPLIER, DEBUT_PREMIUM, LOGISTIC_K, PREMIUM_SCHEDULE, R1_RESULTS, R2_RESULTS, QUALIFYING_OPPONENTS, OPPONENT_STRENGTH, CB_QUALITY, FIFA_RANKING, SQUAD_AVG_AGE, SQUAD_33PLUS_COUNT
from match_schedule import get_venue_for_match, is_home_advantage
from player_ratings import PLAYER_RATINGS, LEAGUE_TIER_DEFAULT
import math

def calc_defense_score(team):
    """防守韧性 (17%): 基于预算赛失球率、零封率、联盟折算
    v3: GA加分非叠加(只取最优档), CS系数降低, 完美记录不打满"""
    q = team.get("qualifying", {})
    if "note" in q and "东道主" in q["note"]:
        return estimate_host_defense(team)

    conf = team["confederation"]
    base_weight = CONFEDERATION_DEFENSE_WEIGHT.get(conf, 0.70)
    # 对手调整: 强对手→高weight→低折算失球→高分; 弱对手→反之
    opp_mult = _opponent_adjusted_mult(team)
    weight = base_weight * opp_mult

    P = q.get("P", 10)
    GA = q.get("GA", 10)
    CS = q.get("CS", 1)

    ga_per_game = GA / P
    cs_rate = CS / P

    # 联盟折算后失球率 (同一尺度比较)
    adjusted_ga = ga_per_game / weight

    # 基线从92起扣, 能区分中上等防守但不至于过度惩罚
    raw_score = max(0, 92 - adjusted_ga * 25)

    # 零封率加成
    cs_bonus = cs_rate * 10  # 曾20

    score = raw_score + cs_bonus

    # 低失球加分: 只取最优一档 (非叠加), 避免完美记录刷满
    ga_rate = GA / P
    if ga_rate <= 0.125:      # 等价8场≤1球, 6场≤0.75球
        score += 8             # 曾叠加 +8+4+6=+18
    elif ga_rate <= 0.250:    # 等价8场≤2球, 6场≤1.5球
        score += 5
    elif ga_rate <= 0.375:    # 等价8场≤3球, 6场≤2.25球
        score += 3

    # 联盟上限 (收紧)
    caps = {"UEFA": 94, "CONMEBOL": 91, "CAF": 85, "AFC": 83, "CONCACAF": 81, "OFC": 79}
    cap = caps.get(conf, 88)

    ga_score = round(min(cap, score), 1)

    # 正赛现实校准: 弱洲联预选赛GA/CS系统性虚低, R1+R2数据修正 (2026-06-22)
    ga_score = round(ga_score * DEFENSE_CONF_REALITY.get(conf, 1.0), 1)

    # CB质量贝叶斯先验: 预选赛场次越少, 失球数据噪音越大, CB先验权重越大
    name = team.get("_name", "")
    cb = CB_QUALITY.get(name)
    if cb is not None:
        cb_weight = max(0.10, min(0.45, 2.4 / P))
        ga_score = round(ga_score * (1 - cb_weight) + cb * cb_weight, 1)

    return ga_score


def _fifa_neighbor_median(host_name, scores, dimension):
    """取FIFA排名+/-5的非东道主球队某维度的中位数"""
    host_rank = FIFA_RANKING.get(host_name)
    if host_rank is None:
        return None
    hosts = {"墨西哥", "美国", "加拿大"}
    values = []
    for team, rank in FIFA_RANKING.items():
        if team in hosts or team == host_name:
            continue
        if abs(rank - host_rank) <= 5:
            s = scores.get(team, {})
            v = s.get(dimension, 0)
            if v > 0:
                values.append(v)
    if not values:
        return None
    values.sort()
    n = len(values)
    return values[n // 2] if n % 2 == 1 else (values[n // 2 - 1] + values[n // 2]) / 2


def estimate_host_defense(team, scores=None):
    """东道主防守韧性: FIFA排名+/-5邻队防守中位数 + CB质量 50/50混合"""
    name = team.get("_name", "")
    if scores is not None:
        med = _fifa_neighbor_median(name, scores, "防守韧性")
        cb = CB_QUALITY.get(name, 50)
        if med is not None:
            return round(med * 0.5 + cb * 0.5, 1)
    fallback = {"墨西哥": 52, "加拿大": 50, "美国": 58}
    for key, score in fallback.items():
        if key in name:
            return score
    return 48


# ── 进攻锐度 (Attack Sharpness) ──
# 统一公式: 实际GF/P / 对手强度调整后预期进球率 → ratio → 0-100分
# 对手强度从FIFA排名推导(已验证, 来源: FIFA.com/ESPN 2026-06-11)

def _fifa_rank_to_strength(rank):
    """FIFA排名 → 对手强度(0-100). rank 1≈95, rank 50≈55, rank 85≈20"""
    if rank is None:
        return 40
    return max(5, min(95, 105 - rank * 1.0))


def _get_avg_opp_strength(team):
    """获取球队预选赛对手平均强度, 优先用FIFA排名推导"""
    from worldcup2026_data import QUALIFYING_OPPONENTS, OPPONENT_STRENGTH, FIFA_RANKING
    name = team.get("_name", "")
    conf = team.get("confederation", "")
    opps = QUALIFYING_OPPONENTS.get(name)

    if opps is None:
        # 无对手数据 → 用联合会典型排名估算
        conf_default_rank = {"UEFA": 55, "CONMEBOL": 30, "AFC": 65, "CAF": 60, "CONCACAF": 62}.get(conf, 55)
        return _fifa_rank_to_strength(conf_default_rank)

    if opps == "ALL_CONMEBOL":
        # CONMEBOL 10队, 打其他9队, 平均排名≈30 (南美整体强)
        return _fifa_rank_to_strength(30)

    if isinstance(opps, list) and opps:
        strengths = []
        for o in opps:
            # 优先用FIFA排名推导, 回退到OPPONENT_STRENGTH
            rank = FIFA_RANKING.get(o)
            if rank is not None:
                strengths.append(_fifa_rank_to_strength(rank))
            else:
                strengths.append(OPPONENT_STRENGTH.get(o, 30))
        return sum(strengths) / len(strengths) if strengths else 40

    conf_default_rank = {"UEFA": 55, "CONMEBOL": 30, "AFC": 65, "CAF": 60, "CONCACAF": 62}.get(conf, 55)
    return _fifa_rank_to_strength(conf_default_rank)


def _get_player_attack_scores(team):
    """从FotMob球员评分+位置数据计算终结力(前锋)和创造力(中场)
    返回 (finishing_0_100, creativity_0_100, fw_count, mf_count)
    无数据时返回 (None, None, 0, 0)"""
    from player_ratings import PLAYER_RATINGS
    from player_positions import PLAYER_POSITIONS

    name = team.get("_name", "")
    players = PLAYER_RATINGS.get(name)
    positions = PLAYER_POSITIONS.get(name)
    if not players or not positions:
        return None, None, 0, 0

    fw_ratings = []
    mf_ratings = []

    for pname, pinfo in players.items():
        pos = positions.get(pname)
        if pos is None:
            continue
        rating = pinfo.get("rating", 6.0)
        apps = pinfo.get("apps", 10)
        # 权重: sqrt(min(apps, 30)/30), 出场越多权重越大但有边际递减
        w = (min(apps, 30) / 30) ** 0.5

        if pos == "FW":
            fw_ratings.append((rating, w))
        elif pos == "MF":
            mf_ratings.append((rating, w))

    def weighted_avg(ratings):
        if not ratings:
            return None
        total_w = sum(w for _, w in ratings)
        return sum(r * w for r, w in ratings) / total_w if total_w > 0 else None

    fw_avg = weighted_avg(fw_ratings)
    mf_avg = weighted_avg(mf_ratings)

    # FotMob评分范围约6.0-8.5, 映射到0-100
    def to_score(avg):
        if avg is None:
            return None
        return round(max(5, min(95, (avg - 6.0) / 2.5 * 100)), 1)

    return to_score(fw_avg), to_score(mf_avg), len(fw_ratings), len(mf_ratings)


def _get_shot_efficiency(team):
    """从预选赛射门数据计算射门转化效率分(0-100)
    回退: 联合会均值; 再回退: None"""
    from qualifying_shooting import SHOOTING_DATA, CONF_DEFAULT_SHOOTING

    name = team.get("_name", "")
    conf = team.get("confederation", "")

    data = SHOOTING_DATA.get(name)
    if data is None:
        data = CONF_DEFAULT_SHOOTING.get(conf)
    if data is None:
        return None, "none"

    g_per_sh = data["G/Sh"]
    sot_pct = data["SoT%"]
    source = data.get("source", "unknown")

    # G/Sh: 0.05(Ecuador) → 0.35(Japan), 映射到 10-70
    eff = g_per_sh / 0.25 * 50
    # SoT% bonus: 30%基准, ±1.5/%
    sot_bonus = (sot_pct - 35) * 1.5
    score = max(5, min(95, eff + sot_bonus))
    return round(score, 1), source


def _load_tournament_xg():
    """加载WC正赛单场xG数据库"""
    import json, os
    fpath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tournament_xg.json")
    if os.path.exists(fpath):
        with open(fpath, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"matches": []}


def _get_tournament_xg90(team_name):
    """计算某队WC正赛xG/90 (未校准, 实弹数据)
    Returns: (xG90, matches_played) 或 (None, 0)"""
    data = _load_tournament_xg()
    total_xg = 0.0
    count = 0
    for m in data.get("matches", []):
        if m["home"] == team_name:
            total_xg += m["home_xG"]
            count += 1
        elif m["away"] == team_name:
            total_xg += m["away_xG"]
            count += 1
    if count == 0:
        return None, 0
    return round(total_xg / count, 3), count


def _get_xg_production(team):
    """xG知情进攻产量: 预选赛xG(60%) + GF/P(40%) + WC正赛xG动态融合
    预选赛xG经洲联校准提供先验(大样本), 正赛xG提供实弹信号(小样本)
    无xG数据时回退到纯GF/P"""
    from qualifying_xg import QUALIFYING_XG

    name = team.get("_name", "")
    q = team.get("qualifying", {})
    P = q.get("P", 8)
    GF = q.get("GF", 10)
    gpg = GF / P

    avg_opp = _get_avg_opp_strength(team)
    expected_gpg = max(0.8, 3.5 - avg_opp / 100 * 3.0)
    gfp_score = max(5, min(95, gpg / expected_gpg * 50))

    xg_data = QUALIFYING_XG.get(name)
    if xg_data and xg_data.get("xG90") is not None:
        # 洲联校准: 不同大洲预选赛强度差异巨大, 同等xG不代表同等实力
        conf = team.get("confederation", "")
        conf_mult = CONFED_XG_MULTIPLIER.get(conf, 1.0)
        calibrated_xg90 = xg_data["xG90"] * conf_mult
        # WC正赛xG动态融合: 预选赛提供先验(大样本), 正赛提供实弹信号
        wc_xg90, wc_matches = _get_tournament_xg90(name)
        if wc_xg90 is not None and wc_matches >= 1:
            wc_weight = min(0.5, 0.25 * wc_matches)
            effective_xg90 = (1 - wc_weight) * calibrated_xg90 + wc_weight * wc_xg90
        else:
            effective_xg90 = calibrated_xg90
        # xG90映射: Portugal 2.84=top(校准后), 低端~0.5→9
        xg_score = max(5, min(95, effective_xg90 / 2.84 * 50))
        # xG占主导(xG更可靠), GF/P保留终结溢价信号
        production = 0.60 * xg_score + 0.40 * gfp_score
        return round(production, 1)
    else:
        # 无xG数据: 新西兰(OFC), 东道主走host路径
        return round(gfp_score, 1)


def calc_attack_sharpness(team):
    """进攻锐度 (10%): xG-GF混合(50%) + FotMob球员评分(30%) + 射门效率(20%)
    四维互补: xG捕获创造质量, GF/P捕获终结, 球员评分捕获底层天赋, 射门效率捕获转化
    仅用于非东道主; 东道主由 _estimate_host_attack 处理"""

    production = _get_xg_production(team)

    # 球员评分维度
    finishing, creativity, fw_n, mf_n = _get_player_attack_scores(team)
    total_rated = fw_n + mf_n

    if total_rated >= 2 and finishing is not None and creativity is not None:
        player_attack = 0.55 * finishing + 0.45 * creativity
    elif finishing is not None and creativity is not None:
        player_attack = finishing if fw_n > 0 else creativity
    elif finishing is not None:
        player_attack = finishing
    elif creativity is not None:
        player_attack = creativity
    else:
        player_attack = None

    # 射门效率维度
    shot_eff, eff_source = _get_shot_efficiency(team)
    is_estimated = "estimated" in eff_source

    # 多维融合, 权重根据数据质量调整
    if player_attack is not None and shot_eff is not None:
        if is_estimated:
            w_prod, w_player, w_eff = 0.55, 0.35, 0.10
        else:
            w_prod, w_player, w_eff = 0.50, 0.30, 0.20
        score = w_prod * production + w_player * player_attack + w_eff * shot_eff
    elif player_attack is not None:
        score = 0.55 * production + 0.45 * player_attack
    elif shot_eff is not None:
        w_eff = 0.10 if is_estimated else 0.20
        score = (1 - w_eff) * production + w_eff * shot_eff
    else:
        score = production

    return round(score, 1)


def _estimate_host_attack(team, scores=None):
    """东道主进攻锐度: FIFA排名±5邻队进攻中位数"""
    name = team.get("_name", "")
    if scores is not None:
        med = _fifa_neighbor_median(name, scores, "进攻锐度")
        if med is not None:
            return med
    fallback = {"墨西哥": 55, "加拿大": 52, "美国": 62}
    for key, score in fallback.items():
        if key in name:
            return score
    return 50


def _aging_factor(name):
    """复合老化折扣: 50%平均年龄 + 50% 33+老将数
    平均年龄>30 OR 33+球员>3触发, 最大折扣15%"""
    age = SQUAD_AVG_AGE.get(name)
    c33 = SQUAD_33PLUS_COUNT.get(name)
    if age is None or c33 is None:
        return 1.0
    f_age = max(0, min(1.0, (age - 30.0) / 1.5))       # 30.0→0, 31.5→1.0
    f_33 = max(0, min(1.0, (c33 - 3) / 5.0))            #  3→0,  8→1.0
    combined = 0.5 * f_age + 0.5 * f_33
    return 1.0 - 0.15 * combined


def calc_club_elite_score(team):
    """豪门核心占比 (12%): 非线性映射 top5_league_ratio -> 0-95
    v3: 压缩天花板 ratio*100 cap95 + 复合老化折扣(年龄+老将数)"""
    ratio = team.get("top5_league_ratio", 0.10)
    raw = ratio * 100
    name = team.get("_name", "")
    raw *= _aging_factor(name)
    return round(min(95, raw), 1)


def _opponent_adjusted_mult(team):
    """基于实际对手数据的联合会系数调整
    UEFA: 对手强度差异极大 (安道尔8 vs 意大利85), 用真实数据
    CONMEBOL: 18场打全部9队, 对手质量为联盟均值~68
    CAF/AFC/CONCACAF: 无对手数据, 回退到PPG残差法
    返回 total_mult = conf_mult × within_conf_adj
    """
    name = team.get("_name", "")
    conf = team["confederation"]

    # 基础联合会系数
    base_conf_mult = {
        "UEFA": 1.00, "CONMEBOL": 0.95, "CAF": 0.82,
        "AFC": 0.82, "CONCACAF": 0.78, "OFC": 0.65,
    }.get(conf, 0.80)

    opponents = QUALIFYING_OPPONENTS.get(name)
    if opponents is None:
        return base_conf_mult  # 无对手数据, 用基础值

    # CONMEBOL联赛制: 18场打全部9队, 对手质量为联盟均值
    if opponents == "ALL_CONMEBOL":
        effective_opp = 68.0
        conf_ref = 68.0
    elif isinstance(opponents, list):
        strengths = [OPPONENT_STRENGTH.get(o, 30) for o in opponents]
        avg_opp = sum(strengths) / len(strengths)
        min_opp = min(strengths)
        # 加权均值: 最弱对手拉低有效强度 (鱼腩对手刷的数据含金量低)
        effective_opp = avg_opp * 0.7 + min_opp * 0.3
        conf_ref = 35.0  # UEFA对手强度参考中位数
    else:
        return base_conf_mult

    within_adj = max(0.78, min(1.12, effective_opp / conf_ref))
    return round(base_conf_mult * within_adj, 3)


def _qualifying_opponent_quality(team):
    """预算赛对手含金量折扣: 用阵容实力预测PPG, 残差越大说明对手越弱
    注意: 有真实对手数据时 _opponent_adjusted_mult 已覆盖, 此函数作为回退"""
    ratio = team.get("top5_league_ratio", 0.10)
    mv = team.get("mv_eur_m", 50)
    # 预期PPG ≈ 1.2 + 1.2*ratio + 0.3*(log10(mv) - 1.5)
    expected_ppg = 1.2 + ratio * 1.2 + (math.log10(max(mv, 10)) - 1.5) * 0.3
    q = team.get("qualifying", {})
    if "note" in q and "东道主" in q.get("note", ""):
        return 1.0
    P = q.get("P", 8)
    W = q.get("W", 3)
    D = q.get("D", 2)
    actual_ppg = (W * 3 + D) / P
    residual = actual_ppg - expected_ppg
    if residual <= 0:
        return 1.0  # 没超常发挥, 不打折
    return max(0.82, 1.0 - residual * 0.10)


def calc_recent_form(team):
    """近一年表现 (10%): 预算赛PPG + 净胜球 + 特殊调整
    v3: 对手调整系数替代平板conf_mult, 基于真实对手数据"""
    q = team.get("qualifying", {})
    name = team.get("_name", "")

    if "note" in q and "东道主" in q["note"]:
        return estimate_host_form(team)

    P = q.get("P", 8)
    W = q.get("W", 3)
    D = q.get("D", 2)
    L = q.get("L", 3)
    GF = q.get("GF", 10)
    GA = q.get("GA", 10)

    pts = W * 3 + D * 1
    ppg = pts / P
    ppg_ratio = ppg / 3.0
    ppg_score = ppg_ratio ** 0.55 * 55  # 非线性压缩: 3.0→55, 2.67→51.3

    gd = GF - GA
    gd_per_game = gd / P
    gd_score = max(0, 22 + gd_per_game * 5)  # 降低斜率7→5

    conf_mult = _opponent_adjusted_mult(team)  # 基于真实对手数据的联合会系数

    raw_score = (ppg_score + gd_score) * conf_mult

    # 全胜小加分 (已从+5降到+2再降到+1), 不败加分取消 (弱队也能躺平不败)
    if W == P:
        raw_score += 1

    # 预算赛对手含金量折扣: 阵容实力预测的PPG远低于实际 → 对手偏弱 → 打折
    opponent_quality = _qualifying_opponent_quality(team)
    raw_score *= opponent_quality

    # 瑞典特殊调整
    if name == "瑞典":
        raw_score = 48
    # 土耳其: 预选赛对手弱(西班牙外是格鲁吉亚+保加利亚), PPG虚高, 世界杯两场零进球
    if name == "土耳其":
        raw_score = 65

    return round(min(92, raw_score), 1)  # 上限从98→92


def estimate_host_form(team, scores=None):
    """东道主近一年表现: FIFA排名+/-5邻队的近一年分中位数"""
    name = team.get("_name", "")
    if scores is not None:
        med = _fifa_neighbor_median(name, scores, "近一年表现")
        if med is not None:
            return round(med, 1)
    fallback = {"墨西哥": 65, "加拿大": 58, "美国": 68}
    for key, score in fallback.items():
        if key in name:
            return score
    return 55


def calc_player_performance_score(team):
    """球员真实表现评分 (0-50): 基于FotMob 2025-26赛季场均评分
    替代原 depth_score + mv_score
    未采集球队自动回退到旧公式"""
    name = team.get("_name", "")
    ratings = PLAYER_RATINGS.get(name, {})

    if not ratings:
        # 回退: 旧公式 (depth + MV)
        ratio = team.get("top5_league_ratio", 0.10)
        mv = team.get("mv_eur_m", 50)
        return min(50, min(25, ratio * 40) + min(25, mv / 40))

    player_scores = []
    for player_name, data in ratings.items():
        raw = data["rating"]
        # FotMob 6.0-8.5 → 0-50
        score = max(0, min(50, (raw - 6.0) * 25))
        apps = data.get("apps", 0)
        if apps >= 25:
            score *= 1.05
        player_scores.append(score)

    player_scores.sort(reverse=True)

    top_n = min(3, len(player_scores))
    top3_avg = sum(player_scores[:top_n]) / top_n

    if len(player_scores) > 3:
        rest_avg = sum(player_scores[3:]) / (len(player_scores) - 3)
    else:
        rest_avg = top3_avg

    # 70%明星 + 30%深度
    return round(min(50, top3_avg * 0.70 + rest_avg * 0.30), 1)


def calc_key_position(team):
    """关键位置硬度 (21%): 核心球员个人实力 + 真实表现
    individual_quality: 手动俱乐部层级评级 (0-50), 锚定校准
    performance_score: 球员赛季评分聚合 (0-50), 替代身价+深度"""
    name = team.get("_name", "")

    individual_quality = {
        "法国": 50, "英格兰": 48, "西班牙": 46, "德国": 44, "巴西": 42,
        "挪威": 42,
        "阿根廷": 42,
        "荷兰": 40,
        "葡萄牙": 40,
        "比利时": 36,
        "克罗地亚": 34,
        "摩洛哥": 32,
        "乌拉圭": 32,
        "奥地利": 30,
        "瑞典": 30,
        "厄瓜多尔": 28,
        "韩国": 32,
        "美国": 28, "土耳其": 28, "阿尔及利亚": 28,
        "科特迪瓦": 28, "塞内加尔": 28, "瑞士": 26,
        "日本": 26,
        "哥伦比亚": 26, "加纳": 26, "苏格兰": 24,
        "埃及": 24,
        "刚果金": 22,
        "墨西哥": 22, "加拿大": 24,
        "巴拉圭": 18, "波黑": 18, "突尼斯": 18, "澳大利亚": 16,
        "捷克": 14,
        "伊朗": 18, "新西兰": 12,
        "库拉索": 14,
        "乌兹别克": 16,
        "约旦": 14,
        "海地": 12, "佛得角": 14,
        "南非": 12, "沙特": 12, "伊拉克": 10, "巴拿马": 8, "卡塔尔": 10,
    }
    individual = individual_quality.get(name, 12)

    # P0: 球员真实表现替代身价+深度 (有回退)
    performance = calc_player_performance_score(team)

    return round(min(100, individual + performance), 1)


def calc_underrated_premium(team):
    """实大于名溢价 (14%): 实战力超出市场价值的程度"""
    name = ""
    for team_name, t in TEAMS.items():
        if t is team:
            name = team_name
            break

    mv = team.get("mv_eur_m", 50)
    ratio = team.get("top5_league_ratio", 0.10)
    conf = team["confederation"]

    # 非欧洲/南美球队通常被低估
    underdog_conf = {"CAF": 8, "AFC": 7, "CONCACAF": 5, "OFC": 12}
    conf_boost = underdog_conf.get(conf, 0)

    # 低身价高效球队加成
    if mv < 100:
        value_boost = 15
    elif mv < 200:
        value_boost = 10
    elif mv < 400:
        value_boost = 5
    else:
        value_boost = 0

    # 特定被低估队
    specific_boost = {
        "伊朗": 18, "日本": 12, "韩国": 8, "摩洛哥": 10, "埃及": 8,
        "科特迪瓦": 12, "突尼斯": 8, "塞内加尔": 6, "阿尔及利亚": 6,
        "奥地利": 6, "苏格兰": 5, "厄瓜多尔": 8, "哥伦比亚": 6,
        "巴拉圭": 6, "澳大利亚": 5, "新西兰": 5, "加纳": 5,
        "卡塔尔": 3, "沙特": 3,
    }

    score = 30 + conf_boost + value_boost + specific_boost.get(name, 0)
    return round(min(100, score), 1)


def calc_mental_score(team):
    """心理韧性 (16%): 大赛经验 + 预算赛韧性 + 对强队表现
    数据来源: tournament_history.py"""
    from tournament_history import TOURNAMENT_HISTORY, WC_POINTS, CONTINENTAL_POINTS

    name = team.get("_name", "")
    q = team.get("qualifying", {})
    conf = team["confederation"]

    # 1. 大赛经验 (0-50)
    history = TOURNAMENT_HISTORY.get(name, {})
    wc2022_pts = WC_POINTS.get(history.get("wc2022", "dnq"), 0)
    cont_pts = CONTINENTAL_POINTS.get(history.get("continental", "dnq"), 0)
    wc2018_pts = WC_POINTS.get(history.get("wc2018", "dnq"), 0) * 0.5
    tournament_exp = min(50, wc2022_pts + cont_pts + wc2018_pts)

    # 2. 预算赛韧性 (0-20): 平局率 + 不败中的胜率, 联盟强度折算
    if "note" in q and "东道主" in q["note"]:
        host_names = ["墨西哥", "加拿大", "美国"]
        host_res = {"墨西哥": 15, "加拿大": 13, "美国": 16}
        qualifying_res = host_res.get(name, 12) if any(h in name for h in host_names) else 12
    else:
        P = q.get("P", 8)
        W = q.get("W", 3)
        D = q.get("D", 2)
        L = q.get("L", 3)
        conf_mult = {
            "UEFA": 1.00, "CONMEBOL": 0.95, "CAF": 0.75,
            "AFC": 0.75, "CONCACAF": 0.70, "OFC": 0.55,
        }.get(conf, 0.75)
        draw_rate = D / P
        non_loss = W + D
        win_when_not_losing = W / non_loss if non_loss > 0 else 0
        loss_rate = 1 - L / P
        raw = draw_rate * 12 + win_when_not_losing * 5 + loss_rate * 3
        qualifying_res = min(20, raw * conf_mult)

    # 3. 对强队表现 (0-30): 大赛经验主导, 预算赛胜率为辅
    if "note" not in q or "东道主" not in q["note"]:
        win_rate = q.get("W", 3) / q.get("P", 8)
        strong_opp = win_rate * 15 + tournament_exp * 0.3
    else:
        strong_opp = 8 + tournament_exp * 0.3
    strong_opp = min(30, strong_opp)

    total = tournament_exp + qualifying_res + strong_opp

    # 心理加成: 已知的大赛型球队/硬仗队
    mental_boost = {
        "阿根廷": 5, "克罗地亚": 8, "摩洛哥": 4, "乌拉圭": 3,
        "德国": 3, "伊朗": 3, "韩国": 2, "日本": 2,
        "瑞典": 4,  # 预算赛极差但欧国联附加赛晋级, 抗压能力强
        "奥地利": 3, "瑞士": 2,
    }.get(name, 0)
    total += mental_boost

    return round(min(100, total), 1)


def _is_host(team):
    q = team.get("qualifying", {})
    return "note" in q and "东道主" in q["note"]


def _compute_one(name, team, results_ref):
    """计算单队七维评分, results_ref为已算完的非东道主分(用于东道主邻队中位数)"""
    team["_name"] = name
    is_host = _is_host(team)

    d1 = calc_club_elite_score(team)
    d2 = estimate_host_form(team, results_ref) if is_host else calc_recent_form(team)
    d3 = calc_key_position(team)
    d4 = calc_underrated_premium(team)
    d5 = estimate_host_defense(team, results_ref) if is_host else calc_defense_score(team)
    d6 = calc_mental_score(team)
    d7 = _estimate_host_attack(team, results_ref) if is_host else calc_attack_sharpness(team)

    composite = (
        d1 * WEIGHTS["豪门核心占比"] +
        d2 * WEIGHTS["近一年表现"] +
        d3 * WEIGHTS["关键位置硬度"] +
        d4 * WEIGHTS["实大于名溢价"] +
        d5 * WEIGHTS["防守韧性"] +
        d6 * WEIGHTS["心理韧性"] +
        d7 * WEIGHTS["进攻锐度"]
    )

    return {
        "豪门核心占比": d1,
        "近一年表现": d2,
        "关键位置硬度": d3,
        "实大于名溢价": d4,
        "防守韧性": d5,
        "心理韧性": d6,
        "进攻锐度": d7,
        "复合分": round(composite, 1),
        "复合分_纯模型": round(composite, 1),
        "group": team["group"],
        "confederation": team["confederation"],
        "mv_eur_m": team.get("mv_eur_m", 0),
    }


def _soft_cap_gd(gd, cap=3.0):
    """指数衰减软上限: 大比分赢球收益递减, 防止屠杀弱队被过度奖励
    gd=1→0.85  gd=2→1.46  gd=3→1.90  gd=5→2.43  gd=7→2.71"""
    if gd == 0:
        return 0.0
    sign = 1 if gd > 0 else -1
    return sign * cap * (1.0 - math.exp(-abs(gd) / cap))


def _get_team_matches(team_name):
    """从R1+R2赛果提取某队所有(对手, 进球差)
    返回: [(opponent_name, gd_from_team_perspective), ...]"""
    matches = []
    for results_dict in [R1_RESULTS, R2_RESULTS]:
        for group, match_list in results_dict.items():
            for t1, t2, g1, g2 in match_list:
                if team_name == t1:
                    matches.append((t2, g1 - g2))
                elif team_name == t2:
                    matches.append((t1, g2 - g1))
    return matches


def calc_tournament_performance(team_name, prior_composite, all_priors):
    """基于R1+R2实际赛果计算赛事表现分
    surprise = soft_cap(actual_gd) - soft_cap(expected_gd)
    opp_factor = min(1.0, opp_composite / 50) — 弱队对手折价
    shift = avg_surprise × 8"""
    matches = _get_team_matches(team_name)
    if not matches:
        return prior_composite

    surprises = []
    for opp_name, actual_gd in matches:
        opp_composite = all_priors.get(opp_name, 50.0)
        expected_gd = (prior_composite - opp_composite) / 12.0
        soft_actual = _soft_cap_gd(actual_gd)
        soft_expected = _soft_cap_gd(expected_gd)
        surprise = soft_actual - soft_expected
        opp_factor = min(1.0, opp_composite / 50.0)
        surprises.append(surprise * opp_factor)

    avg_surprise = sum(surprises) / len(surprises)
    shift = avg_surprise * 8.0
    tournament_score = prior_composite + shift
    return max(5.0, min(98.0, tournament_score))


def calc_all_scores():
    """计算所有48队的六维评分和复合分
    两遍: 先非东道主, 再东道主用FIFA邻队中位数填充防守+近一年"""
    results = {}

    # 第一遍: 非东道主
    for name, team in TEAMS.items():
        if _is_host(team):
            continue
        results[name] = _compute_one(name, team, None)

    # 第二遍: 东道主 (用results做邻队中位数)
    for name, team in TEAMS.items():
        if not _is_host(team):
            continue
        results[name] = _compute_one(name, team, results)

    # ── 赛事表现微调: R1+R2实际赛果 → 5%权重混入复合分 ──
    # 赛前分快照确保预期GD计算无循环依赖
    all_pre_tournament = {name: results[name]["复合分"] for name in results}
    for name in list(results.keys()):
        matches = _get_team_matches(name)
        if len(matches) > 0:
            tourney = calc_tournament_performance(
                name, all_pre_tournament[name], all_pre_tournament
            )
            results[name]["tournament_performance"] = round(tourney, 1)
            results[name]["复合分"] = round(
                all_pre_tournament[name] * 0.95 + tourney * 0.05, 1
            )

    # 博彩市场夺冠赔率全局校准 (beta=0.10)
    try:
        from market_calibrate import blend_composite
        MARKET_BETA = 0.10
        blended = blend_composite(results, MARKET_BETA)
        for name in results:
            results[name]["market_blend"] = blended.get(name, results[name]["复合分"])
            results[name]["复合分"] = blended.get(name, results[name]["复合分"])
    except ImportError:
        pass

    return results


def apply_premium(team_name, match_number, opponent_score=None):
    """应用陌生度溢价。对手综合分越高，溢价打折越快——强队情报网不会漏掉新军"""
    if team_name not in DEBUT_PREMIUM:
        return 0
    base = PREMIUM_SCHEDULE.get(match_number, 0)
    if opponent_score is None or base == 0:
        return base
    # 对手>50分(中上等队)时溢价趋零, >35分开始加速衰减
    factor = max(0.03, 1.0 - max(0, opponent_score - 20) / 30)
    return round(base * factor, 1)


def logistic_prob(delta, k=LOGISTIC_K):
    """Logistic 映射: Δ分 -> 胜率 (二分类, 保留兼容)"""
    if delta > 60:
        return 0.995
    if delta < -60:
        return 0.005
    return 1.0 / (1.0 + math.exp(-delta / k))


def three_way_probs(delta, c=5.0, s=3.5):
    """有序三分类: Δ分 -> P(主胜), P(平), P(主负)
    v2校准: c=5, s=3.5, flatter curve, R1+R2 acc=59%"""
    p_win = 1.0 / (1.0 + math.exp(-(delta - c) / s))
    p_loss = 1.0 / (1.0 + math.exp(-(-delta - c) / s))
    p_draw = 1.0 - p_win - p_loss

    if p_draw < 0.001:
        p_draw = 0.001
        total = p_win + p_draw + p_loss
        p_win /= total
        p_loss /= total
        p_draw /= total

    return p_win, p_draw, p_loss


def draw_calibrated_probs(delta, defense1, defense2, match_round=1, c=5.0, s=3.5):
    """平局概率重校准: 有序logit在大|Δ|时严重低估平局, 用蓄水池修正

    Args:
        delta: 主队Δ分
        defense1, defense2: 双方防守韧性分 (0-100)
        match_round: 1=小组R1, 2=R2, 3=R3, 4+=淘汰赛
    """
    p_win, p_draw, p_loss = three_way_probs(delta, c, s)

    # 防守因子: 双方防守越强, 平局越多
    defense_avg = (defense1 + defense2) / 200
    defense_factor = 0.7 + 0.3 * defense_avg

    # 轮次因子: 首轮试探多平局, 生死战少平局
    round_factor = {1: 1.2, 2: 1.0, 3: 0.8}.get(match_round, 0.85)

    # S型开关: |Δ|<6几乎不变, |Δ|>9逐渐启用, |Δ|>17完全启用 (center=9, 原=12)
    sigmoid = 1.0 / (1.0 + math.exp(-(abs(delta) - 9) / 3))
    draw_reservoir = 0.13 * defense_factor * round_factor * sigmoid

    # 蓄水池混合
    p_draw_new = draw_reservoir + (1 - draw_reservoir) * p_draw

    # 硬性上限: 防止伤停罚分导致的人造平局暴涨 (2026-06-22加入)
    p_draw_new = min(p_draw_new, 0.45)

    # 胜/负按原比例分配剩余概率
    non_draw = p_win + p_loss
    if non_draw > 0:
        p_win_new = p_win * (1 - p_draw_new) / non_draw
        p_loss_new = p_loss * (1 - p_draw_new) / non_draw
    else:
        p_win_new = p_loss_new = (1 - p_draw_new) / 2

    return p_win_new, p_draw_new, p_loss_new


def predict_result(delta, c=5.0, s=3.5):
    """基于Δ分预测比赛结果: 'home', 'draw', 'away'"""
    p_win, p_draw, p_loss = three_way_probs(delta, c, s)
    if p_win > p_draw and p_win > p_loss:
        return "home"
    elif p_loss > p_draw and p_loss > p_win:
        return "away"
    else:
        return "draw"


def calc_climate_delta(team1, team2, match_number, match_round="group"):
    """计算比赛气候+主场优势Δ (加到主队delta上)
    正数=气候有利主队, 负数=气候有利客队
    室内场馆气候返回0, 但东道主优势仍然计入

    v2 (2026-06-23): 温度对称化(冷/热均罚) + 乘数0.5→0.25 + 温湿上限±2
    """
    from venue_climate import VENUES, TEAM_CLIMATE
    from worldcup2026_data import TEAMS

    # === 东道主主场优势 (美/加/墨在北美比赛天然优势) ===
    HOST_NATIONS = {"美国", "加拿大", "墨西哥"}
    home_bonus = 0.0

    t1_host = team1 in HOST_NATIONS
    t2_host = team2 in HOST_NATIONS

    if t1_host and not t2_host:
        home_bonus = 4.0
    elif t2_host and not t1_host:
        home_bonus = -4.0

    # === 气候影响 ===
    venue_key = get_venue_for_match(team1, team2, match_number, match_round)
    if venue_key is None:
        return round(home_bonus, 1)

    venue = VENUES.get(venue_key)
    if venue is None or venue["indoor"]:
        return round(home_bonus, 1)

    t1 = TEAM_CLIMATE.get(team1, (22, False))
    t2 = TEAM_CLIMATE.get(team2, (22, False))
    t1_temp, t1_alt = t1
    t2_temp, t2_alt = t2

    v_temp = venue["avg_temp_C"]
    v_hum = venue["humidity"]
    v_alt = venue["altitude_m"]

    # 温度压力 v2: 对称公式(冷热均罚), 7°C容忍带, 乘数0.25
    TEMP_TOLERANCE = 7.0
    TEMP_MULT = 0.25
    stress1 = max(0, abs(v_temp - t1_temp) - TEMP_TOLERANCE)
    stress2 = max(0, abs(v_temp - t2_temp) - TEMP_TOLERANCE)
    hum_factor = 1.0 + max(0, (v_hum - 70) / 100)
    temp_delta_raw = (stress2 - stress1) * TEMP_MULT * hum_factor
    # 温湿影响上限 ±2
    temp_delta = max(-2.0, min(2.0, temp_delta_raw))

    # 海拔影响: >1000m有效, 不适应队扣分
    alt_delta = 0.0
    if v_alt > 1000:
        pen1 = 0 if t1_alt else v_alt / 2250 * 5
        pen2 = 0 if t2_alt else v_alt / 2250 * 5
        alt_delta = pen2 - pen1

    climate_delta = temp_delta + alt_delta
    total = climate_delta + home_bonus
    return round(max(-6, min(6, total)), 1)  # 温湿±2 + 海拔(~±3) + 主场±4, 总限制±6


def predict_match(team1, team2, match_number, match_round="group", c=5.0, s=3.5,
                   use_market=True, market_alpha=0.45, adj1=1.0, adj2=1.0):
    """完整比赛预测: 复合分 + 陌生度溢价 + 气候调整 → 结果

    Args:
        use_market: 是否融合博彩市场先验 (贝叶斯集成)
        market_alpha: 市场权重 (0=纯模型, 1=纯市场). use_market=True时生效
        adj1, adj2: 球队实力调整因子 (0.8-1.2). <1=削弱(伤停/轮换), >1=增强(生死战)
                    应用于复合分, 来自 match_context.get_match_adjustment()
    """
    scores = calc_all_scores()

    s1 = scores[team1]['复合分']
    s2 = scores[team2]['复合分']

    # 应用阵容/战意调整因子
    s1_adj = s1 * adj1
    s2_adj = s2 * adj2

    premium1 = apply_premium(team1, match_number, s2_adj)
    premium2 = apply_premium(team2, match_number, s1_adj)

    climate_delta = calc_climate_delta(team1, team2, match_number, match_round)

    delta = (s1_adj + premium1) - (s2_adj + premium2) + climate_delta

    defense1 = scores[team1]['防守韧性']
    defense2 = scores[team2]['防守韧性']
    p_win, p_draw, p_loss = draw_calibrated_probs(delta, defense1, defense2, match_number, c, s)

    # 博彩市场贝叶斯集成
    market_probs = None
    posterior_probs = None

    if use_market:
        try:
            from betting_prior import get_market_prior, ensemble_probs
            market_probs = get_market_prior(team1, team2, match_number)
            if market_probs is not None:
                # 自适应alpha: 模型自信时(大|delta|)降低market权重
                confidence = min(abs(delta) / 18, 1.0)
                adaptive_a = market_alpha * (1 - confidence * 0.6)
                posterior_probs = ensemble_probs(market_probs, (p_win, p_draw, p_loss), adaptive_a)
                p_win, p_draw, p_loss = posterior_probs
        except ImportError:
            pass

    pred = "home" if p_win > max(p_draw, p_loss) else \
           ("away" if p_loss > max(p_win, p_draw) else "draw")

    return {
        "prediction": pred,
        "delta": round(delta, 1),
        "base_delta": round((s1 + premium1) - (s2 + premium2), 1),
        "climate_delta": climate_delta,
        "p_win": p_win, "p_draw": p_draw, "p_loss": p_loss,
        "market_used": market_probs is not None,
        "market_probs": market_probs,
        "model_probs": (p_win, p_draw, p_loss),
        "scores": (s1, s2, premium1, premium2),
        "adj1": adj1, "adj2": adj2,  # 阵容/战意调整
    }


def print_all_scores():
    scores = calc_all_scores()

    print("=" * 130)
    print(f"{'球队':<10} {'组':<4} {'豪门核心':<9} {'近一年':<8} {'关键位':<8} {'实>名':<8} {'防守':<8} {'心理':<6} {'进攻':<6} {'复合分':<8} {'身价':<8}")
    print("=" * 130)

    for group_letter in [chr(ord('A')+i) for i in range(12)]:
        group_teams = [(n, s) for n, s in scores.items() if s["group"] == group_letter]
        group_teams.sort(key=lambda x: x[1]["复合分"], reverse=True)

        for name, s in group_teams:
            print(f"{name:<10} {s['group']:<4} {s['豪门核心占比']:<9.1f} {s['近一年表现']:<8.1f} {s['关键位置硬度']:<8.1f} {s['实大于名溢价']:<8.1f} {s['防守韧性']:<8.1f} {s.get('心理韧性',0):<6.1f} {s.get('进攻锐度',0):<6.1f} {s['复合分']:<8.1f} {s['mv_eur_m']:<8.0f}")
        print("-" * 130)

    return scores


def brier_score(predicted_probs, actual_outcomes):
    """多分类Brier Score: 评估概率校准质量

    BS = (1/N) * Σ[(p_h - o_h)² + (p_d - o_d)² + (p_a - o_a)²]
    范围 [0, 2], 越低越好。随机瞎猜(33/33/33) ≈ 0.667。

    Args:
        predicted_probs: [(p_home, p_draw, p_away), ...]
        actual_outcomes: ['home', 'draw', 'away', ...]
    Returns:
        brier_score, baseline (random 33/33/33 vs same outcomes)
    """
    total = 0.0
    for (ph, pd, pa), actual in zip(predicted_probs, actual_outcomes):
        oh = 1 if actual == 'home' else 0
        od = 1 if actual == 'draw' else 0
        oa = 1 if actual == 'away' else 0
        total += (ph - oh) ** 2 + (pd - od) ** 2 + (pa - oa) ** 2
    bs = total / len(predicted_probs) if predicted_probs else 0
    baseline = 2.0 / 3.0  # 0.333²+0.333²+0.667² = 0.6667
    return bs, baseline


def reliability_curve(predicted_probs, actual_outcomes, n_buckets=10):
    """概率校准曲线: 按预测概率分桶, 对比实际频率

    对三个类别(home/draw/away)分别计算。
    每桶输出: 预测概率均值 vs 实际频率, 样本数。

    Args:
        predicted_probs: [(p_home, p_draw, p_away), ...]
        actual_outcomes: ['home', 'draw', 'away', ...]
        n_buckets: 分桶数

    Returns:
        dict: {'home': [(pred_avg, actual_freq, n), ...], 'draw': ..., 'away': ...}
    """
    from collections import defaultdict

    buckets = {label: defaultdict(list) for label in ['home', 'draw', 'away']}

    for (ph, pd, pa), actual in zip(predicted_probs, actual_outcomes):
        # 把每个类别的预测概率放入对应桶
        for label, prob in [('home', ph), ('draw', pd), ('away', pa)]:
            bucket_idx = min(n_buckets - 1, int(prob * n_buckets))
            buckets[label][bucket_idx].append((prob, 1 if actual == label else 0))

    result = {}
    for label in ['home', 'draw', 'away']:
        curve = []
        for i in range(n_buckets):
            items = buckets[label][i]
            if len(items) < 3:  # 至少3个样本才有统计意义
                continue
            pred_avg = sum(p for p, _ in items) / len(items)
            actual_freq = sum(o for _, o in items) / len(items)
            curve.append((pred_avg, actual_freq, len(items)))
        result[label] = curve

    return result


def print_reliability(predicted_probs, actual_outcomes, n_buckets=10):
    """打印校准曲线表格 + 简短诊断"""
    curves = reliability_curve(predicted_probs, actual_outcomes, n_buckets)

    for label in ['home', 'draw', 'away']:
        curve = curves[label]
        if not curve:
            continue
        print(f"\n{'='*70}")
        print(f"  校准曲线 — {label.upper()} (预测 vs 实际)")
        print(f"{'='*70}")
        print(f"{'预测区间':<14} {'预测均值':>8} {'实际频率':>8} {'偏差':>8} {'样本':>6}")
        print("-" * 48)

        max_bias = 0.0
        worst_bucket = None
        for pred_avg, actual_freq, n in curve:
            bias = pred_avg - actual_freq
            lo = pred_avg - 0.5 / n_buckets
            hi = pred_avg + 0.5 / n_buckets
            print(f"{lo:.0%}-{hi:.0%}         {pred_avg:>7.1%}  {actual_freq:>7.1%}  {bias:>+7.1%}  {n:>5}")
            if abs(bias) > abs(max_bias):
                max_bias = bias
                worst_bucket = (lo, hi, n)

        # 诊断
        miscal = sum(abs(pa - af) * n for pa, af, n in curve) / sum(n for _, _, n in curve)
        print("-" * 48)
        if miscal < 0.05:
            diag = "良好 (<5pp 平均偏差)"
        elif miscal < 0.10:
            diag = "可用 (5-10pp 平均偏差)"
        else:
            diag = "需改进 (>10pp 平均偏差)"
        print(f"  平均绝对偏差: {miscal:.1%} — {diag}")
        if worst_bucket and abs(max_bias) > 0.10:
            lo, hi, n = worst_bucket
            direction = "over" if max_bias > 0 else "under"
            print(f"  !! worst bucket: {lo:.0%}-{hi:.0%} {direction}-estimated by {abs(max_bias):.0%} (n={n})")


def evaluate_with_brier(c=5.0, s=3.5, use_market=True):
    """在R1+R2上计算方向准确率 + Brier Score"""
    from worldcup2026_data import R1_RESULTS, R2_RESULTS

    probs = []
    outcomes = []
    correct = 0
    total = 0

    for matches, mn in [(R1_RESULTS, 1), (R2_RESULTS, 2)]:
        for group, lst in matches.items():
            for t1, t2, g1, g2 in lst:
                r = predict_match(t1, t2, mn, use_market=use_market)
                probs.append((r['p_win'], r['p_draw'], r['p_loss']))
                if g1 > g2:
                    actual = 'home'
                elif g1 < g2:
                    actual = 'away'
                else:
                    actual = 'draw'
                outcomes.append(actual)
                if r['prediction'] == actual:
                    correct += 1
                total += 1

    acc = correct / total if total > 0 else 0
    bs, baseline = brier_score(probs, outcomes)

    # 校准曲线: 按预测概率分桶, 对比实际频率
    print_reliability(probs, outcomes)

    return acc, bs, baseline, correct, total


if __name__ == "__main__":
    print_all_scores()
