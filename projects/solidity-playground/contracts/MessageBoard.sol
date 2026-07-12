// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

contract MessageBoard {
    string[] public messages;

    function post(string memory _msg) public {
        messages.push(_msg);
    }
}
