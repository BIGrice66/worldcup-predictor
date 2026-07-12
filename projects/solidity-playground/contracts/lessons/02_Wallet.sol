// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

// 第二课：存钱，查余额
// mapping = Python 的 dict
// msg.sender = 调用这个函数的人的钱包地址
contract Wallet {
    mapping(address => uint256) public balances;  // dict: {地址: 余额}

    function deposit() external payable {
        // msg.value = 调用时附带的 ETH 数量
        balances[msg.sender] += msg.value;
    }

    function myBalance() external view returns (uint256) {
        return balances[msg.sender];  // 查自己的余额
    }
}
