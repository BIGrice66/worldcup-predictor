const hre = require("hardhat");

async function main() {
  const BettingPool = await hre.ethers.getContractFactory("BettingPool");
  const pool = await BettingPool.deploy();
  await pool.waitForDeployment();

  console.log("BettingPool deployed to:", await pool.getAddress());
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
