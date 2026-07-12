// 部署 ToldYouSo V1.2 到 Monad 测试网
import { ethers } from "ethers";
import { readFileSync } from "fs";

const CONFIG = {
  rpcUrl: process.env.RPC_URL || "https://testnet-rpc.monad.xyz",
  adminKey: process.env.ADMIN_KEY,
};

if (!CONFIG.adminKey) {
  console.error("❌ 请设置环境变量 ADMIN_KEY （你的钱包私钥）");
  process.exit(1);
}

// 从 Hardhat artifact 读取 bytecode + ABI
const artifact = JSON.parse(
  readFileSync("artifacts/contracts/ToldYouSo_v1_2.sol/ToldYouSo.json", "utf-8")
);

async function main() {
  const provider = new ethers.JsonRpcProvider(CONFIG.rpcUrl);
  const wallet = new ethers.Wallet(CONFIG.adminKey, provider);
  const balance = await provider.getBalance(wallet.address);

  console.log(`部署钱包: ${wallet.address}`);
  console.log(`余额: ${ethers.formatEther(balance)} MON`);
  console.log(`Bytecode 长度: ${artifact.bytecode.length / 2} bytes`);

  // 部署
  const factory = new ethers.ContractFactory(artifact.abi, artifact.bytecode, wallet);
  console.log("发送部署交易...");
  const contract = await factory.deploy({ gasLimit: 5000000 });
  console.log(`Tx Hash: ${contract.deploymentTransaction().hash}`);
  console.log(`合约地址: ${await contract.getAddress()}`);
  console.log("等待确认...");

  await contract.deploymentTransaction().wait();
  console.log("✅ 部署确认完成");

  const addr = await contract.getAddress();
  console.log(`\n合约地址: ${addr}`);
  console.log(`在 Remix 的 At Address 输入: ${addr}`);
}

main().catch(err => console.error("❌", err));
