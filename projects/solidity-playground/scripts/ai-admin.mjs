// AI Admin — ToldYouSo V1.2 自动结算器
// 用法:
//   单次运行:  node scripts/ai-admin.mjs --once
//   持续轮询:  node scripts/ai-admin.mjs
// 环境变量:  ADMIN_KEY（社区管理员私钥）
//            DEEPSEEK_KEY（DeepSeek API Key）
//            CONTRACT_ADDR（可选，默认 V1.2 地址）

import { ethers } from "ethers";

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

// ——— ABI（仅必要函数）———
const ABI = [
  "function getPendingResolutions() external view returns (uint256[])",
  "function getPrediction(uint256) external view returns (tuple(address,uint256,string,uint256,uint8,string,uint256,uint256,bool,bool,bool,uint256,uint256,uint256))",
  "function resolve(uint256,uint8,bool) external",
  "function communities(uint256) external view returns (string,address,bool)",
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

const provider  = new ethers.JsonRpcProvider(CONFIG.rpcUrl);
const wallet    = new ethers.Wallet(CONFIG.adminKey, provider);
const contract  = new ethers.Contract(CONFIG.contractAddr, ABI, wallet);

console.log(`[AI Admin] 钱包: ${wallet.address}`);
console.log(`[AI Admin] 合约: ${CONFIG.contractAddr}`);
if (ONCE) {
  console.log(`[AI Admin] 模式: 单次运行\n`);
} else {
  console.log(`[AI Admin] 轮询间隔: ${CONFIG.interval / 60000} 分钟\n`);
}

// ——— 从问题文本提取选项名 ———
function parseOptions(question) {
  const vsMatch = question.match(/(.+?)\s*vs\s*(.+?)(?:\?|$|谁|哪|会|能)/i);
  if (vsMatch) return [vsMatch[1].trim(), vsMatch[2].trim()];

  const cnMatch = question.match(/(.+?)[还或是]\s*(.+?)(?:\?|$)/);
  if (cnMatch) return [cnMatch[1].trim(), cnMatch[2].trim()];

  return ["选项A", "选项B"];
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

// ——— AI 判定 ———
async function aiJudge(question, reason, choice0Name, choice1Name) {
  // 1. 判断哪个选项正确
  const outcomeSys = `你是客观事实裁判。用户给了一个二元预测，你需要判断哪个选项正确。
只回答一个数字：0（代表"${choice0Name}"）或 1（代表"${choice1Name}"）。如果无法确定，回答 0。不要解释。`;

  const outcomeReply = await deepseekChat(outcomeSys, question);
  const correctChoice = outcomeReply.includes("1") ? 1 : 0;

  const winner = correctChoice === 0 ? choice0Name : choice1Name;

  // 2. 判断理由质量
  const reasonSys = `你是分析质量裁判。判断一条预测理由是否有深度。
好理由标准：有具体数据、事实或逻辑推理，至少一个可验证的论据。
烂理由标准：纯猜测、没有论据、空话堆砌。
只回答一个字: 好 或 烂。`;

  const reasonReply = await deepseekChat(reasonSys, `问题: ${question}\n正确答案: ${winner}\n用户理由: ${reason}`);
  const goodReason = reasonReply.includes("好");

  console.log(`  AI 判定: 正确选项=${correctChoice} (${winner}), 理由=${goodReason ? "好" : "烂"}`);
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

      const [opt0, opt1] = parseOptions(question);

      try {
        const { correctChoice, goodReason } = await aiJudge(question, reason, opt0, opt1);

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
