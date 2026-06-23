"""2026世界杯比赛-场馆映射
基于FIFA官方赛程。已确定场馆标注来源，未确定标记为预估。
"""

# 已知比赛场馆 (R1+R2 已完赛，场馆根据FIFA官方赛程)
# key: (主队, 客队, 轮次), value: 场馆key
KNOWN_VENUES = {
    # === R1 ===
    # Group A
    ("墨西哥", "南非", 1): "MexicoCity",
    ("韩国", "捷克", 1): "LosAngeles",
    # Group B
    ("加拿大", "波黑", 1): "Toronto",
    ("卡塔尔", "瑞士", 1): "Boston",
    # Group C
    ("巴西", "摩洛哥", 1): "Philadelphia",
    ("海地", "苏格兰", 1): "Miami",
    # Group D
    ("美国", "巴拉圭", 1): "LosAngeles",
    ("澳大利亚", "土耳其", 1): "SanFrancisco",
    # Group E
    ("德国", "库拉索", 1): "NewYork",
    ("科特迪瓦", "厄瓜多尔", 1): "Houston",
    # Group F
    ("荷兰", "日本", 1): "Seattle",
    ("瑞典", "突尼斯", 1): "Dallas",
    # Group G
    ("比利时", "埃及", 1): "Atlanta",
    ("伊朗", "新西兰", 1): "Boston",
    # Group H
    ("西班牙", "佛得角", 1): "Miami",
    ("沙特", "乌拉圭", 1): "KansasCity",
    # Group I
    ("法国", "塞内加尔", 1): "Philadelphia",
    ("伊拉克", "挪威", 1): "SanFrancisco",
    # Group J
    ("阿根廷", "阿尔及利亚", 1): "Atlanta",
    ("奥地利", "约旦", 1): "Seattle",
    # Group K
    ("葡萄牙", "刚果金", 1): "NewYork",
    ("乌兹别克", "哥伦比亚", 1): "Dallas",
    # Group L
    ("英格兰", "克罗地亚", 1): "KansasCity",
    ("加纳", "巴拿马", 1): "Houston",

    # === R2 ===
    ("捷克", "南非", 2): "Monterrey",
    ("瑞士", "波黑", 2): "Vancouver",
    ("加拿大", "卡塔尔", 2): "Toronto",
}

# 场馆归属国
VENUE_COUNTRY = {
    "Atlanta": "USA", "Boston": "USA", "Dallas": "USA", "Houston": "USA",
    "KansasCity": "USA", "LosAngeles": "USA", "Miami": "USA",
    "NewYork": "USA", "Philadelphia": "USA", "SanFrancisco": "USA",
    "Seattle": "USA",
    "MexicoCity": "Mexico", "Monterrey": "Mexico", "Guadalajara": "Mexico",
    "Toronto": "Canada", "Vancouver": "Canada",
}


def get_venue_for_match(team1, team2, match_number, match_round="group"):
    """返回比赛场馆key，未查到返回None"""
    key = (team1, team2, match_number)
    if key in KNOWN_VENUES:
        return KNOWN_VENUES[key]

    # R3及以后暂未录入
    return None


def is_home_advantage(team, venue_key):
    """判断球队是否有本土/准本土优势 (同国 = 半个主场)"""
    if venue_key is None:
        return False
    from worldcup2026_data import TEAMS
    if team not in TEAMS:
        return False
    conf = TEAMS[team]["confederation"]
    country = VENUE_COUNTRY.get(venue_key, "")

    # CONCACAF球队在美/墨/加都有一定适应优势
    if conf == "CONCACAF" and country in ("USA", "Mexico", "Canada"):
        return True
    return False
