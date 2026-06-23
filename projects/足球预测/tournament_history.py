"""48队大赛历史成绩 — P1心理韧性维度数据源
WC2022 + WC2018(半权重) + 洲际杯(最近一届)
收集日期: 2026-06-19
"""

# stage: winner, runner-up, sf, qf, r16, gs, dnq
TOURNAMENT_HISTORY = {
    # === UEFA (16) ===
    "英格兰": {"wc2022": "qf", "continental": "runner-up", "continental_name": "Euro2024", "wc2018": "sf"},
    "法国":   {"wc2022": "runner-up", "continental": "sf", "continental_name": "Euro2024", "wc2018": "winner"},
    "克罗地亚": {"wc2022": "sf", "continental": "gs", "continental_name": "Euro2024", "wc2018": "runner-up"},
    "葡萄牙":  {"wc2022": "qf", "continental": "qf", "continental_name": "Euro2024", "wc2018": "r16"},
    "挪威":    {"wc2022": "dnq", "continental": "dnq", "continental_name": "Euro2024", "wc2018": "dnq"},
    "德国":    {"wc2022": "gs", "continental": "qf", "continental_name": "Euro2024", "wc2018": "gs"},
    "荷兰":    {"wc2022": "qf", "continental": "sf", "continental_name": "Euro2024", "wc2018": "dnq"},
    "比利时":  {"wc2022": "gs", "continental": "r16", "continental_name": "Euro2024", "wc2018": "sf"},
    "奥地利":  {"wc2022": "dnq", "continental": "r16", "continental_name": "Euro2024", "wc2018": "dnq"},
    "瑞士":    {"wc2022": "r16", "continental": "qf", "continental_name": "Euro2024", "wc2018": "r16"},
    "西班牙":  {"wc2022": "r16", "continental": "winner", "continental_name": "Euro2024", "wc2018": "r16"},
    "苏格兰":  {"wc2022": "dnq", "continental": "gs", "continental_name": "Euro2024", "wc2018": "dnq"},
    "瑞典":    {"wc2022": "dnq", "continental": "dnq", "continental_name": "Euro2024", "wc2018": "qf"},
    "土耳其":  {"wc2022": "dnq", "continental": "qf", "continental_name": "Euro2024", "wc2018": "dnq"},
    "捷克":    {"wc2022": "dnq", "continental": "gs", "continental_name": "Euro2024", "wc2018": "dnq"},
    "波黑":    {"wc2022": "dnq", "continental": "dnq", "continental_name": "Euro2024", "wc2018": "dnq"},

    # === CONMEBOL (6) ===
    "阿根廷":  {"wc2022": "winner", "continental": "winner", "continental_name": "CopaAmerica2024", "wc2018": "r16"},
    "厄瓜多尔": {"wc2022": "gs", "continental": "qf", "continental_name": "CopaAmerica2024", "wc2018": "dnq"},
    "巴西":    {"wc2022": "qf", "continental": "qf", "continental_name": "CopaAmerica2024", "wc2018": "qf"},
    "乌拉圭":  {"wc2022": "gs", "continental": "sf", "continental_name": "CopaAmerica2024", "wc2018": "qf"},
    "哥伦比亚": {"wc2022": "dnq", "continental": "runner-up", "continental_name": "CopaAmerica2024", "wc2018": "r16"},
    "巴拉圭":  {"wc2022": "dnq", "continental": "gs", "continental_name": "CopaAmerica2024", "wc2018": "dnq"},

    # === CAF (10) ===
    "摩洛哥":  {"wc2022": "sf", "continental": "qf", "continental_name": "AFCON2023", "wc2018": "gs"},
    "突尼斯":  {"wc2022": "gs", "continental": "gs", "continental_name": "AFCON2023", "wc2018": "gs"},
    "埃及":    {"wc2022": "dnq", "continental": "r16", "continental_name": "AFCON2023", "wc2018": "gs"},
    "阿尔及利亚":{"wc2022": "dnq", "continental": "gs", "continental_name": "AFCON2023", "wc2018": "dnq"},
    "加纳":    {"wc2022": "gs", "continental": "gs", "continental_name": "AFCON2023", "wc2018": "dnq"},
    "佛得角":  {"wc2022": "dnq", "continental": "qf", "continental_name": "AFCON2023", "wc2018": "dnq"},
    "南非":    {"wc2022": "dnq", "continental": "sf", "continental_name": "AFCON2023", "wc2018": "dnq"},
    "科特迪瓦": {"wc2022": "dnq", "continental": "winner", "continental_name": "AFCON2023", "wc2018": "dnq"},
    "塞内加尔": {"wc2022": "r16", "continental": "r16", "continental_name": "AFCON2023", "wc2018": "gs"},
    "刚果金":  {"wc2022": "dnq", "continental": "sf", "continental_name": "AFCON2023", "wc2018": "dnq"},

    # === AFC (9) ===
    "日本":    {"wc2022": "r16", "continental": "qf", "continental_name": "AsianCup2023", "wc2018": "r16"},
    "伊朗":    {"wc2022": "gs", "continental": "sf", "continental_name": "AsianCup2023", "wc2018": "gs"},
    "乌兹别克": {"wc2022": "dnq", "continental": "qf", "continental_name": "AsianCup2023", "wc2018": "dnq"},
    "韩国":    {"wc2022": "r16", "continental": "sf", "continental_name": "AsianCup2023", "wc2018": "gs"},
    "约旦":    {"wc2022": "dnq", "continental": "runner-up", "continental_name": "AsianCup2023", "wc2018": "dnq"},
    "澳大利亚": {"wc2022": "r16", "continental": "qf", "continental_name": "AsianCup2023", "wc2018": "gs"},
    "沙特":    {"wc2022": "gs", "continental": "r16", "continental_name": "AsianCup2023", "wc2018": "gs"},
    "卡塔尔":  {"wc2022": "gs", "continental": "winner", "continental_name": "AsianCup2023", "wc2018": "dnq"},
    "伊拉克":  {"wc2022": "dnq", "continental": "r16", "continental_name": "AsianCup2023", "wc2018": "dnq"},

    # === CONCACAF (6) ===
    "美国":    {"wc2022": "r16", "continental": "sf", "continental_name": "GoldCup2023", "wc2018": "dnq"},
    "墨西哥":  {"wc2022": "gs", "continental": "winner", "continental_name": "GoldCup2023", "wc2018": "r16"},
    "加拿大":  {"wc2022": "gs", "continental": "qf", "continental_name": "GoldCup2023", "wc2018": "dnq"},
    "巴拿马":  {"wc2022": "dnq", "continental": "runner-up", "continental_name": "GoldCup2023", "wc2018": "gs"},
    "海地":    {"wc2022": "dnq", "continental": "gs", "continental_name": "GoldCup2023", "wc2018": "dnq"},
    "库拉索":  {"wc2022": "dnq", "continental": "dnq", "continental_name": "GoldCup2023", "wc2018": "dnq"},

    # === OFC (1) ===
    "新西兰":  {"wc2022": "dnq", "continental": "winner", "continental_name": "OFCNationsCup2024", "wc2018": "dnq"},
}

# 赛事积分映射
WC_POINTS = {"winner": 16, "runner-up": 13, "sf": 10, "qf": 7, "r16": 4, "gs": 1, "dnq": 0}
CONTINENTAL_POINTS = {"winner": 10, "runner-up": 8, "sf": 6, "qf": 4, "r16": 2, "gs": 1, "dnq": 0}
