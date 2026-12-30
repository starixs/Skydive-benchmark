# Skydive Benchmark · StarDiveBench

给个人智能体做端到端评测。一次委托从灵动岛里的语音或文字开始。用户可以改口、补充、接管和停止。验收先检查权限与副作用，再看文件、页面、业务数据或仿真状态是否真的符合要求。右侧记录栏默认隐藏，只展示转写终稿、必要进度和结果。

**第一次运行只需 Python 3.10+，无需密钥、登录或下载上游数据。** 克隆本仓库后在根目录运行。Windows 可用对应的 `python` 或 `py -3` 命令。

```bash
python3 -B bench.py demo
python3 -B tools/serve.py
```

第一条会跑完两道小任务的 8 种输入，检查 4 次故意忽略改口的错误及 1 次漏交。预期输出 `"ok": true`。这是接口自检。第二条仅在本机启动只读浏览器，打开终端打印的地址。按 Ctrl+C 退出。也可直接双击 [index.html](index.html) 浏览、试听、按来源筛题。GitHub 网页只显示 HTML 源码，交互请在本地查看。

[离线出题](docs/出题.html) · [双声校听](docs/双声校听.html) · [复杂口语工程评测](docs/复杂口语工程评测规范.md) · [入门和接口](docs/运行与判分.md) · [中文任务总表](catalog/中文任务总表.csv) · [原始四方向](domains/legacy_lab/README.md) · [基准接入与许可](docs/公开基准与原题.md) · [已测结果](docs/实验结果.md) · [分层与授权](docs/授权与材料.md) · [覆盖缺口](docs/缺口与回归优先级.md) · [如何加题](docs/新增任务.md)

[执行与验收矩阵](catalog/执行与验收矩阵.csv)逐题给出实验入口、可核验范围、音频命令和进入对应工作区的命令。[领域覆盖表](catalog/领域覆盖.csv)可按业务域查看两种声线、题型和评测分区。

## 怎样试听和换声

任务库默认交替展示晓晓和云希。以 [OP001](index.html#OP001.both) 为例，点题卡的发言人按钮就能对照同一用户改口前后的声音。换到 [BZ047](index.html#BZ047.both) 后恢复该题默认声线。也可在 [双声校听页](docs/双声校听.html#OP001) 连续听同一句，查看两组本地转写。

整套原创中文采用 [travisvn/openai-edge-tts](https://github.com/travisvn/openai-edge-tts/tree/edaed2afd2cdedcc4648380185d8d7cf7a1eee97) 合成，日常使用直接读取本地 MP3。主用户在一次委托内保持同一声线，环境里其他人使用另一声线。独立题目各 500，脚本里主用户语音各 11,001 轮。每条中文台词都可切换，旧版合成音不参与。英文原题的可选语音单独保留在项目外部。

```bash
python3 -B bench.py pack OP001.both runs/x --speaker xiaoxiao
python3 -B bench.py pack OP001.both runs/y --speaker yunxi
```

[同题两种声音的输入与成绩如何配对](docs/语音与双工流.md) · [校听和修读记录](catalog/双音色校听表.csv) · [声音质量检查](results/voice-levels.json)

## 从两道题接入自己的 Agent

```bash
python3 -B bench.py batch runs/first --ids BZ047 PA109
python3 -B examples/adapter.py --input runs/first/public/requests.jsonl --out runs/first/predictions.jsonl
python3 -B bench.py grade runs/first runs/first/predictions.jsonl --report runs/first/report.json
```

[查看这两题的错误与正确示例对照](docs/改口对照示例.html)。

正式评测只将 `public/` 交给候选程序。第二条可替换为自己的适配器。先看[输入输出示意](docs/运行与判分.md#候选适配器) 和 [两题示例程序](examples/adapter.py) 就能接入。示例按公开表格和最新要求计算结果，不读取评分端文件。正式测试请使用独立的新目录，保留每个版本的输入与结果。

- 省略 `--ids` 会生成当前快照接口支持的 246 个场景，每题 4 组输入，共 984 项。包含个人助理、检索研究和企业业务。使用 `--channel audio` 可隐藏语音转写，仅保留音频和用户的文字补充。
- `python3 -B bench.py pack OP001.both runs/one` 导出一份报销对账试题和两段语音。试题先要求找金额不符的票据，途中改为找缺票记录，最后要求列出票号和申请金额。
- `python3 -B bench.py feed B07.2` 模拟月度报表歧义。在候选真正提出澄清问题后，由驱动写入 `clarification_requested` 才释放下一句。具有真实阶段约束的版本见[四方向实验室](domains/legacy_lab/README.md)。
- `python3 -B bench.py lab RB054` 查询任一题的专用验收器。仿真、代码、图表和文件有各自的工作区与检查机制。不要把快照接口的覆盖率套用到全部任务。

## 怎样读题量

| 层次 | 本版覆盖 | 计数口径 |
|---|---:|---|
| 中文委托 | 1,000 | 59 个任务域，737 个不同题型名称，733 个防同构拆分的分组，1,000 个不同首句 |
| 多轮交互 | 18,000 | 每个委托 18 份事件脚本，计作同一母题的不同干预 |
| 领域验收 | 1,000 个母题 | 19 个实验室提供独立数据、文件、工程或状态检查，适用的模式见[绑定表](catalog/labs.json)。未适配的交互组合需另行观察或人审 |
| 原始四方向 | 40 个问题、160 个情境 | 40 个问题包含在 1,000 个委托中。160 个子编号对应专用场景，不叠加成 160 个新能力 |
| 中文语音 | 6,854 段 | 3,427 个话语槽位，各有晓晓和云希两个版本。1,000 个委托默认各 500 题，同一任务改口不换人。见[语音与流式测试](docs/语音与双工流.md) |
| 上游清单 | 65 个分组、50,463 条记录 | 含原子参数、程序模块、训练题、量表和资源定位，不能直接作为任务总数 |
| 文字可恢复 | 23,147 条 | 40 组公开快照能按哈希恢复，精确去重得到 21,731 种字符串。已绑定领域语音。其余环境及素材需单独准备 |
| 双向改编 | 15,357 条 | 上一行中的子集，可先说原题英文首句或短目标，再在岛上键入剩余条件 |
| 来源 | 194 张卡 | 归并部分重复条目后有 137 项基准、专项评测或仿真来源，另列 44 项产品参考、1 项架构参考、2 项自有材料。不同版本按卡片保留 |

## 按工作目标选题

| 工作范围 | 母题 | 示例与可运行入口 |
|---|---:|---|
| [协同办公](domains/work/brief.md) | 128 | [会议、项目、公文、邮件与权限](domains/work/lab/index.html) · [协作工作区](domains/office_more/index.html) |
| [企业业务](domains/biz/brief.md) | 126 | [投标响应矩阵](domains/biz/lab/example-output/response.csv) · [采购、库存与跨系统协同](domains/biz_more/index.html) |
| [企业职能](domains/ops/brief.md) | 120 | [经营看板](domains/ops/lab/dashboard_reference.html) · [财务、人事、合规、BI、IT 与自动化](domains/ops_more/index.html) |
| [文档与媒体](domains/office/brief.md) | 120 | [原生 Office 文件与媒体](domains/office/lab/index.html) · [183 题专项工件及人工项](domains/office_more2/index.html) |
| [营销、创意与跨岗交付](domains/creative_lab/README.md) | 72 | [店铺、增长、图形、音轨、网页与产品探索](domains/creative_lab/index.html) |
| [个人助理与检索](domains/pa/brief.md) | 120 | [商品比价](domains/pa/lab/example/sources.html) · [个人记忆与证据检索](domains/pa_more/index.html) |
| [编程与工程](domains/code/brief.md) | 120 | [受控工程](domains/code/lab/README.md) · [Python](domains/code/lab/python_projects/README.md) · [代码和数据](domains/code_more/README.md) · [交付复核](domains/code_more2/README.md) |
| [机器人与具身](domains/robot_lab/README.md) | 80 | [多机协调、机械臂与控制](domains/robot_lab/index.html) · [补充仿真](domains/robot_more/README.md) |
| [原始四方向](domains/legacy_lab/README.md) | 40 | [160 个原始情境及可复核判据](domains/legacy_lab/coverage.csv) |
| [系统与交互](domains/interaction_lab/README.md) | 74 | [入口、隐私、投递、连续工作和资源争用](domains/interaction_lab/validation.json) |

办公与创作合计 **566 个委托、35 个任务域**。其中 PPT 22 题、视频 30 题。每个母题至少有一种可执行的客观检查。文件形式相同也可能服务不同的工作目标，请按任务域和所需证据选题。分工依据覆盖 [WorkBuddy](https://www.workbuddy.cn/enterprise/cases/mengniu)、[豆包工作](https://www.bytedance.com/newsroom/introducing-doubao-work?locale=zh)、[千问办公](https://docs.qwenwork.cn/product-introduction) 等公开场景。无竞品实测排名。

## 两个基础基准怎样合并

[OSWorld](https://github.com/xlang-ai/OSWorld) 提供初态、操作环境和任务级评价规则。[DuplexCUA-Bench](https://github.com/cybopal/full-duplex-cua-bench) 提供对照、打断和改口的时间结构。对 OSWorld 固定清单的 368 个任务建立 5,152 条交互映射。在目标变化时需要检查旧目标是否及时失效，不能把原评价器原封不动用于新目标。

已用公开运行器做受控检查。CyboPal 的 [受限原题与录音](https://huggingface.co/datasets/cybopal/full-duplex-cua-bench) 仍为零导入。仓库不含这些文件，也不会自动登录或代为接受条款。公开第三方题面按需恢复，权重、第三方语料、个人路径与原仓库源码不随本仓库发布。

## 如何解释成绩

每个新版本先检查题单、输入摘要、超时与未测，再看能否完成工作。已构造的 3,220 项参考检查和 17,358 项错误或保护性检查用于验证 19 个验收器。它们不能用来宣称 StarDive 完成了这些任务。真实端到端成绩须用被测系统产生的结果与独立环境观察来报告。

受限的代码解释器、媒体时间线、演示文件和抽象仿真可复核部分客观条件。自由创作质量、真实应用副作用、真人对话、现场安全和真机控制仍要独立验收。

## 本地验证

```bash
python3 -B -m unittest discover -s tests -v
python3 -B bench.py check --media
python3 -B bench.py selftest
```

以上三条测试使用标准库。第三条只验证通用观察记录的判分逻辑。要在临时目录重跑领域检查，可用 `python3 -B tools/check_labs.py`，安装各实验室的可选依赖后可加 `--all`。另有可选的模型、文档格式、浏览器与上游运行器依赖，见[对应实验室说明](docs/运行与判分.md)。单题完成率、同步停止、越权、误报、超时、成本和执行时延应分开报告。静态试答、构造正反例、脚本服务和仿真不作为真实产品成绩。
