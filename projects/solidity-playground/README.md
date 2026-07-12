# ToldYouSo — 链上判断力声誉系统

虎扑式链上预测 + 段位升级 + 社区投票，部署在 Monad Testnet。

## 版本演进

| 版本 | 合约 | 状态 | 地址 | 核心特性 |
|------|------|------|------|----------|
| V1.0 | `ToldYouSo.sol` | 已部署 | `0x92E03E...98e4d` | 9级勋章、owner结算、社区隔离 |
| V1.1 | `ToldYouSo_v1_1.sol` | 已部署 | `0x3697A00...DF112` | 社区投票替代AI评分、质疑窗口、争议机制 |
| **V1.2** | `ToldYouSo_v1_2.sol` | **已部署** | **`0x78806ACC40a3930bb4d8F35Bf7a6C1A8C51710FF`** | XP段位系统、加权投票、衰减机制、灵魂绑定NFT |

## V1.2 部署信息

| 字段 | 值 |
|------|-----|
| 网络 | Monad Testnet (Chain ID 10143) |
| 合约地址 | `0x78806ACC40a3930bb4d8F35Bf7a6C1A8C51710FF` |
| 部署交易 | `0x6c9e606c9a77dde1bcc6702a372067024c016ffb8205ca74d44bd8501d4da48a` |
| 区块 | #44003673 |
| 部署者 | `0xC0B532ecBE5C62cd8f0D782cF2E6aAa0B1207CC8` |
| 浏览器 | https://testnet.monadvision.com/address/0x78806ACC40a3930bb4d8F35Bf7a6C1A8C51710FF |

## V1.2 合约做了什么

一个**多社区链上预测 + XP升级 + 加权投票**系统。核心理念：不做 Polymarket 那种对赌市场，而是做**判断力声誉**——你预测得准不准、理由好不好，构成你的链上信用。

### 核心机制

**预测**：用户选二元结果（0/1），附带 ≥20 字理由，押 0.1 MON（≈¥0.018，纯防刷）

```
predict(社区ID, "阿根廷vs巴西谁会赢?", 截止时间戳, 0或1, "理由是...")
```

**段位系统**（6级，类斐波那契权重）：

| 等级 | 名称 | XP门槛 | 每日预测上限 | 投票权重 |
|------|------|--------|-------------|---------|
| Lv1 | 新秀 | 0 | 3 | 1x |
| Lv2 | 活跃 | 500 | 5 | 2x |
| Lv3 | 资深 | 1,500 | 10 | 3x |
| Lv4 | 专家 | 5,000 | 20 | 5x |
| Lv5 | 大师 | 15,000 | 无限 | 8x |
| Lv6 | 传奇 | 50,000 | 无限 | 13x |

**XP 结算**（由社区管理员 `resolve` 触发）：

| 结果 | 理由质量 | XP奖励 |
|------|---------|--------|
| 正确 | 好理由 | +100 |
| 正确 | 烂理由 | +30 |
| 错误 | 好理由 | +20 |
| 错误 | 烂理由 | 0 |

额外：每有一个投票参与者，预测者 +2 XP。

**衰减机制**：超过 30 天不活跃，每天 XP -10%（防僵尸号）。

**加权投票**：高段位用户的投票权重更高（Lv6 一票抵 13 票），投票给预测者 +5 XP。

**灵魂绑定资产**：Lv5+ 可自定义勋章 URI，`getNFTData()` 返回默认或自定义 URI。

## 如何部署

### 方式一：Remix（推荐，最直观）

1. 打开 [Remix IDE](https://remix.ethereum.org)
2. 加载 `contracts/ToldYouSo_v1_2.sol`
3. **Compiler 设置**：Advanced Configurations → 勾选 Optimizer，JSON 配置加 `"viaIR": true`
4. 编译通过（绿色勾）
5. **Deploy & Run 面板** → ENVIRONMENT 选 **"Injected Provider - MetaMask"**（最容易出错：默认是 Remix VM）
6. 确认 MetaMask 已切到 Monad Testnet，Account 是目标钱包
7. 点 **Deploy** → MetaMask 弹窗确认

### 方式二：Hardhat + ethers.js 脚本

```bash
# 编译
npx hardhat compile

# 设置私钥环境变量
export ADMIN_KEY=你的钱包私钥

# 部署
node scripts/deploy-v1_2.mjs
```

脚本自动从 `artifacts/contracts/ToldYouSo_v1_2.sol/ToldYouSo.json` 读取 bytecode + ABI。

### 方式三：已有合约 At Address 回绑

Remix 的 **At Address** 按钮直接输入已有合约地址即可回绑交互。

## 如何交互

### Read Functions（免费，无需 Gas）

```javascript
// 查段位
contract.getLevel(社区ID, 用户地址)       // → uint8 (1-6)

// 查段位中文名
contract.levelName(等级数字)               // → "新秀"/"活跃"/"资深"/"专家"/"大师"/"传奇"

// 查用户完整数据
contract.getUser(社区ID, 用户地址)         // → {xp, predictionsToday, lastPredDay, lastActive, totalWon, customURI}

// 查预测详情
contract.getPrediction(预测ID)             // → 完整 Prediction 结构体

// 查预测总数
contract.getPredictionCount()              // → uint256

// 查待结算列表（AI Admin 用）
contract.getPendingResolutions()           // → uint256[]

// 查社区数
contract.communityCount()                  // → uint256

// 查NFT元数据
contract.getNFTData(社区ID, 用户地址)      // → (level, totalWon, uri)
```

### Write Functions（需 Gas + MetaMask 签名）

```javascript
// 1. Owner 注册社区
contract.registerCommunity("社区名", 管理员地址)

// 2. 发布预测（附带 0.1 MON）
contract.predict(社区ID, "问题标题", 截止时间戳, 0或1, "≥20字的理由...", {value: ethers.parseEther("0.1")})

// 3. 投票（无费用，纯权重）
contract.voteReason(预测ID, true/false)    // true=理由好, false=理由烂

// 4. 社区管理员结算
contract.resolve(预测ID, 正确选项0或1, 理由是否好)

// 5. Lv5+ 自定义勋章URI
contract.setCustomURI(社区ID, "ipfs://your-metadata")
```

### 已验证交互链路

以下交互已在 Monad Testnet 上完成验证：

```
registerCommunity("测试社区", 0xC0B...07CC8)
  → predict(1, "阿根廷vs巴西谁会赢?", 未来时间戳, 0, "理由是阿根廷近期状态更好...")
  → voteReason(0, true)
  → resolve(0, 正确选项, true)
  → getLevel(1, 0xC0B...07CC8) → 105 XP ✅
```

## 前端

`frontend/index.html` — 纯静态页面，ethers.js v6 连接合约。

```bash
cd frontend
node server.js     # 启动在 http://localhost:8080
```

功能：
- 连接 MetaMask → 显示 XP/等级/勋章
- 发布预测（0.1 MON）
- 预测列表（含状态标签：进行中/预测正确/预测错误）
- 投票（理由好/烂）

## 开发

```bash
npm install
npx hardhat compile    # 编译全部合约
npx hardhat test       # 运行测试
```

## 已知踩坑

- **ENVIRONMENT 默认 Remix VM**：部署前必须切到 Injected Provider，否则部署到本地而不是 Monad
- **VALUE 残留**：Remix Deploy & Run 面板的 VALUE 字段在非 payable 函数调用时会残留，导致 revert。调用 read/write 前确认 VALUE=0
- **viaIR**：V1.2 合约较大（7461 bytes），需开启 IR 编译管道才能通过编译
- **eth_getLogs 限制**：Monad Testnet RPC 限制 100 块范围，链上排查需用 `eth_getCode` + 二分查找
