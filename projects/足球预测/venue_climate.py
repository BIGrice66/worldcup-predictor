"""2026世界杯16场馆气候数据 + 48队气候适应画像
数据来源: FIFA官方场馆信息 + NOAA 30年6-7月均值
"""

# 16个比赛场馆
VENUES = {
    # === 美国 ===
    "Atlanta": {
        "city": "Atlanta, GA", "stadium": "Mercedes-Benz Stadium",
        "avg_temp_C": 28, "humidity": 68, "altitude_m": 320, "indoor": True,
    },
    "Boston": {
        "city": "Foxborough, MA", "stadium": "Gillette Stadium",
        "avg_temp_C": 24, "humidity": 68, "altitude_m": 70, "indoor": False,
    },
    "Dallas": {
        "city": "Arlington, TX", "stadium": "AT&T Stadium",
        "avg_temp_C": 33, "humidity": 60, "altitude_m": 180, "indoor": True,
    },
    "Houston": {
        "city": "Houston, TX", "stadium": "NRG Stadium",
        "avg_temp_C": 32, "humidity": 74, "altitude_m": 15, "indoor": True,
    },
    "KansasCity": {
        "city": "Kansas City, MO", "stadium": "Arrowhead Stadium",
        "avg_temp_C": 28, "humidity": 70, "altitude_m": 275, "indoor": False,
    },
    "LosAngeles": {
        "city": "Inglewood, CA", "stadium": "SoFi Stadium",
        "avg_temp_C": 24, "humidity": 65, "altitude_m": 38, "indoor": True,
    },
    "Miami": {
        "city": "Miami Gardens, FL", "stadium": "Hard Rock Stadium",
        "avg_temp_C": 31, "humidity": 74, "altitude_m": 3, "indoor": False,
    },
    "NewYork": {
        "city": "East Rutherford, NJ", "stadium": "MetLife Stadium",
        "avg_temp_C": 27, "humidity": 65, "altitude_m": 3, "indoor": False,
    },
    "Philadelphia": {
        "city": "Philadelphia, PA", "stadium": "Lincoln Financial Field",
        "avg_temp_C": 27, "humidity": 65, "altitude_m": 12, "indoor": False,
    },
    "SanFrancisco": {
        "city": "Santa Clara, CA", "stadium": "Levi's Stadium",
        "avg_temp_C": 24, "humidity": 62, "altitude_m": 5, "indoor": False,
    },
    "Seattle": {
        "city": "Seattle, WA", "stadium": "Lumen Field",
        "avg_temp_C": 21, "humidity": 68, "altitude_m": 5, "indoor": False,
    },

    # === 墨西哥 ===
    "MexicoCity": {
        "city": "Mexico City", "stadium": "Estadio Azteca",
        "avg_temp_C": 23, "humidity": 55, "altitude_m": 2250, "indoor": False,
    },
    "Monterrey": {
        "city": "Monterrey", "stadium": "Estadio BBVA",
        "avg_temp_C": 30, "humidity": 60, "altitude_m": 540, "indoor": False,
    },
    "Guadalajara": {
        "city": "Guadalajara", "stadium": "Estadio Akron",
        "avg_temp_C": 27, "humidity": 55, "altitude_m": 1566, "indoor": False,
    },

    # === 加拿大 ===
    "Toronto": {
        "city": "Toronto, ON", "stadium": "BMO Field",
        "avg_temp_C": 23, "humidity": 68, "altitude_m": 76, "indoor": False,
    },
    "Vancouver": {
        "city": "Vancouver, BC", "stadium": "BC Place",
        "avg_temp_C": 19, "humidity": 72, "altitude_m": 4, "indoor": True,
    },
}

# 48队气候舒适区: (本国夏季均温°C, 高原适应)
# 起评逻辑: 温度差 > 5°C时出现体能损耗
TEAM_CLIMATE = {
    # === UEFA ===
    "英格兰": (18, False), "德国": (19, False), "荷兰": (18, False),
    "挪威": (15, False), "瑞典": (17, False), "苏格兰": (15, False),
    "捷克": (19, False), "瑞士": (18, False), "奥地利": (19, False),
    "克罗地亚": (25, False), "波黑": (24, False),
    "比利时": (18, False), "法国": (21, False), "葡萄牙": (24, False),
    "西班牙": (27, False), "土耳其": (27, False),

    # === CONMEBOL ===
    "巴西": (26, False), "阿根廷": (24, False), "乌拉圭": (24, False),
    "哥伦比亚": (24, False), "巴拉圭": (26, False),
    "厄瓜多尔": (20, True),  # 基多2850m, 高原适应

    # === CAF ===
    "摩洛哥": (26, False), "埃及": (29, False), "塞内加尔": (28, False),
    "科特迪瓦": (27, False), "加纳": (27, False), "突尼斯": (28, False),
    "阿尔及利亚": (28, False), "南非": (20, False),
    "刚果金": (25, False), "佛得角": (26, False),

    # === AFC ===
    "日本": (27, False), "韩国": (26, False), "伊朗": (32, False),
    "沙特": (35, False), "卡塔尔": (36, False), "伊拉克": (35, False),
    "约旦": (30, False), "乌兹别克": (29, False),
    "澳大利亚": (20, False),

    # === CONCACAF ===
    "美国": (25, False), "墨西哥": (24, True),  # 墨西哥城主场
    "加拿大": (21, False), "巴拿马": (29, False),
    "库拉索": (28, False), "海地": (29, False),

    # === OFC ===
    "新西兰": (16, False),
}
