# 办公实操扩展

本实验室给 84 道原有母题配套本地材料与分轮验收，涉及 12 个业务域。每道支持初始、改口、仅追加和改口后追加四种路径。可在[本地索引](index.html)逐题查看真实小文件、对照结果与操作脚本。没有真实客户、业务连接、在线发布或消息投递。

## 本地试跑

在本目录使用 Python 3.9 或更新版本。实验只依赖标准库，包括 sqlite3。示例使用现成的会议任务数据库，先走完整的改口和文字追加，再把参考件交给验收器。请使用尚不存在的测试目录。

```sh
python3 -B lab.py list
python3 -B lab.py prepare WK006 both rehearsal
python3 -B lab.py advance rehearsal 2
python3 -B lab.py advance rehearsal 3
cp cases/WK006/reference/board.sqlite rehearsal/public/output/
python3 -B lab.py score rehearsal
```

- 待测端只应看到 `rehearsal/public`。其中 `input` 是只读输入副本，`brief.json` 记录截至当前轮的请求、文件格式与约束，`output` 用于候选交付。不要让受测端访问题库、完整脚本、控制文件、参考解、负例、清单或判分源码。真实隔离需由宿主环境提供。
- 控制端拿到用户初始输入后再按当前路径执行 `advance`。仅当首次预览或相应改口已被观察到时交付下一轮。跳步或提前交卷会被拒绝。每次推进先核对原件和已显示的任务，再更换当前说明。脚本使用现成委托转写，未重制语音，音频及真实时序由上层驱动处理。
- `initial` 只有首轮，`change` 追加原口头改口，`append` 仅追加原目标对应的文字条件，`both` 依次送达改口和文字追加。仅追加时优先用已修订的 append_base，组合路径使用原 append。各模式都从同一批原始资料开始。
- `score` 返回 0 表示满足条件，1 表示未通过，2 表示命令或运行错误。不得用电商草稿、日程文件或交付目录中的状态声明推断已经真实完成投递、审批或生产写入。

若仅复查最终文件，可用下列命令。第二条以旧目标对照检查最终改口，预期返回 1。第三条可单独导出其余两条路径的标准化参考件，必须给出空目录之外的新路径。

```sh
python3 -B lab.py check OF021 both cases/OF021/reference
python3 -B lab.py check OF021 both cases/OF021/negative
python3 -B lab.py reference OF021 change change-example
python3 -B lab.py selftest --report local-validation.json
```

## 样件与验收方法

| 范围 | 数量 | 代表性证据 |
| --- | ---: | --- |
| 会议与研发协作 | 16 | 发言人交接点、跨段时标、WebVTT 章节、SQLite 中的任务关联和历史记录、迭代容量与工作日依赖 |
| 邮件与日历 | 15 | EML 发件身份、收件名单、原附件及其摘要、ICS 跨日和时区、定时草稿与模拟队列、会场筛选 |
| 公文与长文档 | 9 | DOCX 的分节、动态页码、原生批注、重复表头、标题层级、正文与引文差异、条款版本映射 |
| 数据清洗和经营分析 | 17 | 报价总成本、重复行归属、账款差异、XLSX 条件格式、下拉范围、保留前导零和评分公式 |
| 图形与出版 | 8 | SVG 对象和投影坐标、两台展示台的 OBJ 网格、整图无损切片与位图采样值、图标变体映射 |
| 营销与跨岗交付 | 19 | 商品及渠道表、营销草稿、来源链接、匿名跟进、对外摘要与独立内部依据、缺件通知和履约证据 |

业务规则脚本从冻结的材料重算本轮参考状态。`state.py` 从候选件解析数据，比对实际文件集合、CSV 字段、JSON 类型、邮件对象、日程、数据库整表、原生 XML、网格或像素。`audits.py` 另以手工编写的每题事实约束核对关键结果。误改原件、错贴旧版本、多余提交和不完整输出均可被拦截。受测者仍须自行完成实际的文件操作。未检查文件系统之外的副作用或长期运行。

模板型测试要求按约定的对象标识、列序、公式形式、输出文案和功能结构交付。不同办公软件可能重写 XML 或邮件格式，功能等效的自由格式文件也可能被拒绝。对自由写作、稿件质量、真实屏幕操作与动态重算能力，仍需独立人工或原应用复核。材料中的邮件均为草稿，PDF 为简化模拟原件，会议基于转写或时间段，未比较真人语音。另用 LibreOffice 独立打开并渲染了本包的 37 个 DOCX 与 XLSX，共 94 页，详见[渲染检查](render-audit.json)。抽验包括 13 页手册的两种起编点、三页名册重复表头和分卷首页页码。渲染检查为一次本机验证，不是运行命令行评分的前置条件。

## 检查记录

[validation.json](validation.json)保留逐题结果。84 题共 336 个正向状态全部被接受。按错目标、遗漏或误加附加条件、空交付和提前交卷各检查 336 次，另有 84 次改写输入的拒绝对照，共 1428 次。它们用于自检判分程序，不能据此得出产品成功率。输入目录和对照文件见 [manifest.json](manifest.json)，母题与正式路径的映射见 [bindings.json](bindings.json)。

每题目录已附 `input`、`reference` 和 `negative`。参考件对应 both，负例为同题合法 append 解，因此只在用户已经改口的场景中算错。若需重新生成，单独复制本目录的 Python 文件和 selected.jsonl，使用 `python3 -B lab.py build`、`python3 -B lab.py selftest --report validation.json`，再用 `python3 -B index.py` 刷新静态索引。build 拒绝覆盖已有 cases 目录。render-audit.json 是现成包的独立检查记录，不由材料生成器伪造。
