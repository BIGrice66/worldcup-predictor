"""自动赔率获取 + 本地缓存

数据源: The Odds API v4 (soccer_fifa_world_cup)
缓存策略: 6h TTL, 过期后回退API, API不可用时使用过期缓存

Usage:
    fetcher = OddsFetcher()
    odds = fetcher.fetch("比利时", "伊朗", 2)
    odds_map = fetcher.fetch_batch([("比利时", "伊朗", 2), ...])
    result = fetcher.fetch_all_available()       # 拉全量, 自动发现新比赛
"""

import json
import os
import time
import urllib.request
import urllib.parse
import urllib.error
import ssl

# ═══════════════════════════════════════
# 路径 & 常量
# ═══════════════════════════════════════

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_FILE = os.path.join(HERE, "odds_cache.json")
CONFIG_FILE = os.path.join(HERE, "odds_config.json")
CACHE_TTL_SECONDS = 6 * 3600
ODDS_API_BASE = "https://api.the-odds-api.com/v4/sports/soccer_fifa_world_cup/odds/"

# ═══════════════════════════════════════
# 队名映射 (2026世界杯48队, 中英双向)
# ═══════════════════════════════════════

TEAM_NAME_CN_TO_EN = {
    "墨西哥": "Mexico",         "南非": "South Africa",     "韩国": "South Korea",     "捷克": "Czech Republic",
    "加拿大": "Canada",         "波黑": "Bosnia & Herzegovina", "卡塔尔": "Qatar",     "瑞士": "Switzerland",
    "巴西": "Brazil",           "摩洛哥": "Morocco",       "海地": "Haiti",          "苏格兰": "Scotland",
    "美国": "USA",              "巴拉圭": "Paraguay",      "澳大利亚": "Australia",    "土耳其": "Turkey",
    "德国": "Germany",          "库拉索": "Curacao",       "科特迪瓦": "Ivory Coast",  "厄瓜多尔": "Ecuador",
    "荷兰": "Netherlands",      "日本": "Japan",           "瑞典": "Sweden",          "突尼斯": "Tunisia",
    "比利时": "Belgium",        "埃及": "Egypt",           "伊朗": "Iran",            "新西兰": "New Zealand",
    "西班牙": "Spain",          "佛得角": "Cape Verde",    "沙特": "Saudi Arabia",    "乌拉圭": "Uruguay",
    "法国": "France",           "塞内加尔": "Senegal",     "伊拉克": "Iraq",          "挪威": "Norway",
    "阿根廷": "Argentina",      "阿尔及利亚": "Algeria",   "奥地利": "Austria",       "约旦": "Jordan",
    "葡萄牙": "Portugal",       "刚果金": "DR Congo",      "乌兹别克": "Uzbekistan",  "哥伦比亚": "Colombia",
    "英格兰": "England",        "克罗地亚": "Croatia",     "加纳": "Ghana",           "巴拿马": "Panama",
}

# EN→CN 反向映射 (基础 + 常见别名)
TEAM_NAME_EN_TO_CN = {v: k for k, v in TEAM_NAME_CN_TO_EN.items()}
TEAM_NAME_EN_TO_CN.update({
    # 别名 (The Odds API 使用的变体)
    "Côte d'Ivoire":    "科特迪瓦",
    "Cabo Verde":       "佛得角",
    "Curaçao":          "库拉索",
    "Korea Republic":   "韩国",
    "United States":    "美国",
    "IR Iran":          "伊朗",
    "Czechia":          "捷克",
    "Congo DR":         "刚果金",
    "Bosnia and Herzegovina": "波黑",
})


# ═══════════════════════════════════════
# 内部工具
# ═══════════════════════════════════════

def _load_cache():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {}


def _save_cache(cache):
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def _get_api_key():
    key = os.environ.get("ODDS_API_KEY", "")
    if key:
        return key
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f).get("odds_api_key", "")
        except (json.JSONDecodeError, IOError):
            pass
    return ""


def _sprint(s):
    """安全print, 处理Windows GBK控制台编码问题"""
    try:
        print(s)
    except UnicodeEncodeError:
        print(s.encode("ascii", "replace").decode("ascii"))


def _match_team_name(en_name):
    """EN→CN 队名映射: 精确匹配 → 别名匹配 → None"""
    if not en_name:
        return None
    # 精确
    if en_name in TEAM_NAME_EN_TO_CN:
        return TEAM_NAME_EN_TO_CN[en_name]
    # 别名 (大小写不敏感)
    en_lower = en_name.strip()
    for en_key, cn in TEAM_NAME_EN_TO_CN.items():
        if en_key.lower() == en_lower.lower():
            return cn
    return None


def _find_existing_key(cache, team1_cn, team2_cn):
    """在缓存中查找队对(主客互换均可), 返回已存在的key或None"""
    for key in cache:
        t1, t2, _ = key.split("|", 2)
        if (t1 == team1_cn and t2 == team2_cn) or (t1 == team2_cn and t2 == team1_cn):
            return key
    return None


def _normalize_key(home_cn, away_cn, cache, commence_time=""):
    """为新比赛生成缓存键, 优先复用已有match_number"""
    existing = _find_existing_key(cache, home_cn, away_cn)
    if existing:
        return existing
    # 无已有记录: 尝试从赛程推测轮次, 否则用 "?"
    match_number = _infer_round_from_schedule(home_cn, away_cn) or "?"
    return f"{home_cn}|{away_cn}|{match_number}"


def _infer_round_from_schedule(team1_cn, team2_cn):
    """从赛程数据中查找比赛轮次 (R1/R2/R3), 未找到返回None"""
    try:
        import sys as _sys
        _here = os.path.dirname(os.path.abspath(__file__))
        if _here not in _sys.path:
            _sys.path.insert(0, _here)
        from worldcup2026_data import GROUP_DRAW_ORDER
        for group in GROUP_DRAW_ORDER.values():
            for i, t1 in enumerate(group):
                for j, t2 in enumerate(group):
                    if i < j and {t1, t2} == {team1_cn, team2_cn}:
                        # i,j 决定了轮次: (0,1)→R1, (2,3)→R1, (0,2)→R2, (1,3)→R2, (0,3)→R3, (1,2)→R3
                        if (i, j) in [(0, 1), (2, 3)]:
                            return "R1"
                        elif (i, j) in [(0, 2), (1, 3)]:
                            return "R2"
                        else:
                            return "R3"
    except ImportError:
        pass
    return None


def _extract_odds(match_data):
    """从API返回的单场数据中提取H/D/A赔率列表"""
    home_en = match_data.get("home_team", "")
    away_en = match_data.get("away_team", "")
    odds_list = []
    for bm in match_data.get("bookmakers", []):
        bm_name = bm.get("title", bm.get("key", "Unknown"))
        for market in bm.get("markets", []):
            if market.get("key") != "h2h":
                continue
            outcomes = {o["name"]: o["price"] for o in market.get("outcomes", [])}
            h = outcomes.get(home_en)
            d = outcomes.get("Draw")
            a = outcomes.get(away_en)
            if all(v is not None for v in [h, d, a]):
                odds_list.append({"bookmaker": bm_name, "home": h, "draw": d, "away": a})
    return odds_list


# ═══════════════════════════════════════
# 核心API调用 (单场, 已知队名)
# ═══════════════════════════════════════

def _fetch_single_from_api(team1_en, team2_en):
    """拉取全量API数据, 从中匹配指定比赛"""
    api_key = _get_api_key()
    if not api_key:
        return None

    params = urllib.parse.urlencode({
        "apiKey": api_key, "regions": "us,uk,eu",
        "markets": "h2h", "dateFormat": "iso",
    })
    url = f"{ODDS_API_BASE}?{params}"

    try:
        ctx = ssl.create_default_context()
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        resp = urllib.request.urlopen(req, timeout=15, context=ctx)
        data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, json.JSONDecodeError, OSError) as e:
        _sprint(f"[odds_fetcher] API error: {e}")
        return None

    t1_lower = team1_en.lower()
    t2_lower = team2_en.lower()
    for match in data:
        home = match.get("home_team", "").lower()
        away = match.get("away_team", "").lower()
        if (t1_lower in home or t1_lower in away) and (t2_lower in home or t2_lower in away):
            odds = _extract_odds(match)
            if odds:
                return odds
    return None


# ═══════════════════════════════════════
# OddsFetcher
# ═══════════════════════════════════════

class OddsFetcher:
    """赔率获取器: 缓存 → API → 过期缓存 三级回退"""

    def __init__(self, api_key=None):
        self.api_key = api_key or _get_api_key()
        self.cache = _load_cache()

    # ── 单场 & 批量 ──

    def fetch(self, team1, team2, match_number):
        """获取单场赔率 (兼容原有接口)"""
        key = f"{team1}|{team2}|R{match_number}"

        # 1. 有效缓存
        if key in self.cache:
            entry = self.cache[key]
            if time.time() - entry.get("fetched_at", 0) < CACHE_TTL_SECONDS:
                odds = entry.get("odds", [])
                if odds:
                    return odds

        # 2. API
        team1_en = TEAM_NAME_CN_TO_EN.get(team1, team1)
        team2_en = TEAM_NAME_CN_TO_EN.get(team2, team2)
        api_odds = _fetch_single_from_api(team1_en, team2_en)

        if api_odds:
            self.cache[key] = {
                "fetched_at": time.time(), "source": "odds_api",
                "team1": team1, "team2": team2,
                "match_number": match_number, "odds": api_odds,
            }
            _save_cache(self.cache)
            return api_odds

        # 3. 过期缓存回退
        if key in self.cache:
            odds = self.cache[key].get("odds", [])
            if odds:
                age_h = (time.time() - self.cache[key]["fetched_at"]) / 3600
                _sprint(f"[odds_fetcher] {team1}vs{team2}: stale cache ({age_h:.1f}h), API unavailable")
                return odds

        return None

    def fetch_batch(self, matches):
        """批量获取 (兼容原有接口)
        matches: [(team1, team2, match_number), ...]
        Returns: {(team1, team2, mn): [odds_list], ...}
        """
        result = {}
        for team1, team2, mn in matches:
            odds = self.fetch(team1, team2, mn)
            if odds:
                result[(team1, team2, mn)] = odds
            else:
                _sprint(f"[odds_fetcher] {team1}vs{team2}: no odds available")
        return result

    # ── 全量自动发现 ──

    def fetch_all_available(self):
        """拉取API当前所有已开盘比赛, 自动EN→CN转换, 写入缓存

        一次API调用获取soccer_fifa_world_cup下全部比赛赔率。
        不预知比赛列表 — API返回什么就收什么。
        自动匹配已有缓存(保留match_number), 新比赛从赛程推断轮次。

        Returns: {"new_matches": [key,...], "updated_matches": [key,...], "total_api_matches": int}
        """
        if not self.api_key:
            _sprint("[odds_fetcher] fetch_all_available: no API key")
            return {"new_matches": [], "updated_matches": [], "total_api_matches": 0}

        params = urllib.parse.urlencode({
            "apiKey": self.api_key, "regions": "us,uk,eu",
            "markets": "h2h", "dateFormat": "iso",
        })
        url = f"{ODDS_API_BASE}?{params}"

        try:
            ctx = ssl.create_default_context()
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            resp = urllib.request.urlopen(req, timeout=15, context=ctx)
            api_data = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, json.JSONDecodeError, OSError) as e:
            _sprint(f"[odds_fetcher] fetch_all_available API error: {e}")
            return {"new_matches": [], "updated_matches": [], "total_api_matches": 0}

        now = time.time()
        new_matches, updated_matches = [], []

        for match in api_data:
            home_en = match.get("home_team", "")
            away_en = match.get("away_team", "")

            home_cn = _match_team_name(home_en)
            away_cn = _match_team_name(away_en)
            if not home_cn or not away_cn:
                _sprint(f"[odds_fetcher] skip unrecognized: {home_en} vs {away_en}")
                continue

            odds_list = _extract_odds(match)
            if not odds_list:
                continue

            key = _normalize_key(home_cn, away_cn, self.cache,
                                 match.get("commence_time", ""))
            is_new = key not in self.cache

            self.cache[key] = {
                "fetched_at": now, "source": "odds_api",
                "team1": home_cn, "team2": away_cn,
                "match_number": key.split("|", 2)[2],
                "commence_time": match.get("commence_time", ""),
                "odds": odds_list,
            }

            (new_matches if is_new else updated_matches).append(key)

        _save_cache(self.cache)

        if new_matches:
            _sprint(f"[odds_fetcher] {len(new_matches)} new: {', '.join(new_matches[:5])}"
                    f"{' ...' if len(new_matches) > 5 else ''}")
        if updated_matches:
            _sprint(f"[odds_fetcher] {len(updated_matches)} updated")
        if not new_matches and not updated_matches:
            _sprint(f"[odds_fetcher] no matches found (API returned {len(api_data)})")

        return {
            "new_matches": new_matches,
            "updated_matches": updated_matches,
            "total_api_matches": len(api_data),
        }

    # ── 手动 & 状态 ──

    def add_manual(self, team1, team2, match_number, odds_list):
        key = f"{team1}|{team2}|R{match_number}"
        self.cache[key] = {
            "fetched_at": time.time(), "source": "manual",
            "team1": team1, "team2": team2,
            "match_number": match_number, "odds": odds_list,
        }
        _save_cache(self.cache)
        _sprint(f"[odds_fetcher] manual: {team1}vs{team2} ({len(odds_list)} bookmakers)")

    def get_status(self):
        now = time.time()
        fresh = sum(1 for e in self.cache.values()
                    if now - e.get("fetched_at", 0) < CACHE_TTL_SECONDS)
        return {
            "total_entries": len(self.cache),
            "fresh": fresh,
            "stale": len(self.cache) - fresh,
        }


# ═══════════════════════════════════════
# 便捷函数
# ═══════════════════════════════════════

def get_odds_map(matches, fetcher=None):
    """便捷: 为matches列表获取 external_odds_map"""
    if fetcher is None:
        fetcher = OddsFetcher()
    return fetcher.fetch_batch(matches)


# ═══════════════════════════════════════
# CLI
# ═══════════════════════════════════════

if __name__ == "__main__":
    import sys
    fetcher = OddsFetcher()

    if len(sys.argv) < 2:
        s = fetcher.get_status()
        print(f"odds_cache: {s['total_entries']} entries ({s['fresh']} fresh, {s['stale']} stale)")
        print(f"API Key: {'configured' if fetcher.api_key else 'NOT configured'}")
        if s['total_entries'] > 0:
            print("\ncache contents:")
            for key in sorted(fetcher.cache):
                e = fetcher.cache[key]
                age_h = (time.time() - e["fetched_at"]) / 3600
                print(f"  {key}  age={age_h:.1f}h  src={e.get('source','?')}  bm={len(e.get('odds',[]))}")
    elif sys.argv[1] == "clear":
        fetcher.cache = {}
        _save_cache({})
        print("cache cleared")
    elif sys.argv[1] == "config":
        key = _get_api_key()
        if key:
            print(f"API Key: {key[:4]}****{key[-4:]}" if len(key) > 8 else "API Key: ****")
        else:
            print("API Key not configured")
            print("  Set env: ODDS_API_KEY=your_key")
            print("  Or file: odds_config.json -> {\"odds_api_key\": \"...\"}")
            print("  Free key: https://the-odds-api.com/#get-access")
    else:
        print(f"unknown: {sys.argv[1]}")
        print("usage: python odds_fetcher.py [clear|config]")
