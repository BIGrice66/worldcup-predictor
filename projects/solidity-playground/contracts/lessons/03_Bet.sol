// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

// 第三课：二分法下注。新概念: enum, struct, require, payable
contract Bet {
    enum Side { Home, Away }  // 只有两个选项

    struct Record {
        address bettor;
        uint256 amount;
        Side side;
    }

    Record[] public records;
    address public owner;
    bool public done;
    Side public winner;
    uint256 public pool;

    // require(条件, "报错信息") = 条件不满足就回退所有操作, 不退钱
    // 很像 Python 的 assert, 但会退钱

    constructor() {
        owner = msg.sender;
    }

    function bet(Side _side) external payable {
        require(!done, "Over");         // 结算了就不能下注
        require(msg.value > 0, "No ETH");
        records.push(Record(msg.sender, msg.value, _side));
        pool += msg.value;
    }

    function settle(Side _winner) external {
        require(msg.sender == owner, "Not owner");  // 只有庄家能结算
        require(!done, "Over");
        done = true;
        winner = _winner;

        uint256 winTotal;  // 赢家一共下了多少
        for (uint i = 0; i < records.length; i++) {
            if (records[i].side == _winner)
                winTotal += records[i].amount;
        }

        for (uint i = 0; i < records.length; i++) {
            if (records[i].side == _winner && winTotal > 0) {
                uint256 share = (records[i].amount * pool) / winTotal;
                payable(records[i].bettor).transfer(share);
                //    ↑ 转换地址为"可收款"类型    ↑ 打钱
            }
        }
    }
}
