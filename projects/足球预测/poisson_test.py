"""Poisson vs Logit 对比 + 组合测试
- R1(24场)训练 score→goals 映射 → R2(16场)测试
- 对比纯logit、纯poisson、50/50 ensemble
"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from worldcup2026_data import TEAMS, R1_RESULTS, R2_RESULTS

def poisson_pmf(k, lam):
    """泊松概率质量函数 P(X=k) = e^(-λ) * λ^k / k!"""
    if lam <= 0:
        return 1.0 if k == 0 else 0.0
    return math.exp(-lam) * (lam ** k) / math.factorial(k)
from scoring_model import calc_all_scores, predict_match

# ============================================================
# 1. 收集所有赛果
# ============================================================
all_matches = []  # [(home, away, hg, ag, round_label)]
for group, matches in R1_RESULTS.items():
    for t1, t2, g1, g2 in matches:
        all_matches.append((t1, t2, g1, g2, "R1", group))
for group, matches in R2_RESULTS.items():
    for t1, t2, g1, g2 in matches:
        all_matches.append((t1, t2, g1, g2, "R2", group))

print(f"总比赛: {len(all_matches)} (R1: {sum(1 for m in all_matches if m[4]=='R1')}, R2: {sum(1 for m in all_matches if m[4]=='R2')})")

# ============================================================
# 2. 获取所有球队的复合分
# ============================================================
scores = calc_all_scores()

# ============================================================
# 3. 将七维分映射到期望进球空间
# 进攻端: attack_sharpness → expected GF
# 防守端: defense_score → expected GA (高分=好防守=少失球)
# 使用指数映射确保正值
# ============================================================

def fit_goal_mapping(matches, scores):
    """用比赛数据拟合 score→goals 指数映射
    E[GF] = exp(a * attack_score / 100 + b * (100 - opp_defense_score) / 100 + c)
    简化: 对每场比赛, 用进攻/防守score拟合实际进球
    """
    X_home = []
    y_home = []
    X_away = []
    y_away = []

    for home, away, hg, ag, _, _ in matches:
        ha = scores.get(home, {}).get("进攻锐度", 40)
        hd = scores.get(home, {}).get("防守韧性", 40)
        aa = scores.get(away, {}).get("进攻锐度", 40)
        ad = scores.get(away, {}).get("防守韧性", 40)

        # Home: home_attack vs away_defense
        X_home.append([ha / 100.0, (100 - ad) / 100.0])
        y_home.append(hg)

        # Away: away_attack vs home_defense
        X_away.append([aa / 100.0, (100 - hd) / 100.0])
        y_away.append(ag)

    X_all = np.array(X_home + X_away)
    y_all = np.array(y_home + y_away)

    # 线性回归: goals = w1*attack_norm + w2*opp_def_weakness_norm + bias
    # 使用最小二乘
    X_design = np.column_stack([X_all, np.ones(len(X_all))])
    w, _, _, _ = np.linalg.lstsq(X_design, y_all, rcond=None)

    return w  # [w_attack, w_opp_def_weakness, bias]


def predict_poisson(home, away, scores, weights):
    """Poisson模型预测胜平负概率"""
    ha = scores.get(home, {}).get("进攻锐度", 40)
    hd = scores.get(home, {}).get("防守韧性", 40)
    aa = scores.get(away, {}).get("进攻锐度", 40)
    ad = scores.get(away, {}).get("防守韧性", 40)

    w_att, w_def, bias = weights

    # 期望进球
    home_lambda = max(0.1, w_att * ha / 100.0 + w_def * (100 - ad) / 100.0 + bias)
    away_lambda = max(0.1, w_att * aa / 100.0 + w_def * (100 - hd) / 100.0 + bias)

    # Poisson概率 (截断到max 8球)
    max_g = 8
    home_prob = 0.0
    away_prob = 0.0
    draw_prob = 0.0

    for i in range(max_g + 1):
        pi = poisson_pmf(i, home_lambda)
        for j in range(max_g + 1):
            pj = poisson_pmf(j, away_lambda)
            joint = pi * pj
            if i > j:
                home_prob += joint
            elif i < j:
                away_prob += joint
            else:
                draw_prob += joint

    total = home_prob + away_prob + draw_prob
    return home_prob / total, draw_prob / total, away_prob / total


def decide_result(probs):
    """根据概率决定预测结果"""
    h, d, a = probs
    if h > d and h > a:
        return "home"
    elif a > h and a > d:
        return "away"
    else:
        return "draw"


# ============================================================
# 4. 交叉验证: R1训练 → R2测试
# ============================================================
r1_matches = [m for m in all_matches if m[4] == "R1"]
r2_matches = [m for m in all_matches if m[4] == "R2"]

# 拟合 R1
w = fit_goal_mapping(r1_matches, scores)
print(f"\nPoisson映射权重: att={w[0]:.3f}, opp_def_weak={w[1]:.3f}, bias={w[2]:.3f}")
print(f"解读: attack_score=60 + opp_defense_weak=50% → {w[0]*0.6 + w[1]*0.5 + w[2]:.2f} 期望进球")

# ============================================================
# 5. R2测试对比
# ============================================================
print(f"\n{'='*100}")
print(f"R2测试 (16场): Poisson (R1训练) vs Logit vs Ensemble")
print(f"{'='*100}")
print(f"{'比赛':<28} {'比分':>6} {'Poisson':>18} {'Logit':>18} {'Ensemble':>18} {'实际':>6}")
print(f"{'':28} {'':6} {'H/D/A':>18} {'H/D/A':>18} {'H/D/A':>18} {'结果':>6}")
print(f"{'-'*100}")

poisson_correct = 0
logit_correct = 0
ensemble_correct = 0

for home, away, hg, ag, _, group in r2_matches:
    # Poisson
    hp, dp, ap = predict_poisson(home, away, scores, w)
    p_pred = decide_result((hp, dp, ap))

    # Logit
    l_result = predict_match(home, away, match_number=0, use_market=False)
    lh, ld, la = l_result["p_win"], l_result["p_draw"], l_result["p_loss"]
    l_pred = decide_result((lh, ld, la))

    # Ensemble (50/50)
    eh = 0.5 * hp + 0.5 * lh
    ed = 0.5 * dp + 0.5 * ld
    ea = 0.5 * ap + 0.5 * la
    e_pred = decide_result((eh, ed, ea))

    # 实际
    if hg > ag:
        actual = "home"
    elif ag > hg:
        actual = "away"
    else:
        actual = "draw"

    p_ok = "OK" if p_pred == actual else "XX"
    l_ok = "OK" if l_pred == actual else "XX"
    e_ok = "OK" if e_pred == actual else "XX"

    if p_pred == actual:
        poisson_correct += 1
    if l_pred == actual:
        logit_correct += 1
    if e_pred == actual:
        ensemble_correct += 1

    print(f"{home}-{away:<22} {hg}-{ag}     {hp:.2f}/{dp:.2f}/{ap:.2f} {p_pred:<5} {p_ok}   "
          f"{lh:.2f}/{ld:.2f}/{la:.2f} {l_pred:<5} {l_ok}   "
          f"{eh:.2f}/{ed:.2f}/{ea:.2f} {e_pred:<5} {e_ok}")

print(f"{'-'*100}")
print(f"Poisson:  {poisson_correct}/16 = {poisson_correct/16:.1%}")
print(f"Logit:    {logit_correct}/16 = {logit_correct/16:.1%}")
print(f"Ensemble: {ensemble_correct}/16 = {ensemble_correct/16:.1%}")

# ============================================================
# 6. 全样本对比 (R1+R2, 都在R1上训练)
# ============================================================
print(f"\n{'='*100}")
print(f"全样本 (R1+R2 40场): Poisson (R1训练) vs Logit")
print(f"{'='*100}")

poisson_all = 0
logit_all = 0
ensemble_all = 0

for home, away, hg, ag, _, _ in all_matches:
    hp, dp, ap = predict_poisson(home, away, scores, w)
    p_pred = decide_result((hp, dp, ap))

    l_result = predict_match(home, away, match_number=0, use_market=False)
    lh, ld, la = l_result["p_win"], l_result["p_draw"], l_result["p_loss"]
    l_pred = decide_result((lh, ld, la))

    eh = 0.5 * hp + 0.5 * lh
    ed = 0.5 * dp + 0.5 * ld
    ea = 0.5 * ap + 0.5 * la
    e_pred = decide_result((eh, ed, ea))

    if hg > ag:
        actual = "home"
    elif ag > hg:
        actual = "away"
    else:
        actual = "draw"

    if p_pred == actual:
        poisson_all += 1
    if l_pred == actual:
        logit_all += 1
    if e_pred == actual:
        ensemble_all += 1

print(f"Poisson:  {poisson_all}/40 = {poisson_all/40:.1%}")
print(f"Logit:    {logit_all}/40 = {logit_all/40:.1%}")
print(f"Ensemble: {ensemble_all}/40 = {ensemble_all/40:.1%}")

# ============================================================
# 7. Brier Score对比
# ============================================================
print(f"\n{'='*100}")
print(f"Brier Score对比 (R1+R2)")
print(f"{'='*100}")

def brier_score(probs, actual_onehot):
    return np.mean(np.sum((probs - actual_onehot) ** 2, axis=1))

p_brier_probs = []
l_brier_probs = []
e_brier_probs = []
brier_actuals = []

for home, away, hg, ag, _, _ in all_matches:
    hp, dp, ap = predict_poisson(home, away, scores, w)
    l_result = predict_match(home, away, match_number=0, use_market=False)
    lh, ld, la = l_result["p_win"], l_result["p_draw"], l_result["p_loss"]
    eh = 0.5 * hp + 0.5 * lh
    ed = 0.5 * dp + 0.5 * ld
    ea = 0.5 * ap + 0.5 * la

    p_brier_probs.append([hp, dp, ap])
    l_brier_probs.append([lh, ld, la])
    e_brier_probs.append([eh, ed, ea])

    if hg > ag:
        brier_actuals.append([1, 0, 0])
    elif ag > hg:
        brier_actuals.append([0, 0, 1])
    else:
        brier_actuals.append([0, 1, 0])

p_brier = brier_score(np.array(p_brier_probs), np.array(brier_actuals))
l_brier = brier_score(np.array(l_brier_probs), np.array(brier_actuals))
e_brier = brier_score(np.array(e_brier_probs), np.array(brier_actuals))

print(f"Poisson  Brier: {p_brier:.4f}")
print(f"Logit    Brier: {l_brier:.4f}")
print(f"Ensemble Brier: {e_brier:.4f}")

# ============================================================
# 8. 最优组合权重搜索
# ============================================================
print(f"\n{'='*100}")
print(f"最优Poisson权重搜索 (grid search)")
print(f"{'='*100}")

best_w = 0.5
best_acc = 0
for alpha in [i/20 for i in range(21)]:  # 0, 0.05, ..., 1.0
    correct = 0
    for home, away, hg, ag, _, _ in all_matches:
        hp, dp, ap = predict_poisson(home, away, scores, w)
        l_result = predict_match(home, away, match_number=0, use_market=False)
        lh, ld, la = l_result["p_win"], l_result["p_draw"], l_result["p_loss"]

        eh = alpha * hp + (1-alpha) * lh
        ed = alpha * dp + (1-alpha) * ld
        ea = alpha * ap + (1-alpha) * la
        e_pred = decide_result((eh, ed, ea))

        if hg > ag:
            actual = "home"
        elif ag > hg:
            actual = "away"
        else:
            actual = "draw"

        if e_pred == actual:
            correct += 1

    if correct > best_acc:
        best_acc = correct
        best_w = alpha

print(f"最优Poisson权重: {best_w:.2f} (准确率: {best_acc}/40 = {best_acc/40:.1%})")
print(f"纯Logit (α=0):    {logit_all}/40 = {logit_all/40:.1%}")
print(f"纯Poisson (α=1):  {poisson_all}/40 = {poisson_all/40:.1%}")
print(f"最佳Ensemble:     {best_acc}/40 = {best_acc/40:.1%}")
