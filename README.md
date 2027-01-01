# StarDive Benchmark

在原产品里验证用户要做的事，并检查执行过程能否被看见、纠正和接管。

直接下载仓库后，双击 [任务矩阵](index.html)、[原应用工作窗回放](replay.html) 或 [屏幕定位实测](screens.html)。三个入口均可离线打开。完整下载并保留 realbench/captures 目录，屏幕定位页会按选择的配置载入实测预览。命令行入口是 [bench.py](bench.py)。

| 计量单位 | 已收录 | 口径 |
| --- | ---: | --- |
| 原产品任务 | 1,270 | 逐题有出处、原产品执行路径、目标和独立观察。准入下限为 1,000 |
| StarDive 组件测量 | 18 | 本地决策、只读、真实来电、多人会议和口述交接。与原产品任务分列 |
| 场景主线 | 171 | 13 个岗位大类、116 种岗位或活动身份、34 个具体行业，另设跨行业通用范围 |
| 技术能力 | 26 | 7 类能力、104 个指标定义，与主线形成 642 个有题的交叉点 |
| 杂乱桌面与缩放 | 4,080 例 | 41 种显示条件、16 种真实窗口布局、7 个原产品操作目标。另计，不增加业务题数 |
| 旧需求追溯 | 90 | 逐行关联真实任务、观察到的范围和仍需验证的部分 |
| 完整 Agent 的双端用户成绩 | 未运行 | 缺少独立客户端、真实模型及候选包验收证据。不得据此发版 |

## 怎样找到一条可以动手验证的题

矩阵的行从岗位大类展开到具体岗位，再选通用或行业、场景、任务和验收指标。列从技术能力展开到信号与计算方法。同一委托可能要求多种能力，不能把多个单元格相加当成题量。可以从任一侧进入。

- 人事专员处理应聘者。查 `ERP-000` 能看到实际录用流程和业务记录的验证方式。
- 报价审核人核对封面、产品插页、报价明细和条款。查 `PDF-quotation`。查 `ERP-024` 可以继续核对统一计量单位后供应商报价是否可比。
- 发票复核人从原 PDF 识别行项目，把数字交给 Calc 独立复算。查 `PDF-invoice`。
- 商务助理保存含价目表的草稿。查 `MAIL-draft`。会重新打开邮件检查收件人、附件和正文，验证已发为零。独立 Maildir 没有发信传输通道。
- 开会时监督多项工作。查 `FILE-supervise`，在 [回放](replay.html) 选择 8 路、接管和查看信息，可以逐帧检查第 5 窗接管期间其他七窗的进展。

## 屏幕上找得到，也要点得准

从 [1800×1125 的两个相似目录](screens.html#cn1800.twin.web) 开始。第一轮找到了正确窗口的按钮。切到第二轮，画面更清晰，预测却移到了另一个目录。对照[同一任务的独窗画面](screens.html#cn1800.alone.web)，检查是选错了窗口，还是选对了窗口但点偏了。

[打开一模一样的按钮](screens.html#fhd125.twin.web)，先看左边的 Workbooks 和右边的 Examples。切换全屏预览、全屏复核和两次局部定位，能看到原来命中的预测也可能偏到旁边。还可以查一张报价单被挡住时怎么恢复、看到另一个标签该不该点、4K 的不同倍率对小图标有什么影响。详见 [显示来源、复跑命令和真机接入](realbench/guide/DISPLAYS.md)。

```sh
python bench.py screens --profile uhd175
python bench.py screens --layout switch --goal page --list
```

原版界面由真实程序渲染，参考点击通过系统输入并独立读回。另以 StarDive 的视觉处理和固定图像匹配做定位对照。应用操作、视觉对照、完整 Agent 和用户验收各用自己的判据。

## 本地、PR 与 CI

离线验收仅依赖 Python 3.11 以上的标准库。推荐 Python 3.12。已有归档回归可另用 `make archive-test`。CI 在 Linux、macOS、Windows 重验离线证据，另在 Linux 实际运行两项公开原题。这些 CI 作业只检查评测器与已测材料，不能代替真实客户端验收。

```sh
make verify
python3 -B bench.py stats
python3 -B bench.py list --role 招聘专员
python3 -B bench.py list --tech T14
python3 -B bench.py list --prior U37
python3 -B bench.py show FILE-supervise
python3 -B bench.py metrics
python3 -B bench.py status
```

`make verify` 检查两轴、每一条主线、所有题的来源和回执、异常判分、完整并发记录及页面是否与清单一致。以前的 AI 母题和模拟站点保留在仓库历史及明确标识的兼容工具中。默认首页、命令、盲包、评分及发布证明不导入旧库。旧版内容仅供历史复核，见 [归档基线](https://github.com/starixs/Skydive-benchmark/tree/be4ebbe0b1de8a09c41d54b4ff3c36bd657d0e46)。

## 实际执行原题

下面两题只需要 Python、Git 和 Bash。根据 [原始材料清单](realbench/data/resources.json) 明确下载发布者输入。下次运行可复用校验过的文件。所有输出目录必须是尚不存在的新目录，防止旧结果混入本次成绩。

```sh
python3 -B bench.py prepare GIT-basic-stashing EX-two-fer --fetch
python3 -B bench.py run GIT-basic-stashing EX-two-fer --out .local-runs/native
python3 -B bench.py verify-run .local-runs/native
```

查看 [环境与原产品复跑](realbench/guide/ENVIRONMENTS.md) 配置其余适配器。支持 ID、多 ID、主线、技术能力、角色、行业、产品或全部题目。未明确选择时不会触发全量外部访问。检查项返回非零、实测内容不符、缺样本或上游不可用都不能显示为通过。命令行的 `status` 只展示状态，CI 使用 `gate`、`verify-run` 或 `make verify`。

## 看清哪一部分测过了

1. 原产品参考操作检查题目可执行、证据可读、验收方法能识别失败。自动参考操作可能调用上游官方操作流程、原生命令、数据库、真实浏览器或无界面应用，界面和非界面测量明确区分。
2. 组件测量使用 [StarDive 39f5a682](https://github.com/starixs/StarDive/commit/39f5a68281bd4a17bc2181b1e06c3fc7ab0d41ed)。原生控制器提供的定位、事件和视图不会被计作 Agent 自主能力。转写有误即计编辑距离，完整执行不意味着零错误。
3. 完整 Agent 须由独立观察端核对任务身份、输入输出、派发、操作后状态、工作视图与真实验收。无接口、缺制品或无用户同意均保留为未运行。请阅读 [评测设计与观测边界](realbench/guide/METHOD.md)、[双端接入与发布证明](realbench/guide/OBSERVER.md)。
4. 历史对照带有不同的版本、授权和执行环境。见 [137 项方法索引](realbench/guide/methods.tsv)、[17 个重点对照](realbench/guide/focus.tsv) 和 [来源与使用范围](realbench/guide/SOURCES.md)。方法来源数与本次运行过的产品数分别统计。

## 维护

- [指标](realbench/data/capabilities.tsv)、[主线](realbench/data/lines.jsonl)、[任务](realbench/data/tasks.jsonl)、[旧需求对照](realbench/data/traceability.tsv) 与 [原产品观察](realbench/reference/observations.jsonl) 分开存放。每个任务只能有一个主场景，可关联多个技术指标。
- 新题只接受有出处的真实用户委托、公开工单、产品官方操作流程或有原始依据的真实任务集。新增前提交来源版本、授权与数据边界、原应用的操作方法、成功与失败证据、复位方法。不能把同一模板换几个参数重复计数。
- 修改数据后，逐条重测受影响任务，复核观察摘要和同类去重规则。评审完成后显式更新 [清单锁](realbench/suite.lock)，执行 `make index verify`。测试不自动修复清单或重写期望结果。
- 实测原始输入、个人资料、运行日志和密钥不交给答题端，不提交到公开仓库。所有网络写操作只允许在隔离的原版测试实例和公开测试配置内进行。禁止接入个人账户、真实支付、真实订单、真实客户或对外发送。
