# WebAccess 隔离浏览器

给 web-access skill 用的独立 Edge 浏览器 Profile，和主 Profile 物理隔离。

## 使用方式

1. 双击桌面 `WebAccess.bat`
2. 弹出空白 Edge 窗口，保持打开
3. 在 Claude Code 里说上网需求，web-access 自动操控此浏览器
4. 用完关掉 Edge 窗口

## 技术细节

- Profile 数据：`C:\webaccess-profile\`
- CDP 调试端口：9222
- CDP Proxy：localhost:3456
- 浏览器：Edge（Chromium，CDP 兼容）
- 纯英文路径：Chromium 引擎不支持中文路径

## 安全

- 主 Profile 数据物理隔离，攻击者即使完全控制隔离 Edge 也拿不到主 Profile 的密码/书签/历史
- 注意：Win11 上 Edge 可能仍显示微软账号头像（SSO），但数据不互通
