// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

/// @title ToldYouSo — 链上判断力声誉系统
/// @notice 极小额预测 + 强制分析理由 + AI评分 + 勋章等级
/// @dev Week 1: predict + resolve + badge. Week 2: ERC-721 badge NFT + fund distribution.
contract ToldYouSo {
    address public owner;

    // ——— 常量 ———

    uint256 public constant MIN_STAKE = 0.1 ether; // 0.1 MON (≈ ¥0.018)
    uint256 public constant MIN_REASON_LENGTH = 20; // 理由最少20字

    // ——— 枚举 ———

    enum ReasonQuality { NONE, SHALLOW, ADEQUATE, DEEP }
    // 0-29 → NONE
    // 30-59 → SHALLOW
    // 60-79 → ADEQUATE
    // 80-100 → DEEP

    enum Badge {
        NONE,       // 新用户
        GAMBLER,    // 烂理由 + 错得多
        LUCKY,      // 烂理由 + 对得多（蒙神）
        FACEPALM,   // 好理由 + 错（打脸）
        TRAGIC,     // 好理由 + 连续5次错（悲情分析师）
        BRONZE,     // 好理由 + 3胜
        SILVER,     // 好理由 + 5胜
        GOLD,       // 好理由 + 10胜
        DIAMOND,    // 好理由 + 20胜
        LEGEND      // 好理由 + 50胜（大神）
    }

    // ——— 结构体 ———

    struct Prediction {
        address predictor;
        string  question;
        uint256 deadline;
        uint8   choice;           // 0 or 1
        string  reason;
        uint8   reasonScore;      // 0-100, AI/owner 打的分
        ReasonQuality quality;
        uint256 stake;
        uint256 timestamp;
        bool    resolved;
        bool    correct;
    }

    struct Reputation {
        uint256 wins;
        uint256 losses;
        uint256 goodReasonWins;    // ADEQUATE/DEEP + 对的次数
        uint256 goodReasonLosses;  // ADEQUATE/DEEP + 错的次数
        int256  streak;            // 正数=连胜, 负数=连败
        uint256 totalWon;          // 累积赢取金额(Week 2用)
        Badge   currentBadge;
    }

    // ——— 存储 ———

    Prediction[] public predictions;
    mapping(address => Reputation) public reps;

    // ——— 事件 ———

    event Predicted(uint256 indexed predId, address indexed predictor, string question);
    event Resolved(uint256 indexed predId, bool correct, uint8 reasonScore);
    event BadgeUpdated(address indexed user, Badge oldBadge, Badge newBadge);

    // ——— 构造函数 ———

    constructor() {
        owner = msg.sender;
    }

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }

    // ——— 核心函数 ———

    /// @notice 提交预测
    /// @param _question  预测问题 (如 "2028 大选：特朗普 vs 哈里斯 谁赢")
    /// @param _deadline  截止时间戳 (unix seconds)
    /// @param _choice    你的预测 (0 or 1)
    /// @param _reason    分析理由 (≥20字, 否则 revert)
    function predict(
        string calldata _question,
        uint256 _deadline,
        uint8   _choice,
        string calldata _reason
    ) external payable {
        require(msg.value >= MIN_STAKE, "Stake too low");
        require(_deadline > block.timestamp, "Deadline passed");
        require(_choice < 2, "Choice must be 0 or 1");
        require(bytes(_reason).length >= MIN_REASON_LENGTH, "Reason too short");

        uint256 predId = predictions.length;
        predictions.push(Prediction({
            predictor:   msg.sender,
            question:    _question,
            deadline:    _deadline,
            choice:      _choice,
            reason:      _reason,
            reasonScore: 0,
            quality:     ReasonQuality.NONE,
            stake:       msg.value,
            timestamp:   block.timestamp,
            resolved:    false,
            correct:     false
        }));

        emit Predicted(predId, msg.sender, _question);
    }

    /// @notice 结算预测 (owner 调用)
    /// @param _predId        预测ID
    /// @param _correctChoice 实际正确选项
    /// @param _score         对理由质量的评分 (0-100)
    function resolve(uint256 _predId, uint8 _correctChoice, uint8 _score) external onlyOwner {
        Prediction storage p = predictions[_predId];
        require(!p.resolved, "Already resolved");
        require(block.timestamp > p.deadline, "Deadline not passed");
        require(_score <= 100, "Score 0-100");

        p.resolved = true;
        p.correct = (p.choice == _correctChoice);
        p.reasonScore = _score;

        // 评分 → 质量等级
        if (_score >= 80) {
            p.quality = ReasonQuality.DEEP;
        } else if (_score >= 60) {
            p.quality = ReasonQuality.ADEQUATE;
        } else if (_score >= 30) {
            p.quality = ReasonQuality.SHALLOW;
        }
        // else NONE

        // 更新声誉
        Reputation storage rep = reps[p.predictor];
        bool goodReason = (p.quality >= ReasonQuality.ADEQUATE);

        if (p.correct) {
            rep.wins++;
            rep.streak = rep.streak > 0 ? rep.streak + 1 : int256(1);
            if (goodReason) {
                rep.goodReasonWins++;
            }
        } else {
            rep.losses++;
            rep.streak = rep.streak < 0 ? rep.streak - 1 : int256(-1);
            if (goodReason) {
                rep.goodReasonLosses++;
            }
        }

        // 计算勋章
        Badge oldBadge = rep.currentBadge;
        rep.currentBadge = _calcBadge(rep);
        if (rep.currentBadge != oldBadge) {
            emit BadgeUpdated(p.predictor, oldBadge, rep.currentBadge);
        }

        emit Resolved(_predId, p.correct, _score);
    }

    // ——— 勋章计算 ———

    function _calcBadge(Reputation memory rep) internal pure returns (Badge) {
        uint256 goodTotal = rep.goodReasonWins + rep.goodReasonLosses;
        uint256 badWins   = rep.wins - rep.goodReasonWins;
        uint256 badLosses = rep.losses - rep.goodReasonLosses;

        bool mainlyGood = goodTotal * 5 >= (rep.wins + rep.losses) * 3; // ≥60% 好理由

        if (mainlyGood) {
            if (rep.goodReasonWins >= 50) return Badge.LEGEND;
            if (rep.goodReasonWins >= 20) return Badge.DIAMOND;
            if (rep.goodReasonWins >= 10) return Badge.GOLD;
            if (rep.goodReasonWins >= 5)  return Badge.SILVER;
            if (rep.goodReasonWins >= 3)  return Badge.BRONZE;

            if (rep.goodReasonLosses >= 5) return Badge.TRAGIC;
            if (rep.goodReasonLosses > rep.goodReasonWins) return Badge.FACEPALM;
            return Badge.FACEPALM;
        } else {
            if (badWins > badLosses) return Badge.LUCKY;
            if (badLosses > 0) return Badge.GAMBLER;
            return Badge.NONE;
        }
    }

    // ——— 查询函数 ———

    function getBadge(address _user) external view returns (Badge) {
        return reps[_user].currentBadge;
    }

    function getReputation(address _user) external view returns (Reputation memory) {
        return reps[_user];
    }

    function getPredictionCount() external view returns (uint256) {
        return predictions.length;
    }

    function getPrediction(uint256 _id) external view returns (Prediction memory) {
        return predictions[_id];
    }

}
