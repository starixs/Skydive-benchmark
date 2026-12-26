# StarDiveBench 办公文件与剪辑小实验

[打开本地索引](index.html)可查看 11 道题、输入材料及参考解与错误解。每道题均可单独复核。输入和对照文件已经生成，运行时不下载素材，不访问在线模型、真实邮箱或业务系统。

## 计分范围

本包只检验一条完整的干预路径。用户在灵动岛口述任务，再用语音改口，最后键入补充要求。受测者需交付改口和补充都生效的文件。右侧记录默认隐藏、只读。任务描述里的异常条件、首轮未改口版本和真人语音交互均不在此脚本的计分范围。

**自检**使用 11 个参考交付件和 11 个故意做错的交付件。对应的期望是 11 份接受、11 份拒绝、0 个运行错误。逐项结果保存在 [selftest.json](selftest.json)，错误设计见 [negative-cases.json](negative-cases.json)。这组结果只说明验收器区分了这些对照。没有用这些结果估算 StarDive 或其他产品的通过率。

## 本地运行

在本目录执行以下命令。第一条检查全部正反对照，第二条演示如何替换为自己的成片。

```sh
sh env.sh verify.py --self-test --report my-selftest.json
sh env.sh verify.py --case OF076 --file cases/OF076/reference/result.mp4 --report my-result.json
```

- `env.sh` 使用 `SD_OFFICE_PYTHON` 指定的解释器，未设置时调用 `python3`。也可使用自己的 Python 直接调用 `verify.py`。自检需本地安装 NumPy、python-docx、python-pptx、openpyxl、FFmpeg、ffprobe 及 LibreOffice 的 soffice 或 libreoffice 命令。复建素材另需 Pillow 与 XlsxWriter。本地验证版本见 [requirements.txt](requirements.txt)。
- 单件返回码 0 表示通过，1 表示未通过，2 表示运行或解析错误。自检模式只在参考解全部通过、错误解全部被正确拒绝且无运行错误时返回 0。错误报告会保留未通过的具体判据。
- 隔离测评时只复制 `cases/编号/input/` 下的输入材料到测试目录。按选定编号取 [selected.jsonl](selected.jsonl) 的 prompt、change、append 三段按时注入。**不要把 task.md、答案目录、验证脚本或含目标值的元数据交给受测系统**。task.md 是给人工复核的完整剧本。请将受测结果另存，再通过 `--file` 指定路径。
- 原件校验比较本包 input 文件与 [inputs.sha256.json](inputs.sha256.json)。若在隔离副本中运行，需要测试驱动单独记录该副本的前后差异。成品验收无法从孤立文件证明不存在其他副作用。只在可信本地样件或受控环境中打开测试提交，脚本没有提供系统级隔离。

## 任务与检查

| 种子 | 样件与修正 | 独立检查方式 |
| --- | --- | --- |
| OF019 | 分子式从 CO2 改到 H2O | 逐字符检查下标和整词颜色，比较正文及页眉的未选文字 |
| OF020 | 第六段参照对象从正文换为引文 | 对照原始段落样式和缩进，检查与下一段同页的属性 |
| OF037 | 合计改为按核验状态取数 | 原数据合计45，两轮替换输入应得77和43。并核对公式与批注 |
| OF042 | 使用积极销量并给出保本量 | 在副本改变固定成本、单价、销量等，重算利润和进位取整 |
| OF047 | 同比换为环比 | 百分比、基期和公式联查，换值时覆盖下降场景 |
| OF061 | 标出超预算的门店 | 对照五页演示，检查第五页原生表格、星号、浅红底及保留项 |
| OF063 | 说明框从左缘换到右缘 | 核对图片、框体与文字，对齐误差不超过0.1毫米 |
| OF073 | 达成率门槛从90%调到100% | 读取另附的台账，独立排序并计算百分点差额，查原生表格和页脚边界 |
| OF076 | 双机位改成先听见再切画面 | 蓝橙色块分别模拟两个机位，按零起算第195帧切换，音调在6秒起。对整段画面与音频进行比较 |
| OF079 | 四拍一切改为六拍一切 | 四种移动色标代替运动镜头。检验切点72、144、216帧，最终288帧并测最后半秒淡出 |
| OF086 | 以原字幕为基准后移600毫秒 | 五段字幕逐条核时长与位移，再同替换的音调轨起始点对齐 |

## 方法边界和复建

表格由 LibreOffice 在临时副本中重新计算，每份三次，检查器不依赖工作簿缓存值。DOCX 和 PPTX 检查原生对象，保留模板对象名以便定位。部分格式等效但对象名或样式标识不同的文件可能需人工复核。剪辑题仅使用自主生成的移动色块、进度条和合成音调。验收器逐帧降至 32×18 检查构图，并核对音频相关性，无法覆盖真实人物语义、审美、专业剪辑节奏、真人语音或不同设备的桌面操作。

只有需要重建测试材料时才运行以下命令。命令会重建固定的对照文件并更新原件摘要。请在单独副本中执行，避免覆盖自己的候选件。文件时间戳或编码器版本可能改变二进制摘要。

```sh
sh env.sh generate_office.py
sh env.sh generate_media.py
sh env.sh freeze.py
sh env.sh verify.py --self-test --report selftest.json
```

题型依据可参阅 [WordEval](https://github.com/microsoft/WordEval)、[SpreadsheetBench 2](https://github.com/RUCKBReasoning/SpreadsheetBench-2)、[PPT-Eval](https://microsoft.github.io/ppteval/)、[TimelineBench](https://timelinebench.tensortest.com/docs) 和 [AgenticVBench Pro](https://huggingface.co/datasets/philo-labs/agentic-vbench-pro)。所有文件均为本地构造的测试样件。

## 附加核验

25 个输入和对照办公文件经独立渲染，含 OF073 的配套台账，共 43 页。每页均可提取文字。逐文件摘要和页数见 [render-audit.json](render-audit.json)。索引附 8 个参考文件的 PDF 预览，批注、公式、原生对象和其他隐藏属性请以实际办公文件为准。索引采用相对路径，适合本地直接打开。
