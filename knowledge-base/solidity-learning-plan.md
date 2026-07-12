# Solidity 学习路径（预测市场原型）

> 创建：2026-07-09 | 状态：进行中

## 进度总览

- [ ] 第一阶段：Solidity 能力闭环（第 1-2 周）
- [ ] 第二阶段：Oracle & 外部数据（第 3 周）
- [ ] 第三阶段：前端连接（第 4 周）
- [ ] 第四阶段：原型整合（第 5-6 周）

## 第一阶段：Solidity 能力闭环

- [x] 1. 改 BettingPool 为二选项（H/D/A → Home/Away）
- [x] Mini Demo 0: ToldYouSo 部署到 Monad 测试网
- [ ] 2. ScoreBoard 合约（mapping 深入）
- [ ] 3. modifier + 权限控制（onlyTeacher）
- [ ] 4. 理解 ERC-20 标准（transfer, balanceOf, _mint, allowance）
- [ ] 5. 写 BetToken（继承 OpenZeppelin ERC-20，部署到 Monad）
- [ ] 6. 改造 BettingPool 用 BetToken 下注

## Week 2 计划 (Tech 方向)

- [ ] 7. ERC-721 勋章铸造（ToldYouSo reputation → NFT）
- [ ] 8. 资金分配逻辑（赢家池 → NFT 内含价值）
- [ ] 9. AI 理由评分自动化（Chainlink Functions / off-chain oracle）

## 第二阶段：Oracle

- [ ] 7. 理解 Oracle 问题（为什么合约不能自己查 API）
- [ ] 8. 实现简易 MatchOracle（owner setResult → BettingPool 结算）
- [ ] 9. 了解 Chainlink 多节点去中心化 Oracle 原理

## 第三阶段：前端

- [ ] 10. ethers.js 读合约（HTML 页面连 MetaMask 读取链上数据）
- [ ] 11. ethers.js 写合约（按钮 → 调合约 → 发交易）
- [ ] 12. 监听事件（实时显示最新下注记录）

## 第四阶段：整合

- [ ] 13. 合约架构设计（BetToken + BettingPool + MatchOracle）
- [ ] 14. Monad 测试网完整部署 + 前后调通
- [ ] 15. README + 2 分钟演示视频
