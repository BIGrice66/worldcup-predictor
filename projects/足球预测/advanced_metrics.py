"""⚠️ 辅助数据文件 — 正赛xG规范数据源已迁移至 tournament_xg.json
scoring_model._get_tournament_xg90() 从JSON读取并融合到进攻锐度
此处保留原始采集记录 + 控球率/传球等未迁移数据

高级进攻指标: xG/90(预选赛) + WC正赛xG + 控球率
数据来源: OneFootball, FootyStats, Sofascore, FIFA.com, Fantasy Football Scout
采集日期: 2026-06-21

数据纪律:
- UEFA xG/90: FootyStats/OneFootball, 10支球队verified
- CONMEBOL: Fantasy Football Scout (Colombia only, partial)
- CAF/AFC/CONCACAF/OFC: 无完整预选赛xG数据 (FBref blocked)
- WC正赛xG: Sofascore match reports, 10场verified
- 控球率: FIFA.com + Sofascore, 25+场verified
"""

# ===== 预选赛xG/90 (UEFA, 8-10场) =====
UEFA_XG_QUALIFYING = {
    "葡萄牙":   {"xG90": 2.84, "xGA90": 0.89, "source": "FootyStats/OneFootball"},
    "西班牙":   {"xG90": 2.74, "xGA90": 0.71, "source": "FootyStats/OneFootball"},
    "比利时":   {"xG90": 2.57, "xGA90": None, "source": "FootyStats/OneFootball"},
    "克罗地亚": {"xG90": 2.56, "xGA90": None, "source": "FootyStats/OneFootball"},
    "法国":     {"xG90": 2.54, "xGA90": 0.48, "source": "FootyStats/OneFootball"},
    "英格兰":   {"xG90": 2.38, "xGA90": 0.43, "source": "FootyStats/OneFootball"},
    "挪威":     {"xG90": 2.21, "xGA90": None, "source": "FootyStats/OneFootball"},
    "荷兰":     {"xG90": 2.07, "xGA90": 0.75, "source": "FootyStats/OneFootball"},
    # 荷兰NPxG/90 = 1.74 (定位球/点球抬高了实际输出)
}

# ===== 预选赛xG (CONMEBOL, partial) =====
# 哥伦比亚: 1.45 NPxG/90 (Fantasy Football Scout, best in CONMEBOL)
# 阿根廷: 31 goals (most in CONMEBOL, 18 matches)
# 巴西/乌拉圭/巴拉圭: 28 pts each

# ===== 预选赛xG (CAF, scattered) =====
# 科特迪瓦: #1 xG in CAF, 10 clean sheets (0 goals conceded in 10 matches)
# 摩洛哥: 0.61 xGC/90 (best defense in CAF)
# 阿尔及利亚: 24 GF, weak defense

# ===== WC正赛单场xG (Sofascore verified, matchday 1+2) =====
MATCH_XG = {
    # Matchday 1
    ("英格兰", "克罗地亚"): {"home_xG": 2.82, "away_xG": 0.53, "score": "4-2"},
    ("挪威", "伊拉克"):     {"home_xG": 2.53, "away_xG": 0.77, "score": "4-1"},
    ("厄瓜多尔", "库拉索"): {"home_xG": 3.06, "away_xG": 0.48, "score": "0-0"},
    ("西班牙", "佛得角"):   {"home_xG": 2.16, "away_xG": 0.30, "score": "0-0"},
    ("法国", "塞内加尔"):   {"home_xG": 1.89, "away_xG": 0.50, "score": "3-1"},
    ("德国", "科特迪瓦"):   {"home_xG": 1.83, "away_xG": 1.23, "score": "2-1"},
    ("哥伦比亚", "乌兹别克"): {"home_xG": 1.61, "away_xG": 1.14, "score": "3-1"},
    ("美国", "巴拉圭"):     {"home_xG": 1.35, "away_xG": 0.47, "score": "4-1"},
    ("葡萄牙", "刚果金"):   {"home_xG": 0.07, "away_xG": 0.14, "score": "1-1"},
    ("荷兰", "日本"):       {"home_xG": 0.78, "away_xG": 0.59, "score": "1-1"},
    # Additional matches (team xG differentials)
    # 瑞士 xG+2.48, 德国 xG+3.81 (top overperformers)
    # 土耳其: 62 shots in 2 matches, 0 goals (biggest xG underperformer)
}

# ===== WC正赛控球率 (Sofascore match reports, matchday 1+2) =====
MATCH_POSSESSION = {
    # (team, opponent) -> possession%
    ("葡萄牙", "刚果金"):   80.0,
    ("土耳其", "巴拉圭"):   79.0,
    ("厄瓜多尔", "库拉索"): 75.0,
    ("西班牙", "佛得角"):   74.0,
    ("美国", "巴拉圭"):     72.0,
    ("土耳其", "澳大利亚"): 72.0,
    ("美国", "澳大利亚"):   62.0,
    ("哥伦比亚", "乌兹别克"): 61.0,
    ("挪威", "伊拉克"):     61.0,
    ("摩洛哥", "苏格兰"):   59.0,
    ("德国", "科特迪瓦"):   59.0,
    ("荷兰", "瑞典"):       59.0,
    ("韩国", "墨西哥"):     58.0,
    ("法国", "塞内加尔"):   57.0,
    ("比利时", None):       54.0,  # opening match
}

# ===== 关键传球/创造力 (WC正赛, Matchday 1 leaders, Planet Football) =====
# Breel Embolo 5, Ferdi Kadioglu 5, Joshua Kimmich 5, Maxi Araujo 5, Pedri 5

# ===== 挪威特殊数据 =====
# xG/shot ratio = 0.18 (elite shot selection, best in UEFA qualifying)
# Sander Berge: 98 line-breaking passes, 250 carries (top 3 in UEFA)
# Odegaard: 21 key passes in 5 qualifying matches (4.2 per game)

# ===== 传球准确率 (FIFA.com, tournament to date) =====
# Portugal 92%, Algeria 91%, Turkiye 91%, Uruguay 91%, USA 91%
