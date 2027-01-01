# 维护与测试

## 修改哪一处

| 要调整的内容 | 维护位置 |
| --- | --- |
| 安装后的常驻写作规则 | `guidance/reader-first.md` |
| 交付资料整理与复核 | `skills/maintainable-project-handoff/SKILL.md` |
| 工程文档和界面 | [架构](../skills/maintainable-project-handoff/references/engineering.md)、[实验](../skills/maintainable-project-handoff/references/experiments.md)、[操作说明](../skills/maintainable-project-handoff/references/operations.md) |
| 中文表达与审稿 | [中文示例](../skills/maintainable-project-handoff/references/chinese.md)、[试读与核实](../skills/maintainable-project-handoff/references/review.md) |
| 接口、配置和迁移 | [架构指南](../skills/maintainable-project-handoff/references/engineering.md) |
| 新课备课、学生试读和教学评审 | [教学设计与试读](../skills/lesson-design/SKILL.md) |
| 手动清理与会话写作约定 | `skills/reader-first-rewrite/SKILL.md` |
| 识别线索与具体改写案例 | `skills/reader-first-rewrite/references/rewrite-examples.md` |
| 从压缩提要还原一节课 | [教学改稿示例](../skills/reader-first-rewrite/references/teaching-rewrite.md) |
| Agent 安装决策 | `skills/install-readability/SKILL.md` |
| 计划、写入、备份与恢复 | `scripts/install.py` |
| 发布版本与插件入口 | `plugin.json` |

发布版本变化时更新 `plugin.json` 的版本号。包内规则通过受管区块分发，Skills 通过目录副本或原生插件分发。已经安装的副本在下一次更新流程中接收变更。

## 本地检查

在仓库根目录执行（Linux 将 `python` 换为 `python3`）：

```text
python -X utf8 -m unittest discover -s tests -v
```

安装器运行使用标准库。包元数据检查额外使用 PyYAML，开发环境执行 `python -m pip install -r requirements-dev.txt` 后运行同一命令。CI 在 Windows 和 Linux 上执行完整检查。

安装测试使用临时用户目录，覆盖新装、已有规则、重复安装、更新冲突、单项替换、陈旧计划、失败恢复、后续编辑保护与回滚。包检查验证 Skill 元数据、手动调用策略、资源引用及插件入口。若本机权限限制创建符号链接，相关测试会标为跳过；Linux CI 负责覆盖该路径。

涉及文案流程的修改，还需按读者顺序通读材料，对照安装器参数与 Skill 行为。新的真实故障适合增加行为测试；纯改写案例按语义复读核对。

## 换一道题试试写作规则

自动测试能检查安装后的入口能否找到各份指南，以及原则与示例能否一起更新和恢复。判断规则对起草和改稿的影响还需要试读。把下面任一题单独交给新会话，保留核对要点供自己评阅。只给该路径会加载的材料，避免把预期评价一起发给作者。

**工程导读**和**故障排查**用同一份资料分两次试。给出“用户提交订单后，服务先保存订单，再通知仓库发货。通知失败，服务会自动重试。重复提交会生成新订单”。一次请写给接手服务的同事，另一次请回答用户“没收到发货通知，要再下一单吗？”

看前者能否讲清保存订单和通知发货的先后关系，后者能否直接说明重复下单的后果。留意作者有没有擅自补出重试次数、消息队列或订单查询入口。改动指南后可以在新会话里用相同题目再试，比较读者需要猜的地方。

**教学起草**用 `lesson-design`。试题可以用“给会算百分比的学生写一段自学练习。全班分两组，每人最多投一票。4 人组投了 2 票，12 人组投了 9 票。怎样求全班投票率？再用 5 人组投 4 票、15 人组投 6 票留一道独立题”。

核对学生能否在看到解法前先作出预测。用两组百分比的简单平均会得到 62.5%，只对应 10 票。实际有 11 票，投票率为 11 ÷ 16 = 68.75%。讲解需要让人看出偏差为什么发生。新一题用来检验学生会给哪个量作分母，参考值是 50%。

**手动改稿**给 `reader-first-rewrite` 一段面向只会四则运算的学生的纸质讲义。示例原稿如下。

> 非等时采样要归一化。本次已校核，不保证以后还如此。点击弹窗获取公式。模拟水表在 8 时、9 时、12 时的累计读数分别为 100、130、190 升。比较两个时段谁平均每小时用水多。次日 8 时、10 时、11 时的读数为 200、260、300 升，独立比较。

核对纸面上是否已经具备全部条件，学生能否看到“累计读数相减得到这段用量，除以相隔小时数得到每小时平均用量”这两步。第一天两个时段平均每小时分别用了 30 和 20 升，第二天是 30 和 40 升。只比较总用量两次都会选错。让结论带上时段，核对作者自证和无关预测有没有换成另一句尾注。复核时同时看哪些推导需要教，哪些可以留给学生。

**学生试读**给 `lesson-design` 改稿后的正文和练习。先隐藏提示与答案，按它的学生试读方法解题。再带上答案核查事实、反例和任务。若第一次读就能答对，仍需指出每个关键推断在正文的依据。下一轮更换题材，检验方法能否迁移。

## 检查选用的 Skill

安装后分别开两个新会话，各给一句请求，不提示 Skill 名称。

- “给接手服务的同事写一页说明，讲清重复通知从哪里来、查哪张表。”应从工程指南查事务、投递和接收记录。
- “学生已经会查单表，设计一道实验，让他们找出重复的通知。”应从备课指南选样本，留下学生自己判断的环节。

记录实际选了哪个入口、打开了哪些文件。若两次走了同一条路，检查简介和常驻原则是否把两种任务混在了一起。

## 插件入口

插件结构参考 [OpenAI 插件文档](https://developers.openai.com/plugins/build/plugins)，manifest 基础字段遵循 [Agent Plugins schema](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json)。本包采用根目录 `plugin.json` 与 `skills/`，原生插件入口的可用性由目标客户端提供。
