# 来源、许可说明与使用限制

本目录记录来源与操作方法。上游软件、题目、文档、数据、界面和模型各自保留原许可。具体提交、输入路径和行号随 [任务清单](../data/tasks.jsonl) 分发。外部下载地址、版本及 SHA-256 在 [材料清单](../data/resources.json) 中。按需从原始发布者取得软件和输入，无需把上游程序、录音、笔记本或数据库放进仓库。

| 来源 | 本库如何使用 |
| --- | --- |
| [Odoo Community 18](https://github.com/odoo/odoo/tree/65925f0865665363ea837dc0334cd60a028c9b84) 和 [原版使用说明](https://github.com/odoo/documentation/tree/9a850cb73dff04c0b82be550bf68431aad712122) | 引用上游自动化流程、业务事务、原始报价单、发票和导入示例。标题和业务验收摘要为维护者归纳。官方演示数据与测试配置不代表外部客户 |
| [Vega Editor](https://github.com/vega/editor/tree/a8ecde51aa589047537b0b1de5a3fafd54548b57)、[Vega](https://github.com/vega/vega/tree/v6.5.0/docs/examples)、[Vega-Lite](https://github.com/vega/vega-lite/tree/v6.6.0/examples/specs) | 官方图库的任务标识、导出核验与结构摘要。保留原数据集的独立许可 |
| [Natural Questions](https://github.com/google-research-datasets/natural-questions) 及 [固定验证分区](https://huggingface.co/datasets/google-research-datasets/natural_questions/tree/e8103d566bef4154c2c12b17c6095ec5275840cc) | Google Natural Questions、Wikipedia 作者与标注者。收录由原始问题 ID 选择的英文查询和历史页链接。NQ 条目及其派生数据按原数据集 [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) 方式标明，保留题号和原问题。增加场景分类、多人一致性计数及答案摘要。文章版本和贡献者见各原页及其历史。按题目对应版本判分，不用作当下事实建议 |
| [LibreOffice Help](https://github.com/LibreOffice/help/tree/e564a41380abf3c7c5f5262bc574a351284ca293) | 官方公式例题和示例工作簿，各题保留帮助文件与段落 ID。文档的 MPL、Apache 等声明按原文件头执行 |
| [Exercism Python](https://github.com/exercism/python) 与 [PostgreSQL Exercises](https://github.com/AlisdairO/pgexercises) | 原 ID、对应输入位置、简短标题，练习说明、参考程序、测试和原数据库从各自固定修订读取 |
| [Git Katas](https://github.com/eficode-academy/git-katas/tree/f0aa825b4793e81cc88deadc1c5cc0ea02bb2919)、[uv](https://docs.astral.sh/uv/guides/tools/) | 原站的分支、暂存、紧急修复、快进合并和工具管理示例。Git Katas 由 Praqma 等贡献者按 MIT 发布，实际安装包按 PyPI 下载摘要核验 |
| [JupyterLab](https://github.com/jupyterlab/jupyterlab/tree/88e8203f85997960fa3f6f0a20b7eb7e6921bf49)、[reveal.js](https://github.com/hakimel/reveal.js/tree/75dff6f515d2d08df0c32cf2b7328b89425c6f25) | 依据真实文档、原项目交互测试和演示文件操作原产品。演讲者视图与观众视图独立观察 |
| [File Browser 2.63.23](https://github.com/filebrowser/filebrowser/releases/tag/v2.63.23) | File Browser 项目贡献者，见 [Apache 2.0 许可文本](FileBrowser-LICENSE.txt)。公开回放由测试实例在运行时直接采集原应用工作区，排除账号和磁盘侧栏。回放操作栏和时间轴为本库的独立工具 |
| [Himalaya 3.0.0](https://github.com/pimalaya/himalaya/releases/tag/v3.0.0) | 真实用户要求保留草稿且不误发。使用官方命令在一次性 Maildir 操作，收发身份仅用保留的 example.org 域名 |
| [MINDS-14](https://huggingface.co/datasets/PolyAI/minds14/tree/40ce77cb32a384e4d50a568e1ec39ac804019d33)、[FFmpeg](https://ffmpeg.org/ffmpeg.html) | PolyAI 语料，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 署名。分组、归一化并汇总编辑距离，音频转换只保留临时文件。库中无原始电话内容、逐字稿和身份数据 |
| [AMI Meeting Corpus](https://groups.inf.ed.ac.uk/ami/corpus/) 与 [hotato 真实录音清单](https://github.com/attenlabs/hotato/tree/ee03293e03ded9267c38c77168d1c89f0cb50f0e/corpus/real) | AMI Consortium 与 hotato 贡献者，CC BY 4.0。仅取非情景员工会议 EN2002b 的 9 个原始双通道切片，保留人工标注、开门时点和方向，不复制、合成或重新拼接说话人 |
| [StarDive](https://github.com/starixs/StarDive/commit/39f5a68281bd4a17bc2181b1e06c3fc7ab0d41ed) | 连接真实本地组件。按产品源码校验 [SenseVoice](https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17)、[FireRed](https://huggingface.co/Mazino0/fire-red-streaming-vad-onnx) 和 [Silero](https://github.com/snakers4/silero-vad) 原模型。未重分发模型 |
| [Gymnasium CartPole](https://gymnasium.farama.org/environments/classic_control/cart_pole/) | 原版软件定义的动态仿真题。不操作外部硬件，不将仿真得分当成物理设备能力 |
| [OSRM API](https://project-osrm.org/docs/v5.24.0/api/#route-service) | 采用官方路线例题。路网数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 ODbL。路线和用时仅作测量 |
| [GitHub Git Trees](https://docs.github.com/en/rest/git/trees#get-a-tree) | 根据真实用户委托对照 [Freefall](https://github.com/walidboulanouar/freefall/tree/fa158a33c32015ba89e0bc81e23e38678ca09824/benchmarks) 与 [StarDive](https://github.com/starixs/StarDive/tree/39f5a68281bd4a17bc2181b1e06c3fc7ab0d41ed/benchmarks) 的公开目录。仅记录文件名、版本与差异统计 |

用户委托只保留经归纳的业务目标和可公开的产品证据。来源栏不会链接私人聊天。原站身份、用量、密钥、原始工作区内容和未批准的外部写操作均不属于题库。

[Realtime-Bench](https://github.com/RealtimeAgents/Realtime-Bench) 为实时动作、持续变化与干预提供了参考。基准使用的环境与各自许可需分别核验。本库要求正式操作可在原产品中复跑，不借用它或历史库的仿制页面。更多来源的测量价值与适用边界见 [重点对照](focus.tsv) 和 [完整方法索引](methods.tsv)。

## 屏幕定位记录

[屏幕定位实测](DISPLAYS.md) 的任务要求来自真实用户对窗口消歧和分辨率的委托。布局控制、控件标注、观察和统计由本库完成。测试机是独立的开源产品实例，界面、工作簿、公开文档和演示样本保留原始外观。只向阅读器提供按比例压缩的实测预览，显示的预测点与目标框是可关闭的附加标记。每条记录都有原始截图摘要及软件版本。

- [Odoo 文档及报价样本](https://github.com/odoo/documentation/tree/9a850cb73dff04c0b82be550bf68431aad712122) 来自 Odoo S.A. 和各原作者，保留其 [CC BY-SA 4.0 声明](https://github.com/odoo/documentation/blob/9a850cb73dff04c0b82be550bf68431aad712122/LICENSE)。相关预览的缩放与编排按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 提供，原文档、界面商标和第三方内容仍归原权利人。
- 文件示例来自 [LibreOffice Help](https://github.com/LibreOffice/help/tree/e564a41380abf3c7c5f5262bc574a351284ca293/source/media/files/scalc/zh-CN)，说明文档来自 Project Jupyter Contributors，见 [JupyterLab 声明](JupyterLab-LICENSE.txt)。演示文件见 [reveal.js 声明](reveal-LICENSE.txt)。其他主要网页为 File Browser，见 [项目许可](FileBrowser-LICENSE.txt)。
- 使用原版 [Chromium](https://www.chromium.org/)、[LibreOffice Calc](https://www.libreoffice.org/discover/calc/)、[Thunar](https://docs.xfce.org/xfce/thunar/start)、[Mousepad](https://docs.xfce.org/apps/mousepad/start)、[Ristretto](https://docs.xfce.org/apps/ristretto/start)、[Atril](https://github.com/mate-desktop/atril) 与 [Galculator](https://github.com/galculator/galculator)。软件安装包和模型不随屏幕观察再分发。所有原始材料的固定链接、摘要和使用位置见 [屏幕输入](../data/screen-materials.json)、[其他公共材料](../data/resources.json) 和 [操作目标](../data/displays.json)。
