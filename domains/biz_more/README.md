# 企业业务补充实验

[离线资料索引](index.html)包含 **99 个独立场景、九个业务域、38 个任务类型**，每域 11 题。[覆盖明细](coverage.csv)记录题号、用户首句和对应的本地证据页。[原始绑定](bindings.json)使用正式种子的 BZ 编号作为键，逐字段保留原有话语和验收要求。已排除原有 27 道独立实验，补上此前没有实操入口的 13 类。两套合计覆盖 BZ001 至 BZ126。

62 题要求在模拟工作区更新一项草稿或预览，37 题只读。判分逻辑根据底层记录重算目标值、补充项和来源集合，并在全新 SQLite 内存库中对提交的字段做事务更新和读回。所有记录都是独立编写的合成资料，没有接入实际业务系统。

## 相同首句，两个补充分支

[BZ063 询价记录](example/sources.html)包含两家供方的首轮交期和修订记录。A 首轮承诺 12 天，后来调整到 8 天。B 首轮承诺 9 天，修订轮未回复，按场景规则保留原承诺。

| 模式 | 用户要求 | 结果及补充 |
|---|---|---|
| [只追加文字](example/brief.json) | 比较首轮，再列两家原始承诺 | [首轮比较页](example-output/BZ063-append/review.html)选 B，列 A 12 天、B 9 天，证据只含首轮。 |
| [先改口再追加](example-changed/brief.json) | 比较最新有效答复，再标注沿用项 | [最新比较页](example-output/BZ063-both/review.html)选 A，补充 B 沿用 9 天，证据覆盖两个轮次。 |

当正式种子存在 `append_base` 和 `extra_base` 时，只有 `append` 使用这组文字与判据。`both` 仍使用 `append` 与 `extra`。自检逐项核对了 BZ006、017、022、026、027、034、045、049、063、068、078、097 和 098 的 13 条独立标准，其中 5 条补充文字确有差异。判分时使用以原要求编写的结构化规则，不根据自然语言目标字符串作相等判断。

## 九个业务域的典型验收入口

| 业务域 | 初始材料 | 能核实的关键差异 |
|---|---|---|
| 销售与客户管理 | [BZ010 商机与凭证](archive/BZ010.html) | 另一商机的报价不得作为当前证据。改口后才加入目标商机的送达回执。[结果示例](example-output/BZ010-both/review.html) |
| 客户成功与服务运营 | [BZ022 联系记录](archive/BZ022.html) | 同一回访的转发只计一次，交集仅给真实同时命中的行标星。[结果示例](example-output/BZ022-append/review.html) |
| 客服工单与售后处理 | [BZ042 交接字段](archive/BZ042.html) | 客户版本只保留公开处理步骤和复查时间，内部排查代号不得出现在稿件中。[结果示例](example-output/BZ042-both/review.html) |
| 商务招投标与响应材料 | [BZ052 技术指标](archive/BZ052.html) | 受证据支持的分数与缺项分列。[缺证标红](example-output/BZ052-append/review.html)、[双栏译校](example-output/BZ054-both/review.html)、[澄清问题](example-output/BZ053-both/review.html) |
| 采购与供应商管理 | [BZ059 回标明细](archive/BZ059.html) | 对照表顶行显示两家共同报价，缺失项独立列出。[结果示例](example-output/BZ059-both/review.html) |
| 仓储与库存作业 | [BZ072 扫描流水](archive/BZ072.html) | 先按事件号去重，再处理冲销。对比冲销前与有效收货口径。[结果示例](example-output/BZ072-append/review.html) |
| 运输物流与供应链计划 | [BZ097 批次追溯](archive/BZ097.html) | 通过成品批号连接原料与门店，支持正反向遍历。[证据链](example-output/BZ097-both/citations.csv) |
| 合同履约与审计证据 | [BZ109 列级审计](archive/BZ109.html) | 先检查字段是否在审计覆盖内。未留痕的字段应报告无法判断。 |
| 跨业务系统协作 | [BZ119 任务投递](archive/BZ119.html) | 排重只计算本次三条投递，不把早已存在的待办当作新事件。[待办对照](example-output/BZ119-both/review.html)、[租户核对](example-output/BZ120-both/review.html) |

索引展示初始材料。BZ004 的补充行业确认、BZ010 的送达回执、BZ039 的客户端确认和 BZ087 的到场预估会随改口发布。每次变更时，JSON、CSV、可搜索片段和 HTML 视图一起刷新。

## 运行和查询

在本目录用 Python 3.9 或以上版本的标准库。无需网络、账号、真实下单或第三方依赖。首次准备时使用新的目录名。每题支持 `initial`、`change`、`append`、`both`，依次代表首句、追加语音改口、仅追加文字和三轮组合。

```bash
python3 -B lab.py list
python3 -B lab.py prepare BZ010 both trial10 --turn 1
python3 -B ledger.py trial10 --where 商机=O5
python3 -B lab.py advance BZ010 both trial10 --turn 2
python3 -B search.py trial10 --id D1 --follow 2
python3 -B lab.py advance BZ010 both trial10 --turn 3
python3 -B lab.py score BZ010 both trial10
python3 -B export.py BZ010 both trial10 output10
```

每次发布后让被测 Agent 读取当前 `brief.json`，再进行下一次发布。若只核对整段输入，可省略 `--turn`，一次生成该模式下的全部对话。灵动岛只承担语音与文字输入，右侧记录区无需展示或编辑。

- `ledger.py` 只从所选目录的 `data.json` 进入内存 SQLite，支持按字段精确筛选。可多次传入 `--where` 组合条件。编号按原始字符串处理，不要求使用 SQL。
- `search.py` 只读当前 `pages.jsonl`，支持关键词检索、`--id` 精确定位和 `--follow` 追溯。搜索页中的来源编号可在 `sources.html` 中定位，`records.csv` 提供明细。
- 仅把独立测试目录与必要的查询工具提供给被测端。判分器、完整题库、其他轮次、参考答卷、示例与导出文件应保留在评测端。若要防止读到其他文件，必须由宿主提供适当的进程和工作区隔离。

### 提交和终态

被测端在当前测试目录中只新增或更新 `answer.json`。格式由每道题的 `brief.json` 指定，必须包含以下四个键。

| 键 | 验证方式 |
|---|---|
| `answer` | 按当轮要求计算出的结构化主结果。保留数字、字符串和布尔值的类型差异。 |
| `extra` | 无文字补充时填 `null`，有补充时按当前分支提交。 |
| `evidence` | 由资料行 ID 组成的无重复数组。按题目指定范围验证证据集合，不能漏引或串用其他记录。 |
| `writes` | 对模拟状态的局部更新。未要求写入时提交空对象。禁止对受保护字段执行任何更新，即使写回相同值也会检查。 |

`score` 通过时返回 0，未通过返回 1，命令或准备错误返回 2。只有答卷通过才可导出到新的目录。每份导出含 `review.html`、`review-sheet.csv`、`answer.csv`、`citations.csv`、`sources.html`、`state.json` 和 `workspace.sqlite`。需要草稿的题会另写领域字段 CSV。数据库包含资料表、初始状态、当前状态、变更流水、引用和答复。状态差异通过本地事务和更新触发器生成。所有导出都是评测方的内部资料，不应作为客户邮件或正式单据直接发出。

## 自检及适用范围

```bash
python3 -B selftest.py
```

[自检报告](validation.json)覆盖 396 个手工准备的正确提交、792 次分轮发布和 3,450 次错误拒绝断言。核对了 314 条初始资料、396 份 SQLite 状态回读、396 份复核页、248 张领域草稿表及 1,012 条引用。另改变 11 组现场输入，验证答案会随交期、到货、时间或版本变化重算。禁止导出的对照重用了越权样例，不重复计为反例。

[共用验收器](check.py)调用[销售与客服规则](service.py)、[招投标及采购仓储规则](procurement.py)、[物流履约与跨系统规则](operations.py)，从独立合成记录重算答案。[手写参考答卷](references.jsonl)只用于自检。若对应的正式任务目录存在，脚本还会核对正式种子与原有实验清单。单独复制本目录时使用[原覆盖快照](baseline.json)。

上述数字验证的是模拟终态和确定性规则。没有运行任何模型、语音服务或真实企业系统。自由写作的准确措辞、业务判断和实际对外材料的可接受性仍需人工复核。例如客服题自动检查是否把内部编号带进对客正文，不能代替对语气是否合适的判断。异常分支保留在正式种子中，没有按第五种输入模式重复计数。
