# analog-bench-audit

[English](README.md) · [日本語](README.ja.md) · [Français](README.fr.md)

一个可移植的 Agent Skill，**每次审计一道模拟电路设计 benchmark 题目**。它检查题意是否清楚、给定材料是否足以作答、参考答案是否正确，以及评分规则能否公平判分。它不评阅答卷，也不评价整个 benchmark。

## 快速开始

1. 将整个 [`skills/analog-bench-audit/`](skills/analog-bench-audit/) 复制到所用工具支持的技能目录，保留 `SKILL.md` 和 `references/` 的相对位置。
2. 对 Agent 说：「用 `analog-bench-audit` 审计 `./items/ota-001`。」也可以不提供目录，直接提交标注好用途的一道题的材料。

如果工具不支持 Skill，把[独立审计提示词](skills/analog-bench-audit/references/audit-item.md)和一道题的材料一起交给模型即可。两种方式使用同一份评分规则，仓库不附带运行时或模拟器。

## 要提供什么

- 考生看到的**原始题干**。
- **考生可见文件**，没有附件则明确说明。仅供审计的材料要单独标注。
- **参考答案（golden answer）**，以及用于佐证的推导、网表或运行结果。
- **答卷评分规则（rubric）**。它是被审计的对象，不是给题目质量打分的规则。

不强制使用固定的题目格式。已有文件清单或明确标注文件用途和可见性，就能帮助审计者判断考生实际拿到了什么。只提供模型服务方获准处理的材料。

## 审题时需要真的做一遍或跑测试吗？

**不必。先做只读审查，再核验会影响结论的关键主张。** 分析题可以独立推导，不一定要仿真。涉及仿真或工具指标时，如果现有日志覆盖了同一指标和条件，通常可以直接引用。否则，指出需要的最小测试，例如在指定负载下测量相位裕度。只有用户明确授权且运行环境可信时才执行。Skill 不自带模拟器，也不会自动执行题目里的命令。

## 会得到什么

[版本化评分规则](skills/analog-bench-audit/references/audit-item.md)包含十个检查项：题意与规格（20 分）、输入与可复现性（20 分）、参考答案（25 分）、答卷评分规则（25 分）、公平性（10 分）。报告逐项引用证据并给出修改建议。有未核验项时不报总分，而不是给该项记零。发布状态单独判断：已确认阻断问题为 `needs_revision`；没有已确认的阻断问题但仍有项目待核验为 `incomplete`；全部评分且无已确认阻断问题为 `ready`。

报告还会建议是编写或复用 checker、先修题、暂缓自动化，还是保留人工判分。它分别说明自动化收益、实现难度，以及哪些判断仍应交给人。没有 checker 本身既不扣分，也不阻止发布。

[v1.7](CHANGELOG.md) 增加了[模拟电路专项检查表](skills/analog-bench-audit/references/analog-checklist.md)。按题目需要核对环路增益、建立时间、噪声积分、PVT、版图等条件，不额外计分。单独使用提示词时也可附上这份检查表。

## 完整示例与可选校验

三份示例均附原题和 JSON 摘要：[可发布的电流镜题](examples/ready/audit-report.md) · [误拒合规 OTA 的评分规则](examples/needs-revision/audit-report.md) · [暂缺测量记录的 OTA 题](examples/incomplete/audit-report.md)。

默认只输出文字报告。需要自动校验时，加一句「请在报告末尾附上 JSON 摘要」，只把 JSON 对象保存为文件。在仓库根目录用 Python 3.8+ 运行（下面用示例文件演示）：

```sh
python3 scripts/validate_report.py examples/*/summary.json
```

校验器检查[摘要格式](schemas/audit-report.schema.json)、分值、总分与发布状态的一致性，不核对正文和证据真伪。分数是审题参考，还不是经过实证校准的量表。[校准测试](calibration/README.md)提供 30 道合成样题和跨次比较工具，日常使用 Skill 不需要运行它。

## 许可证

[MIT](LICENSE)。单独分发 Skill 时，请一并保留版权和许可声明。
