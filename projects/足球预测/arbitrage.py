"""套利检测引擎 — 纯逻辑, 可独立使用

Arbitrage: 同一场比赛在不同博彩公司间, 对三个结果分别取最佳赔率,
若 1/best_h + 1/best_d + 1/best_a < 1, 则存在无风险套利机会。
"""


def detect_arbitrage(odds_list):
    """扫描单场比赛的套利机会

    Args:
        odds_list: [{"bookmaker": "Bet365", "home": 1.44, "draw": 4.50, "away": 7.00}, ...]

    Returns:
        {"arbitrage": bool, "margin": float, "guaranteed_return": float or None,
         "best_home": {"bookmaker": str, "odds": float},
         "best_draw": {"bookmaker": str, "odds": float},
         "best_away": {"bookmaker": str, "odds": float}}
    """
    if not odds_list:
        return {"arbitrage": False, "margin": None, "guaranteed_return": None,
                "best_home": None, "best_draw": None, "best_away": None}

    best_home = max((o for o in odds_list if o.get("home")),
                    key=lambda x: x["home"], default=None)
    best_draw = max((o for o in odds_list if o.get("draw")),
                    key=lambda x: x["draw"], default=None)
    best_away = max((o for o in odds_list if o.get("away")),
                    key=lambda x: x["away"], default=None)

    if not all([best_home, best_draw, best_away]):
        return {"arbitrage": False, "margin": None, "guaranteed_return": None,
                "best_home": best_home, "best_draw": best_draw, "best_away": best_away}

    margin = (1.0 / best_home["home"] +
              1.0 / best_draw["draw"] +
              1.0 / best_away["away"])

    arbitrage = margin < 1.0
    guaranteed_return = ((1.0 - margin) / margin * 100) if arbitrage else None

    return {
        "arbitrage": arbitrage,
        "margin": round(margin, 6),
        "guaranteed_return": round(guaranteed_return, 2) if guaranteed_return else None,
        "best_home": {"bookmaker": best_home["bookmaker"], "odds": best_home["home"]},
        "best_draw": {"bookmaker": best_draw["bookmaker"], "odds": best_draw["draw"]},
        "best_away": {"bookmaker": best_away["bookmaker"], "odds": best_away["away"]},
    }


def scan_all_matches(cache):
    """扫描缓存中所有比赛的套利机会

    Args:
        cache: odds_cache.json 的内容, {"key": {"odds": [...], ...}, ...}

    Returns:
        dict: {key: arbitrage_result, ...}
    """
    results = {}
    for key, entry in cache.items():
        odds_list = entry.get("odds", [])
        results[key] = detect_arbitrage(odds_list)
    return results


def odds_discrepancy(odds_list):
    """计算赔率离散度 — 各博彩公司之间的定价分歧程度

    Returns:
        {"home_range": (min, max), "draw_range": (min, max), "away_range": (min, max),
         "home_spread_pct": float, "draw_spread_pct": float, "away_spread_pct": float}
    """
    if not odds_list:
        return {}

    homes = [o["home"] for o in odds_list if o.get("home")]
    draws = [o["draw"] for o in odds_list if o.get("draw")]
    aways = [o["away"] for o in odds_list if o.get("away")]

    def spread_pct(vals):
        if not vals or min(vals) == 0:
            return 0
        return round((max(vals) - min(vals)) / min(vals) * 100, 1)

    return {
        "home_range": (round(min(homes), 2), round(max(homes), 2)) if homes else None,
        "draw_range": (round(min(draws), 2), round(max(draws), 2)) if draws else None,
        "away_range": (round(min(aways), 2), round(max(aways), 2)) if aways else None,
        "home_spread_pct": spread_pct(homes),
        "draw_spread_pct": spread_pct(draws),
        "away_spread_pct": spread_pct(aways),
    }


if __name__ == "__main__":
    import json
    import os

    cache_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "odds_cache.json")
    with open(cache_path, "r", encoding="utf-8") as f:
        cache = json.load(f)

    results = scan_all_matches(cache)
    print(f"扫描 {len(results)} 场比赛:\n")

    arb_count = 0
    for key, r in results.items():
        team1, team2, mn = key.split("|")
        disc = odds_discrepancy(cache[key].get("odds", []))
        status = f"★ 套利 {r['guaranteed_return']}%" if r["arbitrage"] else "  无套利"
        if r["arbitrage"]:
            arb_count += 1
        margin_str = f"margin={r['margin']:.4f}" if r["margin"] else ""
        print(f"  {team1} vs {team2} ({mn})  {status}  {margin_str}")
        if r["arbitrage"]:
            print(f"    最佳主胜: {r['best_home']['bookmaker']} @ {r['best_home']['odds']}")
            print(f"    最佳平局: {r['best_draw']['bookmaker']} @ {r['best_draw']['odds']}")
            print(f"    最佳客胜: {r['best_away']['bookmaker']} @ {r['best_away']['odds']}")
        if disc.get("home_spread_pct", 0) > 5:
            print(f"    赔率离散: 主胜价差{disc['home_spread_pct']}% | "
                  f"平局价差{disc['draw_spread_pct']}% | 客胜价差{disc['away_spread_pct']}%")

    print(f"\n共 {arb_count} 场套利机会")
