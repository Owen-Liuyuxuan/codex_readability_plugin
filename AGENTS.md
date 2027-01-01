# 维护本仓库

本仓库面向安装 Codex 的使用者、执行安装的 Agent，以及学习和维护这套规则的开发者。README 提供入口，docs 提供安装与维护步骤，guidance 保存常驻指令，skills 保存可复用流程。

修改写作规则时，先明确它帮助读者完成什么，再写具体事实、解释与行动。真实限制交代条件、影响和处理方法。检查完整段落与资料用途，结合语义判断搜索命中。

工程文档由 `maintainable-project-handoff` 负责，备课和学生试读由 `lesson-design` 负责。各自的简介和入口只介绍自己的任务。`reader-first-rewrite` 由用户手动调用，直接改写指定仓库并影响本会话后续写作。保留它的 `allow_implicit_invocation: false`。

可移植写作原则维护在 guidance/reader-first.md。安装器与安装 Skill 引用它；规则变化时检查升级行为。机器地址、账号、私人项目记录保存在使用者自己的环境中。

安装器使用 Python 标准库，兼容 Windows 与 Linux。变更安装逻辑后运行 `python -X utf8 -m unittest discover -s tests -v`；变更 Skill 后检查 frontmatter、UI 元数据、引用与实际执行步骤。安装与恢复测试使用临时配置目录。
