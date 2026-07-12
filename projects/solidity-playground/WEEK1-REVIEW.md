# Week 1 学习复盘

张曜原 | 2026-07-07 ~ 07-12 | Web3 夏令营 Week 1

---

## 一、完成了哪些链上实践

### 学习路径（5 天，从零开始）

```
Day 1-2  Web3 概念 + 工具准备
        → 区块链基础、EVM、Gas、钱包原理
        → MetaMask 独立 Profile + Monad Testnet 网络配置

Day 3    第一笔测试网交易
        → 合约部署交易上链

Day 4    ToldYouSo V1.0 合约 + 部署
        → 从需求分析到 Solidity 代码（200+ 行）
        → Remix 编译 → MetaMask 签名 → 部署到 Monad Testnet

Day 5    Build Log + Mini Demo 0
        → V1.1 迭代（社区投票 + 质疑窗口）
        → V1.2 迭代（XP 段位 + 加权投票 + 衰减 + 灵魂绑定）
        → 前端 ethers.js 连接合约
```

### 合约部署记录

| 版本 | 地址 | 部署 Tx | 区块 | 状态 |
|------|------|---------|------|------|
| V1.0 | `0x92E03E...98e4d` | `0xa652...ad1a` | #43756264 | 已部署 |
| V1.1 | `0x3697A00...DF112` | - | - | 已部署 |
| V1.2 | `0x78806ACC...10FF` | `0x6c9e...a48a` | #44003673 | **当前主力** |

### 交互验证（V1.2，全部通过）

```
registerCommunity → predict → voteReason → resolve → getLevel
                                                      → 105 XP ✅
```

跑了两轮完整链路，确认 XP 累加正确。

### 钱包信息

| 字段 | 值 |
|------|-----|
| 地址 | `0xC0B532ecBE5C62cd8f0D782cF2E6aAa0B1207CC8` |
| 类型 | MetaMask / Firefox 独立 Profile |
| 用途 | 课程专用（非主力钱包） |

---

## 二、遇到了哪些问题

### 技术问题

| 问题 | 情境 | 根因 |
|------|------|------|
| Remix 部署到错误网络 | 点 Deploy 后合约不在 Monad 上 | ENVIRONMENT 默认 Remix VM，忘了切 Injected Provider |
| VALUE 残留导致 revert | 调用 read 函数时报错 | 上次 payable 调用的 VALUE 没清零，残留到了非 payable 调用 |
| 合约编译失败 | V1.2 代码超 size limit | 需开启 viaIR 编译管道 + Optimizer |
| RPC eth_getLogs 报错 | 想查合约所有历史日志 | Monad Testnet 限制 100 块范围 |
| 浏览器 API 被 Cloudflare 挡 | curl 访问 monadvision.com API | Cloudflare JS Challenge |
| Chrome CDP 未连接 | web-access skill 启动失败 | Chrome 远程调试未开启 |

### 设计问题

| 问题 | 解决 |
|------|------|
| V1.0 只有 owner 能结算，太中心化 | V1.1 加社区投票 |
| V1.1 投票无门槛，容易刷 | V1.2 加权投票（段位×权重） |
| 用户长期不活跃怎么办 | V1.2 加 30 天衰减（-10%/天） |
| 勋章只是字符串，不可转让 | V1.2 加灵魂绑定 NFT URI |

---

## 三、AI 帮我解决了什么

### 这次 Claude Code（假维斯）承担的角色

| 任务 | AI 做的 | 质量 |
|------|---------|------|
| Solidity 合约代码 | 从需求描述生成 V1.0/V1.1/V1.2 完整合约 | 编译 0 warning，逻辑正确 |
| 部署和交互脚本 | deploy-v1_2.mjs、test-contract.mjs、ai-admin.mjs | 可用 |
| 前端页面 | frontend/index.html（ethers.js v6 + 完整 UI） | 直接能用 |
| 链上取证 | 通过 RPC eth_getCode 二分查找找回部署 tx hash | 精准定位 block #44003673 |
| README 整理 | 按作业格式逐条对账 | 提交级文档 |
| 学习笔记 | Counter/Wallet/Bet 的 Python 对照版 | 帮助理解 Solidity |

### AI 做不到的

- **私钥和签名**：私钥全程没有离开本地。AI 只能写"签名"这一步的代码，实际签名是 MetaMask 做的，私钥从未暴露给外部。
- **环境判断**：AI 没法看到 Remix 的 ENVIRONMENT 下拉框当前选了什么。Remix VM vs Injected Provider 这个问题只有用户自己能看到。
- **交易确认**：每一笔 Monad 交易都要用户在 MetaMask 弹窗中点确认，AI 无法代替。

---

## 四、哪些地方必须由我人工判断

### 不可委托的决策

1. **合约产品方向**：做什么不做什么。AI 可以生成代码，但"做预测市场还是做声誉系统""要不要加衰减""段位怎么设计"这些从问题本质出发的判断，只有人能做。

2. **环境切换**：Remix ENVIRONMENT 选 Remix VM 还是 Injected Provider，MetaMask 切没切到 Monad Testnet——这些是 UI 操作，AI 看不到屏幕。

3. **安全边界**：私钥不离开本地、课程钱包和主力钱包隔离、交易前确认 gas 价格合理——安全意识必须由人掌握。

4. **"够了 vs 继续"的判断**：V1.0 已经满足 Mini Demo 0 要求，但我选择继续迭代到 V1.2——这种"做到什么程度可以停"的判断，AI 不会主动提。

### 可以委托但需要确认的

- 合约代码：AI 写 → 人看逻辑 → 编译验证
- 前端代码：AI 写 → 人看 UI → 实际交互测试
- 文档：AI 写 → 人确认事实准确

---

## 五、对 Monad / Web3 的理解发生了什么变化

### 进入前

- 区块链 = "比特币那种东西"，模糊知道有智能合约但没概念
- 觉得部署合约很复杂
- 不理解 EVM、Gas、EOA 这些术语
- 对 Monad 一无所知

### 现在

- **EVM 就是一个状态机**：合约代码是不可变的 transition function，存储状态是可变数据。理解了这一点，合约设计就从"黑箱"变成了"明确输入 → 明确输出"
- **Gas 不是手续费，是计算资源计量**：理解了 EIP-1559 的 baseFee + priorityFee 结构
- **Monad 测试网体验极好**：部署复杂合约 ~0.23 MON，gas 极低，block time 快，适合高频迭代
- **合约升级不是改代码，是部署新地址**：V1.0 → V1.1 → V1.2 三次部署三个地址，理解了合约的不可变性
- **链上交互不是"很贵很慢"**：在 Monad 测试网上，发交易到确认通常 2-5 秒，体验接近 Web2

### 最大的认知转变

以前觉得合约是"自动执行的魔法"。现在明白合约就是一段**公开的、不可篡改的代码**，任何人都可以验证它做了什么。它不神秘——就是一个所有人都可以 audit 的后端。

---

## 六、Week 2 方向

### 我选择 Tech

理由：
- Week 1 已经走通了合约开发 → 编译 → 部署 → 前端连接的全链路
- 对 Solidity 语法和 EVM 执行模型有了基础手感
- 英语/技术文档阅读没有问题，可以自主看官方文档
- 更想做"能跑起来的东西"而不是纯研究或纯运维

### Week 2 想做的事

| 优先级 | 目标 | 具体做法 |
|--------|------|---------|
| P0 | ERC-721 勋章铸造 | 将 ToldYouSo 的段位变成真正的 NFT |
| P1 | 资金分配逻辑 | 赢家预测池 → NFT 内含 MON 价值 |
| P1 | AI 评分自动化 | 用 Chainlink Functions 或 off-chain oracle 自动判定预测结果 |
| P2 | 前端完善 | 排行榜（链上索引）、勋章展示 |

### 需要助教或同伴帮助的问题

1. ERC-721 在 Monad Testnet 上有推荐的 NFT 市场或区块浏览器支持吗？
2. Monad 的预编译合约地址和以太坊主网一致吗？
3. Chainlink Functions 在 Monad Testnet 上可用吗？还是有推荐的替代 Oracle 方案？
4. 其他走 Tech 方向的同伴做了什么——想看看不同的设计思路
