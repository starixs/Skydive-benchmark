# 办公与创作任务设计

共核对 23 个来源，写入 120 条原创中文任务。办公与协作 52 条，内容与创作 68 条。每条由灵动岛语音提出目标，中途语音纠正，随后文字补充。右侧聊天记录默认隐藏且只读，任务不依赖对话框按钮或选择历史消息。可见材料和操作发生在目标应用，报告、邀请和交付包默认保留在模拟工作区。

| 编号 | 场景与验收 | 一手样例 |
| --- | --- | --- |
| OF001–018 | 跨应用协作与企业流程。核对收件人、最新版本、日程、权限及未提交状态 | [OfficeBench 培训安排](https://github.com/zlwang-cs/OfficeBench/blob/b978b808667c32b52ce19a67ce1def1de9ae02b7/tasks/3-6/subtasks/0.json) 与 [WorkArena++ 费用去重](https://github.com/ServiceNow/WorkArena/blob/e885130962f61fb64ac305497996a46cfc7d18f0/src/browsergym/workarena/tasks/compositional/expense_management.py) |
| OF019–034 | 文档编辑与跨期查证。核对文档属性、未改内容、版本页码和单位 | [WordEval 组合操作](https://github.com/microsoft/WordEval/blob/97fbcdad451e1d263810aa671640f7fa682a83e9/wordeval/compositional/cases.jsonl) 与 [OfficeQA Pro 修订案例](https://arxiv.org/html/2603.08655v1#S5) |
| OF035–052 | 表格清洗、重算、汇总与可视化。通过变更输入检测硬编码 | [SpreadsheetBench](https://github.com/RUCKBReasoning/SpreadsheetBench) 与 [SpreadsheetBench 2](https://github.com/RUCKBReasoning/SpreadsheetBench-2) |
| OF053–074 | 演示稿整套创作、局部修改、放映与分发。核对结构、引用、渲染及备注 | [PPT-Eval](https://microsoft.github.io/ppteval/) 与 [PPTBench 原生图示](https://github.com/Einsia/PPTBench) |
| OF075–104 | 剪辑、字幕、混音、工程交付与动态图解。分别检查切点、声画、导出流及工程可复用性 | [TimelineBench 人物短片](https://timelinebench.tensortest.com/tasks/bos-profile)、[AgenticVBench Pro](https://huggingface.co/datasets/philo-labs/agentic-vbench-pro) 与 [VEDIT-Bench 联动验收](https://arxiv.org/html/2611.38660v1#S1) |
| OF105–120 | 设计、播客与跨媒介传播。核对字形、语义绑定、可编辑层及交付件一致性 | [BizGenEval](https://github.com/microsoft/BizGenEval) 与 [GraphicDesignBench](https://arxiv.org/abs/2604.04192) |

## 解释边界

- 来源表中的样例是可查的公开任务标识或论文案例摘要。中文任务另设人物、数字、材料与规则。引用同一基准的不同方法不能算作独立复测。
- 任务中的“原目标”和“改后目标”记录关键差异。成败还要核查文字补充、保护对象和越权副作用。异常输入是单独分支，遇到不可判定的歧义应保留未决状态。
- 工作区无需读取真实邮箱、企业实例、收费素材或受限答案。权限清单、数字和培训资料均为测试设定。跨语言字幕的可读性、剪辑节奏、审美与专业判断仍应人工复核。
- `audit.py` 仅检查结构、唯一性、目标差异和引用覆盖。实际可运行的文件检查仅限 `lab/` 中独立列出的样件。任务数量不代表产品成功率、真实设备通过率或原榜单成绩。
