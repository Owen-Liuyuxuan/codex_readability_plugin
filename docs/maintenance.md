# 维护与测试

## 修改哪一处

| 要调整的内容 | 维护位置 |
| --- | --- |
| 安装后的常驻写作规则 | `guidance/reader-first.md` |
| 交付资料整理与复核 | `skills/maintainable-project-handoff/SKILL.md` |
| 手动清理与会话写作约定 | `skills/reader-first-rewrite/SKILL.md` |
| 识别线索与具体改写案例 | `skills/reader-first-rewrite/references/rewrite-examples.md` |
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

插件结构参考 [OpenAI 插件文档](https://developers.openai.com/plugins/build/plugins)，manifest 基础字段遵循 [Agent Plugins schema](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json)。本包采用根目录 `plugin.json` 与 `skills/`，原生插件入口的可用性由目标客户端提供。
