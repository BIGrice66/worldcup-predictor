# 区块链 & Web3 基础

> 最后更新：2026-07-09

## 一、区块链核心结构

### 区块 = 交易记录 + 前区块哈希
每个区块包含两部分：本区块的交易数据，和上一个区块的哈希值（指纹）。改任何一个区块的内容，它的哈希就变了，后面所有区块的"前区块哈希"都对不上——必须全部重算。这就是"链"的含义和防篡改原理。

### 谁在记账？矿工，因为有经济激励
- **区块奖励**：每成功打包一个区块，系统奖励新发行的 BTC（当前 3.125 BTC）
- **交易手续费**：区块内所有交易的手续费归矿工
- 激励循环：矿工记账 → 网络安全 → 人们信任 → 币有价值 → 矿工更愿意记账

### 比特币谁发行的？
没有人在"发"。矿工打包区块时在 coinbase 交易里给自己记一笔，金额必须 ≤ 当时规则允许的区块奖励 + 手续费。全网每个节点独立验证，超出规则就丢弃区块。是中本聪写的规则，但规则由全球节点共同执行。

### 中本聪能藏漏洞吗？
极难。代码开源 15 年，全球无数安全研究者逐行审查。规则由节点独立执行，不由中本聪控制。2010 年真有人利用溢出漏洞造了 1844 亿 BTC，社区几小时内修复回滚——因为全网不认非法记录。真正值得关注的是设计取舍（10 分钟出块、固定总量），不是隐藏漏洞。

### 2100 万挖完怎么办？安全预算问题
约 2140 年最后一枚 BTC 被挖出，之后矿工只靠手续费。风险在于中间阶段：区块奖励持续减半但手续费市场没长到能填补空缺 → 算力撤退 → 网络安全下降。这是已知的、尚无定论的结构性风险（security budget 问题）。

### 交易流程（一笔交易从发起到上链）
1. 用户发起交易（钱包转账、调合约等）
2. 交易广播到全网节点
3. 矿工/验证者验证（余额够不够、签名对不对）
4. 通过共识机制打包成新区块
5. 新区块链接到链上，全网更新账本
6. 出块节点获得区块奖励 + 手续费

### 公链 / 联盟链 / 私链

| 类型 | 节点加入 | 数据可见性 | 管理模式 | 适合场景 |
|------|---------|----------|---------|---------|
| 公链 | 任何人自由加入 | 所有人可见 | 去中心化（投票） | 加密货币、公共存证 |
| 联盟链 | 联盟成员邀请/审批 | 仅成员可见 | 多中心化（董事会） | 供应链、金融协作 |
| 私链 | 严格审批 | 仅内部可见 | 中心化（老板说了算） | 企业内部管理、审计 |

---

## 二、共识机制

### PoW（工作量证明）
- 拼算力猜数字（哈希运算），先猜中的打包区块
- 用物理资源（电力、设备）背书
- 能耗巨大，但经过最长时间考验

### PoS（权益证明）
- 质押资产（ETH），系统随机选验证者打包
- 用经济惩罚背书——作恶会没收质押的 ETH（slashing）
- 能耗可忽略，但"富者越富"争议

### 51% 攻击
控制全网超过一半算力（PoW）或质押量（PoS），就能：
1. 发起一笔交易（买房子）
2. 同时偷偷从更早的区块开始重算一条不含此交易的链
3. 因为你算力占优，你的链最终比别人长
4. 比特币规则"最长链有效" → 全网切换到你的链 → 那笔交易被抹掉
5. 房子在你名下，币也回到你钱包

BTC 要实施 51% 攻击需要大几百亿美元硬件+电力，攻击成功币价崩盘鸡飞蛋打。但小币种被 51% 攻击的例子不少（BCH、ETC、Bitcoin Gold）。

---

## 三、比特币 vs 以太坊

| | BTC | ETH |
|---|---|---|
| 定位 | 数字黄金（储值） | 数字石油（驱动应用） |
| 编程能力 | 非图灵完备，故意受限 | 图灵完备（Solidity），gas 防死循环 |
| 共识 | PoW | PoW → PoS（The Merge 2022.9） |
| 出块时间 | ~10 分钟（减少分叉） | ~12 秒 |
| 总量 | 2100 万硬顶 | 无硬顶，EIP-1559 销毁机制可能通缩 |

---

## 四、以太坊演进路线

### 四阶段
```
Frontier(2015) → Homestead(2016) → Metropolis(2017/2019) → Serenity(2022, The Merge)
```

### Beacon Chain
PoS 协调层，2020 年 12 月上线，空转近两年只管理验证者和质押，不处理交易。2022 年 9 月 The Merge 与主网合并后成为共识层。

### 分片路线转向
- **原计划**：64 条执行分片链，每条独立处理交易 → 跨片通信复杂度爆炸 → 放弃
- **新方案**：主网只做结算 + 数据可用性，L2 负责执行，通过 Danksharding 为 L2 提供便宜的数据存储

---

## 五、Layer 2 扩容

### 为什么需要 L2
以太坊主网 TPS 约 15-30，拥堵时 gas 费极高。L2 在链下打包交易，只把结果和压缩数据提交主网。

### 两大类
| | Optimistic Rollup | ZK Rollup |
|---|---|---|
| 安全假设 | 默认诚实，7 天质疑期 | 数学证明保证正确 |
| 提现速度 | ~7 天 | 几分钟 |
| 代表 | Arbitrum, Optimism, Base | zkSync Era, Scroll |

### EIP-4844（Cancun 升级，2024.3）
引入 Blob——L2 专用的临时数据容器，约 18 天后自动删除，独立费用市场。L2 费用降 70-90%。

### DAS（数据可用性采样）
全面分片后 Blob 数量暴增，节点不可能全量下载。DAS 方案：纠删码扩展数据 + 随机抽样验证。攻击者想藏数据必须藏掉大量块，而大量缺失必然被少量抽查抓到——纠删码把"恶意必须做大"和"大了必然暴露"焊死了。漏网概率小到数学上可忽略（如抽 30 次 50% 缺失都没发现的概率 ≈ 0.000000093%）。

---

## 六、关键概念

### DApp（去中心化应用）
前端页面 + 智能合约 + 区块链。和普通 App 的区别：后端是链上合约不是公司服务器，数据不可篡改，用钱包登录。

### DeFi（去中心化金融）
银行/券商/交易所的链上替代：Aave（存贷）、Uniswap（兑换）、MakerDAO（抵押借贷）。无需许可、非托管、透明可查，但合约漏洞可能导致资金损失，没有存款保险。

### Gas
衡量以太坊操作计算量的单位，用 ETH 支付。gas 用量 = 操作复杂度（固定），gas 单价（gwei）= 随网络拥堵浮动。主网只能用 ETH 付 gas。

### ETH
以太坊原生代币。作用：付 gas、DeFi 抵押品、储值资产。需求来自"有人想用以太坊网络"而非"有人想持有"。

---

## 七、EVM & 执行层

### EVM（以太坊虚拟机）
沙盒计算环境，每个节点都跑同一套。Solidity 编译成 EVM 字节码，所有节点执行结果一致——这是达成共识的前提。图灵完备，按步计费（opcode gas）。

### Opcode
EVM 最底层指令。Solidity 代码编译后就是 opcode 序列。每条 opcode 有固定 gas 标价：ADD 3 gas，SSTORE 20,000+ gas。交易 gas 总额 = 所有 opcode 的 gas 之和。

### EOA vs CA
- **EOA**（外部账户）：私钥控制，人能发起交易，付 gas
- **CA**（合约账户）：代码控制，不能主动发起交易，只能被 EOA 或别的合约调用。地址由部署者地址 + nonce 计算得出
- 每笔交易起点一定是 EOA。合约人写，代码跑——部署后人管不着（除非留了管理函数）

### EIP-1559（2021.8 London 升级）
Gas 费 = Base Fee（协议自动算 + 销毁）+ Priority Fee（小费插队）。让费用可预测，附带 ETH 通缩效果。但网络拥堵时 Base Fee 连续暴涨，gas 照样贵。

### Verkle 树
状态证明从几百 KB 压到几 KB，让无状态客户端成为可能——家用电脑也能做验证节点，降低中心化压力。

---

## 八、扩容方案全对比

| 方案 | 安全模型 | 怎么省钱 | 缺点 |
|------|---------|---------|------|
| Optimistic Rollup | 默认信任，7天质疑期 | 链下执行，数据压缩存 L1 | 提现等 7 天 |
| ZK Rollup | 数学证明，当场敲定 | 同上，且附正确性证明 | 生成证明计算量大 |
| 侧链 | 独立共识，自己管自己 | 完全在自己链上运行 | 桥是薄弱点，不继承 L1 安全 |
| 状态通道 | 只在开关通道时上链 | 中间所有交易链下飞 | 钱被锁，只能和通道里的人交易 |

关键认知：L2 安全性接近 L1（主网合约可裁决），侧链安全靠自己的验证者。Ronin 6.2 亿、Wormhole 3.2 亿被盗都是侧链桥。

---

## 九、Solidity 基础（MessageBoard 合约实战）

### Remix 工具界面
- 左侧图标栏：File Explorer（文件）、Compiler（编译）、Deploy & Run（部署运行）
- Environment 选 Browser Extension = 连 MetaMask 真链；Remix VM = 模拟环境
- 蓝色按钮 = view 函数，只读，点 call，免费
- 橙色/红色按钮 = 写操作，改链上数据，点 transact，花 gas
- 底部 Terminal = 操作日志 + 交易 hash

### calldata vs memory vs storage
| 位置 | 类比 | 特点 | 成本 |
|------|------|------|------|
| `calldata` | 快递单 | 只读，交易自带原始数据 | 最便宜 |
| `memory` | 草稿纸 | 临时用，函数结束就扔 | 中等 |
| `storage` | 保险柜 | 永久存链上 | 最贵（SSTORE 20,000+ gas）|

- calldata：数据已经在交易里了，直接读，别复制 → 省 gas
- memory：临时造的（如返回值），函数结束就没了
- storage：链上持久数据，`Message storage m = messages[i]` 是**指针**不是拷贝 → 省 gas

### post 为什么贵、getMessage 为什么免费
post 的 gas 大头不是 calldata，是 SSTORE（往链上写数据 20,000+ gas）。getMessage 是 view 函数，节点本地跑，不产生交易，gas = 0。

### MessageBoard 合约结构
```
struct Message { author, content, timestamp }  → 定义"一条留言"模板
Message[] public messages                      → 链上的留言列表
post(content)   → require 检查 + messages.push → 花 gas 写入
getMessageCount → messages.length              → view，免费
getMessage(i)   → messages[i]                  → view，免费
```

### uint256
EVM 字长 256 位的非负整数，范围 0 ~ 2^256-1。Solidity 默认整数类型。`block.timestamp` 返回的就是 uint256。

---

## 十、RPC 详解

### 是什么
Remote Procedure Call — 客户端和区块链节点之间的通信协议。你的 MetaMask/Remix/Dapp 说"查这个地址余额"，节点返回"1.5 ETH"，全程通过 RPC。

### JSON-RPC 格式
```
请求：{"jsonrpc":"2.0","method":"eth_getBalance","params":["0x地址","latest"],"id":1}
响应：{"jsonrpc":"2.0","id":1,"result":"0x1bc16d674ec80000"}
```

### 常用方法
| 方法 | 用途 |
|------|------|
| eth_getBalance | 查余额 |
| eth_blockNumber | 最新区块号 |
| eth_sendTransaction | 发交易 |
| eth_call | 调合约（只读） |
| eth_getTransactionReceipt | 查交易收据 |

### RPC 服务商
Alchemy（企业级）、Infura（老牌）、QuickNode（低延迟）、Public Node（免费）。开发测试用免费额度，生产环境用付费。

---

## 十一、ETH vs ERC-20 代币

### ETH
以太坊协议层原生代币。转账是链上的原生操作，固定 21000 gas。不需要合约。

### ERC-20 代币（USDT/USDC 等）
任何人写个合约就能发的代币。本质是合约维护的账本：
```
合约 0x1234 里的数据：
  Alice: 1000
  Bob: 500
```
转 100 USDT = 合约把 Alice-100、Bob+100，Excel 改俩格子。需要调合约的 transfer 函数，gas 比 ETH 转账高（~4-6万）。

### 为什么需要 ERC-20 标准
规定了统一的函数签名（transfer、balanceOf、approve），钱包和交易所可以识别所有 ERC-20 代币，不用每种币写一套代码。类比 USB-C 接口规范。

### 稳定币
USDT（Tether）和 USDC（Circle）都锚定 1 美元。作用：不用出金也能锁定价值，ETH → USDT → 避险 → 跌完换回 ETH。

---

## 十二、Dapp 架构

```
用户 → 前端(React/Vue) → RPC → 智能合约（链上）
                               → Indexer → PostgreSQL → 前端查询
```

四个组件：
- **前端**：通过钱包注入的 Provider 或 RPC 与链交互
- **智能合约**：业务逻辑在链上，Solidity 写，EVM 跑
- **Indexer**：监听合约 Event，把数据存进传统数据库供前端查询
- **去中心化存储**：IPFS/Arweave 存大文件（图片、文档）

为什么需要 Indexer：比如查"某地址持有哪些 NFT"，合约不提供这种查询，需要 Indexer 监听 Transfer 事件写入数据库再查。

---

## 十三、智能合约常见漏洞

### 重入攻击
攻击者利用外部调用的回调，在合约状态更新前反复进入提款函数，多次提走资金。

修复：CEI 模式（先更新状态 Checks-Effects-Interactions，再外部调用）+ ReentrancyGuard 锁。

### 访问控制缺失
withdraw 等敏感函数没加权限 → 任何人都能调用。修复：用 `onlyOwner` 修饰符或 OpenZeppelin 的 AccessControl。

### 整数溢出
Solidity 0.8+ 内置溢出检查，老版本需要用 SafeMath。

---

## 十四、Monad 核心要点

与以太坊 EVM 兼容的 L1，五个创新：

| 组件 | 干什么 |
|------|--------|
| MonadBFT | 流水线 BFT 共识，800ms 最终确认 |
| RaptorCast | 纠删码区块传播，降低带宽 |
| 异步执行 | 共识和执行解耦，执行落后3块 |
| 并行执行 | 乐观并行跑交易，冲突回退 |
| MonadDb | 自研高并发状态数据库 |

对开发者：写 Solidity 一样，hardhat/remix 一样，但跑得快、gas 便宜。测试网链 ID 10143。

---

## 十五、Remix 实操踩坑（Week 1 实战）

### ENVIRONMENT 陷阱
Remix Deploy & Run 面板 ENVIRONMENT 默认 **Remix VM**（本地模拟链）。部署到 Monad 必须手工切到 **Injected Provider - MetaMask**。不看这里直接 deploy，合约在本地虚拟链上，Monad 上找不到。这是 Week 1 最高频错误。

### VALUE 残留
上次调 payable 函数（如 predict）时填了 VALUE=0.1 MON，再调 read/view 函数时 VALUE 字段没清零。MetaMask 弹窗里 ETH value ≠ 0，但目标函数不是 payable → revert。调非 payable 函数前检查 VALUE=0。

### At Address 回绑
合约部署后关了 Remix，重开不用重新部署。在 Deploy & Run 的 **At Address** 输入框粘贴合约地址，Remix 直接回绑交互。配合 Injected Provider 最稳。

### 编译
V1.2 合约 7461 bytes，超过了标准 size limit。必须 Advanced Configurations → 勾选 Optimizer + viaIR 编译管道。

---

## 十六、合约部署完整流程

1. Remix 加载 .sol → 编译器设置（Optimizer + viaIR）→ 编译通过
2. Deploy & Run → ENVIRONMENT = Injected Provider - MetaMask
3. 确认 MetaMask 网络 = Monad Testnet，Account = 课程钱包
4. 点 Deploy → MetaMask 弹窗确认 → 等链上确认
5. 复制 Deployment Tx Hash + 合约地址 → 浏览器验证

---

## 十七、Monad Testnet 实战笔记

- RPC: `https://testnet-rpc.monad.xyz`，Chain ID 10143
- 浏览器: https://testnet.monadvision.com
- Gas 极低：部署 7461 bytes 合约 ~0.23 MON
- Block time 快：交易确认 2-5 秒
- eth_getLogs 限制 100 块范围（排查用 eth_getCode + 二分查找代替）
- 浏览器 API 被 Cloudflare 挡（curl 不方便，用 RPC 直接查）

---

## 十八、AI + Web3 集成模式（Week 1 最终产出）

### 架构
用户发预测 → deadline 过 → GitHub Actions 每10分钟 → DeepSeek API 判定 → resolve() 上链

### 关键点
- AI 判定是完全链下的（调 DeepSeek），结果通过社区管理员的身份写回链上
- 合约不依赖 AI——它只是暴露 resolve() 函数，谁调、什么理由调，合约不管
- GitHub Actions 替代自己开电脑——免费、加密存私钥、定时触发

### 私钥安全
- 本地: .env（gitignored）
- CI: GitHub Secrets（加密 at rest，日志自动打码）
- .gitignore 排除 .env、node_modules、artifacts、cache

---

## 十九、Web3 安全防护清单

- 助记词只写纸上，不截图不存网盘不发任何人
- 任何"连接钱包签名"的网页 99% 是骗局
- 重要账号开 2FA（Google 验证器，非短信）
- 转账前核对完整地址，不只对头尾
- 浏览器插件控制在 3 个以内，只官方出品
- 面试只信任 Zoom/腾讯会议，拒绝安装"专用面试软件"
- 课程钱包与主力钱包隔离，测试币 ≠ 真金白银
