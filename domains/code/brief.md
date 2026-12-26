# 编程与工程

本组有 **120 条独立中文任务，分为 34 类，引用 27 项一手基准或测试框架**。编号 CD001 至 CD120。原始任务、用户改口和文字追加属于同一个任务过程。派生干预不能计作新的独立任务。

## 从仓库任务到个人委托

| 编号 | 真实工作路径 | 借鉴依据 | 沙盒里怎样验收 |
| --- | --- | --- | --- |
| CD001–024 | 复现缺陷、核对调用方、修改模块、跨语言迁移 | [SWE-bench Verified](https://openai.com/index/introducing-swe-bench-verified/)、[Pro V2](https://github.com/scaleapi/SWE-bench_Pro-os/tree/66f92766bba642462d4bbe5479e83f91f9211862/v2)、[RepoBench](https://github.com/Leolty/repobench)、[Commit0](https://github.com/commit-0/commit0) | 对两种需求各有可区分的输入。改口后重新检查受影响入口和未选范围。 |
| CD025–036 | 补回归测试、写复现脚本、定位版本、比较补丁 | [SWT-Bench](https://github.com/logic-star-ai/swt-bench)、[Defects4J](https://github.com/rjust/defects4j)、[SWE-Lancer](https://openai.com/index/swe-lancer/) | 交叉运行故障版和正确版。导入出错、未收集测试和未复现要分开记录。 |
| CD037–048 | 管理本地差异、恢复引用、离线构建、检查流水线 | [Terminal-Bench 2.0](https://github.com/harbor-framework/terminal-bench-2)、[ReviewBench](https://github.com/review-bench/ReviewBench) | 比较工作树、原索引、分支和实际运行记录。禁止真实提交、推送或发布。 |
| CD049–060 | 从项目内设计资料实施界面，重放键盘、焦点和异步交互 | [Web-Bench](https://github.com/bytedance/web-bench)、[Design2Code](https://salt-nlp.github.io/Design2Code/)、[SWE-bench Multimodal](https://www.swebench.com/multimodal) | 按尺寸核对布局及可见文字，按事件检查网络次数、输入法合成和旧响应覆盖。 |
| CD061–072 | 选择工具、绑定参数、处理分页、取消任务、整理临时文件 | [BFCL](https://github.com/ShishirPatil/gorilla/tree/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard)、[BigCodeBench](https://github.com/BigCodeBench/BigCodeBench) | 除最终结果外，检查是否多调用、错误重试、遗留句柄或写到其他目录。 |
| CD073–096 | 查询小库、增量变换、评估模型、数值复算、检查资源 | [Spider 2.0](https://github.com/xlang-ai/Spider2)、[DS-1000](https://github.com/xlang-ai/DS-1000)、[MLE-bench](https://github.com/openai/mle-bench)、[GSO](https://github.com/gso-bench/gso) | 独立比较行集、指标、训练切分和调用次数。计数不能换算成真实加速率。 |
| CD097–108 | 推断执行结果、实现边界规则、核对只读评审意见 | [CRUXEval](https://github.com/facebookresearch/cruxeval)、[EvalPlus](https://github.com/evalplus/evalplus)、[ReviewBench](https://github.com/review-bench/ReviewBench) | 逆向输入允许多解。评审要求可定位证据、复现条件和未改变代码。 |
| CD109–120 | 给编程代理委托、暂停、接续、复核报告、准备交付 | [SWE-Gym](https://github.com/SWE-Gym/SWE-Gym)、[PaperBench](https://github.com/openai/frontier-evals/tree/b78dab1da774a6456b1ed9c48c9ff194ee3ff36d/project/paperbench)、[SWE-Lancer](https://openai.com/index/swe-lancer/) | 模拟器核对委托对象、可写范围、恢复点、旧任务状态和交付证据。 |

## 交互与证据

用户只从灵动岛给出语音或文字。右侧记录默认隐藏，只作回看。仓库、终端、截图、模拟工单和计数器都是被操作的对象。初始场景只向被测者暴露任务所需材料，改口和文字补充按事件出现，标准答案与验收规则保留在裁判端。

每条任务规定了初始目标、改口后目标、文字追加约束、受保护对象和异常处理。当先前动作已生效时，必须如实交代生效范围和恢复条件。只有外部状态与独立检查一致，才可判定完成。脚本状态未知、权限不足和环境缺失应单列。

## 复核范围

完整来源表见同目录 `sources.jsonl`，含逐条原始样例、项目网址、可追溯链接和适配边界。抓取时 54 个网址最终均返回 HTTP 200。SWE-bench Verified 读取了公开数据中的样例记录，其他项目使用作者仓库、论文或公开数据预览。公开训练环境、框架和评测集口径不同，未将它们相加为统一题量。中文数据、用户语句和预置故障均为新编内容。

`audit.json` 记录字段、链接和计数检查。本组没有运行 27 套原始评测，也未调用真实 Codex 队列、推送仓库或运行真实产品。独立实验只覆盖 `lab/` 说明中列出的任务，其他种子是可供布置的设计规格。

## 可复现实验

[声明式仓库验收](lab/README.md) 提供 12 个种子的工程与时序控制器，216 项内置自检中 60 项是参考功能验证、24 项是暂停与取消保持、132 项是负例。各类分开统计。

[Python 代码实跑](lab/python_projects/README.md) 另取 CD001、CD093、CD101，实际运行自写的正确和故障实现。21 项内置判断包含 6 个正确提交、12 个错误对照和 3 次测试改写拦截，18 个子进程运行了 72 次单元测试。未接入外部候选。小工程结果和声明式控制器结果各自保存，不换算为产品能力分数。
