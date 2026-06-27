"""2026 世界杯 48 队完整数据集 + 模型参数
数据来源: FIFA.com, Transfermarkt, FBref, 各洲足联官网, NBC Sports, USA Today
采集日期: 2026-06-19
"""

# ============================================================
# 一、R1 完整赛果 (已验证，多源交叉一致)
# ============================================================
R1_RESULTS = {
    "A": [("墨西哥", "南非", 2, 0), ("韩国", "捷克", 2, 1)],
    "B": [("加拿大", "波黑", 1, 1), ("卡塔尔", "瑞士", 1, 1)],
    "C": [("巴西", "摩洛哥", 1, 1), ("海地", "苏格兰", 0, 1)],
    "D": [("美国", "巴拉圭", 4, 1), ("澳大利亚", "土耳其", 2, 0)],
    "E": [("德国", "库拉索", 7, 1), ("科特迪瓦", "厄瓜多尔", 1, 0)],
    "F": [("荷兰", "日本", 2, 2), ("瑞典", "突尼斯", 5, 1)],
    "G": [("比利时", "埃及", 1, 1), ("伊朗", "新西兰", 2, 2)],
    "H": [("西班牙", "佛得角", 0, 0), ("沙特", "乌拉圭", 1, 1)],
    "I": [("法国", "塞内加尔", 3, 1), ("伊拉克", "挪威", 1, 4)],
    "J": [("阿根廷", "阿尔及利亚", 3, 0), ("奥地利", "约旦", 3, 1)],
    "K": [("葡萄牙", "刚果金", 1, 1), ("乌兹别克", "哥伦比亚", 1, 3)],
    "L": [("英格兰", "克罗地亚", 4, 2), ("加纳", "巴拿马", 1, 0)],
}

# ============================================================
# 二、R2 赛果 (截至 2026-06-23)
# ============================================================
R2_RESULTS = {
    "A": [("捷克", "南非", 1, 1), ("墨西哥", "韩国", 1, 0)],
    "B": [("瑞士", "波黑", 4, 1), ("加拿大", "卡塔尔", 6, 0)],
    "C": [("巴西", "海地", 3, 0), ("苏格兰", "摩洛哥", 0, 1)],
    "D": [("美国", "澳大利亚", 2, 0), ("土耳其", "巴拉圭", 0, 1)],
    # 6/21 新增 — 来源: CCTV/光明网/QQ/Sina + Sofascore交叉验证
    "E": [("德国", "科特迪瓦", 2, 1), ("库拉索", "厄瓜多尔", 0, 0)],
    "F": [("荷兰", "瑞典", 5, 1), ("日本", "突尼斯", 4, 0)],
    # 6/22 新增 — 来源: 新华社/央视/光明网/China.org.cn/ChinaDaily + Sofascore交叉验证
    "G": [("比利时", "伊朗", 0, 0), ("新西兰", "埃及", 1, 3)],
    "H": [("西班牙", "沙特", 4, 0), ("乌拉圭", "佛得角", 2, 2)],
    # 6/23 新增 — 来源: 光明网/中国日报/央视 + Goal.com/Sofascore交叉验证
    "I": [("法国", "伊拉克", 3, 0), ("挪威", "塞内加尔", 3, 2)],
    "J": [("阿根廷", "奥地利", 2, 0), ("约旦", "阿尔及利亚", 1, 2)],
    # 6/24 新增 — 来源: 新华社/光明网/央视/Tempo + Sofascore交叉验证
    "K": [("葡萄牙", "乌兹别克", 5, 0), ("哥伦比亚", "刚果金", 1, 0)],  # Daniel Muñoz 76'
    "L": [("英格兰", "加纳", 0, 0), ("巴拿马", "克罗地亚", 0, 1)],
}

# ============================================================
# 三、R3 赛果 (截至 2026-06-27)
# 来源: 新华社/光明网/央视/凤凰网/中新网/SkySports/ESPN/AS/livesport.com + Sofascore交叉验证
# A/B/C组 6/24, D/E/F组 6/25, G/H/I组 6/26, J/K/L组 6/27(未赛)
# ============================================================
R3_RESULTS = {
    # 6/24 — 来源: 新华社/央视/光明网/Yonhap + Sofascore交叉验证
    "A": [("墨西哥", "捷克", 3, 0), ("南非", "韩国", 1, 0)],
    "B": [("瑞士", "加拿大", 2, 1), ("波黑", "卡塔尔", 3, 1)],
    "C": [("巴西", "苏格兰", 3, 0), ("摩洛哥", "海地", 4, 2)],
    # 6/25 — 来源: 光明网/凤凰网/中新网/直播吧/SkySports + Sofascore交叉验证
    "D": [("土耳其", "美国", 3, 2), ("巴拉圭", "澳大利亚", 0, 0)],
    "E": [("厄瓜多尔", "德国", 2, 1), ("库拉索", "科特迪瓦", 0, 2)],
    "F": [("日本", "瑞典", 1, 1), ("突尼斯", "荷兰", 1, 3)],
    # 6/26 — 来源: 光明网/新华社/TASS/Orangenews/SkySports/央视 + Sofascore交叉验证
    "G": [("埃及", "伊朗", 1, 1), ("新西兰", "比利时", 1, 5)],
    "H": [("佛得角", "沙特", 0, 0), ("乌拉圭", "西班牙", 0, 1)],
    "I": [("塞内加尔", "伊拉克", 5, 0), ("挪威", "法国", 1, 4)],
    # J/K/L组 6/27美东晚间(北京时间6/28上午), 待赛
}

# ============================================================
# 四、48 队完整数据 (分组、预算赛、防守、阵容、身价)
# 格式: {队名: {group, confederation, qualifying: {P, W, D, L, GF, GA, CS},
#        key_players: [], market_value_eur_m, debut_or_long_absence: bool/str}}
# ============================================================

TEAMS = {
    # ===== Group A =====
    "墨西哥": {
        "group": "A", "confederation": "CONCACAF",
        "qualifying": {"note": "东道主自动晋级"},
        "key_players": ["Edson Álvarez(WestHam)", "Santiago Giménez(AC Milan)", "Raúl Jiménez(Fulham)", "Guillermo Ochoa"],
        "mv_eur_m": 226, "top5_league_ratio": 0.19,
        "note": "5/26五大联赛, 大量球员在墨超和MLS"
    },
    "南非": {
        "group": "A", "confederation": "CAF",
        "qualifying": {"P": 10, "W": 5, "D": 3, "L": 2, "GF": 18, "GA": 12, "CS": 4},
        "key_players": ["Ronwen Williams", "Teboho Mokoena", "Lyle Foster"],
        "mv_eur_m": 95, "top5_league_ratio": 0.12,
    },
    "韩国": {
        "group": "A", "confederation": "AFC",
        "qualifying": {"P": 10, "W": 6, "D": 4, "L": 0, "GF": 20, "GA": 7, "CS": 4, "GD": 13,
                       "note": "不败出线, 11届连续晋级"},
        "key_players": ["Son Heung-min(LAFC)", "Kim Min-jae(Bayern)", "Lee Kang-in(PSG)", "Hwang Hee-chan(Wolves)"],
        "mv_eur_m": 355, "top5_league_ratio": 0.19,
        "note_data": "仅5/26在五大联赛, Son已转会MLS不在五大"
    },
    "捷克": {
        "group": "A", "confederation": "UEFA",
        "qualifying": {"P": 8, "W": 5, "D": 1, "L": 2, "GF": 18, "GA": 8, "CS": 3},
        "key_players": ["Tomáš Souček(WestHam)", "Patrik Schick(Leverkusen)", "Vladimír Coufal(Hoffenheim)", "Adam Hložek(Hoffenheim)"],
        "mv_eur_m": 210, "top5_league_ratio": 0.31,
        "note": "8/26五大联赛, 5人德甲+2人英超+1人法甲, 65%来自捷克国内"
    },

    # ===== Group B =====
    "加拿大": {
        "group": "B", "confederation": "CONCACAF",
        "qualifying": {"note": "东道主自动晋级"},
        "key_players": ["Alphonso Davies(Bayern)", "Jonathan David(Juventus)", "Stephen Eustáquio", "Cyle Larin(Mallorca)"],
        "mv_eur_m": 228, "top5_league_ratio": 0.28,
        "note": "7/25五大联赛, Davies+David+Bombito+Cornelius+Koné+Buchanan+Larin"
    },
    "波黑": {
        "group": "B", "confederation": "UEFA",
        "qualifying": {"P": 8, "W": 5, "D": 2, "L": 1, "GF": 17, "GA": 7, "CS": 3},
        "key_players": ["Edin Džeko(Schalke)", "Sead Kolašinac(Atalanta)", "Amar Dedić(Benfica)", "Ermedin Demirović(Stuttgart)"],
        "mv_eur_m": 130, "top5_league_ratio": 0.19,
        "note": "5/26五大联赛, Džeko在德乙, 大量球员在中欧联赛"
    },
    "卡塔尔": {
        "group": "B", "confederation": "AFC",
        "qualifying": {"P": 12, "W": 5, "D": 2, "L": 5, "GF": 14, "GA": 17, "CS": 3, "GD": -3,
                       "note": "第三轮W4 D1 L5 + 第四轮W1 D1 L0出线"},
        "key_players": ["Akram Afif", "Almoez Ali", "Boualem Khoukhi"],
        "mv_eur_m": 35, "top5_league_ratio": 0.04,
    },
    "瑞士": {
        "group": "B", "confederation": "UEFA",
        "qualifying": {"P": 6, "W": 4, "D": 2, "L": 0, "GF": 14, "GA": 2, "CS": 4, "GD": 12},
        "key_players": ["Granit Xhaka(Sunderland)", "Gregor Kobel(Dortmund)", "Manuel Akanji(Inter)", "Breel Embolo(Rennes)"],
        "mv_eur_m": 340, "top5_league_ratio": 0.81,
        "note": "21/26五大联赛, 7德甲+4英超+4意甲+4西甲+3法甲",
    },

    # ===== Group C =====
    "巴西": {
        "group": "C", "confederation": "CONMEBOL",
        "qualifying": {"P": 18, "W": 8, "D": 4, "L": 6, "GF": 24, "GA": 17, "CS": 6, "GD": 7, "rank": 5},
        "key_players": ["Neymar", "Vinícius Jr.", "Alisson", "Raphinha", "Bruno Guimarães", "Endrick"],
        "mv_eur_m": 928, "top5_league_ratio": 0.81,
    },
    "摩洛哥": {
        "group": "C", "confederation": "CAF",
        "qualifying": {"P": 8, "W": 8, "D": 0, "L": 0, "GF": 22, "GA": 2, "CS": 6, "GD": 20},
        "key_players": ["Achraf Hakimi(PSG)", "Brahim Diaz(RealMadrid)", "Ayoub Bouaddi(Lille)", "Bilal El Khannouss(Stuttgart)"],
        "mv_eur_m": 470, "top5_league_ratio": 0.62,
        "note": "16/26在五大联赛, 全队身价4.7亿欧"
    },
    "海地": {
        "group": "C", "confederation": "CONCACAF",
        "qualifying": {"P": 6, "W": 3, "D": 2, "L": 1, "GF": 9, "GA": 6, "CS": 2},
        "key_players": ["Duckens Nazon", "Jean-Ricner Bellegarde", "Frantzdy Pierrot"],
        "mv_eur_m": 40, "top5_league_ratio": 0.15,
        "debut_or_long_absence": "52年未参赛(1974→2026)",
    },
    "苏格兰": {
        "group": "C", "confederation": "UEFA",
        "qualifying": {"P": 6, "W": 4, "D": 1, "L": 1, "GF": 13, "GA": 7, "CS": 1, "GD": 6},
        "key_players": ["Andy Robertson", "Kieran Tierney", "Scott McTominay", "Billy Gilmour"],
        "mv_eur_m": 280, "top5_league_ratio": 0.73,
    },

    # ===== Group D =====
    "美国": {
        "group": "D", "confederation": "CONCACAF",
        "qualifying": {"note": "东道主自动晋级"},
        "key_players": ["Christian Pulisic", "Weston McKennie", "Gio Reyna", "Folarin Balogun"],
        "mv_eur_m": 440, "top5_league_ratio": 0.73,
    },
    "巴拉圭": {
        "group": "D", "confederation": "CONMEBOL",
        "qualifying": {"P": 18, "W": 7, "D": 7, "L": 4, "GF": 14, "GA": 10, "CS": 10, "GD": 4, "rank": 6},
        "key_players": ["Miguel Almirón", "Julio Enciso(Strasbourg)", "Diego Gómez(Brighton)", "Antonio Sanabria(Cremonese)"],
        "mv_eur_m": 160, "top5_league_ratio": 0.15,
        "note": "4/26五大联赛, 大量在巴西/MLS/巴拉圭联赛"
    },
    "澳大利亚": {
        "group": "D", "confederation": "AFC",
        "qualifying": {"P": 10, "W": 5, "D": 4, "L": 1, "GF": 19, "GA": 10, "CS": 4, "GD": 9},
        "key_players": ["Mathew Ryan(Lens)", "Harry Souttar(SheffUtd)", "Nestory Irankunda(Bayern)", "Jackson Irvine(St.Pauli)"],
        "mv_eur_m": 85, "top5_league_ratio": 0.19,
        "note": "5/26在五大联赛, 大部分在英冠/苏超/比甲"
    },
    "土耳其": {
        "group": "D", "confederation": "UEFA",
        "qualifying": {"P": 6, "W": 4, "D": 1, "L": 1, "GF": 17, "GA": 12, "CS": 1, "GD": 5,
                       "note": "小组第二(仅次西班牙), 附加赛出线"},
        "key_players": ["Hakan Çalhanoğlu(Inter)", "Arda Güler(RealMadrid)", "Kenan Yıldız(Juventus)", "Ferdi Kadıoğlu(Brighton)"],
        "mv_eur_m": 380, "top5_league_ratio": 0.35,
        "note": "9/26五大联赛, 3意甲+3德甲+2英超+1西甲, 其余土超/沙特"
    },

    # ===== Group E =====
    "德国": {
        "group": "E", "confederation": "UEFA",
        "qualifying": {"P": 6, "W": 5, "D": 0, "L": 1, "GF": 16, "GA": 3, "CS": 3, "GD": 13},
        "key_players": ["Manuel Neuer", "Joshua Kimmich", "Jamal Musiala", "Florian Wirtz", "Kai Havertz"],
        "mv_eur_m": 947, "top5_league_ratio": 0.85,
    },
    "库拉索": {
        "group": "E", "confederation": "CONCACAF",
        "qualifying": {"P": 6, "W": 3, "D": 3, "L": 0, "GF": 13, "GA": 3, "CS": 3, "GD": 10},
        "key_players": ["Riechedly Bazoer(Konyaspor)", "Tahith Chong(SheffUtd)", "Armando Obispo(PSV)"],
        "mv_eur_m": 25, "top5_league_ratio": 0.04,
        "note": "0-1/26五大联赛, 大部分在荷甲/土超/荷乙",
        "debut_or_long_absence": "首次参赛",
    },
    "科特迪瓦": {
        "group": "E", "confederation": "CAF",
        "qualifying": {"P": 10, "W": 8, "D": 2, "L": 0, "GF": 27, "GA": 2, "CS": 8, "GD": 25},
        "key_players": ["Franck Kessié", "Amad Diallo", "Nicolas Pépé", "Ibrahim Sangaré"],
        "mv_eur_m": 617, "top5_league_ratio": 0.50,
    },
    "厄瓜多尔": {
        "group": "E", "confederation": "CONMEBOL",
        "qualifying": {"P": 18, "W": 8, "D": 8, "L": 2, "GF": 14, "GA": 5, "CS": 14, "GD": 9, "rank": 2,
                       "note": "扣3分后仍排第2, 南美最佳防守仅失5球"},
        "key_players": ["Moisés Caicedo(Chelsea)", "Piero Hincapié(Arsenal)", "Willian Pacho(PSG)", "Enner Valencia"],
        "mv_eur_m": 250, "top5_league_ratio": 0.23,
        "note_data": "6/26五大联赛, Caicedo切尔西+Hincapié阿森纳+Pacho巴黎+Estupiñán米兰"
    },

    # ===== Group F =====
    "荷兰": {
        "group": "F", "confederation": "UEFA",
        "qualifying": {"P": 8, "W": 6, "D": 2, "L": 0, "GF": 27, "GA": 4, "CS": 5, "GD": 23},
        "key_players": ["Virgil van Dijk", "Frenkie de Jong", "Cody Gakpo", "Ryan Gravenberch"],
        "mv_eur_m": 804, "top5_league_ratio": 0.81,
    },
    "日本": {
        "group": "F", "confederation": "AFC",
        "qualifying": {"P": 10, "W": 7, "D": 2, "L": 1, "GF": 33, "GA": 6, "CS": 6, "GD": 27},
        "key_players": ["Takefusa Kubo", "Wataru Endo", "Kaishu Sano", "Daizen Maeda", "Junya Ito"],
        "mv_eur_m": 271, "top5_league_ratio": 0.50,
    },
    "瑞典": {
        "group": "F", "confederation": "UEFA",
        "qualifying": {"P": 6, "W": 0, "D": 2, "L": 4, "GF": 4, "GA": 12, "CS": 0, "GD": -8,
                       "note": "通过欧国联附加赛晋级"},
        "key_players": ["Alexander Isak", "Viktor Gyökeres", "Anthony Elanga", "Victor Lindelöf"],
        "mv_eur_m": 290, "top5_league_ratio": 0.65,
    },
    "突尼斯": {
        "group": "F", "confederation": "CAF",
        "qualifying": {"P": 10, "W": 9, "D": 1, "L": 0, "GF": 24, "GA": 2, "CS": 8, "GD": 22},
        "key_players": ["Ellyes Skhiri", "Hannibal Mejbri", "Elias Achouri"],
        "mv_eur_m": 95, "top5_league_ratio": 0.23,
    },

    # ===== Group G =====
    "比利时": {
        "group": "G", "confederation": "UEFA",
        "qualifying": {"P": 8, "W": 5, "D": 3, "L": 0, "GF": 29, "GA": 7, "CS": 4, "GD": 22},
        "key_players": ["Kevin De Bruyne", "Thibaut Courtois", "Romelu Lukaku", "Jérémy Doku"],
        "mv_eur_m": 548, "top5_league_ratio": 0.85,
    },
    "埃及": {
        "group": "G", "confederation": "CAF",
        "qualifying": {"P": 10, "W": 8, "D": 2, "L": 0, "GF": 20, "GA": 2, "CS": 8, "GD": 18},
        "key_players": ["Mohamed Salah(Liverpool)", "Omar Marmoush(ManCity)", "Mohamed Abdelmonem(Nice)"],
        "mv_eur_m": 160, "top5_league_ratio": 0.12,
        "note": "仅2.5人在五大联赛(Salah+Marmoush+Abdelmonem), 其余全部国内联赛"
    },
    "伊朗": {
        "group": "G", "confederation": "AFC",
        "qualifying": {"P": 10, "W": 7, "D": 2, "L": 1, "GF": 19, "GA": 8, "CS": 4, "GD": 11, "rank": 1,
                       "note": "第三轮A组第一, 仅客场0-1负卡塔尔"},
        "key_players": ["Mehdi Taremi(Olympiacos)", "Alireza Jahanbakhsh(Dender)", "Saman Ghoddos(Kalba)"],
        "mv_eur_m": 55, "top5_league_ratio": 0.08,
        "note_data": "17/26在国内联赛, 仅2人在五大联赛(均在比利时), Taremi在希腊"
    },
    "新西兰": {
        "group": "G", "confederation": "OFC",
        "qualifying": {"P": 5, "W": 5, "D": 0, "L": 0, "GF": 29, "GA": 1, "CS": 4, "GD": 28},
        "key_players": ["Chris Wood(NottmForest)", "Tyler Bindon(NottmForest)", "Ben Old(SaintEtienne)"],
        "mv_eur_m": 38, "top5_league_ratio": 0.12,
        "note": "3/26五大联赛, 2英超+1法甲, 大部在澳超/英冠",
    },

    # ===== Group H =====
    "西班牙": {
        "group": "H", "confederation": "UEFA",
        "qualifying": {"P": 6, "W": 5, "D": 1, "L": 0, "GF": 21, "GA": 2, "CS": 4, "GD": 19},
        "key_players": ["Rodri", "Pedri", "Lamine Yamal", "Gavi", "Nico Williams", "Dani Olmo"],
        "mv_eur_m": 1220, "top5_league_ratio": 0.85,
    },
    "佛得角": {
        "group": "H", "confederation": "CAF",
        "qualifying": {"P": 10, "W": 7, "D": 2, "L": 1, "GF": 17, "GA": 9, "CS": 5, "GD": 8},
        "key_players": ["Ryan Mendes", "Jamiro Monteiro"],
        "mv_eur_m": 30, "top5_league_ratio": 0.08,
        "debut_or_long_absence": "首次参赛",
    },
    "沙特": {
        "group": "H", "confederation": "AFC",
        "qualifying": {"P": 12, "W": 4, "D": 5, "L": 3, "GF": 13, "GA": 13, "CS": 5, "GD": 0,
                       "note": "第三轮W3 D4 L3 + 第四轮W1 D1 L0出线"},
        "key_players": ["Salem Al Dawsari", "Mohamed Kanno"],
        "mv_eur_m": 40, "top5_league_ratio": 0.04,
    },
    "乌拉圭": {
        "group": "H", "confederation": "CONMEBOL",
        "qualifying": {"P": 18, "W": 7, "D": 7, "L": 4, "GF": 22, "GA": 12, "CS": 9, "GD": 10, "rank": 4},
        "key_players": ["Federico Valverde(RealMadrid)", "Ronald Araujo(Barcelona)", "Rodrigo Bentancur(Tottenham)", "Manuel Ugarte(ManUtd)"],
        "mv_eur_m": 420, "top5_league_ratio": 0.27,
        "note": "7/26五大联赛, 3英超+3西甲+1意甲, Nunez在沙特, 大量巴甲",
    },

    # ===== Group I =====
    "法国": {
        "group": "I", "confederation": "UEFA",
        "qualifying": {"P": 6, "W": 5, "D": 1, "L": 0, "GF": 16, "GA": 4, "CS": 2, "GD": 12},
        "key_players": ["Kylian Mbappé", "N'Golo Kanté", "Ousmane Dembélé", "William Saliba"],
        "mv_eur_m": 1520, "top5_league_ratio": 0.92,
    },
    "塞内加尔": {
        "group": "I", "confederation": "CAF",
        "qualifying": {"P": 10, "W": 7, "D": 3, "L": 0, "GF": 25, "GA": 6, "CS": 7, "GD": 19},
        "key_players": ["Sadio Mané(AlNassr)", "Nicolas Jackson(Chelsea)", "Pape Matar Sarr(Tottenham)", "Ismaïla Sarr(CrystalPalace)"],
        "mv_eur_m": 330, "top5_league_ratio": 0.77,
        "note": "20/26五大联赛, 8法甲+7英超+2德甲+2西甲+1意甲, 仅3人在沙特",
    },
    "伊拉克": {
        "group": "I", "confederation": "AFC",
        "qualifying": {"P": 15, "W": 7, "D": 5, "L": 3, "GF": 14, "GA": 11, "CS": 7, "GD": 3,
                       "note": "第三轮W4 D3 L3→第四轮→第五轮胜阿联酋→附加赛2-1玻利维亚"},
        "key_players": ["Zidane Iqbal(Utrecht)", "Ali Al-Hamadi(Luton)", "Marko Farji(Venezia)"],
        "mv_eur_m": 28, "top5_league_ratio": 0.04,
        "note": "1/26五大联赛(Farji意甲威尼斯), 大部在伊拉克/波兰/荷甲",
    },
    "挪威": {
        "group": "I", "confederation": "UEFA",
        "qualifying": {"P": 8, "W": 8, "D": 0, "L": 0, "GF": 37, "GA": 5, "CS": 4, "GD": 32},
        "key_players": ["Erling Haaland", "Martin Ødegaard", "Alexander Sørloth"],
        "mv_eur_m": 590, "top5_league_ratio": 0.69,
    },

    # ===== Group J =====
    "阿根廷": {
        "group": "J", "confederation": "CONMEBOL",
        "qualifying": {"P": 18, "W": 12, "D": 2, "L": 4, "GF": 31, "GA": 10, "CS": 9, "GD": 21, "rank": 1},
        "key_players": ["Lionel Messi", "Emiliano Martínez", "Lautaro Martínez", "Enzo Fernández"],
        "mv_eur_m": 783, "top5_league_ratio": 0.77,
    },
    "阿尔及利亚": {
        "group": "J", "confederation": "CAF",
        "qualifying": {"P": 10, "W": 8, "D": 1, "L": 1, "GF": 22, "GA": 6, "CS": 5, "GD": 16},
        "key_players": ["Rayan Aït-Nouri(ManCity)", "Amine Gouiri(Marseille)", "Ramy Bensebaini(Dortmund)", "Riyad Mahrez(Al-Ahli)"],
        "mv_eur_m": 200, "top5_league_ratio": 0.50,
        "note": "13/26五大联赛, 6法甲+4德甲+2意甲+1英超, Mahrez在沙特",
    },
    "奥地利": {
        "group": "J", "confederation": "UEFA",
        "qualifying": {"P": 8, "W": 6, "D": 1, "L": 1, "GF": 22, "GA": 4, "CS": 5, "GD": 18},
        "key_players": ["David Alaba(RealMadrid)", "Konrad Laimer(Bayern)", "Marcel Sabitzer(Dortmund)", "Kevin Danso(Tottenham)"],
        "mv_eur_m": 350, "top5_league_ratio": 0.65,
        "note": "17/26五大联赛, 14德甲+1英超+1西甲+1意甲, 德甲为主",
    },
    "约旦": {
        "group": "J", "confederation": "AFC",
        "qualifying": {"P": 10, "W": 5, "D": 4, "L": 1, "GF": 17, "GA": 7, "CS": 5, "GD": 10, "rank": "B2",
                       "note": "第三轮B组第二, 队史首次晋级世界杯"},
        "key_players": ["Musa Al-Taamari", "Yazan Al-Naimat"],
        "mv_eur_m": 23, "top5_league_ratio": 0.04,
        "debut_or_long_absence": "首次参赛",
    },

    # ===== Group K =====
    "葡萄牙": {
        "group": "K", "confederation": "UEFA",
        "qualifying": {"P": 6, "W": 4, "D": 1, "L": 1, "GF": 20, "GA": 7, "CS": 2, "GD": 13},
        "key_players": ["Cristiano Ronaldo", "Bruno Fernandes", "Rafael Leão", "Rúben Dias"],
        "mv_eur_m": 1010, "top5_league_ratio": 0.81,
    },
    "刚果金": {
        "group": "K", "confederation": "CAF",
        "qualifying": {"P": 10, "W": 7, "D": 1, "L": 2, "GF": 15, "GA": 6, "CS": 6, "GD": 9,
                       "note": "附加赛出线: 半决赛点球胜尼日利亚, 决赛1-0喀麦隆, 洲际附加赛1-0牙买加"},
        "key_players": ["Chancel Mbemba", "Yoane Wissa", "Aaron Wan-Bissaka"],
        "mv_eur_m": 110, "top5_league_ratio": 0.38,
        "debut_or_long_absence": "52年未参赛(1974扎伊尔→2026)",
    },
    "乌兹别克": {
        "group": "K", "confederation": "AFC",
        "qualifying": {"P": 10, "W": 6, "D": 3, "L": 1, "GF": 13, "GA": 8, "CS": 5, "GD": 5, "rank": "A2"},
        "key_players": ["Eldor Shomurodov", "Jaloliddin Masharipov", "Oston Urunov"],
        "mv_eur_m": 45, "top5_league_ratio": 0.08,
        "debut_or_long_absence": "首次参赛",
    },
    "哥伦比亚": {
        "group": "K", "confederation": "CONMEBOL",
        "qualifying": {"P": 18, "W": 7, "D": 7, "L": 4, "GF": 28, "GA": 18, "CS": 6, "GD": 10, "rank": 3},
        "key_players": ["Luis Díaz(Bayern)", "Daniel Muñoz(CrystalPalace)", "Jefferson Lerma(CrystalPalace)", "James Rodríguez(Minnesota)"],
        "mv_eur_m": 320, "top5_league_ratio": 0.31,
        "note": "8/26五大联赛, Diaz拜仁, 大量在巴甲/葡超/MLS",
    },

    # ===== Group L =====
    "英格兰": {
        "group": "L", "confederation": "UEFA",
        "qualifying": {"P": 8, "W": 8, "D": 0, "L": 0, "GF": 22, "GA": 0, "CS": 8, "GD": 22},
        "key_players": ["Harry Kane", "Jude Bellingham", "Declan Rice", "Bukayo Saka"],
        "mv_eur_m": 1360, "top5_league_ratio": 0.88,
    },
    "克罗地亚": {
        "group": "L", "confederation": "UEFA",
        "qualifying": {"P": 8, "W": 7, "D": 1, "L": 0, "GF": 26, "GA": 4, "CS": 5, "GD": 22},
        "key_players": ["Luka Modrić", "Joško Gvardiol", "Mateo Kovačić"],
        "mv_eur_m": 380, "top5_league_ratio": 0.73,
    },
    "加纳": {
        "group": "L", "confederation": "CAF",
        "qualifying": {"P": 10, "W": 8, "D": 1, "L": 1, "GF": 24, "GA": 7, "CS": 6, "GD": 17},
        "key_players": ["Thomas Partey(Villarreal)", "Mohamed Kudus", "Antoine Semenyo(ManCity)", "Inaki Williams(Athletic)", "Jordan Ayew(Leicester)"],
        "mv_eur_m": 280, "top5_league_ratio": 0.58,
        "note": "15/26在五大联赛, 英超核心众多"
    },
    "巴拿马": {
        "group": "L", "confederation": "CONCACAF",
        "qualifying": {"P": 6, "W": 3, "D": 3, "L": 0, "GF": 9, "GA": 4, "CS": 3, "GD": 5},
        "key_players": ["Amir Murillo(Besiktas)", "Aníbal Godoy(SanDiego)", "José Córdoba(Norwich)"],
        "mv_eur_m": 30, "top5_league_ratio": 0.04,
        "note": "0/26五大联赛, 主要分布在墨超/MLS/中美洲联赛",
    },
}

# ============================================================
# 四、陌生度溢价适用队
# ============================================================
DEBUT_PREMIUM = {
    "库拉索": "首次参赛",          # 第一场+12, 第二场+6, 第三场+3
    "佛得角": "首次参赛",
    "乌兹别克": "首次参赛",
    "约旦": "首次参赛",
    "刚果金": "52年未参赛(1974扎伊尔→2026)",
    "海地": "52年未参赛(1974→2026)",
}

# ============================================================
# 五、模型参数
# ============================================================
WEIGHTS = {
    "豪门核心占比": 0.12,
    "近一年表现": 0.10,
    "关键位置硬度": 0.21,
    "实大于名溢价": 0.14,
    "防守韧性": 0.17,
    "心理韧性": 0.16,
    "进攻锐度": 0.10,
}

LOGISTIC_K = 11  # Δ/k 映射到胜率

PREMIUM_SCHEDULE = {1: 12, 2: 6, 3: 3}  # 第N场溢价分

# ============================================================
# 5.5、阵容平均年龄 (老化折扣信号)
# 来源: RotoWire / Transfermarkt 2026-06-04 官方26人名单统计
# 交叉验证: givemesport.com, gogoal.com.tw
# ============================================================
SQUAD_AVG_AGE = {
    "科特迪瓦": 25.35, "厄瓜多尔": 25.58, "波黑": 25.92, "摩洛哥": 25.92,
    "突尼斯": 26.15, "西班牙": 26.19, "挪威": 26.35, "南非": 26.35,
    "加拿大": 26.42, "加纳": 26.42, "美国": 26.42, "阿尔及利亚": 26.46,
    "法国": 26.58, "英格兰": 26.62, "塞内加尔": 26.62, "伊拉克": 26.65,
    "澳大利亚": 26.88, "瑞典": 27.00, "海地": 27.08, "比利时": 27.12,
    "日本": 27.19, "捷克": 27.23, "土耳其": 27.23, "荷兰": 27.27,
    "韩国": 27.46, "墨西哥": 27.50, "库拉索": 27.54, "德国": 27.54,
    "葡萄牙": 27.54, "新西兰": 27.62, "瑞士": 27.81, "克罗地亚": 27.88,
    "沙特": 27.96, "乌兹别克": 27.96, "约旦": 28.08, "奥地利": 28.12,
    "乌拉圭": 28.19, "刚果金": 28.50, "巴拉圭": 28.54, "阿根廷": 28.62,
    "巴西": 28.65, "埃及": 28.69, "苏格兰": 28.73, "卡塔尔": 28.92,
    "佛得角": 29.23, "哥伦比亚": 29.58, "伊朗": 29.81, "巴拿马": 30.00,
}
# 全48队均值: 27.33, 范围: 25.35-30.00

# 30+球员数 (同一来源: RotoWire / Transfermarkt 2026-06-04)
SQUAD_SENIOR_COUNT = {
    "科特迪瓦": 4, "厄瓜多尔": 3, "波黑": 4, "摩洛哥": 6,
    "突尼斯": 7, "西班牙": 6, "挪威": 4, "南非": 7,
    "加拿大": 5, "加纳": 6, "美国": 3, "阿尔及利亚": 4,
    "法国": 7, "英格兰": 8, "塞内加尔": 6, "伊拉克": 3,
    "澳大利亚": 5, "瑞典": 5, "海地": 4, "比利时": 6,
    "日本": 4, "捷克": 4, "土耳其": 5, "荷兰": 6,
    "韩国": 5, "墨西哥": 6, "库拉索": 5, "德国": 7,
    "葡萄牙": 8, "新西兰": 5, "瑞士": 5, "克罗地亚": 6,
    "沙特": 4, "乌兹别克": 7, "约旦": 7, "奥地利": 5,
    "乌拉圭": 6, "刚果金": 8, "巴拉圭": 12, "阿根廷": 9,
    "巴西": 11, "埃及": 12, "苏格兰": 12, "卡塔尔": 11,
    "佛得角": 11, "哥伦比亚": 12, "伊朗": 16, "巴拿马": 13,
}

# 33+球员数 (Sporting News 2026-06 squad lists, HTML解析)
# 精确捕获\"核心老化\"信号 — 30-32岁仍在巅峰, 33+才是真老化
# 墨西哥缺Age列, 取同档位(30+6个)的中位数估算
SQUAD_33PLUS_COUNT = {
    "科特迪瓦": 1, "厄瓜多尔": 2, "波黑": 1, "摩洛哥": 3,
    "突尼斯": 0, "西班牙": 1, "挪威": 1, "南非": 2,
    "加拿大": 1, "加纳": 2, "美国": 1, "阿尔及利亚": 2,
    "法国": 1, "英格兰": 2, "塞内加尔": 5, "伊拉克": 2,
    "澳大利亚": 5, "瑞典": 1, "海地": 3, "比利时": 7,
    "日本": 3, "捷克": 4, "土耳其": 1, "荷兰": 3,
    "韩国": 4, "墨西哥": 4, "库拉索": 3, "德国": 4,
    "葡萄牙": 2, "新西兰": 4, "瑞士": 4, "克罗地亚": 4,
    "沙特": 4, "乌兹别克": 4, "约旦": 4, "奥地利": 2,
    "乌拉圭": 3, "刚果金": 2, "巴拉圭": 6, "阿根廷": 5,
    "巴西": 6, "埃及": 5, "苏格兰": 3, "卡塔尔": 8,
    "佛得角": 5, "哥伦比亚": 7, "伊朗": 7, "巴拿马": 6,
}

# ============================================================
# 六、联盟防守强度折算系数 (基于历史世界杯+预算赛对手质量)
# ============================================================
CONFEDERATION_DEFENSE_WEIGHT = {
    "UEFA": 1.00,
    "CONMEBOL": 0.95,
    "CAF": 0.65,
    "AFC": 0.63,
    "CONCACAF": 0.58,
    "OFC": 0.50,
}

# ============================================================
# 六-A-2、防守正赛现实校准 (基于R1+R2 WC赛果, 2026-06-22)
# 方法: WC实际GA/90 ÷ 预选赛GA/90, 按洲联聚合
#   CONMEBOL 1.5x (预选赛全打强队, 防守数据最接近真实)
#   UEFA 1.8x
#   AFC 2.3x (预选赛底部弱队拉低失球)
#   CAF 2.9x (预选赛大量鱼腩, GA严重虚低)
#   CONCACAF 3.3x (仅3非东道主, 样本小)
# 最终系数 = 40% WC实测 + 60% 领域先验(1.0), 向1.0收缩防小样本过拟合
# 应用于 calc_defense_score 中的 weight, 降低虚高的防守分
# ============================================================
DEFENSE_CONF_REALITY = {
    "UEFA": 0.83,       # 0.4*(0.79/1.38) + 0.6 = 0.83
    "CONMEBOL": 0.87,   # 0.4*(0.67/1.00) + 0.6 = 0.87
    "CAF": 0.74,        # 0.4*(0.55/1.62) + 0.6 = 0.74
    "AFC": 0.78,        # 0.4*(0.88/2.00) + 0.6 = 0.78
    "CONCACAF": 0.72,   # 0.4*(0.72/2.40) + 0.6 = 0.72
    "OFC": 0.72,        # limited data, conservative
}

# ============================================================
# 六-B、洲联进攻xG折算系数 (基于R1+R2 WC赛果校准, 2026-06-21)
# 方法: WC实际GF/90 ÷ 预选赛xG/90, 按洲联聚合
#   UEFA 1.02 (预选赛对手强度≈WC, xG直接可用)
#   CONMEBOL 1.19 (预选赛全打南美前50, xG被低估)
#   CAF 0.47 (预选赛大量鱼腩, xG严重虚高)
#   AFC 0.92 (预选赛底部弱队拉高xG)
#   CONCACAF 0.88 (仅3非东道主, 样本小)
# 最终系数 = 40% WC实测 + 60% 领域先验, 向1.0收缩防小样本过拟合
# ============================================================
CONFED_XG_MULTIPLIER = {
    "UEFA": 1.00,       # 预选赛xG直接可用(对手强度≈WC)
    "CONMEBOL": 1.12,   # 预选赛全打强队→xG被低估, WC表现更好
    "CAF": 0.62,        # 预选赛大量鱼腩→xG虚高, WC进球骤降
    "AFC": 0.90,        # 预选赛底部弱→xG略虚高
    "CONCACAF": 0.80,   # 仅3非东道主样本, 偏保守
    "OFC": 0.60,        # 预选赛对手半业余→xG严重虚高(NZ已手动打折)
}

# ============================================================
# 七、FIFA官方抽签位序 (Pos1-4)
# R1=1v2,3v4  R2=1v3,4v2  R3=1v4,2v3
# ============================================================
GROUP_DRAW_ORDER = {
    "A": ["墨西哥", "南非", "韩国", "捷克"],
    "B": ["加拿大", "波黑", "卡塔尔", "瑞士"],
    "C": ["巴西", "摩洛哥", "海地", "苏格兰"],
    "D": ["美国", "巴拉圭", "澳大利亚", "土耳其"],
    "E": ["德国", "库拉索", "科特迪瓦", "厄瓜多尔"],
    "F": ["荷兰", "日本", "瑞典", "突尼斯"],
    "G": ["比利时", "埃及", "伊朗", "新西兰"],
    "H": ["西班牙", "佛得角", "沙特", "乌拉圭"],
    "I": ["法国", "塞内加尔", "伊拉克", "挪威"],
    "J": ["阿根廷", "阿尔及利亚", "奥地利", "约旦"],
    "K": ["葡萄牙", "刚果金", "乌兹别克", "哥伦比亚"],
    "L": ["英格兰", "克罗地亚", "加纳", "巴拿马"],
}

# ============================================================
# 八、预算赛对手强度数据库 (联网交叉验证)
# CONMEBOL 18场打全部9队, 对手质量为联盟均值 ~68
# UEFA 各队对手差异极大, 从安道尔(8)到意大利(85)
# CAF/AFC/CONCACAF 使用身价残差法估算 (qualifying_opponent_quality)
# ============================================================

# 对手强度评分 (0-100): 基于FIFA排名区间 + 大赛经验 + 阵容身价
OPPONENT_STRENGTH = {
    # UEFA 强队
    "意大利": 85, "法国": 92, "西班牙": 90, "英格兰": 88, "德国": 85,
    "荷兰": 82, "葡萄牙": 82, "比利时": 78, "克罗地亚": 72,
    # UEFA 中上
    "波兰": 62, "土耳其": 62, "塞尔维亚": 65, "乌克兰": 58, "威尔士": 55,
    "瑞典": 55, "瑞士": 65, "奥地利": 58, "丹麦": 58, "捷克": 55,
    "苏格兰": 52, "挪威": 65, "匈牙利": 50, "斯洛伐克": 48,
    # UEFA 中等
    "爱尔兰": 42, "北爱尔兰": 35, "芬兰": 40, "冰岛": 40, "斯洛文尼亚": 38, "格鲁吉亚": 48,
    "阿尔巴尼亚": 38, "罗马尼亚": 42, "希腊": 42, "以色列": 32,
    "波黑": 40, "北马其顿": 32, "黑山": 30, "保加利亚": 28,
    # UEFA 弱队
    "白俄罗斯": 22, "卢森堡": 18, "科索沃": 25, "亚美尼亚": 22,
    "拉脱维亚": 28, "立陶宛": 20, "爱沙尼亚": 18, "阿塞拜疆": 15,
    "哈萨克斯坦": 15, "塞浦路斯": 15, "法罗群岛": 12, "摩尔多瓦": 12,
    # UEFA 鱼腩
    "马耳他": 10, "安道尔": 8, "列支敦士登": 5, "直布罗陀": 5, "圣马力诺": 3,
    # CONMEBOL
    "阿根廷": 92, "巴西": 85, "乌拉圭": 78, "哥伦比亚": 75,
    "厄瓜多尔": 72, "巴拉圭": 68, "委内瑞拉": 55, "智利": 58,
    "秘鲁": 52, "玻利维亚": 50,
    # CAF
    "摩洛哥": 72, "塞内加尔": 68, "埃及": 55, "尼日利亚": 65,
    "喀麦隆": 58, "科特迪瓦": 65, "阿尔及利亚": 62, "加纳": 58,
    "突尼斯": 52, "南非": 48, "刚果金": 48,
    # AFC
    "日本": 65, "韩国": 60, "伊朗": 58, "澳大利亚": 55,
    "沙特": 42, "卡塔尔": 40, "伊拉克": 35, "乌兹别克": 38,
    "约旦": 35, "阿联酋": 45,

    # AFC (补充)
    "澳大利亚": 58, "阿联酋": 45, "印尼": 25, "中国": 28, "巴林": 22,
    "阿曼": 28, "巴勒斯坦": 18, "科威特": 15, "吉尔吉斯斯坦": 12, "朝鲜": 15,
    # CAF (补充)
    "布基纳法索": 38, "马里": 45, "几内亚": 40, "赞比亚": 28, "贝宁": 25,
    "苏丹": 18, "卢旺达": 12, "埃塞俄比亚": 10, "安哥拉": 35, "多哥": 28,
    "尼日尔": 10, "乌干达": 22, "佛得角": 32, "加蓬": 38, "利比亚": 28,
    "毛里塔尼亚": 12, "乍得": 5, "塞舌尔": 3, "冈比亚": 15, "利比里亚": 10,
    "斯威士兰": 5, "毛里求斯": 5, "赤道几内亚": 8, "圣多美和普林西比": 3,
    # CONCACAF (补充)
    "库拉索": 30, "海地": 35, "巴拿马": 38,

    # CONCACAF (补充, 基于FIFA排名/NBC Sports 2026-06-21)
    "牙买加": 45, "哥斯达黎加": 45, "洪都拉斯": 35, "危地马拉": 30,
    "萨尔瓦多": 22, "苏里南": 28, "尼加拉瓜": 15, "圭亚那": 12,
    "特立尼达和多巴哥": 32, "百慕大": 8,

    "萨尔瓦多": 25, "苏里南": 22, "尼加拉瓜": 12, "圭亚那": 10, "伯利兹": 5,
    "圣基茨和尼维斯": 3, "安提瓜和巴布达": 10, "多米尼克": 5, "开曼群岛": 3,
    # CONCACAF
    "美国": 68, "墨西哥": 60, "加拿大": 58, "哥斯达黎加": 45,
    "巴拿马": 35, "牙买加": 40, "洪都拉斯": 32,
    # OFC
    "新西兰": 30,
    # OFC (来源: OFC官网/Yahoo Sports 2026-06-21)
    "塔希提": 10, "瓦努阿图": 8, "萨摩亚": 5, "斐济": 12, "新喀里多尼亚": 10,
}

# 预算赛对手名单: {队名: [对手1, 对手2, ...]}
# CONMEBOL用特殊标记"ALL_CONMEBOL"表示打全部9队
QUALIFYING_OPPONENTS = {
    # === UEFA (联网查询) ===
    "英格兰":   ["塞尔维亚", "阿尔巴尼亚", "拉脱维亚", "安道尔"],          # Group K
    "法国":     ["乌克兰", "冰岛", "阿塞拜疆"],                            # Group D
    "西班牙":   ["土耳其", "格鲁吉亚", "保加利亚"],                        # Group E
    "荷兰":     ["波兰", "芬兰", "立陶宛", "马耳他"],                      # Group G
    "德国":     ["斯洛伐克", "北爱尔兰", "卢森堡"],                        # Group A
    "葡萄牙":   ["匈牙利", "爱尔兰", "亚美尼亚"],                          # Group F
    "比利时":   ["威尔士", "北马其顿", "哈萨克斯坦", "列支敦士登"],         # Group J
    "克罗地亚": ["捷克", "黑山", "法罗群岛", "直布罗陀"],                   # Group L
    "瑞士":     ["瑞典", "斯洛文尼亚", "科索沃"],                          # Group B
    "挪威":     ["意大利", "以色列", "爱沙尼亚", "摩尔多瓦"],              # Group I
    "瑞典":     ["瑞士", "斯洛文尼亚", "科索沃"],                          # Group B (同瑞士)
    "奥地利":   ["比利时", "威尔士", "北马其顿", "哈萨克斯坦", "列支敦士登"],  # Group J
    "苏格兰":   ["丹麦", "希腊", "白俄罗斯"],                              # Group C estimate
    "土耳其":   ["西班牙", "格鲁吉亚", "保加利亚"],                        # Group E (同西班牙)
    "捷克":     ["克罗地亚", "黑山", "法罗群岛", "直布罗陀"],              # Group L (同克罗地亚)
    "波黑":     ["罗马尼亚", "塞浦路斯", "圣马力诺"],                      # estimate Group H

    # === CONMEBOL (18场联赛制, 打全部9队) ===
    "阿根廷":   "ALL_CONMEBOL",
    "巴西":     "ALL_CONMEBOL",
    "乌拉圭":   "ALL_CONMEBOL",
    "哥伦比亚": "ALL_CONMEBOL",
    "厄瓜多尔": "ALL_CONMEBOL",
    "巴拉圭":   "ALL_CONMEBOL",


    # === AFC (联网查询, 来源: FIFA.com/NBC Sports 2026-06-21) ===
    # Group A: Iran(1), Uzbekistan(2), UAE(3), Qatar(4), Kyrgyzstan(5), North Korea(6)
    "伊朗":     ["乌兹别克", "阿联酋", "卡塔尔", "吉尔吉斯斯坦", "朝鲜"],
    "乌兹别克": ["伊朗", "阿联酋", "卡塔尔", "吉尔吉斯斯坦", "朝鲜"],
    "卡塔尔":   ["伊朗", "乌兹别克", "阿联酋", "吉尔吉斯斯坦", "朝鲜"],
    # Group B: South Korea(1), Jordan(2), Iraq(3), Oman(4), Palestine(5), Kuwait(6)
    "韩国":     ["约旦", "伊拉克", "阿曼", "巴勒斯坦", "科威特"],
    "约旦":     ["韩国", "伊拉克", "阿曼", "巴勒斯坦", "科威特"],
    "伊拉克":   ["韩国", "约旦", "阿曼", "巴勒斯坦", "科威特"],
    # Group C: Japan(1), Australia(2), Saudi Arabia(3), Indonesia(4), China(5), Bahrain(6)
    "日本":     ["澳大利亚", "沙特", "印尼", "中国", "巴林"],
    "澳大利亚": ["日本", "沙特", "印尼", "中国", "巴林"],
    "沙特":     ["日本", "澳大利亚", "印尼", "中国", "巴林"],

    # === CAF (来源: FIFA.com/Wikipedia/NBC Sports 2026-06-21, 交叉验证) ===
    # Group A: Egypt(1), Burkina Faso(2), Sierra Leone(3), Guinea-Bissau(4), Ethiopia(5), Djibouti(6)
    "埃及":     ["布基纳法索", "塞拉利昂", "几内亚比绍", "埃塞俄比亚", "吉布提"],
    # Group B: Senegal(1), DR Congo(2), Sudan(3), Togo(4), Mauritania(5), South Sudan(6)
    "塞内加尔": ["刚果金", "苏丹", "多哥", "毛里塔尼亚", "南苏丹"],
    "刚果金":   ["塞内加尔", "苏丹", "多哥", "毛里塔尼亚", "南苏丹"],
    # Group C: South Africa(1), Nigeria(2), Benin(3), Lesotho(4), Rwanda(5), Zimbabwe(6)
    "南非":     ["尼日利亚", "贝宁", "莱索托", "卢旺达", "津巴布韦"],
    # Group D: Cape Verde(1), Cameroon(2), Libya(3), Angola(4), Mauritius(5), Eswatini(6)
    "佛得角":   ["喀麦隆", "利比亚", "安哥拉", "毛里求斯", "斯威士兰"],
    # Group E: Morocco(1), Niger(2), Tanzania(3), Zambia(4), Congo(5)
    "摩洛哥":   ["尼日尔", "坦桑尼亚", "赞比亚", "刚果(布)"],
    # Group F: Ivory Coast(1), Gabon(2), Gambia(3), Kenya(4), Burundi(5), Seychelles(6)
    "科特迪瓦": ["加蓬", "冈比亚", "肯尼亚", "布隆迪", "塞舌尔"],
    # Group G: Algeria(1), Uganda(2), Mozambique(3), Guinea(4), Botswana(5), Somalia(6)
    "阿尔及利亚": ["乌干达", "莫桑比克", "几内亚", "博茨瓦纳", "索马里"],
    # Group H: Tunisia(1), Namibia(2), Liberia(3), Malawi(4), Equatorial Guinea(5), São Tomé(6)
    "突尼斯":   ["纳米比亚", "利比里亚", "马拉维", "赤道几内亚", "圣多美和普林西比"],
    # Group I: Ghana(1), Madagascar(2), Mali(3), Comoros(4), Central African Rep.(5), Chad(6)
    "加纳":     ["马达加斯加", "马里", "科摩罗", "中非", "乍得"],

    # === CONCACAF (来源: NBC Sports/FIFA.com 2026-06-21, 交叉验证) ===
    # Group A: Panama(1), Suriname(2), Guatemala(3), El Salvador(4)
    "巴拿马":   ["苏里南", "危地马拉", "萨尔瓦多"],
    # Group B: Curaçao(1), Jamaica(2), Trinidad & Tobago(3), Bermuda(4)
    "库拉索":   ["牙买加", "特立尼达和多巴哥", "百慕大"],
    # Group C: Haiti(1), Honduras(2), Costa Rica(3), Nicaragua(4)
    "海地":     ["洪都拉斯", "哥斯达黎加", "尼加拉瓜"],

    # === OFC (来源: OFC官网/Yahoo Sports 2026-06-21) ===
    "新西兰":   ["塔希提", "瓦努阿图", "萨摩亚", "斐济", "新喀里多尼亚"],

    # === 其他联合会 → 回退到 PPG残差法 ===
}

# ============================================================
# 九、中卫质量评分 (CB Quality, 0-100)
# 基于中卫组合的俱乐部层级、欧冠经验、身价、国家队表现综合评定
# 用途: 防守公式的贝叶斯先验, 防止小样本预选赛失球过度惩罚强队
# ============================================================
CB_QUALITY = {
    # Tier 0: 世界顶级 (95+)
    "法国": 96,       # Saliba(Arsenal)+Konaté(Liverpool)+Upamecano(Bayern)+L.Hernandez(PSG)

    # Tier 1: 顶级 (85-89)
    "荷兰": 89,       # Van Dijk(Liverpool)+De Vrij(Inter)+Ake(ManCity)+De Ligt(ManUtd)+Van de Ven(Tottenham)
    "巴西": 87,       # Marquinhos(PSG)+Gabriel(Arsenal)+Militao(RealMadrid)+Bremer(Juventus)
    "葡萄牙": 85,     # Rúben Dias(ManCity)+Inácio(Sporting)+A.Silva(Benfica)+Veiga(Juventus)

    # Tier 2: 准顶级 (80-84)
    "阿根廷": 84,     # Romero(Tottenham)+Lisandro(ManUtd)+Otamendi(Benfica)+Balerdi(Marseille)
    "德国": 82,       # Rüdiger(RealMadrid)+Schlotterbeck(Dortmund)+Tah(Leverkusen)+Anton(Dortmund)
    "英格兰": 80,     # Stones(ManCity)+Guehi(Chelsea)+Konsa(Villa)+Branthwaite(Everton)+Colwill(Chelsea)
    "乌拉圭": 81,     # Araujo(Barcelona)+Giménez(Atletico)+Olivera(Napoli)+Bueno(Wolves)

    # Tier 3: 良好 (75-79)
    "西班牙": 79,     # Cubarsí(Barcelona)+LeNormand(Atletico)+Vivian(Athletic)+Asencio(RealMadrid)+PauTorres(Villa)
    "比利时": 76,     # Faes(Leicester)+Debast(Sporting)+Theate(Frankfurt)+Al-Dakhil(Stuttgart)
    "克罗地亚": 78,   # Gvardiol(ManCity)+Šutalo(Ajax)+Erlić(Bologna)
    "瑞士": 79,       # Akanji(Inter)+Schär(Newcastle)+Elvedi(M'gladbach)
    "塞内加尔": 78,   # Koulibaly(AlHilal)+Diallo(PSG)+Niakhaté(Lyon)
    "厄瓜多尔": 78,   # Hincapié(Arsenal)+Pacho(PSG)+Torres(SantosL)
    "摩洛哥": 74,     # Aguerd(WestHam)+Saiss(Al-Shabab)+Dari(Brest)

    # Tier 4: 中等偏上 (68-74)
    "奥地利": 74,     # Danso(Tottenham)+Lienhart(Freiburg)+Wöber(Leeds)+Posch(Bologna)
    "哥伦比亚": 72,   # Cuesta(Genk)+Mina(Cagliari)+Lucumí(Bologna)+Mosquera(Villarreal)
    "挪威": 71,       # Østigård(Rennes)+Ajer(Brentford)+Hanche-Olsen(Mainz)
    "巴拉圭": 68,     # Balbuena(Dynamo)+Alderete(Getafe)+Gómez(Miami)
    "乌克兰": 70,     # Zabarnyi(Bournemouth)+Matviyenko(Shakhtar)
    "波兰": 68,       # Kiwior(Arsenal)+Bednarek(Southampton)+Walukiewicz(Torino)
    "韩国": 70,       # Kim Min-jae(Bayern)+Kwon Kyung-won(AlAhli)

    # Tier 5: 中等 (60-67)
    "苏格兰": 65,     # Tierney(Arsenal)+Hendry(AlEttifaq)+McKenna(LasPalmas)
    "日本": 64,       # Tomiyasu(Arsenal)+Ito(Stuttgart)+Taniguchi(AlRayyan)
    "土耳其": 63,     # Bardakci(Galatasaray)+Ayhan(Galatasaray)+Akaydin(Fenerbahçe)
    "加纳": 62,       # Salisu(Monaco)+Djiku(Hoffenheim)+Mumin(RayoVallecano)
    "科特迪瓦": 64,   # Ndicka(Roma)+Boly(NottmForest)+Diomande(Sporting)
    "埃及": 61,       # Abdelmonem(Nice)+Rabia(AlAhly)+Fathy(Pyramids)
    "喀麦隆": 62,     # Castelletto(Nantes)+Wooh(Rennes)+Moukoudi(AEK)

    # Tier 6: 中下 (52-59)
    "突尼斯": 56,     # Talbi(Lorient)+Meriah(AlArabi)+Bronn(Salernitana)
    "阿尔及利亚": 57, # Bensebaini(Dortmund)+Touba(Başakşehir)+Mandí(Lille)
    "伊朗": 56,       # Khalizadeh(Tractor)+Kanani(Persepolis)+Mohammadi(Persepolis)
    "澳大利亚": 55,   # Souttar(SheffUtd)+Burgess(Ipswich)+Rowles(Hearts)
    "墨西哥": 54,     # Montes(Lokomotiv)+Vásquez(Genoa)+Araujo(LasPalmas)
    "美国": 58,       # Richards(CrystalPalace)+Trusty(Celtic)+McKenzie(Genk)+Ream(Charlotte)
    "加拿大": 54,     # Bombito(Nice)+Cornelius(Marseille)+Miller(Preston)
    "捷克": 55,       # Krejčí(Girona)+Zima(Feyenoord)+Vitík(Sparta)

    # Tier 7: 较弱 (44-51)
    "波黑": 50,       # Muharemović(Sassuolo)+Gazibegović(Sturm)+Bičakčić(Braunschweig)
    "南非": 44,       # Mvala(Sundowns)+Modiba(Sundowns)+Xulu(SuperSport)
    "刚果金": 46,     # Mbemba(Marseille)+Bope(AlAhli)+Kayembe(Genk)
    "哥斯达黎加": 49, # Vargas(Millonarios)+Calvo(Herediano)+Waston(Saprissa)
    "瑞典": 52,       # Lindelöf(ManUtd)+Hien(Atalanta)+Starfeldt(Celta)+Gudmundsson(Lille)
    "伊拉克": 41,     # Adnan(MesRafsanjan)+Natiq(AlShorta)+Sulaka(AlTalaba)
    "乌兹别克": 43,   # Alibaev(Pakhtakor)+Kobilov(Nasaf)+Abdullaev(Bunyodkor)
    "约旦": 40,       # AlArab(AlWehdat)+Marei(AlFaisaly)+Rashdan(AlHussein)
    "沙特": 44,       # AlBulayhi(AlHilal)+Tambakti(AlShabab)+Lajami(AlNassr)

    # Tier 8: 弱 (35-43)
    "海地": 35,       # Arcus(Auxerre)+Lambese(RWDM)+Christian(Voluntari)
    "卡塔尔": 42,     # Khoukhi(AlSadd)+Salman(AlArabi)+AlRawi(AlRayyan)
    "巴拿马": 36,     # Córdoba(Norwich)+Murillo(Besiktas)+Escobar(Cartaginés)
    "佛得角": 32,     # Lopes(Boavista)+Pina(Estrela)+Borges(CasaPia)
    "库拉索": 30,     # Obispo(PSV)+Gaari(NEC)+Alberto(Breda)
    "新西兰": 38,     # Bindon(NottmForest)+Boxall(Minnesota)+Pijnaker(AucklandFC)
    "中国": 38,       # Browning(Shanghai)+ZhuChenjie(Shanghai)+JiangGuangtai(Shanghai)
}

# ============================================================
# 十、FIFA世界排名 (2026-06-11, 世界杯开幕日)
# 来源: FIFA.com, 多源交叉验证
# ============================================================
FIFA_RANKING = {
    "阿根廷": 1, "西班牙": 2, "法国": 3, "英格兰": 4, "葡萄牙": 5,
    "巴西": 6, "摩洛哥": 7, "荷兰": 8, "比利时": 9, "德国": 10,
    "克罗地亚": 11, "哥伦比亚": 13, "墨西哥": 14, "塞内加尔": 15,
    "乌拉圭": 16, "美国": 17, "日本": 18, "瑞士": 19, "伊朗": 20,
    "土耳其": 22, "厄瓜多尔": 23, "奥地利": 24, "韩国": 25,
    "澳大利亚": 27, "阿尔及利亚": 28, "埃及": 29, "加拿大": 30,
    "挪威": 31, "科特迪瓦": 33, "巴拿马": 34, "瑞典": 38,
    "捷克": 40, "巴拉圭": 41, "苏格兰": 42, "突尼斯": 45,
    "刚果金": 46, "乌兹别克": 50, "卡塔尔": 56, "伊拉克": 57,
    "南非": 60, "沙特": 61, "约旦": 63, "波黑": 64,
    "佛得角": 67, "加纳": 73, "库拉索": 82, "海地": 83,
    "新西兰": 85,
}
