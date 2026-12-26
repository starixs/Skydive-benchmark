# 企业办公任务与核验依据

本组收录 **120 条原创种子，8 个领域各 15 条**。每条都给出初始材料、语音首句、改口目标、文字补充、不可改对象、验收办法和异常处置。用户只有灵动岛文字与语音两种输入渠道。右侧记录默认隐藏，仅供回看。每次改口或追加是同一任务中的一个事件，不加算独立题目。

## 产品能力如何变成可复核任务

| 编号与领域 | 使用场景 | 具体可核验的结果 | 一手参考 |
| --- | --- | --- | --- |
| OP001–015 财务报销与对账 | 费用制度、双向差异、拆分入账、期间切换、抽样底稿 | OP001 从金额相差 5 元的 F02 改为缺票的 F04，输出申请金额 30 元 | [WorkBuddy 财务方案](https://www.workbuddy.cn/enterprise/solutions/role-finance)、[DABstep](https://huggingface.co/blog/dabstep) |
| OP016–030 人事与组织流程 | 招聘流程统计、入职材料、培训、转正节点、调岗差异、交接 | OP017 切换调岗方向时从 E1 换到 E3，新入职 E4 不计作组间调动 | [WorkBuddy HR 方案](https://www.workbuddy.cn/enterprise/solutions/role-hr)、[TheAgentCompany 名册任务](https://github.com/TheAgentCompany/TheAgentCompany/blob/98b68ef82a47690c316f42fddb05baafaab56851/workspaces/tasks/admin-employee-info-reconciliation/task.md) |
| OP031–045 法务与合规材料 | 条款期限、定义、版本、附件、证据索引、披露字段 | OP031 对照第 3 条与第 6 条，分别核对增加 5 天和减少 2 天的符号 | [WorkBuddy 行政方案](https://www.workbuddy.cn/enterprise/solutions/role-admin)、[CUAD](https://www.atticusprojectai.org/cuad/)、[LegalBench](https://hazyresearch.stanford.edu/legalbench/tasks/contract_nli_limited_use.html) |
| OP046–060 Excel 与数据清洗 | 版本去重、跨表查找、公式引用、边界格式、跨期结转 | OP046 工单旧版与新版对应 7 和 9 小时。OP054 改动费率后使用新值重算 | [Excel Power Query](https://support.microsoft.com/zh-cn/excel/keep-or-remove-duplicate-rows-power-query)、[SpreadsheetBench](https://github.com/RUCKBReasoning/SpreadsheetBench)、[SpreadsheetBench 2](https://github.com/RUCKBReasoning/SpreadsheetBench-2) |
| OP061–075 BI 分析与仪表盘 | 区域联动、指标分母、下钻、同期比较、数据覆盖 | OP061 区域切换后从 25 件变成 20 件，全局基准仍为 45 件。OP062 完成率从 42.5% 变成 55.0% | [腾讯云 BI](https://cloud.tencent.com/document/product/590/73479)、[豆包工作与 iDA](https://docs.volcengine.com/docs/data-agent-private/use-doubao-work-ai-colleague-ida?lang=zh)、[千问办公](https://help.aliyun.com/zh/qwenwork/qw-node/) |
| OP076–090 行政与资产管理 | 盘点、借用期限、调拨、工位、配件、保修和用量 | OP076 台账有实物未见是 A2，反向检查是 A5。OP077 只改变到期日边界 | [腾讯文档企业版](https://cloud.tencent.com/document/product/1663/83958)、[WorkBuddy 行政方案](https://www.workbuddy.cn/enterprise/solutions/role-admin) |
| OP091–105 IT 服务台 | 事件分流、响应阈值、重复单、值班交接、材料核查 | OP092 改口后把恰好等了 60 分钟的 I2 纳入，已关单的 I4 始终排除 | [ServiceNow](https://www.servicenow.com/products/itsm/what-is-service-request-management.html)、[WorkArena](https://github.com/ServiceNow/WorkArena) |
| OP106–120 企业自动化与 RPA | 触发、去重、字段映射、重试、暂停、断点恢复和依赖 | OP107 从 4 条工作日计划切到 7 条自然日计划，真实启用次数始终为零 | [腾讯轻联](https://qinglian.tencent.com/help/docs/sHInHG/)、[WorkBuddy 定时任务](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Automation-Guide)、[Power Automate Desktop](https://learn.microsoft.com/zh-cn/power-automate/desktop-flows/actions-reference/loops) |

## 来源和边界

[来源索引](sources.jsonl) 中有 **16 项产品参考和 8 项外部评测**。产品参考用于发现工作路径、工作对象和交付样式。外部评测支撑独立结果校验、材料定位和多步骤任务设计。WorkBuddy 等官网案例描述的是产品方展示的能力。这里没有采用产品宣传数字作为测试得分，没有重跑外部题库或比较供应商排名。

逐项查看了官方产品说明、场景、项目仓库、论文或公开数据预览。表格题读取了两个公开数据包中的任务编号和字段，未复制真实工作簿。来源中的 38 个去重链接有 35 个在命令行跟随跳转后返回 200。[另外三页](fallback_checks.json) 在命令行未读到正文，分别是字节跳动官方介绍与 ServiceNow 的两份产品页，均通过网页工具读到官方内容。WorkBuddy 部分动态方案页依据官方检索正文核对。HTTP 状态只代表请求结果，不能单独证明文档内容。原始链接记录见 [links.jsonl](links.jsonl)。

金额、期限、岗位和制度均为虚构练习。财务任务只生成差异与复核材料，人事只查材料完整性、匿名台账和流程量，合同只做文本定位、版本对照和清单核验。练习不能用于判定付款、录用、人员评价、合同效力或监管合规。所有系统操作只生成本地副本或预演日志，不真实发信、付款、派单、启用定时任务或改账号权限。

## 可复现范围

[业务小实验](lab/README.md) 为每个领域提供两套微型输入和参考结果，共 16 个独立种子。分别核验原始要求、语音改口、单独补充及改口后再补充。其余 104 条是场景设计，尚未逐条制作真实工作簿或接入业务环境。[看板样例](lab/dashboard_reference.html) 可直接查看区域与分母的切换结果。

[字段与文件检查](audit.json) 覆盖种子编号、全部来源引用、任务目标差异、首句及各字段去重、实验数据与题库一致性。[验收器自检](lab/results.json) 的 208 项均符合预期，包括 64 个参考通过和 144 个负例拒绝。产品运行次数为 0，不能推断 StarDive 的实际任务成功率、语音识别或中断表现。
