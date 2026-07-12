// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

/// @title 最简单的下注池 — 你的第一个 Solidity 合约
/// @notice 用户选 H/D/A 下注, 庄家结算赢家, 赢家分钱
contract BettingPool {
    address public owner;

    enum Outcome { Home, Draw, Away }

    struct Bet {
        address bettor;
        uint256 amount;
        Outcome outcome;
    }

    Bet[] public bets;
    bool public settled;
    Outcome public winningOutcome;
    uint256 public totalPool;

    event BetPlaced(address indexed bettor, uint256 amount, Outcome outcome);
    event Settled(Outcome winner, uint256 totalPool);

    constructor() {
        owner = msg.sender;
    }

    /// 下注: 传入你的预测, 附带 ETH
    function placeBet(Outcome _outcome) external payable {
        require(!settled, "Already settled");
        require(msg.value > 0, "Must send ETH");

        bets.push(Bet({
            bettor: msg.sender,
            amount: msg.value,
            outcome: _outcome
        }));
        totalPool += msg.value;

        emit BetPlaced(msg.sender, msg.value, _outcome);
    }

    /// 庄家结算: 指定胜出结果, 自动分钱给赢家
    function settle(Outcome _winner) external {
        require(msg.sender == owner, "Only owner");
        require(!settled, "Already settled");
        settled = true;
        winningOutcome = _winner;

        // 算赢家总投注额
        uint256 winnerPool;
        for (uint i = 0; i < bets.length; i++) {
            if (bets[i].outcome == _winner) {
                winnerPool += bets[i].amount;
            }
        }

        // 按比例分钱
        for (uint i = 0; i < bets.length; i++) {
            if (bets[i].outcome == _winner && winnerPool > 0) {
                uint256 share = (bets[i].amount * totalPool) / winnerPool;
                payable(bets[i].bettor).transfer(share);
            }
        }

        emit Settled(_winner, totalPool);
    }

    /// 查看下注人数
    function getBetCount() external view returns (uint) {
        return bets.length;
    }
}
