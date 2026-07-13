// AI Admin — ToldYouSo V1.2 自动结算器
// 用法:
//   单次运行:  node scripts/ai-admin.mjs --once
//   持续轮询:  node scripts/ai-admin.mjs
// 配置方式:  编辑同目录下的 .env 文件，填入私钥和 API Key
//            ADMIN_KEY（社区管理员私钥）
//            DEEPSEEK_KEY（DeepSeek API Key）
//            CONTRACT_ADDR（可选，默认 V1.2 地址）

import { ethers } from "ethers";
import { readFileSync } from "fs";
import { resolve, dirname } from "path";
import { fileURLToPath } from "url";

// ——— 读 .env 文件 ———
const __dirname = dirname(fileURLToPath(import.meta.url));
function loadEnv() {
  try {
    const content = readFileSync(resolve(__dirname, "../.env"), "utf-8");
    for (const line of content.split("\n")) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith("#")) continue;
      const eq = trimmed.indexOf("=");
      if (eq === -1) continue;
      const key = trimmed.slice(0, eq).trim();
      const val = trimmed.slice(eq + 1).trim();
      if (!process.env[key]) {
        process.env[key] = val;
      }
    }
  } catch { /* .env 不存在也继续 */ }
}
loadEnv();

// ——— 配置 ———
const CONFIG = {
  rpcUrl:        process.env.RPC_URL        || "https://testnet-rpc.monad.xyz",
  adminKey:      process.env.ADMIN_KEY,
  contractAddr:  process.env.CONTRACT_ADDR  || "0x78806ACC40a3930bb4d8F35Bf7a6C1A8C51710FF",
  deepseekKey:   process.env.DEEPSEEK_KEY,
  deepseekModel: "deepseek-chat",
  interval:      10 * 60 * 1000, // 10 分钟轮询
};

const ONCE = process.argv.includes("--once");

// ——— ABI（仅必要函数，内联不依赖 artifact）———
const ABI = [
  {
    "inputs": [],
    "name": "getPendingResolutions",
    "outputs": [{ "internalType": "uint256[]", "name": "", "type": "uint256[]" }],
    "stateMutability": "view", "type": "function"
  },
  {
    "inputs": [{ "internalType": "uint256", "name": "_id", "type": "uint256" }],
    "name": "getPrediction",
    "outputs": [
      { "internalType": "address", "name": "pred", "type": "address" },
      { "internalType": "uint256", "name": "cid", "type": "uint256" },
      { "internalType": "string", "name": "q", "type": "string" },
      { "internalType": "uint256", "name": "dl", "type": "uint256" },
      { "internalType": "uint8", "name": "ch", "type": "uint8" },
      { "internalType": "string", "name": "r", "type": "string" },
      { "internalType": "uint256", "name": "s", "type": "uint256" },
      { "internalType": "uint256", "name": "ts", "type": "uint256" },
      { "internalType": "bool", "name": "resolved", "type": "bool" },
      { "internalType": "bool", "name": "correct", "type": "bool" },
      { "internalType": "bool", "name": "good", "type": "bool" },
      { "internalType": "uint256", "name": "ups", "type": "uint256" },
      { "internalType": "uint256", "name": "downs", "type": "uint256" },
      { "internalType": "uint256", "name": "pc", "type": "uint256" }
    ],
    "stateMutability": "view", "type": "function"
  },
  {
    "inputs": [
      { "internalType": "uint256", "name": "_predId", "type": "uint256" },
      { "internalType": "uint8", "name": "_correctChoice", "type": "uint8" },
      { "internalType": "bool", "name": "_goodReason", "type": "bool" }
    ],
    "name": "resolve",
    "outputs": [],
    "stateMutability": "nonpayable", "type": "function"
  }
];

// ——— 初始化 ———
if (!CONFIG.adminKey) {
  console.error("❌ 请设置 ADMIN_KEY 环境变量（社区管理员的钱包私钥）");
  process.exit(1);
}
if (!CONFIG.deepseekKey) {
  console.error("❌ 请设置 DEEPSEEK_KEY 环境变量");
  process.exit(1);
}

// 规范化私钥：去空格换行，加 0x 前缀
const rawKey = CONFIG.adminKey.trim();
const adminKey = rawKey.startsWith("0x") ? rawKey : "0x" + rawKey;

const provider  = new ethers.JsonRpcProvider(CONFIG.rpcUrl);
const wallet    = new ethers.Wallet(adminKey, provider);
const contract  = new ethers.Contract(CONFIG.contractAddr, ABI, wallet);

console.log(`[AI Admin] 钱包: ${wallet.address}`);
console.log(`[AI Admin] 合约: ${CONFIG.contractAddr}`);
if (ONCE) {
  console.log(`[AI Admin] 模式: 单次运行\n`);
} else {
  console.log(`[AI Admin] 轮询间隔: ${CONFIG.interval / 60000} 分钟\n`);
}

// ——— DeepSeek API 调用 ———
async function deepseekChat(systemPrompt, userPrompt) {
  const resp = await fetch("https://api.deepseek.com/chat/completions", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Authorization": `Bearer ${CONFIG.deepseekKey}`,
    },
    body: JSON.stringify({
      model: CONFIG.deepseekModel,
      messages: [
        { role: "system", content: systemPrompt },
        { role: "user",   content: userPrompt },
      ],
      temperature: 0.1,
      max_tokens: 100,
    }),
  });

  if (!resp.ok) {
    const err = await resp.text();
    throw new Error(`DeepSeek API ${resp.status}: ${err}`);
  }

  const data = await resp.json();
  return data.choices[0].message.content.trim();
}

// ——— AI 判定（不拆选项名，直接把问题+用户选择一起给 AI）———
// ——— 联网搜索（多路搜索 + 交叉验证）———
async function webSearch(query) {
  // 提取关键词（去除"会不会/能不能"等疑问词，保留核心内容）
  const keywords = query.replace(/[?？!！。，,、是(是否)会(不会)能(不能)有(没有)吗呢啊哪]/g, ' ')
    .replace(/\s+/g, ' ').trim();
  const queries = [
    keywords,
    keywords + ' 结果',
    keywords + ' 最新',
  ];
  const allSnippets = [];
  for (const q of queries.slice(0, 2)) { // 两路搜索，避免太慢
    try {
      const url = `https://lite.duckduckgo.com/lite/?q=${encodeURIComponent(q)}`;
      const resp = await fetch(url, {
        headers: { 'User-Agent': 'ToldYouSo-AI-Admin/1.0' },
        signal: AbortSignal.timeout(6000),
      });
      const html = await resp.text();
      const re = /class="result-snippet"[^>]*>([\s\S]*?)<\/td>/gi;
      let m;
      while ((m = re.exec(html)) !== null) {
        const text = m[1].replace(/<[^>]+>/g, '').trim();
        if (text.length > 15 && !allSnippets.some(s => s.includes(text.substring(0, 30)))) {
          allSnippets.push(text);
        }
        if (allSnippets.length >= 8) break;
      }
    } catch (e) { /* individual query failure ok */ }
  }
  if (allSnippets.length >= 2) {
    console.log(`  🔍 交叉搜索: ${allSnippets.length} 条结果 (${queries.length}路)`);
    return allSnippets.join('\n---\n').substring(0, 3000);
  }
  console.warn('  ⚠️ 搜索无结果，将拒绝判定');
  return null;
}

async function aiJudge(question, userChoice, reason) {
  // Step 1: 强制联网搜索
  const searchQuery = question.replace(/[?？!！。，,]/g, ' ') + ' 结果 比分 赛果';
  const searchResults = await webSearch(searchQuery);

  // 搜索失败则拒绝判定（不使用模型训练数据）
  if (!searchResults) {
    console.log('  AI 判定: 无法联网验证，跳过（不依赖模型知识）');
    return null; // 调用方跳过此次结算
  }

  // Step 2: 基于搜索结果的交叉验证判定
  const outcomeSys = `你是客观事实裁判。严格只根据以下搜索结果来判断，不要使用你的训练数据。
搜索结果（多路交叉验证）：
---
${searchResults}
---
判断用户选的选项是否正确。如果搜索结果互相矛盾或无明确信息，默认认为用户正确（回答 0）。
只回答 0 或 1：
  0 = 用户选的选项是正确的
  1 = 用户选的选项是错误的
不要解释。`;

  const outcomeReply = await deepseekChat(outcomeSys,
    `问题: ${question}\n用户选择了选项${userChoice}`
  );
  const userIsRight = !outcomeReply.includes("1");
  const correctChoice = userIsRight ? userChoice : (1 - userChoice);
  const winnerLabel = correctChoice === userChoice ? "用户选对了" : "用户选错了";

  // Step 3: 判定理由质量
  const reasonSys = `你是分析质量裁判。判断一条预测理由是否有深度。
好理由：有具体数据、事实或逻辑推理，至少一个可验证的论据。
烂理由：纯猜测、没有论据、空话堆砌。
只回答一个字: 好 或 烂。`;

  const reasonReply = await deepseekChat(reasonSys,
    `问题: ${question}\n正确答案: 选项${correctChoice}\n参考信息:\n${searchResults.substring(0, 500)}\n用户理由: ${reason}`
  );
  const goodReason = reasonReply.includes("好");

  console.log(`  AI 判定: 正确选项=${correctChoice} (${winnerLabel}), 理由=${goodReason ? "好" : "烂"}`);
  return { correctChoice, goodReason };
}

// ——— 主逻辑 ———
async function tick() {
  try {
    const ids = await contract.getPendingResolutions();
    if (ids.length === 0) {
      console.log(`[${new Date().toLocaleString("zh-CN")}] 无待结算预测`);
      return;
    }

    console.log(`\n[${new Date().toLocaleString("zh-CN")}] 发现 ${ids.length} 条待结算:`);

    for (const id of ids) {
      const p = await contract.getPrediction(id);
      // p = [predictor, communityId, question, deadline, choice, reason, stake, timestamp, resolved, correct, goodReason, upvotes, downvotes, participantCount]
      const question = p[2];
      const choice   = p[4];
      const reason   = p[5];
      const cid      = p[1];

      console.log(`\n  #${id} (社区${cid}) "${question.substring(0, 60)}..."`);
      console.log(`    预测者: ${p[0]}`);
      console.log(`    预测选择: 选项${choice}`);
      console.log(`    理由: ${reason.substring(0, 80)}...`);

      try {
        const result = await aiJudge(question, choice, reason);
        if (!result) {
          console.log(`    ⏭️ 跳过: 无法联网验证`);
          continue;
        }
        const { correctChoice, goodReason } = result;

        const tx = await contract.resolve(id, correctChoice, goodReason);
        console.log(`    Tx: ${tx.hash}`);
        await tx.wait();
        console.log(`    ✅ 已结算: 选择${correctChoice}, 理由${goodReason ? "好" : "烂"}`);
      } catch (err) {
        const msg = err.reason || err.message || String(err);
        console.error(`    ❌ 失败: ${msg}`);
      }
    }
  } catch (err) {
    console.error(`[AI Admin] 错误: ${err.message}`);
  }

  if (ONCE) {
    console.log("\n[AI Admin] 单次运行结束");
    process.exit(0);
  }
}

// ——— 启动 ———
tick();
if (!ONCE) {
  setInterval(tick, CONFIG.interval);
}
