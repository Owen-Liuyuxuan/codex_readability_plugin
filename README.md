# Codex Readability

Codex Readability 帮你把项目写给下一位要用它的人。写架构页时，带同事顺着一次请求找到处理它的代码。写排错指南时，告诉用户刚才的操作有没有成功、接下来该查哪里。备课时，再换到学生的位置，看看他们能不能凭前面的例子独立做题。

## 交给 Agent 安装

在准备使用的 Codex 环境中发送：

> 请从 https://github.com/Owen-Liuyuxuan/codex_readability_plugin 安装 Codex Readability。阅读 README 和 skills/install-readability/SKILL.md，检查我的 Codex 指令与 Skill 目录，选择合适的集成方式，生成并核对安装计划，备份后应用。保留已有定制，遇到内容冲突时给出具体合并建议。最后检查安装结果，告诉我如何调用和恢复。

Agent 需要仓库读取权限、Git 和 Python 3.10+。安装脚本使用 Python 标准库，适用于 Windows 和 Linux。Python 在 Windows 上可使用 `python` 或 `py -3`，在 Linux 上通常使用 `python3`。

安装先检查同名 Skill 和已有指令，再把写作原则放入用户 `AGENTS.md` 的独立区块，并复制 Skills。变更前保存快照；已改动的受管文件会提示合并。执行端、目录选择、更新与恢复方法见 [安装指南](docs/installation.md)。

## 装好以后怎么用

| 组成 | 何时使用 | 作用 |
| --- | --- | --- |
| [常驻原则](guidance/reader-first.md) | Codex 加载用户指令时 | 按读者的需要组织说明，交代结果的适用范围 |
| `maintainable-project-handoff` | 写工程文档、界面提示和 Skill | 讲清系统怎样运行，试读后核对源码和操作步骤 |
| `lesson-design` | 备课、编写实验或试读讲义 | 从学生要独立做的题倒推例子，逐题查找漏讲的步骤 |
| `reader-first-rewrite` | 用户手动调用 | 直接重写指定仓库中的套话、视角问题和过度压缩的教学内容，并在本会话中沿用读者视角 |
| `install-readability` | 安装、更新、检查或恢复本包时 | 引导 Agent 检查环境并执行安装流程 |

### 给接手项目的同事写一份架构说明

```text
用 $maintainable-project-handoff 写一份中文架构说明。新同事想知道付款后
商户怎样收到通知，什么情况下会收到两次。请带他找到相关代码和测试。
```

可以先看[架构指南](skills/maintainable-project-handoff/references/engineering.md)里的订单通知和本地日志工具示例，再对照[中文改稿示例](skills/maintainable-project-handoff/references/chinese.md)，看看怎样把“高可靠”讲成读者能核实的具体行为。

### 写给学生的材料

从 2.0 起，备课和学生试读直接用 `$lesson-design`。如果你在项目指令或常用提示里写过“用 `$maintainable-project-handoff` 备课”，升级后把那一处换成新名字。

要从头设计一讲，可以这样交代学生的基础和目标。

```text
用 $lesson-design 给会写简单查询、还没设计过表的同学写一节实验课。
让他们学会判断哪些列能共同标识一份文件。保留一次自己选列的机会。
```

已有讲义读起来像技术提要时，可以要求直接改稿。

```text
用 $reader-first-rewrite 重写本仓库给学生看的讲义和练习说明。
按第一次阅读的顺序试做，补上读者需要猜的步骤，保留独立题要考的判断。
```

参看[数据库实验课的改稿分析](docs/writing-principles.md)、[备课与试读方法](skills/lesson-design/SKILL.md)和[改稿前后示例](skills/reader-first-rewrite/references/teaching-rewrite.md)。

### 清理仓库与复核交付

手动清理仓库时可以限定要改的材料。

```text
用 $reader-first-rewrite 清理当前仓库的 README、docs 和界面说明。
阅读上下文后直接重写，保留真实条件、科学结论和可执行步骤。
```

复核交付时可以同时检查使用说明和开发文档。

```text
用 $maintainable-project-handoff 检查这个项目的使用说明与开发文档，
按使用者和后续维护者的操作路径整理，并核对示例与实现。
```

安装后开启新会话，检查 Skill 列表或用 `$` 选择 Skill。手动重写 Skill 设置了 `allow_implicit_invocation: false`；日常写作原则由用户指令持续提供。项目内更具体的指令仍按 Codex 的指令层级参与执行。

## 学习与维护

从 [写作原则与改写方法](docs/writing-principles.md) 理解如何判断和重写，再按任务选择相应的 Skill。可复用的长期经验存放在本仓库的 `guidance/` 与 `skills/`，安装后分别进入用户指令和 Skill 目录。

本仓库也提供标准 `plugin.json`，供支持该格式的 Codex 插件入口使用。通过插件加载 Skills 时，运行 setup 中的安装 Skill，以 `guidance` 模式合入常驻原则。具体入口随客户端提供的插件功能而定，Git checkout 安装可直接使用上面的 Agent 提示词。包结构依据 [OpenAI 插件文档](https://developers.openai.com/plugins/build/plugins)。

开发与测试方法见 [维护指南](docs/maintenance.md)。
