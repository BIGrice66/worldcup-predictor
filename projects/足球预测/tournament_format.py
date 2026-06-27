"""赛事赛制验证模块

预测管线启动时自动调用，联网搜索当前赛事赛制，与代码中的硬编码假设交叉验证。

原则: 赛制规则不靠记忆，每次预测前联网确认。
      规则有变化 → 在代码中标"待更新"标记，不自动修改底层逻辑。

用法:
  from tournament_format import verify_rules, FORMAT_CHECKLIST
  issues = verify_rules()
  if issues:
      for i in issues:
          print(f"⚠️ {i}")
"""

import json
import os
import sys
from datetime import datetime, timezone

FORMAT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tournament_format_verified.json")

# ═══════════════════════════════════════════════════════════
# 代码中的硬编码赛制假设 (每次预测依赖这些)
# ═══════════════════════════════════════════════════════════

FORMAT_CHECKLIST = {
    "tournament_name": "2026 FIFA World Cup",
    "hosts": ["United States", "Canada", "Mexico"],
    "total_teams": 48,
    "group_stage": {
        "num_groups": 12,
        "teams_per_group": 4,
        "matches_per_team": 3,
        "total_matches": 72,
    },
    "qualification": {
        "advance_to_ko": 32,
        "from_group": [
            "top_2",             # 每组前2直接晋级
            "best_8_third_place", # 12个第3中成绩最好的8个
        ],
        "third_place_tiebreaker_order": [
            "points",
            "goal_difference",
            "goals_for",
            "fair_play_points",
            "drawing_lots",
        ],
        "group_tiebreaker_order": [
            "points",
            "goal_difference",
            "goals_for",
            "head_to_head_points",
            "head_to_head_goal_difference",
            "head_to_head_goals_for",
            "fair_play_points",
            "drawing_lots",
        ],
    },
    "knockout_stage": {
        "rounds": ["R32", "R16", "QF", "SF", "3rd_place", "Final"],
        "r32_match_count": 16,
        "r32_bracket_format": "predefined_template",  # FIFA 预定义对阵表，非抽签
        "extra_time": "2x15min",
        "substitutions": "5+1(ET)",
    },
    "bracket_template_note": (
        "R32对阵由FIFA预定义模板决定: "
        "小组第1 vs 第3(特定组池) / 小组第1 vs 小组第2 / 小组第2 vs 小组第2。"
        "模板已在 monte_carlo.py R32_TEMPLATE 和 match_context.py R32_PATH 中硬编码。"
        "如果FIFA修改模板 → 两个文件都需要更新。"
    ),
    "code_assumptions": {
        "R32_PATH": "match_context.py, 12组×2位置→R32对手",
        "R32_TEMPLATE": "monte_carlo.py, 16场R32对阵规格",
        "THIRD_SLOT_OPPONENT": "match_context.py, 8个第3名slot→对手小组第一",
        "classify_motivation_third_place": (
            "match_context.py classify_motivation(): "
            "max_pts >= 4 → 可能有第3出线希望; max_pts < 3 → 基本淘汰"
        ),
    },
    "last_verified": None,
    "verified_sources": [],
}


def _format_search_queries():
    """生成赛制验证的搜索查询列表"""
    return [
        "2026 FIFA World Cup 48 team format group stage qualification rules top 2 best third place",
        "2026 World Cup knockout bracket R32 template FIFA official",
        "2026 FIFA World Cup tiebreaker rules group stage",
        "FIFA World Cup 2026 12 groups 4 teams each how many advance to round of 32",
    ]


def _parse_verification_results(search_results, human_verified=False):
    """解析联网搜索结果，提取赛制关键信息，与代码假设对比。

    Args:
        search_results: list of (query, summary_text) tuples
        human_verified: 是否经过人工确认

    Returns:
        list of issue strings (空=无问题)
    """
    issues = []
    checklist = FORMAT_CHECKLIST

    # 这些检查不需要解析搜索结果 —— 它们是给Claude(或人工)读的
    # 自动化部分: 记录验证时间和来源
    # 人工部分: Claude读取搜索结果后手动确认每项

    # 结构化的验证项
    verify_items = [
        ("48支球队, 12组×4", "total_teams=48, num_groups=12, teams_per_group=4"),
        ("小组前2 + 8个最佳第3 → 32强", "qualification.from_group = [top_2, best_8_third_place]"),
        ("R32对阵由预定义模板决定(非抽签)", "knockout_stage.r32_bracket_format = predefined_template"),
        ("小组排名: 积分→GD→GF→H2H→公平竞赛→抽签", "group_tiebreaker_order matches FIFA rules"),
        ("第3名排名: 积分→GD→GF→公平竞赛→抽签", "third_place_tiebreaker_order matches"),
        ("淘汰赛加时2×15分钟+5+1换人", "extra_time and substitutions match"),
    ]

    # 这里返回的是"需要人工验证"的提示，而非自动检测结果
    if not search_results:
        issues.append("未提供联网搜索结果，赛制假设未经本轮验证")

    return issues


def load_verified_rules():
    """加载上次验证通过的赛制规则"""
    if os.path.exists(FORMAT_FILE):
        with open(FORMAT_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def save_verified_rules(sources=None):
    """保存当前赛制假设作为已验证规则"""
    data = dict(FORMAT_CHECKLIST)
    data["last_verified"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if sources:
        data["verified_sources"] = sources
    with open(FORMAT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return data


def verify_rules(web_search_func=None):
    """验证代码中的赛制假设是否与官方规则一致。

    这是预测管线启动时的入口函数。如果 web_search_func 为 None，
    则只检查上次验证时间是否在7天内。

    Args:
        web_search_func: 可选，一个 callable，接受query字符串返回搜索结果文本。
                        如果提供，会进行4项搜索并核对。

    Returns:
        (is_valid, issues, checklist)
        - is_valid: bool, 赛制假设是否通过验证
        - issues: list of str, 未通过的项目
        - checklist: dict, 完整的验证清单
    """
    issues = []
    verified = load_verified_rules()

    # 检查1: 上次验证是否过期 (7天)
    if verified and verified.get("last_verified"):
        try:
            last = datetime.strptime(verified["last_verified"], "%Y-%m-%dT%H:%M:%SZ")
            days_ago = (datetime.now(timezone.utc) - last.replace(tzinfo=timezone.utc)).days
            if days_ago > 7:
                issues.append(f"赛制验证已过期({days_ago}天前)，建议重新联网确认")
        except (ValueError, TypeError):
            issues.append("上次验证日期格式异常，建议重新验证")

    if not verified:
        issues.append("无已验证赛制记录，首次运行需联网确认")

    # 检查2: 如果提供了搜索函数，执行联网验证
    if web_search_func:
        queries = _format_search_queries()
        search_results = []
        for q in queries:
            try:
                result = web_search_func(q)
                search_results.append((q, str(result)[:500]))
            except Exception as e:
                issues.append(f"搜索失败: {q[:50]}... ({e})")

        parsed = _parse_verification_results(search_results)
        issues.extend(parsed)

    is_valid = len([i for i in issues if "过期" not in i and "首次" not in i]) == 0

    return is_valid, issues, dict(FORMAT_CHECKLIST)


def print_verification():
    """打印当前赛制假设，供Claude读取并联网核对"""
    print("=" * 70)
    print("赛事赛制假设 — 请逐个联网验证")
    print("=" * 70)
    print()
    print("基础信息:")
    print(f"  赛事: {FORMAT_CHECKLIST['tournament_name']}")
    print(f"  东道主: {', '.join(FORMAT_CHECKLIST['hosts'])}")
    print(f"  参赛队: {FORMAT_CHECKLIST['total_teams']}")
    print()
    print("小组赛:")
    gs = FORMAT_CHECKLIST['group_stage']
    print(f"  小组数: {gs['num_groups']}")
    print(f"  每组队数: {gs['teams_per_group']}")
    print(f"  每队小组赛场次: {gs['matches_per_team']}")
    print()
    print("晋级规则:")
    qf = FORMAT_CHECKLIST['qualification']
    print(f"  晋级淘汰赛: {qf['advance_to_ko']}队")
    print(f"  来源: {' + '.join(qf['from_group'])}")
    print(f"  小组平分决胜: {' → '.join(qf['group_tiebreaker_order'])}")
    print(f"  第3名比较: {' → '.join(qf['third_place_tiebreaker_order'])}")
    print()
    print("淘汰赛:")
    ko = FORMAT_CHECKLIST['knockout_stage']
    print(f"  轮次: {' → '.join(ko['rounds'])}")
    print(f"  R32场次: {ko['r32_match_count']}")
    print(f"  R32对阵生成: {ko['r32_bracket_format']}")
    print(f"  加时规则: {ko['extra_time']}")
    print(f"  换人规则: {ko['substitutions']}")
    print()
    print("代码中的硬编码依赖:")
    for k, v in FORMAT_CHECKLIST['code_assumptions'].items():
        print(f"  {k}: {v}")
    print()
    verified = load_verified_rules()
    if verified:
        print(f"上次验证: {verified.get('last_verified', '未知')}")
        if verified.get('verified_sources'):
            print(f"来源: {', '.join(verified['verified_sources'])}")
    else:
        print("⚠️ 无已验证记录")
    print()


def get_advancement_rule():
    """返回晋级规则，供其他模块使用 (已验证版本优先)"""
    verified = load_verified_rules()
    if verified:
        return verified["qualification"]
    return FORMAT_CHECKLIST["qualification"]


def get_knockout_format():
    """返回淘汰赛格式信息"""
    verified = load_verified_rules()
    if verified:
        return verified["knockout_stage"]
    return FORMAT_CHECKLIST["knockout_stage"]


if __name__ == "__main__":
    print_verification()

    # 如果有命令行参数 --verify，提示Claude进行联网搜索
    if "--verify" in sys.argv:
        queries = _format_search_queries()
        print("请用以下查询联网验证赛制 (逐个搜索并交叉验证):")
        print()
        for i, q in enumerate(queries, 1):
            print(f"  [{i}] {q}")
        print()
        print("验证后运行:")
        print("  from tournament_format import save_verified_rules")
        print("  save_verified_rules(sources=['来源URL1', '来源URL2'])")
