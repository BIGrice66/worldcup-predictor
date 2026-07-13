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
- [x] Mini Demo 0: ToldYouSo — 链上判断力声誉系统
  - V1.0: `0x92E03E...98e4d` (tx `0xa652...ad1a`, block #43756264)
  - V1.1: `0x3697A00...DF112`
  - **V1.2**: `0x78806ACC...10FF` (tx `0x6c9e...a48a`, block #44003673)
- [x] 前端: `frontend/index.html` — ethers.js v6 连接 V1.2 合约, 部署到 https://toldyouso.netlify.app
- [x] **AI 自动结算**: GitHub Actions 每10分钟 + DeepSeek API → 强制联网搜索 → 自动 resolve()
- [ ] 第五课：ERC-20 代币
- [ ] 第六课：Oracle

## AI Admin 自动结算

```
用户发预测 → deadline 过 → GitHub Actions 每10分钟
  → DuckDuckGo 多路搜索交叉验证 → 搜不到不结算
  → DeepSeek AI 判定对错 + 判理由好坏
  → resolve() 上链 → XP 自动结算 → 段位更新
```

- 配置: `.env`（本地私钥+Key）+ GitHub Secrets（CI私钥+Key）
- 本地调试: `node scripts/ai-admin.mjs --once`
- 线上: `.github/workflows/ai-admin.yml`，每10分钟定时 + 手动触发
- CI 踩坑: ethers 须加为直接依赖 / 私钥要 trim + 0x / GitHub Secret 不能含多余字符

## Week 1 成果

- **合约**: ToldYouSo 三版本迭代，V1.2 为当前主力
- **部署**: Monad Testnet，完整链路跑通
- **前端**: ethers.js 连接合约
- **AI Admin**: DeepSeek 自动判定 + GitHub Actions 定时结算
- **方向**: Ops（运营）— 社区冷启动、产品说明书、用户增长
- **文档**: README.md / WEEK1-BUILD-LOG.md / WEEK1-REVIEW.md / MINI-DEMO-0.md

## 常用命令

```bash
npx hardhat compile                    # 编译
npx hardhat test                       # 测试
node scripts/ai-admin.mjs --once       # AI 单次结算
node scripts/ai-admin.mjs              # AI 持续轮询
node frontend/server.js                # 前端 localhost:8080
```
