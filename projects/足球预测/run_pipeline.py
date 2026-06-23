"""足球预测一键管线
用法: python run_pipeline.py
流程: 校准 → Brier评估 → 预测剩余比赛 → 保存输出
"""
import sys
sys.stdout.reconfigure(encoding='utf-8')

from scoring_model import calc_all_scores, predict_match, evaluate_with_brier, apply_premium, three_way_probs
from worldcup2026_data import R1_RESULTS, R2_RESULTS
import random, math
random.seed(42)


def main():
    print("=" * 80)
    print("2026世界杯预测管线")
    print("=" * 80)

    # ── 1. Brier Score ──
    print("\n[1/3] Brier Score 概率校准评估")
    acc, bs, baseline, correct, total = evaluate_with_brier()
    print(f"  方向准确率: {correct}/{total} = {acc:.1%}")
    print(f"  Brier Score: {bs:.4f}  (基准: {baseline:.4f}, 顶尖: 0.50-0.57)")

    # ── 2. 预测剩余小组赛 ──
    print("\n[2/3] 预测剩余小组赛")
    scored = {}
    # Determine which matches already happened
    played = set()
    for g, matches in R1_RESULTS.items():
        for t1, t2, g1, g2 in matches:
            played.add((g, t1, t2))
            played.add((g, t2, t1))
    for g, matches in R2_RESULTS.items():
        for t1, t2, g1, g2 in matches:
            played.add((g, t1, t2))
            played.add((g, t2, t1))

    # Get team order from R1_RESULTS
    groups = {}
    for g in ['A','B','C','D','E','F','G','H','I','J','K','L']:
        m = R1_RESULTS.get(g, [])
        if len(m) >= 2:
            groups[g] = [m[0][0], m[0][1], m[1][0], m[1][1]]

    lines = []
    for g in ['A','B','C','D','E','F','G','H','I','J','K','L']:
        if g not in groups:
            continue
        a, b, c_team, d_team = groups[g]
        lines.append(f'\n--- Group {g} ---')
        for t1, t2 in [(a, c_team), (b, d_team)]:
            if (g, t1, t2) in played:
                continue
            r = predict_match(t1, t2, 2)
            pred = r['prediction']
            ph, pd, pa = r['p_win'], r['p_draw'], r['p_loss']
            lines.append(f'  {t1} vs {t2:<8}  Δ={r["delta"]:+5.1f}  {ph:.0%}/{pd:.0%}/{pa:.0%}  pred={pred}')

    # Print predictions
    for line in lines:
        print(line)

    # ── 3. 保存 ──
    print("\n[3/3] 保存预测")
    with open('pipeline_output.txt', 'w', encoding='utf-8') as f:
        f.write(f"2026世界杯预测 | Brier={bs:.4f} | 准确率={acc:.1%}\n")
        f.write("=" * 80 + "\n")
        f.write('\n'.join(lines))
    print("  已保存到 pipeline_output.txt")

    print("\n" + "=" * 80)
    print("管线完成。下次新赛果录入后在 worldcup2026_data.py 更新 R2_RESULTS。")
    print("=" * 80)


if __name__ == "__main__":
    main()
