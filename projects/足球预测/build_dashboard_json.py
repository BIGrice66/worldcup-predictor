"""从 odds_cache.json 生成 dashboard 用的 JSON 数据文件

用法:
    python build_dashboard_json.py          # 生成 dashboard_data.json
    python build_dashboard_json.py --watch  # 每30秒刷新(fetcher拉新数据+重新生成)
"""

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

CACHE_FILE = os.path.join(HERE, "odds_cache.json")
OUTPUT_FILE = os.path.join(HERE, "dashboard_data.json")

from arbitrage import detect_arbitrage, odds_discrepancy


def build_dashboard_data(cache_path=None):
    if cache_path is None:
        cache_path = CACHE_FILE

    if not os.path.exists(cache_path):
        return {"error": "odds_cache.json not found", "matches": []}

    with open(cache_path, "r", encoding="utf-8") as f:
        cache = json.load(f)

    matches = []
    arb_count = 0
    now = time.time()

    for key, entry in cache.items():
        team1, team2, mn = key.split("|")
        odds_list = entry.get("odds", [])
        num_bookmakers = len(odds_list)

        arb_result = detect_arbitrage(odds_list)
        disc = odds_discrepancy(odds_list)

        if arb_result["arbitrage"]:
            arb_count += 1

        # 从所有公司中提取最佳赔率
        best_h = max(odds_list, key=lambda x: x.get("home", 0), default=None)
        best_d = max(odds_list, key=lambda x: x.get("draw", 0), default=None)
        best_a = max(odds_list, key=lambda x: x.get("away", 0), default=None)

        # 计算中位数赔率(共识)
        homes = sorted([o["home"] for o in odds_list if o.get("home")])
        draws = sorted([o["draw"] for o in odds_list if o.get("draw")])
        aways = sorted([o["away"] for o in odds_list if o.get("away")])
        mid = len(homes) // 2

        # 隐含概率 (基于中位数)
        implied_h = round(1.0 / homes[mid] * 100, 1) if homes else 0
        implied_d = round(1.0 / draws[mid] * 100, 1) if draws else 0
        implied_a = round(1.0 / aways[mid] * 100, 1) if aways else 0
        overround = round(implied_h + implied_d + implied_a - 100, 1)

        age_hours = round((now - entry.get("fetched_at", 0)) / 3600, 1)

        matches.append({
            "key": key,
            "team1": team1,
            "team2": team2,
            "match_number": mn,
            "num_bookmakers": num_bookmakers,
            "age_hours": age_hours,
            "source": entry.get("source", "unknown"),

            # 最佳赔率
            "best_home": {"bookmaker": best_h["bookmaker"], "odds": round(best_h["home"], 2)} if best_h else None,
            "best_draw": {"bookmaker": best_d["bookmaker"], "odds": round(best_d["draw"], 2)} if best_d else None,
            "best_away": {"bookmaker": best_a["bookmaker"], "odds": round(best_a["away"], 2)} if best_a else None,

            # 中位数共识
            "median_home": round(homes[mid], 2) if homes else None,
            "median_draw": round(draws[mid], 2) if draws else None,
            "median_away": round(aways[mid], 2) if aways else None,

            # 隐含概率 + overround
            "implied_home_pct": implied_h,
            "implied_draw_pct": implied_d,
            "implied_away_pct": implied_a,
            "overround": overround,

            # 赔率范围
            "home_range": [round(min(homes), 2), round(max(homes), 2)] if homes else None,
            "draw_range": [round(min(draws), 2), round(max(draws), 2)] if draws else None,
            "away_range": [round(min(aways), 2), round(max(aways), 2)] if aways else None,

            # 离散度
            "spread": disc,

            # Arbitrage
            "arbitrage": arb_result["arbitrage"],
            "arb_margin": arb_result["margin"],
            "arb_return": arb_result["guaranteed_return"],
            "arb_best_home": arb_result["best_home"],
            "arb_best_draw": arb_result["best_draw"],
            "arb_best_away": arb_result["best_away"],

            # 全部博彩明细 (按主胜排序)
            "all_odds": sorted(odds_list, key=lambda x: x.get("home", 999)),
        })

    # 按套利收益降序排列
    matches.sort(key=lambda m: m["arb_return"] if m["arb_return"] else -999, reverse=True)

    return {
        "generated_at": time.time(),
        "generated_at_iso": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
        "total_matches": len(matches),
        "arbitrage_count": arb_count,
        "total_bookmakers": max((m["num_bookmakers"] for m in matches), default=0),
        "matches": matches,
    }


def main():
    watch = "--watch" in sys.argv
    interval = int(sys.argv[sys.argv.index("--interval") + 1]) if "--interval" in sys.argv else 3600

    while True:
        # watch模式: 先从API拉全量(自动发现新比赛)
        if watch:
            try:
                from odds_fetcher import OddsFetcher
                fetcher = OddsFetcher()
                result = fetcher.fetch_all_available()
                if result["new_matches"]:
                    print(f"  ★ 新比赛开盘: {result['new_matches']}")
            except Exception as e:
                print(f"  刷新赔率失败: {e}")

        data = build_dashboard_data()
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print(f"[{data['generated_at_iso']}] "
              f"{data['total_matches']}场比赛, "
              f"{data['arbitrage_count']}场套利 → {OUTPUT_FILE}")

        if not watch:
            break

        print(f"  下次刷新: {interval}s 后")
        time.sleep(interval)


if __name__ == "__main__":
    main()
