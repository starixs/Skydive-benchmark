# 原产品复跑

## 用独立环境启动

所有命令在仓库根目录执行。先用 `python3 bench.py prepare ID` 查看明确列出的下载对象和摘要。加 `--fetch` 才会下载，目标默认为 `.real-lab/`。可用 `BENCH_HOME` 或 `--home` 指定专用目录。禁止把个人浏览器资料、业务数据库、邮箱、密钥或客户文件设置成材料目录。

复现下面全部网页和数据库功能的实测环境是 macOS arm64、Python 3.12、独立 Chromium 配置和仅绑定本机的服务。Linux 可使用相应的发布包和依赖，所有适配器在 Windows 上的完整实机成绩未测。浏览器、模型、数据库及系统依赖缺失时直接报告阻断。下例使用 uv，常规 venv 与 pip 也可以。

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements/real.txt
source .venv/bin/activate
python -m playwright install chromium
python bench.py prepare --product lab --fetch
python bench.py prepare --product deck --fetch
python bench.py run SLIDE-present SLIDE-overview --watch --out .local-runs/presentation
```

| 产品或输入 | 材料选择 | 原生运行方式和核验 |
| --- | --- | --- |
| Git Katas | `--product git` | 使用临时 HOME 和本地练习仓。启动脚本与依赖均验摘要，禁止远端写入 |
| Exercism Python | `--product python` | Python 在临时练习目录运行上游参考解和原始测试，核对测试集合，跳过不能算分 |
| PostgreSQL Exercises | `--product pg` | 安装 PostgreSQL 16。使用新建的本地集群、官方俱乐部数据和固定查询，写题核对三张表后回滚 |
| 执行计划 | `SQL-plan` | 只读事务中获取 EXPLAIN ANALYZE、缓存、耗时和实际结果。优化器单位不可换算成货币 |
| LibreOffice Calc | `--product calc` | 用本机 LibreOffice 的 `soffice`，或设置 `BENCH_OFFICE`。按帮助文档段落提取例题，原生计算并读回 ODS |
| PDF | `--product pdf` | 另装 Poppler 的 `pdftoppm` 及 LibreOffice。原件留在材料目录，渲染和复算在输出目录 |
| 邮件 | `MAIL-draft` | 独立 Himalaya 3.0.0 和 Odoo 价目表。仅本地临时 Maildir，不配置 SMTP |
| 环境维护 | `--product uv` | 先装 uv。使用官方 Ruff 0.14.13 和 0.14.14 发行包，整个任务在独立工具目录离线运行 |
| JupyterLab | `--product lab` | 为 Jupyter 启动专用 Python，回读原生文件和内核结果。只运行固定上游示例笔记 |
| 放映 | `--product deck` | 本地启动原版 reveal.js。讲者窗与观众窗分别观察。原应用不插入仿制控件 |
| 原站资料 | `--product wiki` | 下载 Google Natural Questions 验证分区，按原问题 ID 定位历史网页与多数答案。原站不可达不会换成缓存网页 |
| GitHub 对照 | `REPO-compare` | 只读查询两个公开 Git 树。固定版本，遇到截断或不可用则阻断 |
| 原站出行 | `ROUTE-berlin` | OSRM 官网公布的 3 个柏林坐标。原站实际返回的里程和时间可能变化，校验顺序、路段和合计 |
| 音频归档 | `MEDIA-lossless` | 需要 FFmpeg。取真实语音做 FLAC 无损往返，逐字节比较 PCM，不发布录音 |
| 动态控制 | `CTRL-pole` | 原版 Gymnasium CartPole-v1。固定 5 个初始种子并检查运动帧、步数和终止原因。无物理设备操作 |

## JupyterLab 与 Odoo

将服务端依赖相互隔离。Odoo 18 的依赖组合用于这个固定本地实验，不要作为对外服务运行。PostgreSQL 只能由普通本地用户启动。所有数据库在一个新的短路径临时目录中运行，只有私有 Unix 套接字，无 TCP 监听。适配器不使用已有服务或业务数据库。若系统安装了 PostgreSQL 16，可用 `BENCH_PGBIN` 指向包含 initdb、postgres、pg_ctl、psql 和 createuser 的目录。

```sh
uv venv --python 3.12 .venv-lab
uv pip install --python .venv-lab/bin/python -r requirements/notebook.txt
export BENCH_JLAB_PYTHON="$PWD/.venv-lab/bin/python"
python bench.py run LAB-run LAB-tabs --out .local-runs/lab

uv venv --python 3.12 .venv-odoo
uv pip install --python .venv-odoo/bin/python -r requirements/odoo-lab.txt
export BENCH_ODOO_PYTHON="$PWD/.venv-odoo/bin/python"
export BENCH_PGBIN="$PWD/.venv-odoo/lib/python3.12/site-packages/pgserver/pginstall/bin"
python bench.py prepare OD-017 ERP-013 --fetch
python bench.py run OD-017 ERP-013 --out .local-runs/odoo
```

如果 Playwright 的 Chromium 安装位置不同，请将 `BENCH_CHROME` 指向匹配的 chrome-headless-shell 文件。网页题在原版 Odoo 实例里执行官方浏览器流程，浏览器只访问本机。服务端关闭计划任务，SMTP 指向本机未使用端口。事务题按对应模块新建演示数据库，并检查具体测试被运行，要求没有跳过、异常或非零退出。`hr_holidays` 需要一并安装上游的 base_automation。

菜单编辑题 `OD-272` 按原 Website 模块单独初始化。全套业务模块会在导航栏添加条目，编辑器的附加下拉菜单与二级菜单可能重叠。全模块复核三次中一次在第 53 步等不到编辑浮层，另两次成功。独立 Website 对照三次均完成全部 116 步。两个配置使用同一上游方法和原始等待限制。需要重现全模块问题时运行 `BENCH_ODOO_SITE=expanded python bench.py run OD-272 --out .local-runs/expanded-site`，失败仍返回非零。

## Vega Editor

使用 Node 24、npm、Bash、curl 和 tar。构建由原版发行包的锁文件和原项目脚本完成，Vega 6.5.0、Vega-Lite 6.6.0。浏览器仅开放本机编辑器与原项目需要的 jsDelivr 模块地址。应用启动后打开指定示例，按原生 Run 和 Export，保存 JSON 与 SVG。不要在受限网络中用自制图表代替。

```sh
python bench.py prepare VL-bar --fetch --build-editor
python bench.py run VL-bar VG-clock --watch --out .local-runs/figures
```

构建过的同一目录无需重复 `--build-editor`。若已有可审核的同版本原版构建，把其 dist 放在 `$BENCH_HOME/vega-src/dist`，每份规格仍按来源摘要核验。完整审计可用 `SD_BROWSER_CHANNEL=chrome` 在独立 Chrome 资料目录上重复实测的配置。

## StarDive 组件、工作窗和真实语音

只指向独立的产品源码签出。不要用生产数据目录。先准备 StarDive 工程依赖，再在独立的观察端 Python 环境安装本库依赖。系统应报告被实际加载的提交。

```sh
git clone https://github.com/starixs/StarDive.git .real-lab/StarDive
git -C .real-lab/StarDive checkout --detach 39f5a68281bd4a17bc2181b1e06c3fc7ab0d41ed
export BENCH_STARDIVE="$PWD/.real-lab/StarDive"
uv pip install --python .venv/bin/python -e "$BENCH_STARDIVE" -r requirements/real.txt -r requirements/voice-observer.txt
python bench.py prepare FILE-supervise LOCAL-guard LOCAL-decisions --fetch
python bench.py run LOCAL-guard LOCAL-decisions --out .local-runs/fast
python bench.py run FILE-supervise --out .local-runs/windows
python bench.py verify-windows .local-runs/windows/products/FILE-supervise
python bench.py replay .local-runs/windows/products/FILE-supervise --html my-replay.html
python bench.py supervise --interactive --layout shared --size 4 --out .local-runs/hand
```

File Browser 只在环回地址启动，每窗拥有临时目录，只有七份经核验的公开工作簿。该上游已归档，不要将实例暴露到公网。交互时从监督窗口接管，切到原应用查看信息，关闭信息框后回到监督窗口继续。若用户已改变当前视图则停止并重新判定。用 `--workspace-only` 只采集应用工作区，避免把主机磁盘信息带入对外材料。所有外传画面仍需人工审阅。

```sh
python bench.py prepare --product speech --fetch
python bench.py prepare LIVE-turns LIVE-dictation --fetch
python bench.py run --product speech --out .local-runs/speech
python bench.py run LIVE-turns LIVE-dictation --out .local-runs/meeting
```

语音样本使用 MINDS-14 的中文与美国英语原始录音。SenseVoice 模型默认在 `$BENCH_HOME/models/sensevoice-small/`，也可将专用模型根目录设在 `BENCH_MODEL_DIR`。FireRed 与 Silero 从本次实验的 meeting 子目录加载，按产品固定摘要验证。原模型无法下载时只能用具有相同摘要的授权本地副本。不得回退为人工音频、空分数或不匹配的模型。

## 查看运行目录

`plan.json` 是冻结计划，`events.jsonl` 逐条出现，`report.json` 记录总数、状态、运行时间和退出码。`products/` 存放本次实际成果。原始文件和上游版本缺失时命令保持非零退出。网络请求只在还没读到原页、且明确发生瞬时连接错误时允许重取同一地址一次，原因记入 transport_events。不会重试判分、绕过站点拒绝或换题。所有设备级报告应先移除无关标识，并保存在独立非公开目录。
