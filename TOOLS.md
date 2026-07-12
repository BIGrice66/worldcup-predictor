# 工具箱清单

## Claude Code 技能（`.claude/skills/`）

### 文档办公
| 技能 | 用途 |
|------|------|
| **xlsx** | Excel 电子表格创建、编辑、公式、财务模型 |
| **docx** | Word 文档处理 |
| **pdf** | PDF 读取、填写、处理 |
| **pptx** | PowerPoint 演示文稿 |

### 设计视觉
| 技能 | 用途 |
|------|------|
| **canvas-design** | 画布设计、海报、图形 |
| **frontend-design** | 前端 UI 设计与实现 |

### 研究分析
| 技能 | 用途 |
|------|------|
| **aihot** | AI 行业热点监控（调 aihot.virxact.com） |
| **hv-analysis** | 横纵分析法研究报告生成 |

### 网络通讯
| 技能 | 用途 |
|------|------|
| **web-access** | 网页访问与内容抓取 |
| **internal-comms** | 内部通讯文档撰写 |

### 元技能
| 技能 | 用途 |
|------|------|
| **skill-creator** | 手动创建/评估/调优新的 Claude Code 技能 |
| **neat-freak** | 代码目录整理、项目结构规范 |

---

## Claude Code 插件（`.claude/plugins/`）

| 插件 | 版本 | 用途 |
|------|------|------|
| **claude-mem** | 7.2.4 | 记忆压缩系统，自动管理长对话上下文 |
| **pua** | — | 多平台技能包（12 技能 × 9 平台） |
| **superpowers** | 5.1.0 | TDD、调试、协作模式核心技能库 |

---

## 系统 CLI 工具

### 编程运行时
| 工具 | 版本 | 安装方式 |
|------|------|----------|
| **Python** | 3.13.13 | winget |
| **Node.js** | 24.15.0 | winget |
| **npm** | 11.12.1 | 随 Node.js |

### 文档转换
| 工具 | 版本 | 安装方式 |
|------|------|----------|
| **Pandoc** | 3.9.0.2 | winget |

### 音视频
| 工具 | 版本 | 安装方式 |
|------|------|----------|
| **FFmpeg** | 8.1.1 | winget |
| **Sox** | 14.4.2 | 手动 |
| **yt-dlp** | 2026.03.17 | pip |

### 图像
| 工具 | 版本 | 安装方式 |
|------|------|----------|
| **ImageMagick** | 7.1.2 | winget |

### 电子表格
| 工具 | 版本 | 安装方式 |
|------|------|----------|
| **SheetJS xlsx** | 0.18.5 | npm global |

---

## Python 包

| 包 | 版本 | 用途 |
|------|------|------|
| **skill-seekers** | 3.6.0 | 自动将文档/代码仓/PDF 转为 Claude Code 技能 |
| **archivebox** | 0.7.1 | 网页归档存储 |

---

## 目录结构

```
D:\claude workspace\claude1\
├── CLAUDE.md              ← 工作区总规范
├── TOOLS.md               ← 本文件，工具箱清单
├── projects/              ← 开发项目目录（见 projects/CLAUDE.md）
│   ├── CLAUDE.md          ← 项目目录规范
│   ├── solidity-playground/ ← ToldYouSo 链上声誉系统
│   └── 足球预测/          ← 世界杯预测模型
├── knowledge-base/        ← 学习笔记本（区块链/Solidity/Web3）
├── chrome-webaccess/      ← web-access 隔离浏览器启动脚本
│   └── README.md          ← 隔离浏览器使用说明
├── .claude/
│   ├── skills/            ← Claude Code 技能
│   └── plugins/           ← Claude Code 插件
└── 桌面 WebAccess.bat     ← 隔离浏览器一键启动
```
跨会话记忆位置：`C:\Users\张曜原\.claude\projects\D--claude-workspace-claude1\memory\`
