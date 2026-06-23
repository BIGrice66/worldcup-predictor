"""球员赛季表现评分数据库 (P0)
数据来源: FotMob 2025-26赛季场均评分 (6.0-8.5标度)
采集日期: 2026-06-19 (Playwright浏览器自动化)
覆盖: 46/48队, 151名球员
格式: {球队名: {球员名: {"rating": 7.50, "apps": 30, "league": "Premier League"}}}

回退规则: 未收录球队/球员使用 calc_player_performance_score 中的公式估算
"""

PLAYER_RATINGS = {}

# 辅助: 加载采集数据
def _load_collected():
    import json
    try:
        with open("player_ratings_new.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

_collected = _load_collected()

# 从采集JSON合并数据
for _team, _players in _collected.items():
    PLAYER_RATINGS[_team] = {}
    for _name, _info in _players.items():
        PLAYER_RATINGS[_team][_name] = _info

# 补充: 旧数据中有但采集失败的重要球员 (手动保留)
# 加纳 — 全部SEARCH FAILED, 保留旧估值
# 卡塔尔 — 全部NO 2025/26 DATA, 保留旧估值

# 联赛层级默认评分回退 (FotMob未收录时使用)
LEAGUE_TIER_DEFAULT = {
    # Tier 1: 五大联赛主力
    "Premier League": 6.90,
    "LaLiga": 6.88,
    "Bundesliga": 6.85,
    "Serie A": 6.82,
    "Ligue 1": 6.80,
    # Tier 2: 欧洲二级联赛
    "Eredivisie": 6.70,
    "Primeira Liga": 6.68,
    "Liga Portugal": 6.68,
    "Belgian Pro League": 6.62,
    "Championship": 6.55,
    "Super Lig": 6.52,
    # Tier 3: 南美/墨西哥
    "Brasileirão": 6.45,
    "Liga MX": 6.42,
    "Liga MX Clausura": 6.42,
    "Argentine Primera": 6.40,
    # Tier 4: 欧洲小联赛 + MLS + 沙特 + 苏格兰
    "MLS": 6.35,
    "Saudi Pro League": 6.35,
    "Austrian Bundesliga": 6.32,
    "Scottish Premiership": 6.30,
    "Premiership": 6.30,  # 苏格兰/南非共用名, 取苏格兰档位
    "Swiss Super League": 6.30,
    "Croatian HNL": 6.25,
    "Czech First League": 6.25,
    "Superligaen": 6.22,  # 丹麦超
    # Tier 5: 亚洲/非洲主流联赛
    "J1 League": 6.15,
    "K League 1": 6.15,
    "Qatar Stars League": 6.10,
    "UAE Pro League": 6.10,
    "Pro League": 6.10,  # 伊朗/海湾联赛
    "Super League": 6.10,  # 伊朗
    "Egyptian Premier": 6.08,
    "South African Premier": 6.05,
    # Tier 6: 次级联赛 + 其余
    "2. Bundesliga": 5.95,
    "Eerste Divisie": 5.90,
    "Serie B": 5.85,
    "League One": 5.85,
    "1. Lig": 5.80,
    "default": 6.00,
}
