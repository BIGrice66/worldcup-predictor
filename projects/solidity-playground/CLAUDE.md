# Solidity 从零学习项目

目标：从零学会 Solidity 基础，最终做出链上预测市场原型。

## 学习方式

- Remix（浏览器 IDE，免安装）为主，快速试代码
- Hardhat（本地命令行）为辅，跑测试和自动化
- 每课只引入一个新概念，对应的 Python 对照版在同目录

## 当前进度

- [x] 第一课：Counter.sol — 变量、函数、部署
- [x] 第二课：Wallet.sol — mapping、msg.sender、payable
- [x] 第三课：Bet.sol — enum、struct、require、transfer
- [x] BettingPool.sol — 完整下注池（三选项 H/D/A）
- [x] Mini Demo 0: ToldYouSo.sol — 链上判断力声誉系统（9级勋章+AI评分）
  - V1.0: `0x92E03E8774211dC38BeCa58d88517Ec088f3984d` (tx `0xa652...ad1a`, block #43756264)
  - V1.1: `0x3697A00e8bbcf0675a12f8dbb338b405417df112`
  - **V1.2**: `0x78806ACC40a3930bb4d8F35Bf7a6C1A8C51710FF` (tx `0x6c9e...a48a`, block #44003673) — XP段位+加权投票+衰减+灵魂绑定NFT
- [x] 前端: `frontend/index.html` — ethers.js v6 连接 V1.2 合约, `localhost:8080`
- [ ] 第五课：ERC-20 代币（测试币下注，不用真 ETH）
- [ ] 第六课：Oracle（合约自动获取比赛结果）

## Week 1 成果

- **合约**: ToldYouSo 三版本迭代，V1.2 为当前主力
- **部署**: Monad Testnet，完整链路跑通（registerCommunity → predict → voteReason → resolve → getLevel）
- **前端**: ethers.js 连接合约，预测发布+列表+投票
- **Build Log**: WEEK1-BUILD-LOG.md
- **README**: README.md — 合约说明+部署指南+交互文档
- **Week 2 方向**: Tech（ERC-721勋章 + 资金分配 + AI评分自动化）

## 常用命令

```bash
npx hardhat compile    # 编译
npx hardhat test       # 测试
```

## 文件结构

```
contracts/
  BettingPool.sol        # 完整下注池合约
  lessons/
    01_Counter.sol       # 第1课：计数器
    02_Wallet.sol        # 第2课：钱包
    03_Bet.sol           # 第3课：二分法下注
    *.py                 # Python 对照版
test/
  BettingPool.test.js    # 4个测试
scripts/
  deploy.js              # 部署脚本
```
