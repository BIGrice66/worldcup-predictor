// AI Admin 脚本 — ToldYouSo V1.2 自动结算器
// 用法: node scripts/ai-admin.mjs
// 前置: 设置环境变量 ADMIN_KEY + RPC_URL + CONTRACT_ADDRESS

import { ethers } from "ethers";
import { readFileSync } from "fs";

// ——— 配置 ———
const CONFIG = {
  rpcUrl:        process.env.RPC_URL        || "https://testnet-rpc.monad.xyz",
  adminKey:      process.env.ADMIN_KEY,       // 社区 admin 的私钥
  contractAddr:  process.env.CONTRACT_ADDR    || "0x_YOUR_CONTRACT",
  deepseekKey:   process.env.DEEPSEEK_KEY,    // DeepSeek API Key
  deepseekModel: process.env.DEEPSEEK_MODEL   || "deepseek-v4-flash",
  interval:      10 * 60 * 1000,              // 10分钟轮询
};

// ——— ABI（仅保留脚本需要的函数）———
const ABI = [
  "function getPendingResolutions() external view returns (uint256[])",
  "function getPrediction(uint256) external view returns (tuple(address,uint256,string,uint256,uint8,string,uint256,uint256,bool,bool,bool,uint256,uint256,uint256))",
  "function resolve(uint256,uint8,bool) external",
];

// ——— 初始化 ———
const provider  = new ethers.JsonRpcProvider(CONFIG.rpcUrl);
const wallet    = new ethers.Wallet(CONFIG.adminKey, provider);
const contract  = new ethers.Contract(CONFIG.contractAddr, ABI, wallet);

console.log(`[AI Admin] 启动 — 钱包: ${wallet.address}`);
console.log(`[AI Admin] 合约: ${CONFIG.contractAddr}`);
console.log(`[AI Admin] 轮询间隔: ${CONFIG.interval / 60000} 分钟\n`);

// ——— AI 判定（DeepSeek API）———
async function aiJudge(question, choice0Name, choice1Name, reason) {
  console.log(`  [AI] 判定: ${question.substring(0, 60)}...`);

  // 1. 先搜结果
  const outcome = await searchOutcome(question, choice0Name, choice1Name);

  // 2. 再判理由好坏
  const good = await judgeReason(question, reason, outcome === 0 ? choice0Name : choice1Name);

  console.log(`  [AI] 结果: ${outcome === 0 ? choice0Name : choice1Name}, 理由=${good ? "好" : "烂"}`);
  return { correctChoice: outcome, goodReason: good };
}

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
      max_tokens: 200,
    }),
  });

  if (!resp.ok) {
    const err = await resp.text();
    throw new Error(`DeepSeek API ${resp.status}: ${err}`);
  }

  const data = await resp.json();
  return data.choices[0].message.content.trim();
}

async function searchOutcome(question, opt0, opt1) {
  const sys = `你是客观事实裁判。用户给一个二元预测问题，你搜索并判断哪个选项正确。
只回答一个数字：0（${opt0}）或 1（${opt1}）。不确定时回答 0。不要解释。`;
  const reply = await deepseekChat(sys, `问题: ${question}`);
  return reply.includes("1") ? 1 : 0;
}

async function judgeReason(question, reason, correctAnswer) {
  const sys = `你是分析质量裁判。用户对预测问题写了一段理由，你需要判断该分析是否"有深度"。

好理由标准:
- 有具体数据、事实或逻辑推理
- 至少提到了一个可验证的论据
- 不是空洞的口号或猜测

烂理由标准:
- 纯猜测（"我觉得会赢"）
- 没有论据支撑
- 字数虽多但全是空话

只回答一个字: 好 或 烂。`;
  const reply = await deepseekChat(sys,
    `问题: ${question}\n正确答案: ${correctAnswer}\n用户预测理由: ${reason}`
  );
  return reply.includes("好");
}

// ——— 解析 question 中的选项名 ———
function parseOptions(question) {
  // 简单启发式: 找 "X vs Y" 或 "X 还是 Y" 模式
  const vsMatch = question.match(/(.+?)\s*vs[\s.]+(.+?)(?:\?|$|谁|哪|会)/i);
  if (vsMatch) return [vsMatch[1].trim(), vsMatch[2].trim()];

  const cnMatch = question.match(/(.+?)[还或是]+是\s*(.+?)(?:\?|$)/);
  if (cnMatch) return [cnMatch[1].trim(), cnMatch[2].trim()];

  return ["选项A", "选项B"];
}

// ——— 主循环 ———
async function tick() {
  try {
    const ids = await contract.getPendingResolutions();
    if (ids.length === 0) {
      console.log(`[${new Date().toISOString()}] 无待结算预测`);
      return;
    }

    console.log(`\n[${new Date().toISOString()}] 发现 ${ids.length} 条待结算:`);

    for (const id of ids) {
      const p = await contract.getPrediction(id);
      const question    = p[2];
      const choice      = p[4];  // 用户选的 0 or 1
      const reason      = p[5];
      const [opt0, opt1] = parseOptions(question);

      console.log(`\n  #${id} "${question.substring(0, 50)}..."`);
      console.log(`    预测者: ${p[0]}`);
      console.log(`    选择: ${choice === 0 ? opt0 : opt1}`);
      console.log(`    理由: ${reason.substring(0, 80)}...`);

      // AI 判定
      const { correctChoice, goodReason } = await aiJudge(question, opt0, opt1, reason);
      console.log(`    判定: 正确选项=${correctChoice} (${correctChoice === 0 ? opt0 : opt1}), 理由=${goodReason ? "好" : "烂"}`);

      // 上链
      try {
        const tx = await contract.resolve(id, correctChoice, goodReason);
        console.log(`    交易已发送: ${tx.hash}`);
        await tx.wait();
        console.log(`    ✅ 已确认`);
      } catch (err) {
        console.error(`    ❌ 上链失败: ${err.reason || err.message}`);
      }
    }
  } catch (err) {
    console.error(`[AI Admin] 错误: ${err.message}`);
  }
}

// ——— 启动 ———
if (!CONFIG.adminKey) {
  console.error("❌ 请设置 ADMIN_KEY 环境变量");
  process.exit(1);
}

tick();
setInterval(tick, CONFIG.interval);
