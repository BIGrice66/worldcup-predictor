# 等效的 Python 代码（对照看）

class Wallet:
    def __init__(self):
        self.balances = {}  # 相当于 mapping(address => uint256)

    def deposit(self, sender_address, amount):
        # sender_address 相当于 Solidity 的 msg.sender
        # amount 相当于 Solidity 的 msg.value
        if sender_address not in self.balances:
            self.balances[sender_address] = 0
        self.balances[sender_address] += amount

    def my_balance(self, sender_address):
        return self.balances.get(sender_address, 0)
