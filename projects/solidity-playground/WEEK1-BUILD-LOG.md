# Week 1 Build Log — ToldYouSo

> 张曜原 | 2026-07-07 ~ 07-11 | Web3 实习计划 Week 1

---

## Day 1 | 开营与 Web3 入门

**学到的概念**：
- 区块链 = 分布式账本，EVM = 执行智能合约的运行时
- 钱包（EOA vs 合约账户）、私钥/公钥/地址的关系
- 交易结构：from / to / value / data / gasLimit / maxFeePerGas
- Gas 本质：计算资源的计量器，不是"手续费"
- EIP-1559：baseFee（销毁）+ priorityFee（给验证者）

---

## Day 2 | 工具准备与 Builder 身份

**已配置的工具**：
- GitHub: BIGrice66
- Claude Code: 主开发环境
- MetaMask: Firefox 独立 Profile（课程钱包）
- Monad Testnet: RPC / Chain ID 10143 已添加

---

## Day 3 | 钱包、安全与第一笔测试网交易

**完成**：
- 课程专用钱包（非主力钱包）
- Monad Testnet 网络已配置
- 合约部署交易完成 → 链上记录

---

## Day 4 | AI + Solidity + 合约部署

**ToldYouSo.sol** — 链上判断力声誉系统

- 极小额投注（0.1 MON ≈ ¥0.018），消除赌博感
- 强制分析理由（≥20字），AI/owner 评分
- 勋章系统：2x2矩阵（理由质量 × 结果正确性）
  - 好理由+对 → 青铜/白银/黄金/钻石/大神
  - 好理由+错 → 打脸/悲情分析师
  - 烂理由+对 → 蒙神
  - 烂理由+错 → 赌徒
- commit-reveal 模式、deadline 锁定、streak 追踪

**部署信息**：
| 字段 | 值 |
|------|-----|
| 网络 | Monad Testnet |
| 合约地址 | `0x92E03E8774211dC38BeCa58d88517Ec088f3984d` |
| 部署交易 | `0xa6524f4e0d9ea685c4fe6f1c917380faf6771140dff105c2a0461ccb5444ad1a` |
| 区块 | #43756264 |
| 浏览器 | https://testnet.monadvision.com |

---

## Day 5 | Build Log 与 Mini Demo 0

### Mini Demo 0: ToldYouSo

**做了什么**：
- 从零设计并编写 Solidity 合约（200+ 行）
- 设计了一套链上声誉机制（9级勋章 × 4级理由质量）
- Hardhat 本地编译通过（0 warning）
- Remix 部署到 Monad 测试网 → 浏览器可查

**为什么不直接用之前的 BettingPool**：
- BettingPool 是学习练习，没有独立设计
- ToldYouSo 是从需求分析到合约设计到部署的完整流程
- 勋章系统比简单下注池有更多设计思考（2x2矩阵、AI评分预留、升级/降级逻辑）

### Week 2 方向选择

选择 **Tech**（智能合约开发深入）

Week 2 计划：
- [ ] ERC-721 勋章铸造（reputation → NFT）
- [ ] 资金分配逻辑（赢家池 → NFT 内含价值）
- [ ] AI 理由评分自动化（Chainlink Functions / off-chain oracle）
- [ ] 前端 ethers.js 连接合约

---

## 可复用的经验

- **Monad gas 极低**：复杂合约部署 ~0.23 MON，非常适合高频小额交互
- **Remix + MetaMask 是最快的原型验证路径**，比 Hardhat 本地测试更直观
- **合约设计先画状态机再写代码**：2x2 的 reason×correct 矩阵先定下来，代码自然跟着走
- **别在合约里用 "bet" "赌" 这种词**：产品定性影响合规判断

---

## Day 6 | AI 自动结算 + GitHub Actions CI/CD

**AI Admin 脚本**：`scripts/ai-admin.mjs`

- DeepSeek 搜索事实判定哪个选项正确 + 判理由好不好
- 调用合约 `resolve()` 上链结算
- 原始问题 + 用户选择直接给 AI（不拆选项名，避免解析歧义）
- `--once` 模式调试，不加参数持续轮询

**GitHub Actions 自动化**：`.github/workflows/ai-admin.yml`

- 每 10 分钟自动跑一次，手动也可触发
- 私钥和 API Key 存 GitHub Secrets（加密，日志自动打码）
- 不需要开电脑，GitHub 服务器跑

**CI 踩坑**：
1. ethers 是 hardhat 的传递依赖，`--omit=dev` 会跳过 → 加入 `dependencies`
2. GitHub Secret 粘贴时容易带多余空格换行 → 脚本加 `.trim()` + 自动补 `0x`
3. `.mjs` 文件在 `"type": "commonjs"` 的 package.json 中通过扩展名强制 ESM
4. GitHub Actions 中 Re-run 用旧 YAML，更新后必须点 Run workflow 新触发

**最终架构**：

```
用户发预测 → deadline 过 → GitHub Actions 每10分钟
  → DeepSeek AI 搜事实判定 → resolve() 上链 → XP 到账
```

全程自动化，关了电脑也照跑。
