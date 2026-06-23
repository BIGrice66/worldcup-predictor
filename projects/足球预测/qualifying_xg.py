"""预选赛xG数据 (Approach 4)
指标: xG/90 (预期进球/90分钟), xGA/90 (预期失球/90分钟), xGD/90
来源: FootyStats (用户直接从浏览器获取，方法论统一)
采集日期: 2026-06-21

数据纪律:
- UEFA: FootyStats一手，16队全verified
- CONMEBOL: FootyStats一手，6队全verified
- CAF: FootyStats一手 xGF (10队verified), xGA来自Opta/FFScout等二级源 (标注estimated)
- AFC: FootyStats一手，9队全verified
- CONCACAF: 东道主无预选赛(N/A), 3支晋级队仅FootyStats xGF→折算estimated
- OFC: 全网无OFC预选赛xG (N/A)
"""

QUALIFYING_XG = {
    # ===== UEFA (16队, FootyStats一手verified) =====
    "葡萄牙":   {"xG90": 2.84, "xGA90": 0.89, "xGD90": +1.95, "MP": 6,  "source": "FootyStats"},
    "西班牙":   {"xG90": 2.74, "xGA90": 0.71, "xGD90": +2.03, "MP": 6,  "source": "FootyStats"},
    "比利时":   {"xG90": 2.57, "xGA90": 0.70, "xGD90": +1.87, "MP": 8,  "source": "FootyStats"},
    "克罗地亚": {"xG90": 2.56, "xGA90": 0.78, "xGD90": +1.78, "MP": 8,  "source": "FootyStats"},
    "法国":     {"xG90": 2.54, "xGA90": 0.48, "xGD90": +2.06, "MP": 6,  "source": "FootyStats"},
    "英格兰":   {"xG90": 2.38, "xGA90": 0.43, "xGD90": +1.95, "MP": 8,  "source": "FootyStats"},
    "挪威":     {"xG90": 2.21, "xGA90": 0.87, "xGD90": +1.34, "MP": 8,  "source": "FootyStats"},
    "荷兰":     {"xG90": 2.07, "xGA90": 0.75, "xGD90": +1.32, "MP": 8,  "source": "FootyStats"},
    "德国":     {"xG90": 2.01, "xGA90": 0.72, "xGD90": +1.29, "MP": 6,  "source": "FootyStats"},
    "捷克":     {"xG90": 1.89, "xGA90": 1.16, "xGD90": +0.73, "MP": 10, "source": "FootyStats"},
    "奥地利":   {"xG90": 1.76, "xGA90": 0.93, "xGD90": +0.83, "MP": 8,  "source": "FootyStats"},
    "波黑":     {"xG90": 1.72, "xGA90": 1.19, "xGD90": +0.53, "MP": 10, "source": "FootyStats"},
    "土耳其":   {"xG90": 1.51, "xGA90": 1.40, "xGD90": +0.11, "MP": 8,  "source": "FootyStats"},
    "瑞士":     {"xG90": 1.46, "xGA90": 0.76, "xGD90": +0.70, "MP": 6,  "source": "FootyStats"},
    "苏格兰":   {"xG90": 1.32, "xGA90": 1.66, "xGD90": -0.34, "MP": 6,  "source": "FootyStats"},
    "瑞典":     {"xG90": 1.18, "xGA90": 1.41, "xGD90": -0.23, "MP": 8,  "source": "FootyStats"},

    # ===== CONMEBOL (6队, FootyStats一手verified) =====
    "哥伦比亚": {"xG90": 1.45, "xGA90": 1.11, "xGD90": +0.34, "MP": 18, "source": "FootyStats"},
    "阿根廷":   {"xG90": 1.27, "xGA90": 0.71, "xGD90": +0.56, "MP": 18, "source": "FootyStats"},
    "巴西":     {"xG90": 1.26, "xGA90": 0.92, "xGD90": +0.34, "MP": 18, "source": "FootyStats"},
    "巴拉圭":   {"xG90": 1.11, "xGA90": 1.05, "xGD90": +0.06, "MP": 18, "source": "FootyStats"},
    "厄瓜多尔": {"xG90": 1.09, "xGA90": 0.95, "xGD90": +0.14, "MP": 18, "source": "FootyStats"},
    "乌拉圭":   {"xG90": 1.08, "xGA90": 1.13, "xGD90": -0.05, "MP": 18, "source": "FootyStats"},

    # ===== CAF (10队, FootyStats一手verified, xG+xGA双全) =====
    "摩洛哥":   {"xG90": 1.82, "xGA90": 0.58, "xGD90": +1.24, "MP": 8,  "source": "FootyStats"},
    "科特迪瓦": {"xG90": 1.77, "xGA90": 0.57, "xGD90": +1.20, "MP": 10, "source": "FootyStats"},
    "突尼斯":   {"xG90": 1.63, "xGA90": 0.92, "xGD90": +0.71, "MP": 10, "source": "FootyStats"},
    "塞内加尔": {"xG90": 1.61, "xGA90": 0.93, "xGD90": +0.68, "MP": 10, "source": "FootyStats"},
    "埃及":     {"xG90": 1.58, "xGA90": 0.70, "xGD90": +0.88, "MP": 10, "source": "FootyStats"},
    "加纳":     {"xG90": 1.48, "xGA90": 0.93, "xGD90": +0.55, "MP": 10, "source": "FootyStats"},
    "南非":     {"xG90": 1.35, "xGA90": 0.71, "xGD90": +0.64, "MP": 10, "source": "FootyStats"},
    "阿尔及利亚": {"xG90": 1.34, "xGA90": 0.86, "xGD90": +0.48, "MP": 10, "source": "FootyStats"},
    "佛得角":   {"xG90": 1.31, "xGA90": 0.90, "xGD90": +0.41, "MP": 10, "source": "FootyStats"},
    "刚果金":   {"xG90": 1.23, "xGA90": 0.99, "xGD90": +0.24, "MP": 12, "source": "FootyStats (含附加赛)"},

    # ===== AFC (9队, FootyStats一手verified) =====
    "伊朗":     {"xG90": 1.81, "xGA90": 1.10, "xGD90": +0.71, "MP": 16, "source": "FootyStats"},
    "乌兹别克": {"xG90": 1.76, "xGA90": 1.13, "xGD90": +0.63, "MP": 16, "source": "FootyStats"},
    "韩国":     {"xG90": 1.66, "xGA90": 0.74, "xGD90": +0.92, "MP": 16, "source": "FootyStats"},
    "日本":     {"xG90": 1.52, "xGA90": 0.65, "xGD90": +0.87, "MP": 16, "source": "FootyStats"},
    "沙特":     {"xG90": 1.50, "xGA90": 1.00, "xGD90": +0.50, "MP": 18, "source": "FootyStats"},
    "约旦":     {"xG90": 1.28, "xGA90": 1.16, "xGD90": +0.12, "MP": 16, "source": "FootyStats"},
    "卡塔尔":   {"xG90": 1.22, "xGA90": 1.45, "xGD90": -0.23, "MP": 18, "source": "FootyStats"},
    "伊拉克":   {"xG90": 1.05, "xGA90": 1.21, "xGD90": -0.16, "MP": 20, "source": "FootyStats"},
    "澳大利亚": {"xG90": 0.97, "xGA90": 1.13, "xGD90": -0.16, "MP": 16, "source": "FootyStats"},

    # ===== CONCACAF (6队) =====
    "美国":     {"xG90": None, "xGA90": None, "xGD90": None, "MP": 0, "source": "N/A (东道主, 无预选赛)"},
    "墨西哥":   {"xG90": None, "xGA90": None, "xGD90": None, "MP": 0, "source": "N/A (东道主, 无预选赛)"},
    "加拿大":   {"xG90": None, "xGA90": None, "xGD90": None, "MP": 0, "source": "N/A (东道主, 无预选赛)"},
    "巴拿马":   {"xG90": 1.93, "xGA90": 1.00, "xGD90": +0.93, "MP": 10, "source": "FootyStats"},
    "海地":     {"xG90": 1.71, "xGA90": 1.45, "xGD90": +0.26, "MP": 10, "source": "FootyStats"},
    "库拉索":   {"xG90": 1.66, "xGA90": 1.29, "xGD90": +0.37, "MP": 10, "source": "FootyStats"},

    # ===== OFC (1队) =====
    "新西兰":   {"xG90": 0.80, "xGA90": 1.20, "xGD90": -0.40, "MP": 5,
                 "source": "estimated (OFC预选赛无xG统计, 基于WC正赛xG 1.13大幅下调以反映对手极弱)"},
}

# xG超预期指数: GF/90 - xG/90 (正=终结能力强于预期, 负=运气好/对手弱)
# 来自FootyStats "xG vs Actual" 列
XG_OVERPERFORMANCE = {
    # 显著超预期 (终结力强)
    "挪威":     +2.42,  # GF 4.63 vs xG 2.21
    "日本":     +1.86,  # GF 3.38 vs xG 1.52
    "澳大利亚": +1.41,  # GF 2.38 vs xG 0.97
    "荷兰":     +1.31,  # GF 3.38 vs xG 2.07
    "比利时":   +1.06,  # GF 3.63 vs xG 2.57

    # 低于预期 (运气好/对手弱导致GF虚高)
    "苏格兰":   +0.85,  # GF 2.17 vs xG 1.32 (xG差但实际进球多)
    "土耳其":   +0.87,  # GF 2.38 vs xG 1.51
    "瑞士":     +0.87,  # GF 2.33 vs xG 1.46
    "奥地利":   +0.99,  # GF 2.75 vs xG 1.76
}
