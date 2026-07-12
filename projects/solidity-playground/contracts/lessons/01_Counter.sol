// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

// 第一课：存一个数，查它，改它
contract Counter {
    uint256 public count;  // 存在链上的数字，初始值 0

    function add() external {
        count = count + 1;  // 每次调用 +1
    }
}
