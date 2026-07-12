# 等效的 Python 代码（对照看）

class Counter:
    def __init__(self):
        self.count = 0   # 相当于 Solidity 的 uint256 public count

    def add(self):
        self.count = self.count + 1
