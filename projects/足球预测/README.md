# 2026 FIFA World Cup Prediction & Odds Monitor

2026 世界杯 48 队预测模型 + 赔率异动实时监控 Dashboard。

## Overview

- **Prediction Engine**: 七维评分体系 → logit 概率模型 → Monte Carlo 100k 淘汰赛模拟
- **Odds Dashboard**: The Odds API 实时赔率 → 49 家博彩公司 arbitrage 扫描 → Web UI
- **Betting Engine**: 竞彩推荐 (edge/Kelly/信号评级/主辅分单/P&L 追踪)

## Quick Start

```bash
# 预测模型
python scoring_model.py          # 48队七维评分表
python calibrate_model.py        # 参数校准 (c, s, Brier Score)
python monte_carlo.py            # Monte Carlo 淘汰赛模拟

# 赔率监控 Dashboard
python start_dashboard.py        # 一键启动 → http://localhost:8080/dashboard.html
python start_dashboard.py --watch  # 持续监控 (自动发现新比赛)

# 竞彩推荐
python betting_recommend.py      # 全自动推荐 (赔率拉取 → 价值检测 → 信号评级)
```

## Dashboard Features

| Feature | Description |
|---------|-------------|
| Arbitrage Scanner | 实时扫描 49 家博彩公司，检测跨平台无风险套利机会 |
| Odds Range Visualization | 赔率分布条 / 隐含概率 / 共识 overround |
| Auto-Discovery | `--watch` 模式自动拉取 The Odds API，新比赛开盘即感知 |
| Bookmaker Comparison | 点击卡片展开 49 家公司完整赔率对比表 |
| Spread Detection | 赔率离散度标记 (博彩公司定价分歧 > 5% 高亮) |

## Project Structure

```
projects/足球预测/
├── scoring_model.py         核心: 七维评分 + predict_match()
├── worldcup2026_data.py     48队基础数据 + R1/R2赛果
├── monte_carlo.py           Monte Carlo 淘汰赛模拟
├── calibrate_model.py       参数扫描校准 (c, s)
├── market_calibrate.py      BetMGM 赔率 → 贝叶斯融合
├── betting_recommend.py     竞彩推荐引擎
├── betting_prior.py         博彩先验数据库
│
├── odds_fetcher.py          赔率获取 (The Odds API, 6h缓存)
├── arbitrage.py             套利检测引擎
├── build_dashboard_json.py  Dashboard 数据生成 (支持 --watch)
├── dashboard.html           Dashboard 前端 (Vanilla JS, 深色主题)
├── start_dashboard.py       一键启动器
│
├── match_schedule.py        小组赛对阵 + 场馆映射
├── match_context.py         小组积分/战意/伤停调整
├── venue_climate.py         场馆气候数据 + 气候Δ
├── tournament_history.py    历史成绩 (心理韧性维度)
├── player_ratings.py        球员评分 (FotMob 2025-26赛季)
├── qualifying_xg.py         预选赛 xG 数据
├── qualifying_shooting.py   预选赛射门效率
├── backtest_betting.py      R1+R2 回测
├── injury_watch.json        伤停数据库
└── CLAUDE.md                项目规范 + 参数文档
```

## Dependencies

Standard library only — no `pip install` needed. Python 3.11+.

Optional: The Odds API key (free tier: 500 req/month at [the-odds-api.com](https://the-odds-api.com/)) for live odds data. Dashboard works with cached data without it.

## R1+R2 Performance

- Accuracy: 28/40 = 70.0% (model only, c=4/s=1.5)
- Brier Score: 0.5219
- Betting ROI: +38.8% (41 bets, 23 wins, R1+R2 backtest)

## Disclaimer

For research and educational purposes only. No gambling advice. All odds data from The Odds API — no guarantee of accuracy or timeliness.
