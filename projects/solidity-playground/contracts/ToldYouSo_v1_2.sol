// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

/// @title ToldYouSo V1.2 — 虎扑式链上判断力等级系统
/// @notice 多社区 · XP升级 · 加权投票 · 灵魂绑定NFT · 中国大陆合规
contract ToldYouSo {
    address public owner;

    // ——— 常量 ———
    uint256 public constant MIN_STAKE      = 0.1 ether;
    uint256 public constant MIN_REASON_LEN = 20;
    uint256 public constant INACTIVE_DAYS  = 30 days;

    // 等级 → 每日预测上限
    function dailyLimit(uint8 _lv) internal pure returns (uint8) {
        if (_lv >= 5) return type(uint8).max; // 无限
        if (_lv == 4) return 20;
        if (_lv == 3) return 10;
        if (_lv == 2) return 5;
        return 3; // Lv1
    }

    // 等级 → 投票权重
    function voteWeight(uint8 _lv) internal pure returns (uint8) {
        // 1x, 2x, 3x, 5x, 8x, 13x (类斐波那契)
        uint8[6] memory weights = [1, 2, 3, 5, 8, 13];
        return _lv > 0 && _lv <= 6 ? weights[_lv - 1] : 1;
    }

    // 等级 → XP门槛
    function xpForLevel(uint8 _lv) internal pure returns (uint256) {
        if (_lv <= 1) return 0;
        if (_lv == 2) return 500;
        if (_lv == 3) return 1500;
        if (_lv == 4) return 5000;
        if (_lv == 5) return 15000;
        return 50000; // Lv6
    }

    // ——— 结构体 ———
    struct Prediction {
        address predictor;
        uint256 communityId;
        string  question;
        uint256 deadline;
        uint8   choice;
        string  reason;
        uint256 stake;
        uint256 timestamp;
        bool    resolved;
        bool    correct;
        bool    goodReason;
        uint256 upvotes;
        uint256 downvotes;
        uint256 participantCount;
    }

    struct User {
        uint256 xp;
        uint256 predictionsToday;
        uint256 lastPredDay;   // 上次预测的日期(天)
        uint256 lastActive;
        uint256 totalWon;      // 锁定的 MON
        string  customURI;     // Lv5+ 自定义勋章
    }

    struct Community {
        string  name;
        address admin;
        bool    active;
    }

    // ——— 存储 ———
    Prediction[] public predictions;
    mapping(uint256 => Community) public communities;
    uint256 public communityCount;

    // communityId → user → data
    mapping(uint256 => mapping(address => bool)) public voted; // predId → voter → done
    mapping(uint256 => mapping(address => User)) public users;

    // ——— 事件 ———
    event CommunityRegistered(uint256 id, string name, address admin);
    event Predicted(uint256 indexed predId, address indexed predictor, uint256 communityId);
    event Voted(uint256 indexed predId, address voter, bool upvote);
    event Resolved(uint256 indexed predId, bool correct, bool goodReason);
    event LevelUp(address indexed user, uint256 communityId, uint8 newLevel);

    modifier onlyOwner() { require(msg.sender == owner, "Only owner"); _; }
    modifier onlyAdmin(uint256 _cid) {
        require(communities[_cid].admin == msg.sender, "Only admin");
        _;
    }

    constructor() { owner = msg.sender; }

    // ——— 社区管理 ———
    function registerCommunity(string calldata _name, address _admin) external onlyOwner {
        communityCount++;
        communities[communityCount] = Community(_name, _admin, true);
        emit CommunityRegistered(communityCount, _name, _admin);
    }

    function setAdmin(uint256 _cid, address _admin) external onlyOwner {
        communities[_cid].admin = _admin;
    }

    // ——— 每日限制 ———
    function _checkDailyLimit(uint256 _cid, address _user) internal {
        User storage u = users[_cid][_user];
        uint256 today = block.timestamp / 1 days;
        if (u.lastPredDay != today) {
            u.predictionsToday = 0;
            u.lastPredDay = today;
        }
        u.predictionsToday++;
        uint8 lv = getLevel(_cid, _user);
        require(u.predictionsToday <= dailyLimit(lv), "Daily limit reached");
    }

    // ——— 预测 ———
    function predict(
        uint256 _communityId,
        string  calldata _question,
        uint256 _deadline,
        uint8   _choice,
        string  calldata _reason
    ) external payable {
        require(communities[_communityId].active, "Community not found");
        require(msg.value >= MIN_STAKE, "Stake too low");
        require(_deadline > block.timestamp, "Deadline passed");
        require(_choice < 2, "0 or 1");
        require(bytes(_reason).length >= MIN_REASON_LEN, "Reason too short");

        _applyDecay(_communityId, msg.sender);
        _checkDailyLimit(_communityId, msg.sender);

        predictions.push();
        uint256 predId = predictions.length - 1;
        Prediction storage p = predictions[predId];
        p.predictor = msg.sender;
        p.communityId = _communityId;
        p.question = _question;
        p.deadline = _deadline;
        p.choice = _choice;
        p.reason = _reason;
        p.stake = msg.value;
        p.timestamp = block.timestamp;

        users[_communityId][msg.sender].lastActive = block.timestamp;

        emit Predicted(predId, msg.sender, _communityId);
    }

    // ——— 加权投票 ———
    function voteReason(uint256 _predId, bool _upvote) external {
        Prediction storage p = predictions[_predId];
        require(!p.resolved, "Already resolved");
        require(!voted[_predId][msg.sender], "Already voted");

        uint8 lv = getLevel(p.communityId, msg.sender);
        uint8 w = voteWeight(lv);
        voted[_predId][msg.sender] = true;

        if (_upvote) p.upvotes += w;
        else         p.downvotes += w;

        // 给预测发起者 +5 XP/票
        _addXP(p.communityId, p.predictor, 5);

        emit Voted(_predId, msg.sender, _upvote);
    }

    // ——— 结算 (社区管理员) ———
    function resolve(uint256 _predId, uint8 _correctChoice, bool _goodReason) external {
        Prediction storage p = predictions[_predId];
        require(!p.resolved, "Already resolved");
        require(block.timestamp > p.deadline, "Deadline not passed");
        require(communities[p.communityId].admin == msg.sender, "Only admin");

        p.resolved = true;
        p.correct = (p.choice == _correctChoice);
        p.goodReason = _goodReason;

        _awardXP(_predId);
        emit Resolved(_predId, p.correct, _goodReason);
    }

    // ——— XP 结算 ———
    function _awardXP(uint256 _predId) internal {
        Prediction storage p = predictions[_predId];
        address pred = p.predictor;
        uint256 cid = p.communityId;
        uint256 xp;

        if (p.correct && p.goodReason)       xp = 100;
        else if (p.correct && !p.goodReason)  xp = 30;
        else if (!p.correct && p.goodReason)  xp = 20;
        // else: wrong + bad reason = 0 XP

        // 参与奖励：发起者 +2 XP/人
        xp += p.participantCount * 2;

        _addXP(cid, pred, xp);
        users[cid][pred].lastActive = block.timestamp;
    }

    function _addXP(uint256 _cid, address _user, uint256 _amount) internal {
        uint8 oldLv = getLevel(_cid, _user);
        users[_cid][_user].xp += _amount;
        uint8 newLv = getLevel(_cid, _user);
        if (newLv > oldLv) {
            emit LevelUp(_user, _cid, newLv);
        }
    }

    // ——— 段位衰减 ———
    function _applyDecay(uint256 _cid, address _user) internal {
        User storage u = users[_cid][_user];
        if (u.lastActive == 0) return;
        uint256 elapsed = block.timestamp - u.lastActive;
        if (elapsed <= INACTIVE_DAYS) return;

        uint256 daysInactive = (elapsed - INACTIVE_DAYS) / 1 days;
        for (uint i = 0; i < daysInactive && i < 100; i++) {
            u.xp = (u.xp * 90) / 100; // -10%/day
        }
        u.lastActive = block.timestamp;
    }

    // ——— 等级查询 ———
    function getLevel(uint256 _cid, address _user) public view returns (uint8) {
        uint256 xp = users[_cid][_user].xp;
        if (xp >= 50000) return 6;
        if (xp >= 15000) return 5;
        if (xp >= 5000)  return 4;
        if (xp >= 1500)  return 3;
        if (xp >= 500)   return 2;
        return 1;
    }

    function levelName(uint8 _lv) public pure returns (string memory) {
        if (_lv == 6) return unicode"传奇";
        if (_lv == 5) return unicode"大师";
        if (_lv == 4) return unicode"专家";
        if (_lv == 3) return unicode"资深";
        if (_lv == 2) return unicode"活跃";
        return unicode"新秀";
    }

    // ——— 灵魂绑定资产 ———
    function setCustomURI(uint256 _cid, string calldata _uri) external {
        require(getLevel(_cid, msg.sender) >= 5, "Lv5+ only");
        users[_cid][msg.sender].customURI = _uri;
    }

    function getNFTData(uint256 _cid, address _user)
        external view returns (uint8 level, uint256 totalWon, string memory uri)
    {
        User storage u = users[_cid][_user];
        level = getLevel(_cid, _user);
        totalWon = u.totalWon;
        uri = bytes(u.customURI).length > 0 ? u.customURI : _defaultURI(level);
    }

    function _defaultURI(uint8 _lv) internal pure returns (string memory) {
        if (_lv == 6) return "ipfs://legend";
        if (_lv == 5) return "ipfs://master";
        if (_lv == 4) return "ipfs://expert";
        if (_lv == 3) return "ipfs://senior";
        if (_lv == 2) return "ipfs://active";
        return "ipfs://rookie";
    }

    // ——— 查询 ———
    function getUser(uint256 _cid, address _user) external view returns (User memory) {
        return users[_cid][_user];
    }

    function getPrediction(uint256 _id) external view returns (
        address pred, uint256 cid, string memory q, uint256 dl,
        uint8 ch, string memory r, uint256 s, uint256 ts,
        bool resolved, bool correct, bool good,
        uint256 ups, uint256 downs, uint256 pc
    ) {
        Prediction storage p = predictions[_id];
        return (p.predictor, p.communityId, p.question, p.deadline,
                p.choice, p.reason, p.stake, p.timestamp,
                p.resolved, p.correct, p.goodReason,
                p.upvotes, p.downvotes, p.participantCount);
    }

    function getPredictionCount() external view returns (uint256) {
        return predictions.length;
    }

    /// @notice AI admin 用：返回已过截止时间但未结算的预测ID列表
    function getPendingResolutions() external view returns (uint256[] memory) {
        uint256 count;
        for (uint i = 0; i < predictions.length; i++) {
            if (!predictions[i].resolved && block.timestamp > predictions[i].deadline) {
                count++;
            }
        }
        uint256[] memory ids = new uint256[](count);
        uint256 idx;
        for (uint i = 0; i < predictions.length; i++) {
            if (!predictions[i].resolved && block.timestamp > predictions[i].deadline) {
                ids[idx] = i;
                idx++;
            }
        }
        return ids;
    }
}
