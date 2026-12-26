# 个人助理与检索研究任务选型

[来源索引](sources.jsonl)包含 30 条记录，每条列出原始任务结构、样例定位、判分方式、适配方法和访问条件。[原创种子](seeds.jsonl)共 120 条，个人助理与检索研究各 60 条，分布在 31 个任务类型。每条来源至少被一条种子采用。一个任务可能同时参考两个基准，不能将引用次数相加当作题量。

## 为什么选这些任务

| 范围 | 主要能力与可复核原型 | 对应任务 |
|---|---|---|
| 个人记忆 | [LongMemEval](https://github.com/xiaowu0162/LongMemEval)测时序、纠错和证据不足。[MemPABench](https://github.com/mempabench/mempabench)区分工作与生活习惯。[π-Bench](https://simplified-reasoning.github.io/Pi-Bench/)关注历史工件中的隐含要求。 | PA001–PA012、PA049–PA060 |
| 主动协作 | [ProactiveBench](https://github.com/thunlp/ProactiveAgent)考察何时提醒及何时克制。[τ²-Bench](https://github.com/sierra-research/tau2-bench)提供用户侧状态和语音实体参考。[ToolSandbox](https://github.com/apple/ToolSandbox)给出有依赖的状态检查。 | PA013–PA028、PA034–PA036 |
| 日常事务 | [AppWorld](https://arxiv.org/abs/2407.18901)检查跨应用终态。[ClawBench](https://github.com/TIGER-AI-Lab/ClawBench)覆盖生活服务流程。[TraceRoot 的个人助理基准](https://github.com/traceroot-ai/personal-agent-bench)分开检查完成与遵守既有规则。 | PA029–PA033、PA037–PA048 |
| 证据检索 | [AssistantBench](https://arxiv.org/abs/2407.15711)要求满足多个现实约束。[GAIA](https://arxiv.org/pdf/2311.12983#page=2)将附件与查找结合。[BrowseComp](https://openai.com/index/browsecomp/)提供逆向线索思路，[BrowseComp-Plus](https://github.com/texttron/BrowseComp-Plus)则采用固定资料库。 | PA061–PA084 |
| 判据与推理 | [TabFact](https://github.com/wenhuchen/Table-Fact-Checking)检验表格陈述，[TAT-QA](https://github.com/NExTplusplus/TAT-QA)要求同时处理正文、数量级和表格，[QASPER](https://arxiv.org/abs/2105.03011)区分文中有据和无法回答。 | PA085–PA100 |
| 研究与比较 | [Perplexity DRACO](https://huggingface.co/datasets/perplexity-ai/draco)提供任务专属评价条目。[DeepResearch Bench](https://github.com/Ayanami0730/deep_research_bench)将报告质量与引文支持分开评估。[ALCE](https://github.com/princeton-nlp/ALCE)追查逐句证据。 | PA101–PA120 |

## 从用户话语到验收

语音首句提出目标，语音改口覆盖冲突内容，文字补充保留其他约束。交互只依赖灵动岛，右侧记录栏可保持隐藏和只读。实验维护者单独保管目标值、异常分支、保护对象和验收方法。

- PA013 先找周二最早的空档，改口后改取午饭前最晚的半小时，再要求仅自己可见。核对最终只有一个占位，原会议、邀请和未选时段都不受影响。
- PA023 到点前若已经验收，系统应保持静默。没有通知须与成功完成检查的记录一起核验，否则不能区分主动克制和漏做。
- PA102 删除一项结论后也要删除对应的无关引证。PA109 改为到店自提后要重算排名，缺货项始终不能入选。
- PA120 区分用户提出的需求、路线图计划和发布说明所证实的交付，避免把计划日期说成已上线。

## 使用边界

上游材料只用于选择任务结构和核对评估方法。原始题面、隐藏答案、私有轨迹和真实账户均未纳入原创场景。BrowseComp 与 BrowseComp-Plus 共享问题来源。交互偏好不能替代外发、付款或变更权限的授权。所有需要操作的场景均以模拟副本、离线草稿或受控状态为准。

[独立离线实验](lab/README.md)从中抽取 24 条，四种输入模式共 96 组。96 个手写正例通过，694 个错误对照被拦截，详见[验收器自检记录](lab/validation.json)。其余种子提供可布置的初始数据、用户话语和人工复核条件。带附件、语音和长报告的任务描述不能代替对应的真实附件、音频测量或整篇报告评阅。上述数字仅统计场景与验收器自检，未测试 StarDive 产品或复跑上游排行榜。
