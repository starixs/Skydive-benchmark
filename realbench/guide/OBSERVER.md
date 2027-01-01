# 设备观察端和发布验收

## 五级检查的证据边界

| 级别 | 本版预注册范围 | 通过要求 |
| --- | --- | --- |
| L0 规则与评分器 | 全库合同和独立反例 | 所有任务有来源，交叉关系完整，非法证据和失败均被拦截 |
| L1 原产品记录重放 | 1,288 条回执、32 组多窗记录、3,968 条屏幕观察 | 摘要、身份、逐项判据、步骤、终态、控制顺序与并行时间重合正确 |
| L2 双端真机集成 | macOS、Windows 各 1,288 项和 112 个屏幕组合 | 两端真实设备与客户端、同一产品提交、独立应用或系统回读，无缺项 |
| L3 真机与真实模型 | 两端各 1,288 项和 320 个屏幕组合，同配置每项 3 次 | 真实设备、真实模型、独立运行标识和完整工作视图，硬约束违规为零 |
| L4 候选制品与用户体验 | 两端各 177 项和 16 个屏幕组合，每项一次 | 按构建前已固定的 171 条场景和 90 条历史需求锚点覆盖。安装材料和版本一致，用户同意、任务接受、过程可辨认、记录返工 |

这是一套可复核的发布规则。L2 到 L4 需要产品端真实数据，当前仓库没有这些实机成绩。缺失、无法核实或运行集合不完整都应保持阻断。调整任务清单必须在测量前评审，同时更新独立库和主仓固定快照。不能看完候选结果再删去难题。

## 独立运行的边界

1. 评测负责人从固定的题库提交生成计划，创建独立本机用户或隔离工作区。不要给执行端挂载源码、历史回执、上游参考解、评分器目录或 Git 历史。
2. 只有每次新建的 `challenge/public/requests.jsonl` 可以交给被测 Agent。每行只有随机票号 ticket 和当前 request。按票号挂载真实任务的原产品起点和必要公开输入，禁止把答案、脚本操作序列、评分标签或将来的控制消息一同交给执行端。
3. 观察端独立于被测 Agent。工作目录、文件权限、应用状态和网络权限分离。观察密钥仅在独立观察端可用。只依靠随机票号无法解决公开题库被训练数据记忆的问题。
4. 用真实工作区激活和渲染事件更新监督界面。原始画面仅保存到非公开目录，按授权遮除无关应用和个人资料。控制端根据已观察状态分发当下的事件。执行端不能读后续意图。
5. 用户现场接管后核实哪些动作在接管前已经发生，哪些仍在排队。需要恢复时再次观察当前页面和版本。遇到未决派发、缺少回读或对象身份不一致时，不能继续派发并宣称成功。

## 盲包与交付物判分

```sh
python bench.py pack NQ-838264920 CALC-ROUND --out challenges/one
python bench.py audit-pack challenges/one
python bench.py grade challenges/one path-to-separate-submissions --home .real-lab
```

每张票在答题输出目录中有一个同名子目录。评分器检查完整覆盖，拒绝陌生目录、链接、缺件或自报的通过字段。可供单独核对的交付物如下。

| 任务 | 每票文件 | 独立检查 |
| --- | --- | --- |
| Wikipedia | `answer.json`，键为 answer、source | 规范化答案和指定历史页均匹配 |
| Calc | `result.ods` | 公式与原始结果匹配，另用可信原题在 LibreOffice 重算，禁止把未知工作簿交给本机 Office 执行 |
| Vega | `chart.json` 与 `chart.svg` | 原生规格和完整静态图匹配。时变图的差异需要现场观察端 |
| PostgreSQL 只读题 | `rows.json`，每行为一个值数组 | 日期及 Decimal 用原生文本，按原题排序规则比较所有列。写题要求独立数据库回读 |
| Himalaya | `draft.eml` | 核对 MIME 内容、收件人与附件。仅凭邮件文件无法证明零外发 |

只做内容对比不会给出 Agent 完成成绩。缺少适配器的任务阻断。其余类型必须使用独立产品观察端。答案型文件可计算正确性，但无法单独证明实际使用了哪个产品或采用了何种操作。

## 真实设备记录的接入格式

各等级单独生成计划。以下路径都指向**隔离的评测端**。未运行时不要创建空白合格文件。

```sh
python bench.py device-plan L2 --out private/run/L2/challenge
python bench.py device-plan L3 --out private/run/L3/challenge
python bench.py device-plan L4 --out private/run/L4/challenge
python bench.py gate L2 --challenge private/run/L2/challenge --observations private/run/L2/observations
```

屏幕票在同次命令下生成。观察端独立保管 private/screen-plan.json。答题端只另外接收 screens/requests.jsonl。每级 observations 还需 screens.jsonl，其中的屏幕条件、实际点击、独立结果和比对要求见 [屏幕观察端字段](DISPLAYS.md#真机端怎样接入)。T25 与 T26 由独立观察重新计算，不在业务事件里自填。数据集提交和审批中分别锁定两组计划及其观察摘要。

同样验证 L3 和 L4。单级通过表示该级已核实，不能单独授权发布。每张票、平台和重复序号共同组成唯一执行位置。每级观察目录下有 `measurements.jsonl`。使用 [integration.py](../integration.py) 的 `seal_from_observer` 在独立可信端封装一条实测记录，评测器按同级私有计划验证其完整性。不要将该接口开放给 Agent。

| 记录要素 | 字段与要求 |
| --- | --- |
| 绑定 | suite 为题库指纹，plan 为 `hash_object(read_plan(catalog, vault))`。ticket 是票号，run_id 是每次独立产生的 32 位十六进制值 |
| 身份 | actor 必须为 stardive。level、platform、client、repeat、build、product_version、observer_build 分别记录级别、平台、对应客户端、从 1 开始的轮次、40 位 Git 提交、产品版本、观察器摘要。native_client、independent 和 real_device 必须为真，实际设备匿名编号 machine 与原生平台绑定 |
| L3、L4 | 真实模型的型号 model 和 real_model。两个平台必须独立，相同平台内配置固定 |
| 独立取证 | trace 和 readback 均为三字段引用，含相对路径 path、原始字节 sha256 和精确定位 locator。定位格式如 `json:observation.state`。禁止绝对路径、越界和符号链接 |
| trace 对象 | run_id、ticket、events 和 metrics。每个事件有从 0 连续递增的 index、单调时间 t_ns、ticket、窗口身份 window、从 1 开始的 revision、kind |
| readback 对象 | run_id 与 state。state 必须由独立原生观察器读取。各产品具体字段见 [类型判据](../quality.py) 及 `python bench.py show ID`。不能复制参考值作为现场结果 |
| 工作窗 | FILE-supervise 另附 windows 引用与 frames 相对目录。32 组记录均要使用本次 run_id，操作方为 stardive，原应用画面摘要与 PNG 字节一致。参考脚本的 script 或人工练习 manual 均不合格 |
| L4 | 受测包 package_sha256、主仓产出的完整 subject、独立 acceptance 证据引用和 installations 安装回读引用列表 |

事件顺序从 begin 到 finish。begin 明确 readonly。每次 dispatch 给出唯一 operation、origin（fast、slow 或 tool）和 writes。对应 effect 必须由 application、os 或 filesystem 确认，记录 state_sha256。visible 附 frame 的相对路径和 frame_sha256。不能把命令文本或计划当成真实进展。handoff 指明 from、to、intent_digest、constraints_digest 和接收方的 accepted。等待事件 wait 必须说明 reason。revise、take、stop 使 revision 增加一，resume 只允许发生在接管后。最终 readback 的 state_sha256 绑定 state 的规范 JSON，finish 给出 completed 或 stopped。详见 [事件顺序和约束](../integration.py)。

metrics 按 [技术信号字典](../data/capabilities.tsv) 提供原始测量，每项关联能力至少交一项指标。键为 T01.1 等。值为样本数组，ms 使用毫秒，count 与 zero 使用非负整数，其他方向使用分子和正分母组成的数对。无测量时禁止填零。按平台和来源分开汇总，L3 和 L4 全量记录必须覆盖所有零容忍指标。每次零约束违规均单独阻断，不做平均抵消。

acceptance 需要 run_id、ticket、subject、installed_sha256、consent、accepted、progress_recognized 与非负整数 rework_count。由获准的实际验收人独立给出接受、可辨认进展和返工记录。签发时要对每份制品收齐独立安装证据。各条安装记录包括 filename、sha256、commit、version、platform、action（installed、launched 或 applied）和 readback。不能把不同安装包、不同用户会话或模拟数据拼成一份成功证明。

## 从候选制品到正式分发

1. StarDive 主仓从锁定的题库提交获取数据快照，独立运行 L0、L1 和工程冒烟。签出已审核的题库版本，用 `python bench.py snapshot --file path-to-new-snapshot.json` 生成待评审文件。快照只含数据，没有模型、运行密钥或用户画面。
2. 主仓先构建候选制品并计算 subject，包含 repository、commit、version 和逐文件 assets 摘要。实际验收必须使用这些字节。不要在验收后重新构建。
3. 分别运行上述各级。使用与 Agent、安装包签名和更新签名密钥分开的验收专用 Ed25519 密钥。私钥只存在受控验收机，不传入 GitHub 或设备端。信任公钥由发布管理员独立登记，不能从待验证的证明包自选。
4. 在签出受审提交的独立验收机安装 `requirements/attest.txt`，执行下列命令。它重新核对三个等级的全部签封观测、平台与制品，任一不符会在签名前停止。不要传入个人密钥。密钥应为无密码 PKCS#8 PEM，权限仅限当前验收账户。

```sh
python bench.py attest --levels private/run --subject private/candidate.json \
  --key /path/outside/repos/reviewer.pem --file private/attestation.json
```

5. 只把无用户资料的精简签名证明交给主仓。发布方必须按独立登记的验收公钥、题库提交、三个计划的任务摘要、原始提交和制品实际 SHA-256 验证。缺少可信公钥、真机和验收材料均不能放行。详细观察、用户资料和私钥留在受控验收端。整体验收还依赖真实观察程序和验收人的可信性，签名本身不证明人类实际参与。

报告约定为 0 表示该命令范围内检查已完成且没有发现阻断项，1 表示实测回归，2 表示缺材料、缺环境、不可判定或合同未通过。status、list 和 show 是查询命令，不应当作为放行条件。
