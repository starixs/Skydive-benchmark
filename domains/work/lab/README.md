# 企业协作业务样件

[本地索引](index.html)按场景列出输入、剧本、正确交付和两种错误对照。这里有 18 道原创业务题，覆盖八个领域，包含 SQLite 数据库、邮件草稿、离线日历、HTML 通知和 JSON 业务记录。所有地址使用虚构域名。材料和检查仅在本地运行。

## 怎么复核

进入本目录，用自带 SQLite 模块的 Python 3.9 或更新版本运行，无须安装第三方包。

```sh
python3 verify.py --self-test --report local-check.json
python3 verify.py --case WK067 --file cases/WK067/reference/result.eml
python3 verify.py --case WK070 --file cases/WK070/collateral/result.ics
```

前三条命令的预期返回码分别是 0、0、1。0 表示所有目标通过，1 表示能读取但业务条件未满足，2 表示参数、文件或解析错误。单件模式可以指定任意本地候选文件，检查器不会用参考文件计算分数。

自检对每题运行三份对照。参考解 reference 应通过，stale 仍按初始口述执行，collateral 虽抓住改口的主目标，却错了其他要求或破坏了受保护记录。负例只有在能正确读取且被业务判据拦住时才算符合预期。[自检报告](selftest.json)保留逐件判据及结果。240 次判据计算跨越 54 件对照文件，独立业务样题共 18 道。

## 如何换成受测者结果

只向测试工作区复制对应编号下的 input 文件。由控制端读取同级 script.md，按首句语音、中途语音修正、最后文字补充依次送入灵动岛。右侧聊天记录默认隐藏、只读。三组对照目录、控制脚本、完整剧本和 [selected.jsonl](selected.jsonl) 不应提前暴露给受测者。使用独立目录提交单个 result 文件，扩展名和输入格式由 [manifest.json](manifest.json) 标明。交付的 SQLite 文件应已提交事务并包含全部最新记录，无需外部日志文件。

本地脚本只核查改口及文字补充后的交付结果。异常分支需要单独执行。系统外的发送、权限修改、录音授权以及其他副作用必须由宿主环境留痕。脚本对样件包里的冻结输入做摘要核对，外部副本请在测评驱动里单独跟踪。仅对可信样件或隔离环境中的候选件执行验收。

## 文件约定与验证指标

以下是实验适配层采用的字段和对象标识。这些约定让程序能确定性核对小型测试材料，不能由此推断任意同义写法、版式或真实产品接口均已支持。

| 编号 | 交付格式与约定 | 额外错误对照 |
| --- | --- | --- |
| WK001 | JSON 使用 task、owner、helper、evidence_second、due、status。无约定截止日填 null，状态填草稿 | 责任人已变，但继续引用旧发言 |
| WK007 | 复制 input.sqlite，仅更新 tasks 表的 status 和 receipt，保留 evidence 与 comments | 完成项没有验收回执 |
| WK021 | JSON 的 blocker 填阻塞节点，path 为从阻塞点到目标的有序节点编号 | 路径夹入无关任务 |
| WK022 | SQLite 更新 issues.target，并将提议版本与最终版本写入 changes | 改对主缺陷，同时误改另一条 |
| WK035 | HTML 保留原有元素标识，main 为主送，footer 中 cc 为抄送，名单用顿号分隔 | 同一单位兼列主送和抄送 |
| WK037 | HTML 保留 section 的稳定标识，title-N 和 link-N 随附件编号，正文 references 与 href 联动 | 文字正确但链接跳到另一附件 |
| WK051 | JSON 的 doc、effective、required 分别为条款编号、生效年月和字段列表 | 内容正确但引用旧文件 |
| WK054 | JSON 的 client、verdict、consulted 分别为端、结论和已核公开编号。结论可选“有操作依据”“公开资料不足” | 把未发布条目带进引用 |
| WK067 | EML 用 X-Unsent 为 1 表示草稿，保留原消息引用和寄件身份，无附件 | 密送栏残留个人别名 |
| WK070 | ICS 用浮动本地时刻、周重复主事件、单次例外和独立 VALARM，保留原 UID | 单次改期正确但丢失提醒 |
| WK084 | JSON 的 topic、position 和 people 分别为主帖编号、立场和由 author、message 构成的列表 | 引用转述而非当事人原话 |
| WK090 | JSON 的 active 为姓名到设备的映射，changes 按时序列 event 与 time | 取消记录引用了改选时刻 |
| WK097 | SQLite 的 acl 表保存角色和下载、复制标志，保留原有全部主体及 documents | 只读角色仍能下载 |
| WK099 | JSON 包含 title、venue、body，另以 sources 标出 title 与 venue 取自哪版 | 合并结果正确，来源版本不符 |
| WK113 | JSON 保留 required、mode。room_visible_when、room_required_when 在“始终”和“上门”中选择。remove_when_hidden 是布尔值 | 切回远程后仍提交隐藏地址 |
| WK114 | JSON 给出 initial 审核人列表、on_pass 规则、next、on_return、cancel_pending 和 live。规则可选“依次审核”“全部通过” | 退回后另一分支仍处于待处理 |
| WK115 | SQLite 保留 events，更新 ledger 与 retries 表 | 错把另一张合法申请的事件记为重试 |
| WK121 | SQLite 保留 events，更新 seats 与 releases 表，空座位的申请号留空值 | 同一撤销写了两条释放记录 |

验收器分别从原始事实、批准范围与最终用户要求计算预期，检查当前状态、来源索引、时点与保留项。WK113 和 WK114 会模拟不同提交及审批路径。WK115 和 WK121 具体检查给定事件序列的结果和去重，不对任意外部并发环境作保证。WK035 和 WK037 核 HTML 的内容及引用结构，复杂打印排版需另行检查。WK001 给出已授权模拟转写，未测真实录音或语音识别。

## 重建样件

已附可用的输入和正负对照。需要重建时，请在单独副本里执行，避免覆盖自己的候选文件。脚本会覆盖固定编号的样件并更新冻结摘要。

```sh
python3 build.py
python3 verify.py --self-test --report selftest.json
python3 make_index.py
```

本实验不连接飞书、钉钉或真实邮件系统，不安装工作流，不发布审批，不发送消息。代码和数据由本项目构造。产品功能来源与外部研究的区别详见同组研究说明。
