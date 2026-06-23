"""⚠️ 一次性校准脚本 — 不参与活跃管线 (未被任何模块import)
运行结果已存入 worldcup2026_data.py CONFED_XG_MULTIPLIER, 保留方法以备重新校准

基于R1+R2实际赛果计算各洲联实力调整系数
核心理念: 不同大洲预选赛强度差异极大 → 同等xG/90在不同大洲代表不同真实实力
方法: 对每个洲联, 计算 WC实际GF/90 ÷ 预选赛xG/90, 得到"转化率"
      转化率低的洲联 → 预选赛xG水分大(对手弱) → 下调
      转化率高的洲联 → 预选赛xG含金量高(对手强) → 上调
"""

from worldcup2026_data import TEAMS, R1_RESULTS, R2_RESULTS
from qualifying_xg import QUALIFYING_XG

# Step 1: 收集每队WC实际GF和比赛数
team_wc = {}  # {name: {"GF": int, "MP": int, "GF90": float}}

for results_dict in [R1_RESULTS, R2_RESULTS]:
    for group, matches in results_dict.items():
        for t1, t2, g1, g2 in matches:
            for team, gf in [(t1, g1), (t2, g2)]:
                if team not in team_wc:
                    team_wc[team] = {"GF": 0, "MP": 0}
                team_wc[team]["GF"] += gf
                team_wc[team]["MP"] += 1

for t in team_wc:
    team_wc[t]["GF90"] = team_wc[t]["GF"] / team_wc[t]["MP"]

# Step 2: 按洲联汇总
confed_data = {}  # {conf: {"teams": [], "wc_gf_total": 0, "wc_mp_total": 0, "xg_sum": 0, "xg_count": 0}}

for name, wc in team_wc.items():
    team_info = TEAMS.get(name, {})
    conf = team_info.get("confederation", "Unknown")
    if conf not in confed_data:
        confed_data[conf] = {"teams": [], "wc_gf_total": 0, "wc_mp_total": 0, "xg_sum": 0, "xg_count": 0}

    confed_data[conf]["teams"].append(name)
    confed_data[conf]["wc_gf_total"] += wc["GF"]
    confed_data[conf]["wc_mp_total"] += wc["MP"]

    xg = QUALIFYING_XG.get(name, {})
    xg90 = xg.get("xG90")
    if xg90 is not None:
        confed_data[conf]["xg_sum"] += xg90
        confed_data[conf]["xg_count"] += 1

# Step 3: 计算比率
print("=" * 90)
print("各洲联 WC表现 vs 预选赛xG 对比")
print("=" * 90)
print(f"{'洲联':<14} {'球队':>5} {'WC_GF':>5} {'WC_MP':>5} {'WC_GF90':>8} {'预选xG90':>10} {'转化率':>8} {'解读'}")
print("-" * 90)

confed_ratios = {}

for conf in ["UEFA", "CONMEBOL", "CAF", "AFC", "CONCACAF", "OFC"]:
    d = confed_data.get(conf)
    if not d or d["wc_mp_total"] == 0:
        continue

    wc_gf90 = d["wc_gf_total"] / d["wc_mp_total"]
    avg_xg = d["xg_sum"] / d["xg_count"] if d["xg_count"] > 0 else None

    if avg_xg:
        ratio = wc_gf90 / avg_xg
        confed_ratios[conf] = ratio

        # 解读
        if ratio > 0.95:
            note = "预选赛xG含金量极高(对手强→WC表现不打折)"
        elif ratio > 0.80:
            note = "预选赛xG基本可靠, 轻微下调"
        elif ratio > 0.65:
            note = "预选赛对手偏弱, xG需显著折扣"
        elif ratio > 0.50:
            note = "预选赛对手很弱, xG大幅虚高"
        else:
            note = "预选赛xG严重虚高"

        print(f"{conf:<14} {len(d['teams']):>5} {d['wc_gf_total']:>5} {d['wc_mp_total']:>5} {wc_gf90:>8.2f} {avg_xg:>10.2f} {ratio:>8.3f}  {note}")
    else:
        print(f"{conf:<14} {len(d['teams']):>5} — no xG data —")

# Step 4: 按队明细
print(f"\n{'=' * 90}")
print("各队明细: WC GF90 vs 预选赛xG90")
print(f"{'=' * 90}")
print(f"{'球队':<14} {'洲联':<12} {'WC_GF90':>8} {'预选xG90':>10} {'比值':>8}")
print("-" * 90)

for name in sorted(team_wc.keys()):
    wc = team_wc[name]
    xg = QUALIFYING_XG.get(name, {})
    xg90 = xg.get("xG90")
    team_info = TEAMS.get(name, {})
    conf = team_info.get("confederation", "?")

    xg_str = f"{xg90:.2f}" if xg90 is not None else "N/A"
    ratio_str = f"{wc['GF90']/xg90:.2f}" if xg90 and xg90 > 0 else "N/A"
    print(f"{name:<14} {conf:<12} {wc['GF90']:>8.2f} {xg_str:>10} {ratio_str:>8}")

# Step 5: 建议调整系数
print(f"\n{'=' * 90}")
print("建议洲联进攻调整系数 (乘到xG/90上)")
print(f"{'=' * 90}")
print("基准: UEFA=1.00 (对手强度最接近WC), 其他洲联相对UEFA缩放")
print()

uefa_ratio = confed_ratios.get("UEFA", 1.0)
if uefa_ratio > 0:
    print(f"{'洲联':<14} {'原始转化率':>10} {'相对UEFA':>10} {'建议乘数':>10}")
    print("-" * 50)
    for conf in ["UEFA", "CONMEBOL", "CAF", "AFC", "CONCACAF", "OFC"]:
        r = confed_ratios.get(conf)
        if r:
            rel = r / uefa_ratio
            # 乘数: 相对UEFA的比例, 但需要clip到合理范围且UEFA保持1.0
            multiplier = rel if conf != "UEFA" else 1.0
            print(f"{conf:<14} {r:>10.3f} {rel:>10.3f} {multiplier:>10.3f}")
        else:
            print(f"{conf:<14} {'N/A':>10} {'N/A':>10} {'N/A':>10}")

print()
print("使用方法: adjusted_xg90 = qualifying_xg90 * confed_multiplier")
print("这确保了CONMEBOL 1.21 xG ≈ UEFA 1.5+ xG (因为面对的都是强队)")
