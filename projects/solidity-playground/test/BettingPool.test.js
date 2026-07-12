const { expect } = require("chai");
const hre = require("hardhat");

describe("BettingPool", function () {
  let pool, owner, alice, bob;

  before(async function () {
    [owner, alice, bob] = await hre.ethers.getSigners();
    const BettingPool = await hre.ethers.getContractFactory("BettingPool");
    pool = await BettingPool.deploy();
    await pool.waitForDeployment();
  });

  it("should accept bets", async function () {
    await pool.connect(alice).placeBet(0, { value: hre.ethers.parseEther("0.1") }); // Home
    await pool.connect(bob).placeBet(2, { value: hre.ethers.parseEther("0.2") });   // Away
    expect(await pool.getBetCount()).to.equal(2);
  });

  it("should distribute winnings to correct outcome", async function () {
    const bobBefore = await hre.ethers.provider.getBalance(bob.address);
    await pool.settle(2); // Away wins
    const bobAfter = await hre.ethers.provider.getBalance(bob.address);

    // Bob bet 0.2 out of 0.3 total → gets it all
    expect(bobAfter - bobBefore).to.equal(hre.ethers.parseEther("0.3"));
  });

  it("should not allow non-owner to settle", async function () {
    const pool2 = await hre.ethers.getContractFactory("BettingPool");
    const p = await pool2.deploy();
    await p.waitForDeployment();
    await expect(p.connect(alice).settle(0)).to.be.revertedWith("Only owner");
  });

  it("should not allow double settlement", async function () {
    await expect(pool.settle(0)).to.be.revertedWith("Already settled");
  });
});
