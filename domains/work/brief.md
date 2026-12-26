# 业务协作题的取材与边界

本组有 128 条中文原创种子，分成八个业务领域。来源表为 12 条产品能力参考和 6 项外部评测，前者按功能拆分，同一产品可占多条。逐条记录可查的官方说明、论文图示、任务编号或数据结构。本次核对了 32 个不同的来源链接，含样例页。链接在检查时可达，登录限制、租户授权、地区和版本仍可能影响实际可用性。

## 产品能力如何进入任务

[字节跳动的正式介绍](https://www.bytedance.com/newsroom/introducing-doubao-work?locale=zh)将对应产品称为“豆包工作”，举例说明可结合群聊、共享文档和会议纪要编制团队周报。这组以此设计跨来源的状态核对，避免把计划、已提交和已验收混为同一件事。[腾讯 WorkBuddy Enterprise](https://cloud.tencent.com/document/product/1831/134399)说明周期任务如何配置工作空间和执行时间。[千问办公产品页](https://www.aliyun.com/benefit/scene/qwenwork)介绍在处理过程中查看进展、调整要求与继续编辑交付件。由此设计的模拟任务允许用户在执行中改口并追加条件，所有定时触发仅在本地事件流中预演。

| 场景与题号 | 主要取材 | 验收重点 |
| --- | --- | --- |
| 会议与行动项 WK001–018 | [飞书智能纪要](https://www.feishu.cn/content/article/7594772423082396858)、[AliMeeting4MUG](https://github.com/alibaba-damo-academy/SpokenNLP/tree/main/alimeeting4mug)、[QMSum](https://aclanthology.org/2021.naacl-main.472/) | 复听位置、角色归属、承诺、提交与验收分开处理 |
| 项目与研发协同 WK019–034 | [飞书项目软件研发模板](https://project.feishu.cn/home/template/rjkf) | 需求和缺陷关联、阻塞路径、迭代及验证版本 |
| 公文与长文档 WK035–050 | [WPS 公文模式](https://help.wps.cn/c/docs-cjwt/2113567268114460674?entry=category&from=docs-cjwt) | 版头版记、主抄送、原文保护、交叉引用与分页 |
| 知识检索与内训 WK051–066 | [飞书 Aily 问答规则](https://www.feishu.cn/content/23r9cfyr)、[EnterpriseRAG-Bench](https://github.com/onyx-dot-app/EnterpriseRAG-Bench) | 条款适用范围、证据完整性、生效时点、缺证与弃答 |
| 邮件与日历 WK067–082 | [飞书日程邀请](https://www.feishu.cn/hc/zh-CN/articles/141615748254-通过邮件发送日程邀请)、[WorkBench](https://proceedings.colm.cc/paper_files/paper/2024/hash/cb9e74b26c174b60e94e14c73646a55d-Abstract-Conference.html) | 收件人、回复线程、事件例外和消息草稿 |
| 即时通讯与协作 WK083–096 | [飞书会议群组](https://www.feishu.cn/hc/zh-CN/articles/360024859654-使用会议群组)、[SlackBench](https://arxiv.org/abs/2611.05512) | 群与作者消歧、引用及转述、撤回事件和有效报名 |
| 多人协作与权限 WK097–112 | [飞书云文档版本管理](https://www.feishu.cn/hc/zh-CN/articles/263283633266-在文档中使用版本管理功能) | 三方合并、权限继承、可见范围和保护其他编辑者 |
| 低代码表单与审批 WK113–128 | [飞书 aPaaS](https://ae.feishu.cn/hc/zh-CN/articles/401587315107)、[审批表单](https://www.feishu.cn/content/860027653150)、[AutomationBench 1.5](https://zapier.com/blog/introducing-automationbench-1-5/) | 动态字段、并行审核、撤销、重复事件与迟到回调 |

## 评测使用边界

- 所有指令从灵动岛输入，先口述、再口头改口、最后打字补充。右侧记录默认隐藏且只读，任务不要求在其中点击、选择或编辑。异常条件由注入器单独触发。
- 产品文档用于选工作场景，外部评测用于选取证据和判定方式。应用名称并不代表实际运行过该产品。题目中的审批条件、编号、单位名和时限是本地测试设定，均不替代真实制度、发文审批或权限。
- [18 道独立实验](lab/index.html)用 Python 标准库运行。每题配参考解、未响应改口的错误解和主目标正确但附加条件或保护项有误的错误解。自检 18 个参考件通过，36 个错误件被业务条件拦截，解析错误 0。参见 [逐项报告](lab/selftest.json)。其余种子是测试设计，不能折算成已运行样题。
- 每题的一次正反对照没有测量产品的真实工作完成率、语音识别、真人响应延迟或多次重复成功率。外部基准的分数不得直接与这里的对照结果比较。
