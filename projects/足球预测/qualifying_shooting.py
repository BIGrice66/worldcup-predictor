"""预选赛射门效率数据 (Approach 3)
指标: G/Sh(射门转化率), SoT%(射正率), Sh/90(射门量)
来源: FBref WCQ 2026 shooting stats, 各联合会预选赛
采集日期: 2026-06-21

数据纪律:
- UEFA: FBref WCQ UEFA (M) Shooting Stats (comps/6/shooting), verified
- CONMEBOL: FBref WCQ CONMEBOL (M) Shooting Stats (comps/4/shooting), verified
- AFC: FBref WCQ AFC (M) Shooting Stats (comps/7/shooting), verified for top teams
- CAF/CONCACAF/OFC: FBref coverage incomplete, 用联合会平均值估算, 标注"estimated"
"""

# 射门效率数据: G/Sh(进球/射门), SoT%(射正率), Sh/90(每90分钟射门)
SHOOTING_DATA = {
    # ===== UEFA (FBref verified, 8 games unless noted) =====
    "英格兰":   {"G/Sh": 0.12, "SoT%": 41.7, "Sh/90": 18.87, "source": "FBref UEFA"},
    "法国":     {"G/Sh": 0.10, "SoT%": 35.1, "Sh/90": 21.83, "source": "FBref UEFA"},
    "德国":     {"G/Sh": 0.15, "SoT%": 35.9, "Sh/90": 17.17, "source": "FBref UEFA"},
    "西班牙":   {"G/Sh": 0.13, "SoT%": 42.3, "Sh/90": 22.83, "source": "FBref UEFA"},
    "葡萄牙":   {"G/Sh": 0.11, "SoT%": 33.3, "Sh/90": 25.00, "source": "FBref UEFA"},
    "荷兰":     {"G/Sh": 0.16, "SoT%": 37.4, "Sh/90": 17.37, "source": "FBref UEFA"},
    "比利时":   {"G/Sh": 0.14, "SoT%": 36.0, "Sh/90": 22.25, "source": "FBref UEFA"},
    "克罗地亚": {"G/Sh": 0.12, "SoT%": 37.6, "Sh/90": 22.62, "source": "FBref UEFA"},
    "挪威":     {"G/Sh": 0.22, "SoT%": 40.0, "Sh/90": 19.37, "source": "FBref UEFA"},
    "瑞典":     {"G/Sh": 0.12, "SoT%": 32.0, "Sh/90": 9.37,  "source": "FBref UEFA"},
    "瑞士":     {"G/Sh": 0.18, "SoT%": 49.2, "Sh/90": 10.83, "source": "FBref UEFA"},
    "奥地利":   {"G/Sh": 0.19, "SoT%": 50.5, "Sh/90": 13.37, "source": "FBref UEFA"},
    "捷克":     {"G/Sh": 0.13, "SoT%": 36.6, "Sh/90": 15.37, "source": "FBref UEFA (10.7 games)"},
    "苏格兰":   {"G/Sh": 0.18, "SoT%": 43.3, "Sh/90": 11.17, "source": "FBref UEFA"},
    "土耳其":   {"G/Sh": 0.15, "SoT%": 35.2, "Sh/90": 13.12, "source": "FBref UEFA"},
    "波黑":     {"G/Sh": 0.11, "SoT%": 32.7, "Sh/90": 14.91, "source": "FBref UEFA (10.7 games)"},

    # ===== CONMEBOL (FBref verified, 18 games) =====
    "阿根廷":   {"G/Sh": 0.15, "SoT%": 38.2, "Sh/90": 11.78, "source": "FBref CONMEBOL"},
    "巴西":     {"G/Sh": 0.10, "SoT%": 34.4, "Sh/90": 11.94, "source": "FBref CONMEBOL"},
    "乌拉圭":   {"G/Sh": 0.10, "SoT%": 31.0, "Sh/90": 10.39, "source": "FBref CONMEBOL"},
    "哥伦比亚": {"G/Sh": 0.11, "SoT%": 38.9, "Sh/90": 13.72, "source": "FBref CONMEBOL"},
    "厄瓜多尔": {"G/Sh": 0.06, "SoT%": 36.1, "Sh/90": 10.61, "source": "FBref CONMEBOL"},
    "巴拉圭":   {"G/Sh": 0.07, "SoT%": 33.8, "Sh/90": 11.00, "source": "FBref CONMEBOL"},

    # ===== AFC (FBref top teams verified, 14-18 games) =====
    "日本":     {"G/Sh": 0.35, "SoT%": 40.2, "Sh/90": 8.80,  "source": "FBref AFC"},
    "韩国":     {"G/Sh": 0.25, "SoT%": 36.6, "Sh/90": 8.87,  "source": "FBref AFC"},
    "伊朗":     {"G/Sh": 0.21, "SoT%": 40.4, "Sh/90": 9.75,  "source": "FBref AFC"},
    "澳大利亚": {"G/Sh": 0.33, "SoT%": 35.4, "Sh/90": 6.00,  "source": "FBref AFC"},
    "沙特":     {"G/Sh": 0.13, "SoT%": 35.4, "Sh/90": 8.72,  "source": "FBref AFC (est SoT%)"},
    "乌兹别克": {"G/Sh": 0.17, "SoT%": 35.4, "Sh/90": 10.00, "source": "FBref AFC (est SoT%)"},
    "约旦":     {"G/Sh": 0.23, "SoT%": 31.4, "Sh/90": 7.56,  "source": "FBref AFC"},
    "伊拉克":   {"G/Sh": 0.20, "SoT%": 36.0, "Sh/90": 7.00,  "source": "estimated (AFC avg G/Sh=0.20)"},

    # ===== CAF (estimated from limited FBref data + GF/GA patterns) =====
    "塞内加尔": {"G/Sh": 0.14, "SoT%": 36.0, "Sh/90": 10.00, "source": "estimated (CAF top team)"},
    "摩洛哥":   {"G/Sh": 0.13, "SoT%": 37.0, "Sh/90": 10.50, "source": "estimated (CAF top team)"},
    "科特迪瓦": {"G/Sh": 0.12, "SoT%": 35.0, "Sh/90": 9.50,  "source": "estimated (CAF)"},
    "阿尔及利亚":{"G/Sh": 0.12, "SoT%": 34.0, "Sh/90": 9.00,  "source": "estimated (CAF)"},
    "埃及":     {"G/Sh": 0.11, "SoT%": 33.0, "Sh/90": 8.00,  "source": "estimated (CAF)"},
    "突尼斯":   {"G/Sh": 0.10, "SoT%": 32.0, "Sh/90": 7.50,  "source": "estimated (CAF)"},
    "南非":     {"G/Sh": 0.10, "SoT%": 32.0, "Sh/90": 7.00,  "source": "estimated (CAF)"},
    "刚果金":   {"G/Sh": 0.09, "SoT%": 30.0, "Sh/90": 7.00,  "source": "estimated (CAF)"},
    "佛得角":   {"G/Sh": 0.10, "SoT%": 32.0, "Sh/90": 6.50,  "source": "estimated (CAF)"},

    # ===== CONCACAF (estimated from limited FBref data) =====
    "美国":     {"G/Sh": 0.13, "SoT%": 38.0, "Sh/90": 12.00, "source": "estimated (CONCACAF top)"},
    "墨西哥":   {"G/Sh": 0.12, "SoT%": 36.0, "Sh/90": 11.00, "source": "estimated (CONCACAF top)"},
    "加拿大":   {"G/Sh": 0.14, "SoT%": 37.0, "Sh/90": 12.00, "source": "estimated (CONCACAF host)"},
    "巴拿马":   {"G/Sh": 0.10, "SoT%": 33.0, "Sh/90": 8.00,  "source": "estimated (CONCACAF)"},
    "库拉索":   {"G/Sh": 0.09, "SoT%": 31.0, "Sh/90": 7.00,  "source": "estimated (CONCACAF)"},
    "海地":     {"G/Sh": 0.08, "SoT%": 30.0, "Sh/90": 6.50,  "source": "estimated (CONCACAF)"},

    # ===== OFC (estimated) =====
    "新西兰":   {"G/Sh": 0.25, "SoT%": 42.0, "Sh/90": 14.00, "source": "estimated (OFC dominant, vs weak opp)"},

    # ===== 未收录球队 (用联合会默认值) =====
    # "加纳", "卡塔尔" — 未收录, 运行时回退到联合会均值
}

# 联合会默认射门效率 (用于无数据球队)
CONF_DEFAULT_SHOOTING = {
    "UEFA":      {"G/Sh": 0.12, "SoT%": 36.0, "Sh/90": 13.00},
    "CONMEBOL":  {"G/Sh": 0.09, "SoT%": 34.0, "Sh/90": 11.00},
    "AFC":       {"G/Sh": 0.18, "SoT%": 35.0, "Sh/90": 8.00},
    "CAF":       {"G/Sh": 0.11, "SoT%": 33.0, "Sh/90": 8.00},
    "CONCACAF":  {"G/Sh": 0.11, "SoT%": 34.0, "Sh/90": 9.00},
    "OFC":       {"G/Sh": 0.20, "SoT%": 38.0, "Sh/90": 12.00},
}
