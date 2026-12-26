# 企业业务任务的设计与验收

新增 [126 条中文业务种子](seeds.jsonl)，分为九个业务域、38 个任务类型。每个业务域有 14 条独立场景。每条都写明语音首句、中途改口、文字补充、两个可区分的目标、受保护记录、异常情况及独立核验方式。用户只在灵动岛输入，右侧记录区可以保持隐藏和只读。

[来源索引](sources.jsonl)包含 13 项产品参考和 14 项外部评测。产品资料用于确认工作中有哪些信息和操作，评测资料用于设计输入、业务规则、干扰记录与结果检查。46 个去重后的入口或样例链接已逐个检查可访问。

## 产品能力怎样转换为业务题

- [千问办公网页端](https://help.aliyun.com/zh/qwenwork/qw-node/)列出文件处理、结构化分析和交付能力。[资料空间](https://help.aliyun.com/zh/qwenwork/cn-web-materials)支持组合不同对话里的资料及追溯来源。题目据此设置同项目多份文件，要求交付一张有凭证的差异表、交接卡或响应矩阵。
- [钉钉 7.7.0 的 CRM 示例](https://page.dingtalk.com/wow/dingtalk/default/dingtalk/xTBh68vbSjQR9kar2Nyd)从跟进记录中提取客户信息，[开放平台](https://open.dingtalk.com/group)列出了表格和待办能力。BZ117–BZ124 重点看事件迟到、回执丢失、重复建单和局部恢复。
- [通义听悟](https://help.aliyun.com/zh/tingwu/terms)区分中间转写和最终结果，支持说话人相关总结。[会话组质检](https://help.aliyun.com/zh/ccs/sca/user-guide/create-a-quality-inspection-rule-for-session-groups)展示了一个服务事件跨多次沟通的情境。BZ007 区分客户要求与销售提议，BZ040 核验是否真的收到客户确认。
- [智能招中标解析](https://help.aliyun.com/zh/document-mind/intelligent-tendering-and-bidding)介绍多标段字段关联，[PDS 投标案例](https://help.aliyun.com/zh/pds/drive-and-photo-service-ent/document-understanding-and-content-refinement)展示怎样对照技术规格和内部证明材料。BZ047 的补遗只提高一包门槛，改问二包时要恢复原始指标。
- 仓储及供应链场景参考 [Dynamics 365 询报价](https://learn.microsoft.com/en-us/dynamics365/supply-chain/procurement/request-quotations)、[入库载荷](https://learn.microsoft.com/en-us/dynamics365/supply-chain/warehousing/inbound-load-handling)和[分段运输](https://learn.microsoft.com/en-us/dynamics365/supply-chain/transportation/plan-freight-transportation-routes-multiple-stops)。审计题参考 [Dataverse 变更历史](https://learn.microsoft.com/en-us/power-apps/developer/data-platform/auditing/retrieve-audit-data?tabs=sdk)。场景中的时限、权重、权限和状态均为虚构企业的业务规则。

## 九个业务域分别检查什么

| 业务域与编号 | 工作产物和关键判断 | 可复查的外部评测 |
|---|---|---|
| 销售与客户管理 BZ001–014 | 线索归属、留存方向、销售阶段与设备配置。核对客户主键，保留未选中的对象。 | [CRMArena-Pro](https://arxiv.org/abs/2505.18878)、[CRM-Agent-Bench](https://github.com/salesforce-misc/crm-agent-bench) |
| 客户成功与服务运营 BZ015–028 | 开通清单、采用率、权益余额与客户意愿。已送达、已使用、已确认分别取证。 | [AutomationBench](https://github.com/zapier/AutomationBench)、[STATE-Bench](https://github.com/microsoft/STATE-Bench) |
| 客服工单与售后处理 BZ029–042 | 归并预览、工作小时、备件兼容性和对客草稿。核对同一故障及不同处理节点。 | [WorkArena++](https://github.com/ServiceNow/WorkArena)、[τ²-Bench](https://github.com/sierra-research/tau2-bench) |
| 商务招投标与响应材料 BZ043–056 | 公告、标段、补遗、逐项证据及澄清单。避免套用其他标段或废止版本。 | [Tendergate ProcureBench](https://tendergate.ai/benchmark)、[Procurement Lab 公开结果](https://github.com/procurementlab/procurement-bench) |
| 采购与供应商管理 BZ057–070 | 询价名单、交期、整箱约束、供给拆分及备件回收。比较条件改变时重新排序。 | [Agentic Labs ERP-Bench](https://github.com/agentic-labs/erp-bench)、[SMB Bench](https://github.com/ORO-AI/smb-bench) |
| 仓储与库存作业 BZ071–084 | 到货差异、冻结库存、库位、波次、拣选和缺货。重复扫码与有效冲销不能混算。 | [ERPBench-100](https://github.com/blobfishai/erp-agent-simulation)、[InventoryBench](https://github.com/TianyiPeng/InventoryBench) |
| 运输物流与供应链计划 BZ085–098 | 路线可行性、送货余量、物料瓶颈、门店批次和签收证据。区分业务发生与系统接收。 | [供应链模拟分析](https://github.com/deepsense-ai/agent-based-simulation-benchmark)、[ERPBench-100](https://github.com/blobfishai/erp-agent-simulation) |
| 合同履约与审计证据 BZ099–112 | 已交与已验、证明文件、变更发起人与执行方、审计覆盖和缺件。只检查履约事实。 | [Procurement Bench V1](https://github.com/procurementlab/procurement-bench)、[CRM-Agent-Bench](https://github.com/salesforce-misc/crm-agent-bench) |
| 跨业务系统协作 BZ113–126 | 字段映射、单位转换、版本冲突、重复投递、断点恢复与用途白名单。 | [Accenture ERPBench](https://github.com/Accenture/ERPBench)、[AutomationBench](https://github.com/zapier/AutomationBench) |

## 可运行部分与边界

[离线实验](lab/README.md)从每域选择 3 题。27 个独立场景各支持四种输入组合，共 108 组。19 题要求生成局部业务草案，8 题为只读查询。[标段切换示范](lab/example/sources.html)和[导出的响应表](lab/example-output/response.csv)展示了用户改口对最终产物的影响。

[自检记录](lab/validation.json)显示 108 个手写正例通过，1,104 个反例均按预期拦截。导出回读另核查了 108 组结果和 78 张业务草稿表，108 次未授权写入的导出请求均被拒绝。这些检查使用同一批场景，不重复计入独立题量。

其余 99 条为可布置的场景说明。所有实验均采用合成资料和本地事务，没有登录真实业务系统、实际投标、下单、外发、审查现实合同或改变组织权限。转写仅模拟用户话语，不代表实际收音、双工打断或说话人分离结果。原始基准的隐藏题、账号和受限制材料均未打包。产品公开功能只用于场景设计，没有据此认定 StarDive 已支持相关集成，也未运行任何产品实测。
