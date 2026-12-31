---
name: maintainable-project-handoff
description: Write or review READMEs, architecture guides, runbooks, experiment reports, UI copy, Agent Skills and maintainable frontend code. Also use for lesson plans, labs and interactive tutorials. Select the guide for the intended reader.
---

# 按读者的任务写文档

先试着用一两句话回答读者最想问的事。比如，同事问“导出的文件里怎么没有我刚改的代码？”你大概会说“这里用的是 `git archive HEAD`，它读的是当前提交。先提交你要带走的改动，再导出一次。”这两句就可以写进排错指南。

同一件事写进发布步骤，顺序就变了。把“提交要发布的改动”放在导出命令前面，读者就有机会一次做对。

## 这次要写什么

动笔或审稿前，先读与手头这部分对应的指南。一份网页既讲架构又教人安装，就在写到安装时再读操作指南。

| 读者想做的事 | 打开这份指南 |
| --- | --- |
| 了解项目、读源码、选择运行方式 | [README 与架构](references/engineering.md) |
| 比较实验结果、判断数据能说明什么 | [实验与测试报告](references/experiments.md) |
| 安装、发布、复现、排错，或在界面上完成操作 | [操作说明与界面](references/operations.md) |
| 维护 Skill、接口说明或手写前端源码 | [给接手的开发者](references/maintenance.md) |
| 跟着讲义、实验课或互动教程学会一项本领 | [教学设计与试读](references/lesson-design.md) |

写中文初稿或改稿时，读一读[中文改稿示例](references/chinese.md)。遇到一个词怎么翻都别扭，先看看它在这里指什么。

## 写完以后，换个位置读一遍

做完一长串开发和测试，先重读用户最初的要求和后来补充的意见。合上工作记录，只看交付物。读者从哪里开始？读到哪一句，需要知道只有你在调试时才见过的事？

先找出读者会卡住的地方，再对照实现检查事实。完整交付或请人审稿时，读[试读与核实](references/review.md)。补一个漏掉的参数，改那一行就够了。要是读者连为什么走这一步都不清楚，把前因后果放回同一段，连着上下文再读一次。
