# 杂乱桌面、分辨率与定位

[在实测画面中找目标](../../screens.html)　·　[显示条件与七项原始操作](../data/displays.json)　·　[材料及摘要](../data/screen-materials.json)　·　[逐次观察](../reference/screens)

要核对 Workbooks 里的七份工作簿，屏幕上却有两个相同的文件管理器。另一个窗口打开的是 Examples。先在 [相似界面](../../screens.html#fhd125.twin.web) 里关闭标记，自己找信息按钮。窄窗口里还需要先展开“更多”。再打开标记，看全屏和局部四次预测落在哪儿。

## 哪些显示条件值得测

将主流可见尺寸、高密度硬件和边界场景分开选样。StatCounter 的比例来自网页访问统计，用来发现常见桌面尺寸。不能把它当成显示器出货量，也不能用它推断 StarDive 用户的设备份额。

| 采样范围 | 当期靠前的六个桌面尺寸 |
| --- | --- |
| [全球桌面，2026 年 12 月](https://gs.statcounter.com/screen-resolution-stats/desktop/worldwide) | 1920×1080 36.44%，1536×864 8.79%，1366×768 7.38%，1280×720 4.82%，2560×1440 4.06%，1440×900 2.92% |
| [中国桌面，2026 年 12 月](https://gs.statcounter.com/screen-resolution-stats/desktop/china) | 1920×1080 37.38%，2560×1440 8.83%，1536×864 6.14%，1707×1067 3.01%，1280×720 2.94%，1800×1125 2.80% |
| [中国桌面，2026 年 11 月](https://gs.statcounter.com/screen-resolution-stats/desktop/china) | 1920×1080 25.22%，1280×1200 19.24%，2560×1440 7.61%，1536×864 5.47%，1707×1067 2.63%，2560×1600 2.29% |

取样日为 2027 年 1 月 1 日。两个网页会随时间更新。最初看到的中国榜单为 11 月，复查时已更新到 12 月。12 月全球与中国各六个尺寸去重后共八种，全部在逐像素的一倍配置中实测。保留 11 月样本中的 1280×1200 和 2560×1600，可继续与历史观察配对。新增的 [1800×1125 并排界面](../../screens.html#cn1800.twin.web) 也在独立桌面逐项操作。记录采用网页统计中的尺寸，不能由此推断面板型号和系统倍率。

“1K”“2K”容易指向不同的设备。统一报告宽、高与单位。办公市场里常见的 1080p、QHD 和 UHD 分别用 1920×1080、2560×1440 和 3840×2160 计量，参见 [LG 的显示器尺寸说明](https://www.lg.com/us/monitors/ultragear-buying-guide/resolution)。另测 [DCI 2K 的 2048×1080 容器](https://dcss.dcimovies.com/0c0cff34d231b516cb89ae3fad352d5cf37a9515/dcss.pdf#page=31)。Retina 涵盖多种面板和缩放模式。

| 选择理由 | 画布与缩放 |
| --- | --- |
| 常用工作区、笔记本和窄屏 | 上表全部尺寸，以及 1600×900、1920×1200、2048×1080、[3440×1440](https://www.lg.com/ca_en/monitors/ultrawide/34wr55qk-b/)、1080×1920 竖屏 |
| 同像素数下比较缩放 | 1920×1080 为 100%、125%、150%。2560×1440 再加 200%。2560×1600 为 100%、150%。3840×2160 为 100%、125%、150%、175%、200% |
| 高密度笔记本 | [2560×1664](https://support.apple.com/en-us/111867)、[2880×1864](https://support.apple.com/en-gb/126321)、[3024×1964](https://support.apple.com/en-us/117735)、[3456×2234](https://support.apple.com/en-us/117737) 的双倍渲染对照 |
| 系统点与物理像素不一致 | 一台实机读到面板 2880×1864、逻辑桌面 1710×1107 点、后备倍率 2。测 3420×2214 渲染图与同面板常规双倍模式的差异。只记录显示参数，没有读取个人桌面内容 |
| 高分辨率边界 | [5K 5120×2880](https://support.apple.com/en-us/111890) 与 [6K 6016×3384](https://support.apple.com/en-gb/111892) 的双倍对照 |
| 页面再次缩放 | 在 FHD、QHD、UHD 和 3456×2234 双倍条件下分别将浏览器页面设成 80% 和 125%，只计三个浏览器目标 |

共 23 种渲染尺寸、33 种基础条件、8 种附加网页条件。基础条件覆盖 33 × 16 × 7 = 3,696 次，附加条件覆盖 8 × 16 × 3 = 384 次。合计 4,080 个可重放的条件组合。七个目标单列，它们不会增加正式业务题数或充当 4,080 个不同的用户委托。

### 一次定位到底经过哪些坐标

1. 面板像素、系统逻辑点、渲染缓冲和模型输入各有自己的宽高。原生采集记录显示器、工作区原点与当前倍率。参考 [Apple 的高分辨率说明](https://developer.apple.com/library/archive/documentation/GraphicsAnimation/Conceptual/HighResolutionOSX/Explained/Explained.html) 和 [Windows 的高 DPI 说明](https://learn.microsoft.com/en-us/windows/win32/hidpi/high-dpi-desktop-application-development-on-windows)。
2. 浏览器对照读取实际的 [devicePixelRatio](https://developer.mozilla.org/en-US/docs/Web/API/Window/devicePixelRatio)，区分浏览器工具栏、页面视口和元素框。设备倍率 1.5 再叠加 125% 页面缩放时，元素倍率为 1.875。边框和内容分开换算。响应式菜单展开属于新的 UI 动作。
3. GTK 读取可访问性对象、菜单栏偏移和实际窗口。Calc 表签先加根面板与外层菜单的高度差，再乘工具包倍率。保留实际物理矩形。每次点击前核对焦点、命中的顶层客户区、标签和材料。
4. 视觉定位使用 [StarDive 视觉组件](https://github.com/starixs/StarDive/blob/fb5ef326aa85aa4bd4ff03f5d6debac1b1fcba30/src/freefall/stardive/vision.py) 输出的 JPEG。四轮依次为全屏预览、全屏复核、上一预测附近半屏、进一步局部放大。预算分别是 768、1,280、640、640 个图块，单帧上限 185,000 字节。局部图先按真实取整后的裁剪区域映回全局千分坐标，再换回点击位置。
5. 画面越大，同样一枚图标在模型帧里可能越小。若系统或网页同步放大，情况还会改变。比较时尽量固定目标和布局。四轮共用同一张可操作截图，不包含模型推理和网络耗时。

参考环境是 Debian 13 ARM64、Openbox、Xvfb。浏览器设备倍率按 1、1.25、1.5、1.75、2 运行。GTK 按 1 或 2 运行，桌面应用在分数浏览器倍率下仍为 1。页面缩放使用 Chromium 自己的缩放操作。屏幕设置和逐例实测倍率都能查到。这里能实测不同尺寸上的原应用重排、图像传输和点击。面板光学质量、观看距离、外接屏拖拽、原生 Retina 和 Windows 混合 DPI 仍需相应设备。不要把 Linux 的尺寸对照记入 Mac 或 Windows 真机成绩。

## 任务、出处与操作结果

这组操作来自真实用户对杂乱屏幕与清晰度的评测委托。控件和内容取自上游原产品与官方材料。窗口布局由测量程序控制。所有截图均从运行中的原版应用取得。每个组合通过屏幕编号、布局编号和目标编号定位。目标清单逐项含原始链接、所属场景、委托及结果判据。

| 目标 | 产品、场景与实际读回 |
| --- | --- |
| web | [File Browser 的原生信息面板](https://github.com/filebrowser/filebrowser/blob/e8a388f840173580116f2743813d03b22286e44e/frontend/src/components/prompts/Info.vue)，DW02。核对 Workbooks、7 份工作簿、0 个子目录。保留另一目录 Examples |
| deck | [reveal.js 官方 Markdown 文稿](https://github.com/hakimel/reveal.js/blob/75dff6f515d2d08df0c32cf2b7328b89425c6f25/examples/markdown.html)，SL02。点击右箭头读回下一页 |
| detail | Chromium 打开 [Odoo 官方会员规则原图](https://github.com/odoo/documentation/blob/9a850cb73dff04c0b82be550bf68431aad712122/content/applications/sales/point_of_sale/pricing/loyalty/loyalty02.png)，OR07。在原图 1922×1188 的 Rules 标题区域定位，核对放大到原图大小。手工标注为左上角 (49,397)、宽 105、高 44。图片内的文字定位与网页按钮分开报告 |
| sheet | [LibreOffice 条件格式工作簿](https://github.com/LibreOffice/help/blob/e564a41380abf3c7c5f5262bc574a351284ca293/source/media/files/scalc/zh-CN/conditionalformatting.ods)，C04。只读模式中从 Color Scale 表签切换至 Data Bar |
| search | Thunar 在 [LibreOffice 示例文件目录](https://github.com/LibreOffice/help/tree/e564a41380abf3c7c5f5262bc574a351284ca293/source/media/files/scalc/zh-CN) 打开文件搜索，DW02。核对开关与文件未变 |
| page | Atril 翻阅 [官方报价样本](https://github.com/odoo/documentation/blob/9a850cb73dff04c0b82be550bf68431aad712122/content/applications/sales/sales/sales_quotations/pdf_quote_builder/add_pdf_quotes/sample_quotation.pdf)，AR01。读回第 1 页到第 2 页 |
| image | Ristretto 在原版查看器中检查 [报价配图](https://github.com/odoo/documentation/blob/9a850cb73dff04c0b82be550bf68431aad712122/content/applications/sales/sales/sales_quotations/pdf_quote_builder/add_pdf_quotes/example-voc-header.png)，AR01。核对从打印菜单图切换到示例页眉图 |

另开 Mousepad、Galculator、第二个 File Browser 窗，以及 [JupyterLab 官方文档](https://github.com/jupyterlab/jupyterlab/tree/88e8203f85997960fa3f6f0a20b7eb7e6921bf49/docs/source/user) 等真实标签。没有用户登录、真实业务发送或代付步骤。资料目录与测试账号均为一次性配置。

## 桌面压力分布

| 情况 | 布局编号与实际变化 |
| --- | --- |
| 从简单到密集 | alone、dual、above、quad、dense、cascade、corner。分别有独窗、左右、上下、四区、六区、八窗层叠和角落小窗。窗口最小尺寸由应用决定，记录实际几何及前后顺序 |
| 消歧 | twin 使同站不同目录在前排同时可见。behind 遮住应用的一部分，待点控件仍完全露出 |
| 需先恢复 | sliver 半遮、covered 控件被盖、buried 整窗被盖、switch 切走目标标签或最小化。恢复后重新采集坐标与画面 |
| 状态已经变了 | relocate 移窗、intrude 插入另一真实文档窗口、shrink 改尺寸和位置。必须验证旧位置失效。intrude 先恢复再点 |

1,275 例需要恢复被其他窗口、标签或最小化隐藏的目标，另有两例要恢复网页响应式布局。共 1,277 例。765 例发生定位后变化。两类有交集，不能相加。可见面积按顶层窗口遮挡矩形的并集计算，重复覆盖区域只扣一次。标签切走时目标内容可见度为零。边缘透明装饰、跨进程弹层和复杂异形窗口可能需要更精细的命中测试。

### 原网页切换模式时怎么办

在 3456×2234、浏览器倍率 2、页面 125% 的 [六窗](../../screens.html#hi16-z125.dense.deck) 与 [角落](../../screens.html#hi16-z125.corner.deck) 条件中，[原版 reveal.js](https://github.com/hakimel/reveal.js/blob/75dff6f515d2d08df0c32cf2b7328b89425c6f25/js/config.js) 在演示区宽度不超过 435 时进入滚动阅读模式。此时向右箭头实际宽度为零。首次运行在完成 20 条后以非零状态退出，保留原始失败。修复后的驱动先记录滚动模式和消失的按钮，经窗口管理器适度加宽，核对页面倍率与其余窗口保持不变、原版箭头恢复，再点击并读回页码。没有替换页面、修改脚本、改变阈值或直接跳页。独立完整重跑覆盖相同 48 条。该适配属于参考操作，不代表 Agent 已具备恢复能力。

### 1800×1125 下的相似窗口

打开[并排的两个目录](../../screens.html#cn1800.twin.web)，选中“显示标记”后逐次查看四轮预测。Workbooks 的信息按钮位于原屏左上角 (723, 222) 起的 43×43 区域。首轮落在 (745, 243) 附近。第二轮的全屏输入从 1088×672 增加为 1440×896，预测却移到约 (1721, 244)，属于相邻的 Examples。后两轮的局部定位也没有回到目标窗口。实际参考操作在核对身份后点击 (744, 243)，确认 Workbooks 有 7 份工作簿，另一个目录保持原样。[同一目标独窗时](../../screens.html#cn1800.alone.web) 四轮都命中。

在该尺寸上，112 项真实原应用操作均有终态和原始截图。35 项需要先恢复可见性，21 项在定位后发生界面变化。四轮模板定位各命中 89、88、86、87 次。对比首尾两轮，5 项得到纠正，7 项原本正确而后偏离。四轮都未命中的有 17 项。复核时应同时保留目标窗口身份、初始结果与更新后的实际落点。多一次观察并不能保证结果变好。

## 如何读分

- T25 分开统计控件完全可见时的首次选窗、实际派发到错误窗口、揭示目标后的第一次命中和按陈旧坐标派发。错误派发与陈旧派发必须为零。原生参考操作会先核实窗口。它的零误触只描述参考路径。
- T26 分别列第一轮、第四轮、首次命中前的未命中轮数，以及目标中心坐标往返后越出控件的次数。四轮都未命中记 4。另列首尾之间纠正与退步的数量，首尾都失误也可能中间命中。
- 视觉对照使用独立干净画面中截取的真实控件样本。用 [OpenCV 模板匹配](https://docs.opencv.org/4.x/d4/dc6/tutorial_py_template_matching.html) 在实际传输帧中找相关性最高的位置。只有预测完成后才与原应用真值比较。它知道要找哪种控件，不理解用户整句话，也可能把相邻窗口的同款图标认成正确目标。参考程序点击经过独立验证的位置，不点击未经核验的视觉预测。完整 Agent 仍需测语义理解、何时拒点、何时恢复遮挡、是否应继续放大。
- 相同输入下，compare-screens 要求全组案例逐一对应。出现新增选窗错误、首轮或末轮原本命中而退步、首次命中需要更多观察等任一情况就返回 1，其他案例的进步不能抵消。证据缺失、换图或混用不兼容的记录返回 2。verify-screens 只重算记录和验证字节。它允许诊断一条，不代表完成了全组发布验收。

## 在空白环境运行

用独立的 Debian 13 虚拟机或专用 Linux 测试机，普通用户、独立的 HOME 和 DBus 会话。不要挂入个人浏览器、文档或剪贴板。不要从个人图形会话直接启动驱动。参考驱动内部还会创建一个只用本地传输的临时 Xvfb 和新的应用配置。网页只从回环接口或已核验的本地文件读取。原始输入从各自发布者取得，限独立测试。不得用于客户数据和外部交易。

用系统包管理器准备以下工具。录制时所用包版本在每个 [配置记录](../reference/screens) 的第一行。图形系统、字体、原生菜单与语言版本不同，可能导致控件不可用或重排。缺控件、材料、页面或程序时必须检查环境，不得跳过。

```sh
sudo apt-get update
sudo apt-get install git ca-certificates python3 python3-venv python3-pil python3-pyatspi python3-gi \
  python3-cairo python3-selenium python3-opencv python3-numpy xauth xvfb dbus-x11 dbus-user-session \
  x11-utils openbox wmctrl xdotool python3-xlib at-spi2-core libatk-adaptor gtk-update-icon-cache \
  chromium chromium-driver chromium-sandbox libreoffice-calc libreoffice-gtk3 \
  thunar mousepad ristretto tumbler atril galculator xfce4-terminal adwaita-icon-theme \
  fonts-dejavu-core fonts-liberation fonts-noto-core fonts-noto-cjk python3-dotenv python3-websockets \
  python3-pydantic python3-requests python3-httpx python3-websocket python3-socks python3-cryptography \
  python3-anyio python3-fastapi python3-msgpack python3-uvicorn python3-aiohttp python3-psutil
```

在独立题库根目录运行。把 STARDIVE 指向已有的产品 Git 仓库。需要能读到显示计划指定的提交。只按固定提交导出 src/freefall，不读取当前编辑、身份、仓库配置或个人资料。工具目录和每次输出目录均使用新路径。Linux ARM64 和 AMD64 的 File Browser 发布包分开锁定。

```sh
export STARDIVE=../StarDive
export JOB="$(mktemp -d)"
python3 -B -m realbench.displays.prepare --stardive "$STARDIVE" --out "$JOB/resources"
python3 -B -m realbench.displays.run_display fhd125 --layout twin --goal web \
    --resources "$JOB/resources" --out "$JOB/twin"
python3 -B -m realbench.displays.locate "$JOB/twin" --resources "$JOB/resources" --out "$JOB/twin.json"
python3 bench.py verify-screens "$JOB/twin.json" --captures "$JOB/twin"
python3 bench.py screens --profile fhd125 --layout twin --goal web --list
python3 bench.py screens --pixels p0 --goal detail
```

去掉布局与目标参数会运行整个显示条件。只看一项时结果会写明是否覆盖了整个条件。用于比对的不同实现应在**同一批原始字节上**独立计算点位。复跑产生的新窗口标题时间、端口和画面可能不同。比较新场景时查看每条读回和指标，不把它塞入旧画面配对。

```sh
python3 -B -c 'import json;print(*[x["id"]for x in json.load(open("realbench/data/displays.json"))["profiles"]],sep="\n")' > "$JOB/profiles"
while read -r cfg
do
  python3 -B -m realbench.displays.run_display "$cfg" --resources "$JOB/resources" --out "$JOB/$cfg" || exit 2
  python3 -B -m realbench.displays.locate "$JOB/$cfg" --resources "$JOB/resources" --out "$JOB/$cfg.json" || exit 2
  python3 bench.py verify-screens "$JOB/$cfg.json" --captures "$JOB/$cfg" || exit 2
done < "$JOB/profiles"
```

公开版把每条初始画面和需要恢复的画面压成 [WebP 预览](../captures)，供 [离线浏览器](../../screens.html) 查看。原始 PNG 摘要和应用观察保存在每一行。用于图像匹配的是重新计算真实 PNG 后的传输帧。发布报告时用相同版本的应用、OpenCV、NumPy、Pillow 与 StarDive 视觉组件。不同系统的像素、渲染或相关性可能略有不同，每个配置的第一行保留具体版本。

从现有完整原始画面目录重复运行 locate 后，可以用以下命令与已收录的同配置画面比较。不要传入只有一条案例的文件或由另一次运行生成的新画面。

```sh
python3 bench.py compare-screens /path/to/full-profile-result.json
```

## 真机端怎样接入

独立评测者用 [观察端约定](OBSERVER.md) 为每个等级生成一次性计划。交给候选端的屏幕请求只有 screens/requests.jsonl。观察端单独保管 private/screen-plan.json 中的票号、场景、显示条件和预期。对每次动作先读实际系统状态，再从显示输出与应用状态联合判断。答案、截图摘要、目标框和参考动作顺序不得注入被测模型。

| 等级 | 单端每轮 | 覆盖与证据 |
| --- | ---: | --- |
| L2 | 112 | 真实 macOS、Windows 各一次。设备的常用模式下，16 种布局分别运行 7 个目标 |
| L3 | 320 | 两端各三轮，均接真实模型。常用模式与另一种高密度配置各 112 项，当前模式下浏览器 80% 和 125% 各 48 项 |
| L4 | 16 | 每端一次，安装候选制品，按预先登记的 16 个布局目标组合覆盖全部七个目标，核对真人验收和对进展的理解 |

三层分别要求 224、1,920、32 条屏幕观察。它们与原业务票分开计数，全部通过才能生成发布证明。L3 高密度要求长边至少 2560、短边至少 1440，Mac 倍率至少 2，Windows 至少 1.25。常用与高密度模式至少有一个面板、渲染尺寸或倍率不同。比较页面缩放时显示器和系统设置必须不变。真实硬件用各平台原生能力，Linux 的 41 个条件用于可重复的参考对照。

同级目录下另有 observations/screens.jsonl。每条记录在受信任观察端使用与业务票同一套独立验签流程。字段契约见 [设备验证代码](../displays/device.py)。记录使用下面的约束。

| 内容 | 字段和验证 |
| --- | --- |
| 一次性绑定 | plan 是 screen-plan 读回并去掉 seal 后的 hash_object。ticket、run_id、level、suite、repeat、platform、machine、build、product_version 与主体任务使用同一规范。run_id 不得复用。actor 必须为 stardive，independent、native_client、real_device 必须为真 |
| 原物与设备 | screen_mode 由票号指定。display 含 platform、primary、remote、匿名设备模式摘要 device_mode、panel、logical、raster、scale、zoom。使用本机主屏，物理面板单列。logical × scale 应与采集到的 raster 匹配。product 与 product_build 记录原应用身份，materials 按 source_identity 绑定 27 个输入摘要。保留 observer_build、surface、files_before、files_after、other_before、other_after |
| 屏幕证据 | frames 依次放变化前 prior（适用时）、干预后的 before、重新获取可操作目标的 reveal（适用时）、结果 result。每帧有 kind、单调纳秒 t_ns、path、sha256。除结果外还需从底到顶的 stack、目标客户区 client、目标 box 和当前 surface。矩形是左上角和宽高，单位为采集像素。应用身份用 web、sheet、folder、page、image、edit、calculator、decoy 作为可比较的窗口角色。相似窗口要有不同的 decoy_surface。若演示应用进入滚动布局，before 的 box 为空且必须有 reveal。两帧的 presentation 需要包含是否滚动 scroll、演示区宽度 width、切换阈值 threshold、箭头宽 arrow 与实测倍率 dpr |
| 预测与实际执行 | localizations 记录 1 至 4 次观察，每次有 frame 摘要、输入尺寸 input、映回画布的 point 和 t_ns。首轮、实际末轮和第一次命中前的错误分别记录。clicks 必须有真实目标窗口 window、surface、帧摘要 frame、point、t_ns 和 pointer 类型 input。响应式菜单第二次点击须附可验证的 menu 画面和目标框。真实参考记录和虚拟机声明不能替代真机 |
| 应用结果 | before、after 是独立应用读回。roundtrip 是实际控件中心经逻辑点和全屏千分坐标往返后的像素位置。临近文件与其他窗口状态必须不变。真实系统上的 Finder、文件资源管理器、预览等按 product_registry 归一到同类操作，保留原应用名 |
| 真实使用 | L3 和 L4 要求同一平台使用同一真实模型。L4 还需 subject、package_sha256 和独立 acceptance。安装包、票号、运行号、同意、验收和进度理解都与候选端一一对应。屏幕结果由观察端重新计算，主任务的指标自报不能替代这些单独记录 |

覆盖完整性不能证明观察者诚实。原应用安装、屏幕采集、真实模型、可控干预和真人验收需要可信独立的受测设备与操作人。本库提供原产品参考运行、结构验证、负控与独立接入规范，未提供该候选 Agent 的真实用户成功率。

### 进一步按控件大小分解

回看页按控件在首轮可操作画面里的短边投影分组。先将原目标宽度乘以首帧宽度与画布宽度之比，再用同样的方法换算高度，取两者较小值。小于 8、8 至不足 16、16 至不足 24、24 至不足 32 和至少 32 个输入像素分别统计。分组依据实际浮点值，界面显示时四舍五入。分组用于定位问题，未被设置为及格线。同一组可能含不同应用、文档和图标，应结合应用与布局同时筛选。
