# 2026世界杯48队预测模型

## 项目结构

| 文件 | 职责 |
|------|------|
| `worldcup2026_data.py` | 48队基础数据、R1/R2赛果、FIFA排名、预算赛对手、CB质量、阵容年龄 |
| `scoring_model.py` | 七维评分 + 赛事表现微调(5%)、`predict_match()`、`calc_all_scores()` |
| `monte_carlo.py` | 10万次模拟淘汰赛，输出夺冠/四强/小组出局概率 |
| `calibrate_model.py` | R1+R2参数扫描(c,s)，模型vs博彩vs集成对比 |
| `market_calibrate.py` | BetMGM 48队赔率 → 隐含概率 → 分数量表 → 贝叶斯融合 |
| `betting_prior.py` | 单场博彩先验（Bet365赔率数据库） |
| `match_schedule.py` | 48队小组赛对阵生成（FIFA抽签位序） |
| `venue_climate.py` | 场馆气候数据，气候Δ计算 |
| `tournament_history.py` | 世界杯+洲际杯历史成绩（心理韧性维度） |
| `player_ratings.py` + `player_ratings_new.json` | FotMob 2025-26赛季球员评分 (233名, 48队) |
| `player_positions.py` | 球员位置映射 (FW/MF/DF/GK), 联网验证 | 
| `qualifying_shooting.py` | 预选赛射门效率: G/Sh, SoT%, Sh/90 (FBref, 31队verified) |
| `qualifying_xg.py` | 预选赛xG/90: FootyStats一手数据 (44/48队verified) |
| `tournament_xg.json` | WC正赛单场xG (Sofascore, 每日更新), _get_xg_production动态融合 |
| `confed_calibrate.py` | ⚠️辅助: 洲联xG系数校准(结果已存入worldcup2026_data) |
| `advanced_metrics.py` | ⚠️辅助: WC正赛xG原始数据(已整合至qualifying_xg) |
| `odds_fetcher.py` | 自动赔率获取 (The Odds API, 48家博彩, 6h缓存) |
| `betting_recommend.py` | **竞彩推荐引擎** (edge/Kelly/信号评级/主辅分单/P&L追踪) |
| `match_context.py` | 小组积分/战意分类/伤停调整 |
| `backtest_betting.py` | R1+R2回测 + 校准诊断 (强队偏误/平局/edge可靠性) |
| `injury_watch.json` | 关键伤停数据库 (联网自更新) |
| `betting_log.json` | 投注盈亏日志 |
| `run_pipeline.py` | 一键管线：校准→Brier→预测→保存 |

## 数据纪律

- **联网优先**：需要外部事实（球员数据、比赛统计、赔率、排名、转会身价）时，必须先联网搜索权威来源交叉验证，再写入项目数据文件。不准只依赖 `worldcup2026_data.py` 或 `betting_prior.py` 中的存量数据——数据库里的信息可能过期
- **多源交叉**：关键数据至少两个独立来源互相印证（如 Bet365 + Pinnacle 赔率、FIFA 官网 + ESPN 赛果），单一来源标注"待验证"
- **录赛果铁律**：①确认是终场报道再录入，比赛进行中的实时更新不可作为数据源；②至少两个独立来源核对比分+进球者；③只有一个来源或无法确认终场的标注"待验证"先跳过，不录入
- **结论先验源数据**：任何涉及赛程对阵、比分、积分、排名的结论输出前，必须回到 `worldcup2026_data.py` 或 `match_schedule.py` 确认底层数据一致。不凭记忆或推断写结论——模型跑对了但总结写错了，等于白跑
- **一手优于二手**：赛果查 FIFA 官网/ESPN，赔率查博彩公司官网/oddschecker，不依赖聚合新闻的转述
- **存量数据即过期**：`betting_prior.py` 和 `worldcup2026_data.py` 中的数据采集于特定日期，使用前需确认是否仍然有效
- **覆盖率自检（强制）**：创建或更新追踪"已知全集"的数据文件（赛果、xG、伤停、赔率）后，必须打印三条信息：①应覆盖总数（从上游数据源推算，如 R1_RESULTS + R2_RESULTS 的比赛场次数）②实际覆盖数 ③覆盖率百分比 + 缺失清单。禁止更新完就默认任务完成——数字说话

## 当前参数

- 权重：豪门核心12% + 近一年表现10% + 关键位置硬度21% + 实大于名溢价14% + 防守韧性17% + 心理韧性16% + 进攻锐度10%
- 赛事表现微调: 5%权重混入复合分, 基于R1+R2实际赛果 — soft_cap(cap=3) + 对手折价(opp/50) + expected_gd=(Δ/12), 防止屠杀弱队被过度奖励
- 进攻锐度三维融合: xG-GF混合(50%) + FotMob球员评分终结力/创造力(30%) + 射门转化效率(20%)
  - xG-GF混合内: 预选赛xG/90(洲联校准) + WC正赛xG/90动态融合, 权重=min(0.5, 0.25*n), 正赛xG无需洲联校准
- xG混合: xG/90(60%) + GF/P(40%), 无xG时回退纯GF/P
- 洲联xG校准: 预选赛xG90 × 洲联系数 (UEFA 1.00 / CONMEBOL 1.12 / CAF 0.62 / AFC 0.90 / CONCACAF 0.80 / OFC 0.60)
  - 方法: WC R1+R2 GF/90 ÷ 预选赛xG/90 按洲联聚合, 40%实测+60%领域先验向1.0收缩
  - 逻辑: CONMEBOL预选赛全打强队→xG被低估; CAF/AFC预选赛大量鱼腩→xG虚高
- 球员评分: FW评分→终结力(55%), MF评分→创造力(45%), 按出场数加权
- 射门效率: G/Sh + SoT% 映射至0-100, 来源标注verified/estimated
- logit: c=5.0, s=3.5 (predict_match默认值; calibrate_model在裸predict_result上调出c=4/s=1.5, 但不含draw reservoir)
- 平局蓄水池 base=0.13, sigmoid_center=9 (原12, 2026-06-22调整: 比利时+乌拉圭均势翻车后左移)
- market_beta=0.10
- 土耳其特殊调整：近一年79→65
- R1+R2准确率：28/40=70.0%（2026-06-22，防守正赛校准+深度折扣+平局cap后）
- 平局硬上限: 0.45 (防止伤停罚分共振导致人造平局暴涨, 2026-06-22加入)
- 伤停深度折扣: 豪门核心→depth_factor, 高深度队伤停罚分打折 (2026-06-22加入)
- 防守正赛现实校准: DEFENSE_CONF_REALITY, 基于R1+R2实际失球率修正弱洲联虚高防守分 (2026-06-22加入)
- 东道主主场优势: 美/加/墨对非东道主 +4Δ分 (2026-06-22加入, calc_climate_delta内计算, 即使venue=None也生效)
- 气候公式 v2 (2026-06-23): 对称温差(abs)、乘数0.5→0.25、温湿上限±2、冷热均罚
  - 旧: stress=max(0, venue-home-7), 只罚热; 乘数0.5
  - 新: stress=max(0, |venue-home|-7), 冷热对称; 乘数0.25; temp_delta capped ±2
  - 总限制: ±8→±6 (温湿±2 + 海拔 + 主场±4)
- R1+R2准确率：27/40=67.5%（model only, c=4/s=1.5）
- ⚠️ 参数冻结: R2剩余+R3+淘汰赛不改任何参数, 赛后统一retrospective
- Brier Score: 0.5219
- 新增工具:
  - `reliability_curve()` / `print_reliability()`: 概率校准曲线, 分桶对比预测vs实际频率
  - MC参数不确定性: σ=10/√P, 每迭代采样N(0,σ), `--no-param-uncertainty`关闭

## 竞彩参数 (基于R1+R2回测校准)

- edge阈值: 10% (回测: 5-15%区间负ROI, 15%+才稳定盈利)
- ★★★: edge>15% + ≥3家博彩 | ★★☆: edge>10% | ★☆☆: edge<10%无推荐
- 概率校准: 模型≥80%时向市场收缩30% (回测: 80-90%桶实际70.6% vs 预测85.5%, 偏差-15pp)
- 主单: 原始概率≥55% + 信号≥★★☆ | 预算70% | 半凯利+25%单注上限
- 客胜惩罚: edge打8折 (回测: 客胜ROI -10.6%)
- 平局蓄水池 base=0.13 校准良好 (实际30.6% vs 模型27.9%, 偏差+2.7pp)
- R1+R2回测: 41笔投注, 中23, ROI +38.8% (Bet365 DB赔率)
- 赔率自动获取: The Odds API (soccer_fifa_world_cup), 48家博彩公司, 6h缓存
- 投注日志: betting_log.json, 赛后update_results()更新盈亏

## 赔率监控 Dashboard

一键启动:
- `python start_dashboard.py` — 生成数据 + 启动服务器，浏览器打开 `http://localhost:8080/dashboard.html`
- `python start_dashboard.py --watch` — 持续监控模式，每 1 小时自动拉取新比赛赔率
- `python start_dashboard.py --watch --interval 1800` — 自定义刷新间隔（秒）

组件:
| 文件 | 职责 |
|------|------|
| `arbitrage.py` | 套利检测引擎（跨博彩公司最佳赔率扫描） |
| `build_dashboard_json.py` | 从 odds_cache.json 生成 dashboard_data.json，支持 --watch |
| `dashboard.html` | 深色主题单页 Dashboard（比赛卡片网格、套利标记、赔率明细） |
| `start_dashboard.py` | 一键启动器（生成数据 + HTTP 服务器 + 自动打开浏览器） |
| `odds_fetcher.py` | 新增 fetch_all_available()：一次 API 请求自动发现所有已开盘比赛 |

## 竞彩推荐流程（全自动）

`python betting_recommend.py` 一条命令完成所有步骤：

1. **赔率自动拉取**：The Odds API → 48家博彩公司实时赔率（需 `odds_config.json` 配 API key），6h 缓存
2. **多源交叉验证（必须）**：竞彩推荐必须结合 ≥3 家博彩公司数据交叉验证，禁止单源推荐。竞彩赔率作为投注目标，国际博彩（Pinnacle/Bet365/William Hill等）作为验证锚点。单源时信号降级为 ★★☆ 并标注"单源验证"
3. **场外因素排查（必须）**：推荐前必须联网搜索所有涉及球队的近期新闻（队内矛盾、奖金纠纷、住宿饮食、将帅不和、足协冲突等非量化因素）。命中问题时必须在推荐中标注，并视严重程度调整或撤下推荐。模型不捕捉这类因素，不查就是漏算
4. **伤停/战意调整**：`match_context.py` 检查 `injury_watch.json` 新鲜度 → 计算实力调整因子 → 传入 `predict_match(adj1=, adj2=)`
5. **价值检测**：模型概率（经回测校准+伤停调整）vs 市场共识隐含概率 → edge/Kelly/EV
6. **信号评级**：★★★(edge>15%+≥3家) / ★★☆(edge>10%) / 低于10%不推荐
7. **主辅分单**：主单(原始概率≥55%+信号≥★★☆)占预算70%，辅单(高edge低命中率)占30%
8. **投注日志**：自动写入 `betting_log.json`，赛后 `update_results()` 更新盈亏

**禁止**：无市场赔率不做纯模型推荐、不把高EV低命中率当主单、不跳过伤停新鲜度检查、不做单博彩公司推荐（必须≥3家交叉验证）、**不查场外新闻就出推荐（队内矛盾/奖金纠纷等非量化因素必须人工排查）**
