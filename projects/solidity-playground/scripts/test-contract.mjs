// 快速验证 V1.2 合约是否可交互
import { ethers } from "ethers";

const CONTRACT_ADDR = "0x78806ACC40a3930bb4d8F35Bf7a6C1A8C51710FF"; // V1.2
const RPC_URL = process.env.RPC_URL || "https://testnet-rpc.monad.xyz";

const ABI = [
  "function owner() external view returns (address)",
  "function communityCount() external view returns (uint256)",
  "function getPredictionCount() external view returns (uint256)",
  "function getPendingResolutions() external view returns (uint256[])",
];

const provider = new ethers.JsonRpcProvider(RPC_URL);
const contract = new ethers.Contract(CONTRACT_ADDR, ABI, provider);

async function main() {
  console.log("合约地址:", CONTRACT_ADDR);

  const code = await provider.getCode(CONTRACT_ADDR);
  console.log("链上字节码长度:", code.length, "bytes");
  if (code === "0x") {
    console.error("❌ 该地址没有合约代码！");
    process.exit(1);
  }

  const owner = await contract.owner();
  console.log("Owner:", owner);

  const cc = await contract.communityCount();
  console.log("社区数:", cc.toString());

  const pc = await contract.getPredictionCount();
  console.log("预测数:", pc.toString());

  const pending = await contract.getPendingResolutions();
  console.log("待结算:", pending.length, "条");

  console.log("\n✅ 合约正常，可交互");
}

main().catch(err => console.error("❌", err.message));
