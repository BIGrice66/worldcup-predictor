# ToldYouSo V1.2 — 链上判断力声誉系统

Web3 夏令营 Week 1 作业提交。所有步骤已在 Monad Testnet 完成并验证。

---

## 1. 编译合约

使用 Remix IDE 编译 `contracts/ToldYouSo_v1_2.sol`。

编译器配置：
- Solidity 版本：`0.8.28`
- Advanced Configurations → 勾选 **Optimizer**（runs: 200）
- JSON 配置添加 `"viaIR": true`（合约较大，需 IR 编译管道）

编译结果：0 warning，bytecode 7461 bytes，22 个 ABI 函数。

也支持 Hardhat 命令行编译：
```bash
npx hardhat compile
```

## 2. 课程专用钱包连接部署环境

| 字段 | 值 |
|------|-----|
| 钱包地址 | `0xC0B532ecBE5C62cd8f0D782cF2E6aAa0B1207CC8` |
| 钱包类型 | MetaMask（Firefox 独立 Profile 课程专用钱包） |
| 连接方式 | Remix Deploy & Run → ENVIRONMENT → **Injected Provider - MetaMask** |

⚠️ 最容易出错的点：Remix 默认 ENVIRONMENT 是 Remix VM（本地模拟链），必须手动切到 Injected Provider 才能部署到 Monad Testnet。

## 3. 部署到 Monad Testnet

**部署信息：**

| 字段 | 值 |
|------|-----|
| 网络 | Monad Testnet |
| Chain ID | 10143 |
| RPC | `https://testnet-rpc.monad.xyz` |
| 合约地址 | `0x78806ACC40a3930bb4d8F35Bf7a6C1A8C51710FF` |
| 部署交易 | `0x6c9e606c9a77dde1bcc6702a372067024c016ffb8205ca74d44bd8501d4da48a` |
| 区块高度 | #44003673 |

部署方式：Remix 点击 Deploy → MetaMask 弹窗确认 → 等待链上确认。
也可用脚本部署：`ADMIN_KEY=私钥 node scripts/deploy-v1_2.mjs`

## 4. 合约地址和部署交易 Hash

```
合约地址: 0x78806ACC40a3930bb4d8F35Bf7a6C1A8C51710FF
交易 Hash: 0x6c9e606c9a77dde1bcc6702a372067024c016ffb8205ca74d44bd8501d4da48a
区块浏览器: https://testnet.monadvision.com/address/0x78806ACC40a3930bb4d8F35Bf7a6C1A8C51710FF
```

## 5. Read Function 调用

以下 read 调用已通过验证（免费，无需 Gas）：

| 函数 | 调用 | 返回值 |
|------|------|--------|
| `owner()` | 查询合约 Owner | `0xC0B5...7CC8` |
| `communityCount()` | 查询已注册社区数 | `1`（测试社区） |
| `getLevel(1, 钱包地址)` | 查询段位 | `1`（新秀） |
| `levelName(1)` | 查询段位中文名 | `"新秀"` |
| `getPredictionCount()` | 查询预测总数 | `≥1` |
| `getPendingResolutions()` | 查询待结算列表 | `[]`（已全部结算） |
| `getUser(1, 钱包地址)` | 查询用户完整数据 | XP、今日预测数等 |
| `getPrediction(0)` | 查询第 0 号预测详情 | 完整 Prediction 结构体 |

调用方式：Remix Deploy & Run 面板直接点击按钮，或前端页面自动读取。

## 6. Write Function 调用

已完成的完整交互链路（每步均发送交易并确认）：

```
1. registerCommunity("测试社区", 0xC0B532ecBE5C62cd8f0D782cF2E6aAa0B1207CC8)
   → 注册第一个社区，社区ID=1
   → Tx: 0x5330e14731c44a14d4a9a46ed3b24deafb3fa29570299f63ac47b4da02438278

2. predict(1, "阿根廷vs巴西谁会赢?", 截止时间戳, 0, "理由是阿根廷近期状态更好阵容完整且梅西状态火热")
   → 发布预测，附带 0.1 MON 防刷押金

3. voteReason(0, true)
   → 给预测#0的理由投票（true=理由好）

4. resolve(0, 正确选项, true)
   → 社区管理员结算预测，触发 XP 计算

5. getLevel(1, 钱包地址)
   → 验证 XP 结算结果 → 105 XP ✅
```

前 3 步还做了第二次完整链路测试，确认 XP 累加正确。

## 7. README（本文档）

---

## 合约概述

**ToldYouSo** 是一个多社区链上判断力声誉系统。核心理念：不做 Polymarket 对赌市场，而是建立**链上信用**——你预测得准不准、理由好不好，构成可验证的判断力声誉。

### 核心机制

**段位系统（6 级）**

| 等级 | 名称 | XP 门槛 | 每日预测上限 | 投票权重 |
|------|------|---------|-------------|---------|
| Lv1 | 新秀 | 0 | 3 次 | 1x |
| Lv2 | 活跃 | 500 | 5 次 | 2x |
| Lv3 | 资深 | 1,500 | 10 次 | 3x |
| Lv4 | 专家 | 5,000 | 20 次 | 5x |
| Lv5 | 大师 | 15,000 | 无限 | 8x |
| Lv6 | 传奇 | 50,000 | 无限 | 13x |

**XP 结算公式**

| 结果 | 理由质量 | XP |
|------|---------|-----|
| 正确 | 好理由 | +100 |
| 正确 | 烂理由 | +30 |
| 错误 | 好理由 | +20 |
| 错误 | 烂理由 | 0 |
| 每投票者 | - | +2 |

**额外机制**：30 天不活跃每天 XP -10% 衰减、高段位用户投票权重更高、Lv5+ 可自定义灵魂绑定勋章 URI。

## 文件结构

```
contracts/
  ToldYouSo.sol           # V1.0（9级勋章）
  ToldYouSo_v1_1.sol      # V1.1（社区投票+质疑窗口）
  ToldYouSo_v1_2.sol      # V1.2 当前主力（XP段位+加权投票+衰减+NFT）
  BettingPool.sol          # 学习期练习合约
  MessageBoard.sol         # 学习期练习合约
  lessons/                 # 学习笔记（Counter/Wallet/Bet + Python 对照）
scripts/
  deploy-v1_2.mjs          # V1.2 部署脚本（ethers.js v6）
  test-contract.mjs        # 快速验证脚本
  ai-admin.mjs             # AI 自动结算器（DeepSeek API）
frontend/
  index.html               # 前端页面（连接MetaMask + 预测列表 + 投票）
  server.js                # 静态服务器
test/
  BettingPool.test.js      # 单元测试
```

## 构建

```bash
npm install
npx hardhat compile
npx hardhat test
```

## 已知踩坑

- Remix ENVIRONMENT 默认 Remix VM，不切 Injected Provider 部署不到 Monad
- Remix VALUE 字段在调用非 payable 函数时残留上次的值，导致 revert
- ViaIR 编译管道必须开启，否则合约太大超过 size limit
- Monad Testnet RPC `eth_getLogs` 限 100 块范围
