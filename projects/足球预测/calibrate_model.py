"""R1调参 + R2独立验证 + 博彩市场对比"""
from scoring_model import calc_all_scores, apply_premium, three_way_probs, predict_result, predict_match
from worldcup2026_data import R1_RESULTS, R2_RESULTS

scores = calc_all_scores()

def get_matches(results, match_num):
    matches = []
    for group, lst in results.items():
        for t1, t2, g1, g2 in lst:
            matches.append((t1, t2, g1, g2, match_num))
    return matches

r1 = get_matches(R1_RESULTS, 1)
r2 = get_matches(R2_RESULTS, 2)

# === Tune on R1 (model only) ===
best_acc = 0
best_params = (4, 2)
for c in [3, 4, 5, 6, 7, 8, 9, 10]:
    for s in [1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 7.0, 8.0]:
        correct = 0
        for t1, t2, g1, g2, mn in r1:
            s1 = scores.get(t1, {}).get('复合分', 50)
            s2 = scores.get(t2, {}).get('复合分', 50)
            delta = (s1 + apply_premium(t1, mn)) - (s2 + apply_premium(t2, mn))
            predicted = predict_result(delta, c, s)
            if g1 > g2: result = 'home'
            elif g1 < g2: result = 'away'
            else: result = 'draw'
            if predicted == result: correct += 1
        acc = correct / len(r1)
        if acc > best_acc:
            best_acc = acc
            best_params = (c, s)

c_opt, s_opt = best_params

# === R1: Model vs Market vs Ensemble ===
print("=" * 100)
print(f"R1 回测 (c={c_opt}, s={s_opt}) — 三种预测方式对比")
print("=" * 100)
print(f"{'比赛':<28} {'结果':<6} {'Model':<7} {'Market':<7} {'Ensemble':<9} {'Δ':>5}  {'Note'}")
print("-" * 100)

mod_ok = mkt_ok = ens_ok = 0
total = 0

for t1, t2, g1, g2, mn in r1:
    if g1 > g2: actual = 'home'
    elif g1 < g2: actual = 'away'
    else: actual = 'draw'

    r = predict_match(t1, t2, 1, use_market=True)
    mod_pred = predict_result(r['delta'], c_opt, s_opt)

    mkt_probs = r.get('market_probs')
    if mkt_probs:
        ph, pd, pa = mkt_probs
        mkt_pred = 'home' if ph>pd and ph>pa else ('away' if pa>pd and pa>ph else 'draw')
    else:
        mkt_pred = '-'

    ens_pred = r['prediction']

    if mod_pred == actual: mod_ok += 1
    if mkt_pred == actual: mkt_ok += 1
    if ens_pred == actual: ens_ok += 1
    total += 1

    note = ''
    if mod_pred != ens_pred:
        note = f'FLIP {mod_pred}->{ens_pred}'

    m1 = 'OK' if mod_pred == actual else 'XX'
    m2 = 'OK' if mkt_pred == actual else ('--' if mkt_pred == '-' else 'XX')
    m3 = 'OK' if ens_pred == actual else 'XX'

    match_str = f'{t1}-{t2}'
    print(f'{match_str:<28} {actual:<6} {mod_pred}({m1})   {mkt_pred}({m2})   {ens_pred}({m3})    {r["delta"]:>+4.0f}  {note}')

print("-" * 100)
print(f'Model:    {mod_ok}/{total} = {mod_ok/total:.1%}')
print(f'Market:   {mkt_ok}/{total} = {mkt_ok/total:.1%}')
print(f'Ensemble: {ens_ok}/{total} = {ens_ok/total:.1%}')

# === R2 Test ===
print(f"\n{'='*100}")
print(f"R2 验证 (c={c_opt}, s={s_opt})")
print(f"{'='*100}")

r2_correct = {'model': 0, 'market': 0, 'ensemble': 0}
r2_total = 0

for t1, t2, g1, g2, mn in r2:
    if g1 > g2: actual = 'home'
    elif g1 < g2: actual = 'away'
    else: actual = 'draw'
    r2_total += 1

    r = predict_match(t1, t2, 2, use_market=True)

    mod_pred = predict_result(r['delta'], c_opt, s_opt)
    if mod_pred == actual: r2_correct['model'] += 1

    mkt_probs = r.get('market_probs')
    if mkt_probs:
        ph, pd, pa = mkt_probs
        mkt_pred = 'home' if ph>pd and ph>pa else ('away' if pa>pd and pa>ph else 'draw')
        if mkt_pred == actual: r2_correct['market'] += 1
    else:
        mkt_pred = '-'

    if r['prediction'] == actual: r2_correct['ensemble'] += 1

    ok_m = 'OK' if mod_pred == actual else 'XX'
    ok_e = 'OK' if r['prediction'] == actual else 'XX'

    match_str = f'{t1} {g1}-{g2} {t2}'
    mkt_str = f'{mkt_pred}({r2_correct["market"]})' if mkt_pred != '-' else '-'
    print(f'{match_str:<35} Δ={r["delta"]:>+5.0f}  model={mod_pred}({ok_m})  ensemble={r["prediction"]}({ok_e})  mkt={mkt_str}')

print(f"\nR2 Model:    {r2_correct['model']}/{r2_total}")
print(f"R2 Market:   {r2_correct['market']}/{r2_total}")
print(f"R2 Ensemble: {r2_correct['ensemble']}/{r2_total}")
print(f"\nTotal (R1+R2): {(mod_ok+r2_correct['model'])}/{total+r2_total} = {(mod_ok+r2_correct['model'])/(total+r2_total):.1%} (model)")
print(f"Total (R1+R2): {(ens_ok+r2_correct['ensemble'])}/{total+r2_total} = {(ens_ok+r2_correct['ensemble'])/(total+r2_total):.1%} (ensemble)")

# === Brier Score ===
print(f"\n{'='*100}")
print("Brier Score 概率校准评估")
print(f"{'='*100}")
from scoring_model import evaluate_with_brier
acc, bs, baseline, correct, total_all = evaluate_with_brier(c=c_opt, s=s_opt)
print(f"方向准确率: {correct}/{total_all} = {acc:.1%}")
print(f"Brier Score: {bs:.4f}  (基准随机: {baseline:.4f})")
print(f"相对提升:   {(1 - bs/baseline)*100:.1f}%")
print(f"顶尖模型参考区间: 0.50-0.57 (越低越好)")
