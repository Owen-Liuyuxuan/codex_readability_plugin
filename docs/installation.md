# 安装、更新与恢复

2.0 将备课和学生试读移到独立的 `lesson-design`。从 1.x 升级时，完整安装会更新工程 Skill 并新增教学 Skill。原生插件用户先更新插件，再更新常驻原则。升级后在新会话中检查两个入口。项目里手写的备课指令需要改用 `$lesson-design`。

操作在使用 Codex 的那台机器上进行。准备 Git、Python 3.10+ 和仓库读取权限；由当前用户执行，安装目标是该用户的 Codex 配置与 Skill 目录。

## Agent 先检查什么

1. 读取当前用户指令和相关项目指令，确认现有写作规则、特例及用户希望采用的内容。
2. 确认 `CODEX_HOME`。设置了该变量时以它为配置目录，否则使用 `~/.codex`。
3. 检查 `~/.agents/skills` 和已有的 Codex Skill 目录。旧环境可能使用 `~/.codex/skills`；发现同名副本时，先比较内容并选定一个位置。
4. 根据下表选择组件，读取 [安装 Skill](../skills/install-readability/SKILL.md)，执行计划并比较目标内容。

| 模式 | 合入用户 AGENTS.md | 复制 Skills | 适用环境 |
| --- | --- | --- | --- |
| `all`，默认 | 是 | 四个 | 从 Git checkout 完整安装 |
| `skills` | 保留现状 | 四个 | 已有合适常驻规则，只需要工作流程 |
| `guidance` | 是 | 复用已加载的 Skills | 原生插件已提供四个 Skill |

写作规则已有等效内容时，Agent 应结合原文整理集成方式。脚本检查文件状态和路径，语义取舍由 Agent 与使用者确定。

## 从 Git checkout 安装

选择一个长期保留源码的目录。以下命令在该目录的终端执行；如果本仓库已克隆，直接进入已有 checkout。

Windows PowerShell：

```powershell
git clone https://github.com/Owen-Liuyuxuan/codex_readability_plugin.git
Set-Location codex_readability_plugin
New-Item -ItemType Directory -Force .local | Out-Null
python -X utf8 scripts/install.py plan --output .local/install-plan.json
Get-Content -Raw .local/install-plan.json
```

Linux Bash：

```bash
git clone https://github.com/Owen-Liuyuxuan/codex_readability_plugin.git
cd codex_readability_plugin
mkdir -p .local
python3 -X utf8 scripts/install.py plan --output .local/install-plan.json
cat .local/install-plan.json
```

默认配置目录是 `CODEX_HOME` 或 `~/.codex`，首次安装的 Skill 目标是 `~/.agents/skills`。升级时沿用回执记录的 Skill 目录。自定义位置通过 `plan --codex-home <配置目录> --skills-dir <Skill目录>` 传入，路径包含空格时加引号。尖括号参数由 Agent 换成检查得到的绝对路径。

`plan` 只写指定的 JSON 计划文件，列出 source、目标目录、内容指纹以及每项 `keep/write`。Agent 应阅读将要合入的原则和同名文件差异，确认规则相容。计划生成后，源码、目标或回执有变化时，`apply` 会要求重新计划。

确认计划后，在同一 checkout 执行：

Windows PowerShell：

```powershell
python -X utf8 scripts/install.py apply --plan .local/install-plan.json
python -X utf8 scripts/install.py status
```

Linux Bash：

```bash
python3 -X utf8 scripts/install.py apply --plan .local/install-plan.json
python3 -X utf8 scripts/install.py status
```

`status` 和 `rollback` 接受 `--codex-home`，自定义配置目录时使用安装计划中的同一路径。Python 在 Windows 上名为 `py` 时，将上文 `python` 换成 `py -3`。

## 变更与备份位置

| 路径 | 内容与维护方式 |
| --- | --- |
| `<配置目录>/AGENTS.md` | 追加或更新 `codex-readability:begin/end` 标记之间的原则，区块以外的字节保留 |
| `<Skill目录>/<名称>/` | 包内四个 Skill 的副本；相同的既有内容直接复用 |
| `<配置目录>/readability-plugin/state.json` | 已管理目标的指纹、源码位置、版本及最近一次变更编号 |
| `<配置目录>/readability-plugin/backups/<编号>/` | 变更前快照、`installed/` 中的安装完成快照及 `transaction.json` |

已有 `AGENTS.md` 须为 UTF-8，支持 BOM 与 CRLF。脚本只处理表中的目标；原有模型、认证、工具、权限和其他配置继续沿用。安装后的常驻原则在 Codex 加载用户指令时生效；新开会话核对 Skill 发现情况。

这些持久规则和流程可以迁移到另一台机器。安装位置与私有文件快照属于各机器的本地状态，备份目录按配置文件的敏感程度保管。

## 同名与定制冲突

| 情况 | Agent 的处理 |
| --- | --- |
| 相同的既有 Skill | 复用，恢复时保留该目录 |
| 不同的既有 Skill | 阅读差异，合并有用定制或决定采用包内版本 |
| 已管理 Skill 被用户修改 | 先整理定制与新版本差异，再计划更新 |
| AGENTS.md 安装后有编辑 | 比较整个文件与当前规则；保持用户修改，选择只更新 Skills 或手工合入新原则 |
| 同名 Skill 位于另一发现目录 | 选定现有目录，或先整理重复副本，再生成计划 |
| 目标或路径祖先是 symlink / junction | 保留链接结构，由 Agent 手工集成，或选择普通目录 |

对于已决定采用包内版本的单个 Skill，在原 `plan` 命令上追加 `--replace-skill reader-first-rewrite`（按实际名称填写），生成新计划后应用。该选项针对一个名称，原目录仍会保存快照。用户自定义流程需要合并时，先把合并结果整理到受维护的源码位置，再生成计划。

受管 AGENTS.md 的检查覆盖整个文件，因此追加个人指令也会触发合并提示。手工维护可以保留回执作对照，`status` 会显示 `edited-or-missing`；后续自动更新或恢复前需先整理差异。

## 更新

在源码 checkout 检查 `git status`，处理本地定制后执行 `git pull --ff-only`，重新运行 plan/apply/status。重复应用相同内容返回 `already-current`。回执继续记录首次选择的 Skill 目录。

原生插件安装使用客户端提供的更新入口更新 Skills，然后从更新后的插件目录以 `--components guidance` 计划原则变更。原生插件 setup 需要 Agent 执行 [安装 Skill](../skills/install-readability/SKILL.md)。插件加载提供 Skills，用户 AGENTS.md 提供常驻原则。

## 恢复最近一次变更

在安装 checkout 执行，Windows 使用：

```powershell
python -X utf8 scripts/install.py rollback
```

Linux 使用：

```bash
python3 -X utf8 scripts/install.py rollback
```

恢复前会检查本次涉及的所有目标与快照。目标保持安装完成时的内容时，恢复其原件，删除本次新建的目标，并退回上一份回执。连续执行可以逐次退回早先更新；初次安装恢复后，快照仍保留在本地。

安装后编辑过的目标会先要求合并，避免覆盖后续工作。Agent 应另存当前修改，对比变更前快照和 `installed/` 快照。若继续使用脚本恢复，先将对应 `installed/<序号>` 还原到目标，运行 rollback，再合回需要保留的修改。序号对应 `transaction.json` 中 `changes` 数组的索引，从 0 开始。复用的既有 Skill 始终由原环境维护。

## 安装异常

普通写入异常会用快照恢复已开始变更的目标。错误信息指出恢复需要人工继续时，Agent 从对应 `transaction.json` 的 `changes`、编号快照及目标路径核对恢复内容。

进程被终止或机器断电时，可能留下 `install.lock` 和状态为 `prepared` 的事务。确认安装进程已经结束，保留当前文件副本，按该事务快照整理目标与回执，再移除锁并重新计划。锁中的 PID、事务文件和回执可辅助判断。文件系统写入故障期间应先恢复可写状态，再继续安装。
