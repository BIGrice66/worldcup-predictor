# Projects

## 目录约定

- 每个项目一个独立子目录，命名用 kebab-case（如 `my-bot/`）
- 每个项目必须有自己的 CLAUDE.md，定义该项目的规范
- 原型/实验性项目加前缀 `exp-`（如 `exp-scraper/`），确认方向后去掉前缀
- 废弃项目移到 `_archived/`，不要直接删除
- 通用脚本放 `_shared/scripts/`，不复制到各项目

## 项目模板

新建项目时至少包含：
- `CLAUDE.md` — 项目说明和规范
- `README.md` — 项目简介
- `src/` — 源代码
