"""自动赔率获取 + 本地缓存
支持多源: The Odds API (免费key) / 手动输入 / 缓存回退
缓存6小时有效期, 避免同场比赛重复请求

使用方式:
    fetcher = OddsFetcher(api_key="...")  # api_key可选, 不传则只用缓存/手动
    odds = fetcher.fetch("比利时", "伊朗", 2)  # → external_odds格式
    odds_map = fetcher.fetch_batch([("比利时", "伊朗", 2), ...])  # → external_odds_map格式
"""

import json
import os
import time
import urllib.request
import urllib.parse
import urllib.error
import ssl

# ═══════════════════════════════════════════════════════════
# 配置
# ═══════════════════════════════════════════════════════════

CACHE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "odds_cache.json")
CACHE_TTL_SECONDS = 6 * 3600  # 6小时
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "odds_config.json")

# The Odds API 免费套餐: 500 req/month, soccer_world_cup
ODDS_API_BASE = "https://api.the-odds-api.com/v4/sports/soccer_fifa_world_cup/odds/"

# 中文→英文队名映射 (用于API查询匹配) — 2026世界杯48队完整
TEAM_NAME_CN_TO_EN = {
    "捷克": "Czech Republic", "南非": "South Africa", "墨西哥": "Mexico", "韩国": "South Korea",
    "瑞士": "Switzerland", "波黑": "Bosnia & Herzegovina", "加拿大": "Canada", "卡塔尔": "Qatar",
    "巴西": "Brazil", "海地": "Haiti", "苏格兰": "Scotland", "摩洛哥": "Morocco",
    "美国": "USA", "澳大利亚": "Australia", "土耳其": "Turkey", "巴拉圭": "Paraguay",
    "德国": "Germany", "库拉索": "Curacao", "科特迪瓦": "Ivory Coast", "厄瓜多尔": "Ecuador",
    "荷兰": "Netherlands", "日本": "Japan", "瑞典": "Sweden", "突尼斯": "Tunisia",
    "比利时": "Belgium", "埃及": "Egypt", "伊朗": "Iran", "新西兰": "New Zealand",
    "西班牙": "Spain", "佛得角": "Cape Verde", "沙特": "Saudi Arabia", "乌拉圭": "Uruguay",
    "法国": "France", "塞内加尔": "Senegal", "伊拉克": "Iraq", "挪威": "Norway",
    "阿根廷": "Argentina", "阿尔及利亚": "Algeria", "奥地利": "Austria", "约旦": "Jordan",
    "葡萄牙": "Portugal", "刚果金": "DR Congo", "乌兹别克": "Uzbekistan", "哥伦比亚": "Colombia",
    "英格兰": "England", "克罗地亚": "Croatia", "加纳": "Ghana", "巴拿马": "Panama",
}

# EN→CN 反向映射 + 模糊匹配别名
TEAM_NAME_EN_TO_CN = {v: k for k, v in TEAM_NAME_CN_TO_EN.items()}
TEAM_NAME_EN_TO_CN.update({
    "Côte d'Ivoire": "科特迪瓦",
    "Cabo Verde": "佛得角",
    "Curaçao": "库拉索",
    "Korea Republic": "韩国",
    "Korea DPR": "韩国",
    "United States": "美国",
    "IR Iran": "伊朗",
    "Saudi Arabia": "沙特",
    "New Zealand": "新西兰",
    "Congo DR": "刚果金",
    "Bosnia and Herzegovina": "波黑",
    "Czechia": "捷克",
})


# ═══════════════════════════════════════════════════════════
# 缓存管理
# ═══════════════════════════════════════════════════════════

def _load_cache():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}
    return {}


def _save_cache(cache):
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def _cache_key(team1, team2, match_number):
    """标准化缓存键, 队名字母序避免主客顺序问题"""
    return f"{team1}|{team2}|R{match_number}"


def _get_api_key():
    """优先级: 环境变量 > config文件"""
    key = os.environ.get("ODDS_API_KEY", "")
    if key:
        return key
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            return cfg.get("odds_api_key", "")
        except (json.JSONDecodeError, IOError):
            pass
    return ""


# ═══════════════════════════════════════════════════════════
# Odds API 获取
# ═══════════════════════════════════════════════════════════

def _fetch_from_api(team1_en, team2_en):
    """从 The Odds API 拉取单场赔率

    Returns:
        list[dict] 或 None: [{"bookmaker": "Bet365", "home": 1.44, "draw": 4.50, "away": 7.00}, ...]
    """
    api_key = _get_api_key()
    if not api_key:
        return None

    params = urllib.parse.urlencode({
        "apiKey": api_key,
        "regions": "us,uk,eu",
        "markets": "h2h",
        "dateFormat": "iso",
    })
    url = f"{ODDS_API_BASE}?{params}"

    try:
        ctx = ssl.create_default_context()
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        resp = urllib.request.urlopen(req, timeout=15, context=ctx)
        data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, json.JSONDecodeError, OSError) as e:
        print(f"[odds_fetcher] API请求失败: {e}")
        return None

    # 在返回的比赛中匹配
    team1_lower = team1_en.lower()
    team2_lower = team2_en.lower()

    for match in data:
        home = match.get("home_team", "")
        away = match.get("away_team", "")
        if team1_lower in home.lower() or team1_lower in away.lower():
            if team2_lower in home.lower() or team2_lower in away.lower():
                # 匹配成功, 提取h2h赔率
                odds_list = []
                for bm in match.get("bookmakers", []):
                    bm_name = bm.get("title", bm.get("key", "Unknown"))
                    for market in bm.get("markets", []):
                        if market.get("key") == "h2h":
                            outcomes = {o["name"]: o["price"] for o in market.get("outcomes", [])}
                            h_odds = outcomes.get(home)
                            d_odds = outcomes.get("Draw")
                            a_odds = outcomes.get(away)
                            if all(v is not None for v in [h_odds, d_odds, a_odds]):
                                odds_list.append({
                                    "bookmaker": bm_name,
                                    "home": h_odds,
                                    "draw": d_odds,
                                    "away": a_odds,
                                })
                if odds_list:
                    return odds_list

    return None


def _dedup_cache(cache):
    """移除重复: 同一队对保留博彩公司数最多的键"""
    seen = {}
    to_remove = []
    for key in sorted(cache.keys()):
        t1, t2, mn = key.split("|")
        pair = tuple(sorted([t1, t2]))
        bm_count = len(cache[key].get("odds", []))
        if pair in seen:
            prev_key, prev_bm = seen[pair]
            if bm_count > prev_bm:
                to_remove.append(prev_key)
                seen[pair] = (key, bm_count)
            else:
                to_remove.append(key)
        else:
            seen[pair] = (key, bm_count)
    for key in to_remove:
        del cache[key]


def _match_team_name(en_name):
    """EN→CN 队名匹配: 精确 → 别名 → 子串模糊"""
    if en_name in TEAM_NAME_EN_TO_CN:
        return TEAM_NAME_EN_TO_CN[en_name]

    en_lower = en_name.lower().strip()
    # 别名字典遍历
    for en_key, cn in TEAM_NAME_EN_TO_CN.items():
        if en_key.lower() == en_lower:
            return cn

    # 模糊: en子串在key中, 或key子串在en中
    for en_key, cn in TEAM_NAME_EN_TO_CN.items():
        if en_lower in en_key.lower() or en_key.lower() in en_lower:
            return cn

    return None


def _find_cache_key(cache, team1_cn, team2_cn, match_number=None):
    """在已有缓存中查找匹配的比赛键(可能主客互换, 队名相同即匹配)"""
    for key in cache:
        t1, t2, mn = key.split("|")
        if (t1 == team1_cn and t2 == team2_cn) or (t1 == team2_cn and t2 == team1_cn):
            return key
    return None


def _guess_match_round(commence_time):
    """根据比赛时间推测轮次(R1/R2/R3/KO)"""
    if not commence_time:
        return "R?"
    # commence_time 格式: "2026-06-25T19:00:00Z" 或类似
    try:
        from datetime import datetime
        dt = datetime.fromisoformat(commence_time.replace("Z", "+00:00").replace("T", " "))
        # 简易映射 (2026世界杯: 6.11-6.19 R1, 6.20-6.24 R2, 6.25-6.29 R3)
        day = dt.day
        if day <= 19:
            return "R1" if dt.month == 6 else "R?"
        elif day <= 24:
            return "R2"
        elif day <= 29:
            return "R3"
        else:
            return "KO"
    except (ValueError, AttributeError):
        return "R?"


# ═══════════════════════════════════════════════════════════
# 主类
# ═══════════════════════════════════════════════════════════

class OddsFetcher:
    """赔率获取器: 缓存 → API → 手动 三级回退"""

    def __init__(self, api_key=None):
        self.api_key = api_key or _get_api_key()
        self.cache = _load_cache()

    def fetch(self, team1, team2, match_number):
        """获取单场赔率

        Returns:
            list[dict] 或 None: external_odds格式
        """
        key = _cache_key(team1, team2, match_number)

        # 1. 检查缓存
        if key in self.cache:
            entry = self.cache[key]
            age = time.time() - entry.get("fetched_at", 0)
            if age < CACHE_TTL_SECONDS:
                odds = entry.get("odds", [])
                if odds:
                    return odds

        # 2. 尝试API
        team1_en = TEAM_NAME_CN_TO_EN.get(team1, team1)
        team2_en = TEAM_NAME_CN_TO_EN.get(team2, team2)
        api_odds = _fetch_from_api(team1_en, team2_en)

        if api_odds:
            self.cache[key] = {
                "fetched_at": time.time(),
                "source": "odds_api",
                "team1": team1,
                "team2": team2,
                "match_number": match_number,
                "odds": api_odds,
            }
            _save_cache(self.cache)
            return api_odds

        # 3. 缓存过期但API不可用 → 返回过期缓存(标注过期)
        if key in self.cache:
            entry = self.cache[key]
            age_hours = (time.time() - entry.get("fetched_at", 0)) / 3600
            odds = entry.get("odds", [])
            if odds:
                print(f"[odds_fetcher] {team1}vs{team2}: 缓存已过期{age_hours:.1f}h, API不可用, 使用过期缓存")
                return odds

        return None

    def fetch_batch(self, matches):
        """批量获取赔率

        Args:
            matches: [(team1, team2, match_number), ...]

        Returns:
            dict: {(team1, team2, mn): [odds_list], ...}
        """
        result = {}
        for team1, team2, mn in matches:
            odds = self.fetch(team1, team2, mn)
            if odds:
                result[(team1, team2, mn)] = odds
            else:
                print(f"[odds_fetcher] {team1}vs{team2}: 无可用赔率")
        return result

    def fetch_all_available(self):
        """拉取API返回的所有已开盘比赛, 自动匹配队名, 写入缓存

        一次API请求返回soccer_fifa_world_cup下所有当前有赔率的比赛。
        不需要预先知道有哪些比赛 — API返回什么就收什么。
        自动完成EN→CN队名转换和match_number推断。

        Returns:
            {"new_matches": [...], "updated_matches": [...], "total_api_matches": int}
        """
        api_key = self.api_key
        if not api_key:
            print("[odds_fetcher] fetch_all_available: 无API Key")
            return {"new_matches": [], "updated_matches": [], "total_api_matches": 0}

        params = urllib.parse.urlencode({
            "apiKey": api_key,
            "regions": "us,uk,eu",
            "markets": "h2h",
            "dateFormat": "iso",
        })
        url = f"{ODDS_API_BASE}?{params}"

        try:
            ctx = ssl.create_default_context()
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            resp = urllib.request.urlopen(req, timeout=15, context=ctx)
            api_data = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, json.JSONDecodeError, OSError) as e:
            print(f"[odds_fetcher] fetch_all_available API失败: {e}")
            return {"new_matches": [], "updated_matches": [], "total_api_matches": 0}

        now = time.time()
        new_matches = []
        updated_matches = []

        for match in api_data:
            home_en = match.get("home_team", "")
            away_en = match.get("away_team", "")
            commence = match.get("commence_time", "")

            # EN→CN 转换
            home_cn = _match_team_name(home_en)
            away_cn = _match_team_name(away_en)
            if not home_cn or not away_cn:
                home_safe = home_en.encode('ascii', 'replace').decode('ascii')
                away_safe = away_en.encode('ascii', 'replace').decode('ascii')
                print(f"[odds_fetcher] Unrecognized team: {home_safe} vs {away_safe}, skip")
                continue

            # 提取赔率
            odds_list = []
            for bm in match.get("bookmakers", []):
                bm_name = bm.get("title", bm.get("key", "Unknown"))
                for market in bm.get("markets", []):
                    if market.get("key") == "h2h":
                        outcomes = {o["name"]: o["price"] for o in market.get("outcomes", [])}
                        h_odds = outcomes.get(home_en)
                        d_odds = outcomes.get("Draw")
                        a_odds = outcomes.get(away_en)
                        if all(v is not None for v in [h_odds, d_odds, a_odds]):
                            odds_list.append({
                                "bookmaker": bm_name,
                                "home": h_odds,
                                "draw": d_odds,
                                "away": a_odds,
                            })

            if not odds_list:
                continue

            # 尝试匹配已有缓存键(保留match_number), 否则分配R?
            existing_key = _find_cache_key(self.cache, home_cn, away_cn)
            if existing_key:
                match_number = existing_key.split("|")[2]
            else:
                match_number = _guess_match_round(commence)

            key = f"{home_cn}|{away_cn}|{match_number}"
            is_new = key not in self.cache

            self.cache[key] = {
                "fetched_at": now,
                "source": "odds_api",
                "team1": home_cn,
                "team2": away_cn,
                "match_number": match_number,
                "commence_time": commence,
                "odds": odds_list,
            }

            if is_new:
                new_matches.append(key)
            else:
                updated_matches.append(key)

        # 去重: 同一队对只保留博彩公司数最多的键
        _dedup_cache(self.cache)

        _save_cache(self.cache)

        if new_matches:
            print(f"[odds_fetcher] 新发现 {len(new_matches)} 场比赛: {', '.join(new_matches)}")
        if updated_matches:
            print(f"[odds_fetcher] 更新 {len(updated_matches)} 场已有比赛")
        if not new_matches and not updated_matches:
            print(f"[odds_fetcher] 无新比赛 (API返回 {len(api_data)} 场, 均未识别或无h2h赔率)")

        return {
            "new_matches": new_matches,
            "updated_matches": updated_matches,
            "total_api_matches": len(api_data),
        }

    def add_manual(self, team1, team2, match_number, odds_list):
        """手动添加赔率并写入缓存

        Args:
            odds_list: [{"bookmaker": "Bet365", "home": 1.44, "draw": 4.50, "away": 7.00}, ...]
        """
        key = _cache_key(team1, team2, match_number)
        self.cache[key] = {
            "fetched_at": time.time(),
            "source": "manual",
            "team1": team1,
            "team2": team2,
            "match_number": match_number,
            "odds": odds_list,
        }
        _save_cache(self.cache)
        print(f"[odds_fetcher] 手动写入: {team1}vs{team2} ({len(odds_list)}家)")

    def get_status(self):
        """返回缓存状态摘要"""
        total = len(self.cache)
        fresh = 0
        stale = 0
        now = time.time()
        for entry in self.cache.values():
            age = now - entry.get("fetched_at", 0)
            if age < CACHE_TTL_SECONDS:
                fresh += 1
            else:
                stale += 1
        return {"total_entries": total, "fresh": fresh, "stale": stale}


# ═══════════════════════════════════════════════════════════
# 便捷函数: 直接生成external_odds_map (兼容betting_recommend)
# ═══════════════════════════════════════════════════════════

def get_odds_map(matches, fetcher=None):
    """为matches列表获取external_odds_map, 一条调用搞定

    Args:
        matches: [(team1, team2, match_number), ...]
        fetcher: OddsFetcher实例, None=新建

    Returns:
        dict: {(team1, team2, mn): [odds_list], ...}
    """
    if fetcher is None:
        fetcher = OddsFetcher()
    return fetcher.fetch_batch(matches)


# ═══════════════════════════════════════════════════════════
# CLI: 查看缓存状态 / 手动添加
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys

    fetcher = OddsFetcher()

    if len(sys.argv) < 2:
        status = fetcher.get_status()
        print(f"odds_cache: {status['total_entries']}条 ({status['fresh']}新鲜, {status['stale']}过期)")
        print(f"API Key: {'已配置' if fetcher.api_key else '未配置 — 仅缓存/手动模式'}")
        if status['total_entries'] > 0:
            print("\n缓存内容:")
            for key, entry in sorted(fetcher.cache.items()):
                age = (time.time() - entry["fetched_at"]) / 3600
                src = entry.get("source", "?")
                n_bm = len(entry.get("odds", []))
                print(f"  {key}  age={age:.1f}h  src={src}  bm={n_bm}")
    else:
        cmd = sys.argv[1]
        if cmd == "clear":
            fetcher.cache = {}
            _save_cache({})
            print("缓存已清空")
        elif cmd == "config":
            key = _get_api_key()
            if key:
                masked = key[:4] + "****" + key[-4:] if len(key) > 8 else "****"
                print(f"API Key: {masked}")
            else:
                print("API Key 未配置")
                print("配置方法:")
                print("  1. 环境变量: export ODDS_API_KEY=your_key")
                print("  2. 配置文件: odds_config.json → {\"odds_api_key\": \"your_key\"}")
                print("  免费获取: https://the-odds-api.com/#get-access")
        else:
            print(f"未知命令: {cmd}")
            print("用法: python odds_fetcher.py [clear|config]")
