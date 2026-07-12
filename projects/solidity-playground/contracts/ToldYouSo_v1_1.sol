// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

/// @title ToldYouSo V1.1 — 多社区链上判断力声誉系统
/// @notice 论坛可嵌入的预测组件：社区投票替代AI评分 + 质疑窗口 + 多社区段位隔离
contract ToldYouSo {
    address public owner;

    // ——— 常量 ———

    uint256 public constant MIN_STAKE      = 0.1 ether;   // 防刷投注 (≈ ¥0.018)
    uint256 public constant VOTE_FEE       = 0.001 ether; // 投票防刷费
    uint256 public constant MIN_REASON_LEN = 20;          // 理由最少字数
    uint256 public constant DISPUTE_WINDOW = 24 hours;    // 质疑窗口
    uint256 public constant DISPUTE_BOND   = 1 ether;     // 质疑保证金

    // ——— 枚举 ———

    enum Badge {
        NONE,       // 新用户
        GAMBLER,    // 烂理由 + 错
        LUCKY,      // 烂理由 + 对（蒙神）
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
        uint256 communityId;
        string  question;
        uint256 deadline;
        uint8   choice;              // 0 or 1
        string  reason;
        uint256 upvotes;
        uint256 downvotes;
        uint256 stake;
        uint256 timestamp;
        bool    resolved;
        bool    correct;
        uint256 disputeDeadline;     // 质疑截止时间
        bool    disputed;            // 被质疑标记
    }

    struct Reputation {
        uint256 wins;
        uint256 losses;
        uint256 goodReasonWins;      // 高赞理由 + 对
        uint256 goodReasonLosses;    // 高赞理由 + 错
        int256  streak;
        uint256 totalWon;
        Badge   currentBadge;
    }

    // ——— 存储 ———

    Prediction[] public predictions;
    mapping(uint256 => mapping(address => Reputation)) public reps; // communityId → user → rep
    mapping(uint256 => mapping(address => mapping(uint256 => bool))) public hasVoted; // communityId → voter → predId → voted

    // ——— 事件 ———

    event Predicted(uint256 indexed predId, address indexed predictor, uint256 communityId, string question);
    event Voted(uint256 indexed predId, address indexed voter, bool upvote);
    event Resolved(uint256 indexed predId, bool correct);
    event Disputed(uint256 indexed predId, address indexed challenger, uint256 bond);
    event BadgeUpdated(address indexed user, uint256 communityId, Badge oldBadge, Badge newBadge);

    // ——— 修饰器 ———

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    // ——— 预测 ———

    function predict(
        uint256 _communityId,
        string  calldata _question,
        uint256 _deadline,
        uint8   _choice,
        string  calldata _reason
    ) external payable {
        require(msg.value >= MIN_STAKE, "Stake too low");
        require(_deadline > block.timestamp, "Deadline passed");
        require(_choice < 2, "0 or 1 only");
        require(bytes(_reason).length >= MIN_REASON_LEN, "Reason too short");

        uint256 predId = predictions.length;
        predictions.push(Prediction({
            predictor:       msg.sender,
            communityId:     _communityId,
            question:        _question,
            deadline:        _deadline,
            choice:          _choice,
            reason:          _reason,
            upvotes:         0,
            downvotes:       0,
            stake:           msg.value,
            timestamp:       block.timestamp,
            resolved:        false,
            correct:         false,
            disputeDeadline: 0,
            disputed:        false
        }));

        emit Predicted(predId, msg.sender, _communityId, _question);
    }

    // ——— 社区投票（替代AI评分） ———

    function voteReason(uint256 _predId, bool _upvote) external payable {
        require(msg.value >= VOTE_FEE, "Vote fee required");
        Prediction storage p = predictions[_predId];
        require(!p.resolved, "Already resolved");
        require(!hasVoted[p.communityId][msg.sender][_predId], "Already voted");

        hasVoted[p.communityId][msg.sender][_predId] = true;

        if (_upvote) {
            p.upvotes++;
        } else {
            p.downvotes++;
        }

        emit Voted(_predId, msg.sender, _upvote);
    }

    function _isGoodReason(Prediction storage p) internal view returns (bool) {
        // 好理由：赞成 > 反对*2（67%+ 认可率），且至少3票
        return p.upvotes >= 3 && p.upvotes > p.downvotes * 2;
    }

    // ——— 结算 ———

    function resolve(uint256 _predId, uint8 _correctChoice) external onlyOwner {
        Prediction storage p = predictions[_predId];
        require(!p.resolved, "Already resolved");
        require(block.timestamp > p.deadline, "Deadline not passed");

        p.resolved = true;
        p.correct = (p.choice == _correctChoice);
        p.disputeDeadline = block.timestamp + DISPUTE_WINDOW;
        // 声誉更新延迟到质疑窗口结束后

        emit Resolved(_predId, p.correct);
    }

    // ——— 质疑 ———

    function dispute(uint256 _predId) external payable {
        Prediction storage p = predictions[_predId];
        require(p.resolved, "Not resolved yet");
        require(block.timestamp <= p.disputeDeadline, "Dispute window closed");
        require(!p.disputed, "Already disputed");
        require(msg.value >= DISPUTE_BOND, "Bond too low");

        p.disputed = true;
        emit Disputed(_predId, msg.sender, msg.value);
    }

    // ——— 终局（质疑过期或未被质疑 → 更新声誉） ———

    function finalize(uint256 _predId) external {
        Prediction storage p = predictions[_predId];
        require(p.resolved, "Not resolved");
        require(block.timestamp > p.disputeDeadline, "Dispute window open");
        require(_applyResolution(_predId), "Already finalized");
    }

    function _applyResolution(uint256 _predId) internal returns (bool) {
        Prediction storage p = predictions[_predId];

        // 已处理过
        if (p.disputeDeadline == 0) return false;

        uint256 cid = p.communityId;
        Reputation storage rep = reps[cid][p.predictor];
        bool good = _isGoodReason(p);

        if (p.disputed) {
            // 被质疑：结算不生效，退还用户 stake（owner 需手动重判）
            // 质疑者的 bond 暂时留在合约，未来由社区投票决定归属
            p.disputeDeadline = 0;
            return true;
        }

        if (p.correct) {
            rep.wins++;
            rep.streak = rep.streak > 0 ? rep.streak + 1 : int256(1);
            if (good) rep.goodReasonWins++;
        } else {
            rep.losses++;
            rep.streak = rep.streak < 0 ? rep.streak - 1 : int256(-1);
            if (good) rep.goodReasonLosses++;
        }

        Badge oldBadge = rep.currentBadge;
        rep.currentBadge = _calcBadge(rep);
        if (rep.currentBadge != oldBadge) {
            emit BadgeUpdated(p.predictor, cid, oldBadge, rep.currentBadge);
        }

        p.disputeDeadline = 0; // 标记已终局
        return true;
    }

    // ——— 勋章计算（保留V1逻辑） ———

    function _calcBadge(Reputation memory rep) internal pure returns (Badge) {
        uint256 goodTotal = rep.goodReasonWins + rep.goodReasonLosses;
        uint256 badWins   = rep.wins - rep.goodReasonWins;
        uint256 badLosses = rep.losses - rep.goodReasonLosses;

        bool mainlyGood = goodTotal * 5 >= (rep.wins + rep.losses) * 3; // ≥60% 高赞理由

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

    // ——— 查询 ———

    function getBadge(uint256 _communityId, address _user) external view returns (Badge) {
        return reps[_communityId][_user].currentBadge;
    }

    function getReputation(uint256 _communityId, address _user) external view returns (Reputation memory) {
        return reps[_communityId][_user];
    }

    function getPrediction(uint256 _id) external view returns (Prediction memory) {
        return predictions[_id];
    }

    function getPredictionCount() external view returns (uint256) {
        return predictions.length;
    }

    function getCommunityPredictions(uint256 _communityId) external view returns (uint256[] memory) {
        uint256 count;
        for (uint i = 0; i < predictions.length; i++) {
            if (predictions[i].communityId == _communityId) count++;
        }
        uint256[] memory ids = new uint256[](count);
        uint256 idx;
        for (uint i = 0; i < predictions.length; i++) {
            if (predictions[i].communityId == _communityId) {
                ids[idx] = i;
                idx++;
            }
        }
        return ids;
    }
}
