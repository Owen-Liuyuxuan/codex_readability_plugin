---
name: install-readability
description: Install, update, inspect, or roll back the codex-readability package in a Codex environment. Use for setup of this package, including its plugin onboarding and integration with existing user instructions and Skills.
---

# 安装 Codex Readability

将常驻写作原则和两个工作 Skill 接入使用者的 Codex 环境。先明确目标配置目录与现有安装方式，再生成计划、核对差异并应用。用户已经要求安装时，完成检查后按授权执行。

## 找到安装入口

本 Skill 随仓库或原生插件加载时，仓库根目录是本文件向上两级，入口是 `scripts/install.py`。阅读该目录的 `README.md` 和 `docs/installation.md`，按当前系统选择 Python 命令。

若当前 Skill 是用户目录里的独立副本，从目标 Codex 目录的 `readability-plugin/state.json` 中读取 `source`，找到原始 checkout。该目录已移走时，将 `https://github.com/Owen-Liuyuxuan/codex_readability_plugin` 克隆到用户选择的维护位置，再阅读安装说明。仓库访问通过用户现有的 Git 认证完成。

## 选择集成方式

- 从 Git checkout 安装：选择 `--components all`，复制三个 Skill，并合入 `guidance/reader-first.md`。
- 已通过 Codex 原生插件加载 Skills：选择 `--components guidance`，复用插件提供的 Skill。
- 用户仅需要 Skills：选择 `--components skills`。

检查 `CODEX_HOME`、用户 AGENTS.md、用户 Skill 目录及同名 Skill。脚本默认使用 `CODEX_HOME` 或 `~/.codex`，Skill 默认位于 `~/.agents/skills`；旧安装的同名 Skill 可能位于 `~/.codex/skills`。根据实际发现位置设置 `--skills-dir`，核对重复副本。

阅读现有指令，判断写作偏好、项目特例和本包规则是否相容。普通追加规则、与已有规则整合、替换用户自定义 Skill 分别处理。内容冲突由 Agent 结合用户意图提出具体合并结果；涉及用户尚未决定的取舍时询问该取舍。

## 生成并执行计划

使用安装文档中的命令生成 JSON 计划，查看目标路径、`keep/write` 项和现有内容差异。在当前配置里已经有等效规则时，向用户说明重复处，再按选择保留现有配置、只装 Skills，或先手工整合。

同名 Skill 不同时，先阅读并比较。优先合并有用定制；需要用包内版本替换时，针对具体名称设置 `--replace-skill`，重新生成计划。安装器会备份原件。符号链接、Windows junction 和已修改的受管指令按安装文档处理。

按已核对的计划执行 `apply`，运行 `status`，阅读实际生成的 AGENTS 区块与 Skill 元数据。确认 `reader-first-rewrite` 保持 `allow_implicit_invocation: false`。向用户说明新会话中的发现/调用方法、实际文件路径和备份位置。

## 更新与恢复

更新时先检查 checkout 的 Git 状态，处理本地修改，再获取所选版本，重新执行 plan/apply。已修改的安装文件需要先合并。仅安装原则的环境更新插件 Skills 后，再单独更新原则。

恢复时读取安装回执，按安装文档执行 `rollback`。用户在安装后修改过的目标先比较当前内容与备份，再选择保留哪些内容。个人配置、认证和运行状态继续由原环境维护。
