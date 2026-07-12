# ToldYouSo AI Admin 自动结算流水线

## 架构

用户前端发预测 → deadline 过 → GitHub Actions 每10分钟定时触发
→ DeepSeek API 搜索事实判定对错 + 判理由好坏
→ 调用合约 resolve() 上链 → XP 自动结算 → 段位更新

## 关键文件

- `scripts/ai-admin.mjs` — 核心脚本（ESM, ethers.js v6）
- `.github/workflows/ai-admin.yml` — CI/CD 定时任务
- `.env` — 本地私钥和 DeepSeek Key（gitignored）
- GitHub Secrets: ADMIN_KEY, DEEPSEEK_KEY（加密存储）

## 已知踩坑（2026-07-12）

1. ethers 须加为 package.json 直接依赖（不能依赖 hardhat 传递）
2. 私钥：脚本加 .trim() + 自动补 0x 前缀，兼容 CI 环境
3. GitHub Actions: 更新 YAML 后必须点 Run workflow（新触发），Re-run 用的是旧 YAML
4. DeepSeek 判定：不拆选项名，直接把原始问题+用户选择给 AI
5. GitHub Secret 粘贴时容易残留空格换行 → trim 兜底
6. .mjs 扩展名在 CommonJS package.json 中强制 ESM，无需改 type

## 部署信息

- 合约: 0x78806ACC40a3930bb4d8F35Bf7a6C1A8C51710FF
- 网络: Monad Testnet (Chain ID 10143)
- 钱包: 0xC0B532ecBE5C62cd8f0D782cF2E6aAA0B1207CC8
- 社区 ID: 1 ("测试社区")

## 方向

Ops — 社区冷启动、产品说明书、用户增长。
技术链路已完成，下一步是拉真实用户进来用。
