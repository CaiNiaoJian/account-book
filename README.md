# 记账本 · AccountBook Desktop

> 本地优先、离线可用、Apple 美学的个人记账与财务分析桌面工具。
> 账本只存在你自己的电脑上 —— 没有云同步、没有遥测、没有启动联网。

**当前版本：0.3.0，主要功能覆盖 P0–P6。** 更新与恢复见 [docs/UPDATE.md](docs/UPDATE.md)，变更见 [docs/CHANGELOG.md](docs/CHANGELOG.md)。

0.3.0 优化快捷记账草稿与原地新增分类，新增 Q1–Q4 季报和比较，补齐指标口径弹窗，并放大自适应年历。验收见 [docs/ACCEPTANCE_0_3_0.md](docs/ACCEPTANCE_0_3_0.md)。

---

## 这是什么

一个 Windows 桌面应用，用 **Python 做内核**、**前端库做界面**：

| 层 | 技术 | 说明 |
|---|---|---|
| 桌面外壳 | pywebview + Edge WebView2 | 复用系统运行时，安装包体积小；不可用时自动降级为浏览器外壳 |
| 本地服务 | FastAPI + Uvicorn | 只监听 `127.0.0.1`，随机端口 + 每次启动的随机令牌 |
| 界面 | React 18 + TypeScript + Vite + Tailwind | Apple 风格设计令牌驱动，日/夜/跟随系统 |
| 图表 | ECharts + 自研 SVG 微图表 | 分析图表用 ECharts，KPI 卡片用轻量 SVG |
| 数据 | SQLite + SQLAlchemy + Alembic | 全本地，可在应用内可视化浏览 |

详细架构见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)，设计规范见 [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md)。

---

## 快速开始

### 环境要求

* Windows 10/11 x64
* Python 3.11+（推荐 3.12）
* Node.js 18+（仅前端开发与构建需要）
* Microsoft Edge WebView2 Runtime —— Windows 11 默认已安装；缺失时程序会自动降级为浏览器外壳

### 从源码运行

```powershell
# 1. 创建虚拟环境并安装 Python 依赖
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"   # 或按需单独安装

# 2. 构建前端（首次必须执行）
powershell -ExecutionPolicy Bypass -File packaging\build_frontend.ps1

# 3. 启动
.\.venv\Scripts\python.exe run.py
```

### 常用命令

```powershell
python run.py                    # 正常启动（原生窗口）
python run.py --dev              # 配合 `cd web; npm run dev` 做前端热更新
python run.py --serve-only       # 只起本地服务，不建窗口（自动化 / 自带浏览器）
python run.py --doctor           # 环境自检：Python、依赖、WebView2、数据目录可写性
python run.py --print-paths      # 打印路径与运行模式（JSON），排查用
python run.py --data-dir D:\账本  # 指定数据目录（多档案隔离）
```

### 打包

```powershell
# 前端 → 后端 → 便携 zip / 安装包（一键）
powershell -ExecutionPolicy Bypass -File packaging\build_backend.ps1
powershell -ExecutionPolicy Bypass -File packaging\build_release.ps1

# 仅打包后端（含冒烟测试）
powershell -ExecutionPolicy Bypass -File packaging\build_backend.ps1
```

---

## 数据放在哪里

应用会**按优先级探测多个位置并真实写入验证**，第一个可用者即为数据目录：

| 顺序 | 安装版 | 便携版 |
|---|---|---|
| 1 | `%LOCALAPPDATA%\AccountBook\` | `<程序目录>\data\` |
| 2 | `%APPDATA%\AccountBook\` | `%LOCALAPPDATA%\AccountBook\` |
| 3 | `%USERPROFILE%\Documents\AccountBook\` | （同上，依次回退） |
| 4 | `<程序目录>\data\` | … |
| 5 | `%TEMP%\AccountBook\`（可能被系统清理） | … |

* 用 `--data-dir "D:\我的账本"` 可显式指定；**显式指定时不做任何回退**（尊重用户意图）。
* 一旦发生回退，概览页的「运行状态」会显示黄色提示：当前数据目录、来源，以及被跳过的位置与原因。
* 目录内包含 `accountbook.db`、`attachments/`、`backups/`、`logs/`、`plugins/`、`models/`、`exports/`、`cache/` 与 `webview/`。
  **这些内容全部被 [.gitignore](.gitignore) 排除**，不会被误提交到版本库。

### 更新会清空账本吗？

正常更新和修复不会重置账本：启动只升级数据库结构，内置账户和分类仅按需补充。
继续使用原数据目录即可保留流水、账户、附件与设置；切换数据目录会打开另一份账本。
需要结构升级时，程序会先通过 SQLite 备份完整账本（含 WAL 中已提交的记录），
存到 `backups/pre-upgrade-*.db`，备份失败则停止升级。

打包脚本在独立目录生成新程序，仅替换 `AccountBook.exe` 与 `_internal`，
保留程序目录里的 `data`、`portable.flag` 与其他用户文件。
手动更新便携版时同样保留原 `data` 文件夹和 `portable.flag`。

汇总金额目前以人民币为口径；其他币种的账户保留原币余额，分币种返回总额。
未配置汇率时不会直接相加不同币种，也不允许跨币种转账。
定时任务在程序启动时补办到期任务，运行期间每 30 秒检查一次；试运行不会写入业务记录。

---

## 隐私与安全

* 本地服务仅绑定 `127.0.0.1`，端口由系统随机分配；
* 每次启动生成一次性会话令牌；静态资源与接口双重校验 Host / Origin，阻断同机其它程序与网页的访问；
* 响应头强制 `connect-src 'self'`，页面无法把数据发往任何外部地址；
* 无遥测、无云同步、无启动联网；AI 分析与更新检查都是显式的用户动作，默认关闭；
* 卡号默认脱敏，另提供隐私模式（金额打码）供演示与公共场合使用。

细节与威胁模型见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#安全模型)。

---

## 常见问题

**双击程序后没有任何反应，或没有窗口？**

先看数据目录下的日志：`<数据目录>\logs\accountbook.log`（数据目录位置见上一节）。
常见原因与对策：

| 日志中的迹象 | 原因 | 对策 |
|---|---|---|
| `已选定 CLR 运行时：coreclr` 且随后 `桌面外壳启动失败` | 程序所在目录被 .NET Framework 判定为**网络位置**（网络驱动器、映射盘，或被安全策略/沙箱标记的目录）。.NET Framework 会拒绝加载该目录下的程序集，于是 netfx 宿主不可用 | 把程序移动到本地磁盘的普通目录（例如 `C:\Apps\AccountBook`），删除数据目录下的 `runtime-cache.json` 后重新启动 |
| 弹出「请在浏览器中打开界面」提示框 | 原生窗口不可用，且未能确认浏览器窗口出现 | 提示框里有可复制的地址，粘贴到浏览器即可使用；点「取消」会退出程序（不会残留后台进程） |
| `未找到可用的 .NET 运行时` | 未安装 .NET Framework 4.7.2+ 或 .NET 6+ 桌面运行时 | 安装任一运行时后重试 |

**提示**：无论是否降级，应用**一定会给你可见的反馈** —— 要么原生窗口，要么浏览器，
要么一个带地址的提示框。绝不会静默变成一个看不见的后台进程。

---

## 项目结构

```
accountbook/
├─ src/accountbook/         Python 包（paths / config / logging / core / api / shell）
│   └─ resources/           只读资源：图标、字体、前端构建产物 web_dist
├─ web/                     React 前端（design / components / app / pages / i18n）
├─ packaging/               构建脚本、PyInstaller spec、版本资源
├─ scripts/                 开发辅助脚本（图标生成等）
├─ tests/                   pytest 用例
├─ docs/                    计划、架构、设计系统、功能清单、路线图
└─ data/                    运行时数据（git 忽略）
```

---

## 当前进度

| 阶段 | 内容 | 状态 |
|---|---|---|
| **P0** | 基座骨架：外壳、本地服务、设计系统、主题、i18n、导航 | ✅ 已完成 |
| **P1** | 记账核心闭环：数据模型、流水、账户、分类、快捷记账 | ✅ 已完成 |
| **P2** | 资产卡片墙与可视化体系（含 GitHub 式日历） | ✅ 已完成 |
| **P3** | 资产 K 线与长期趋势 | ✅ 已完成 |
| P4 | 存钱罐与目标储蓄 | ✅ 已完成 |
| P5 | 报告引擎与台账 | ✅ 已完成 |
| P6 | 薪酬、五险一金与定时任务 | ✅ 已完成 |
| P7 | AI 分析与智能预留 | ⏳ |
| P8 | 导入导出与数据治理 | ⏳ |
| P9 | 插件与自定义 | ⏳ |
| P10 | 打包、安装程序与打磨 | ⏳ |

**P1 已可真实使用**：建账户 → 记流水（快捷记账或详细填表，支持分账）→
看余额与本月收支。共 109 个内置分类、12 种币种、127 个自绘图标；
数据落在本地 SQLite，启动时自动建库与迁移。
验收记录见 [docs/ACCEPTANCE_P1.md](docs/ACCEPTANCE_P1.md)，
数据结构见 [docs/DATA_MODEL.md](docs/DATA_MODEL.md)。

**P2 已可用**：资产卡片墙（自绘卡面、拖拽排序、额度进度）、GitHub 式年历热力图
（六类颜色指标、事件角标、导出 PNG）、当日详情（余额阶梯曲线、构成、变动归因、事件日志）、
ECharts 图表（Apple 主题随日夜切换）。

验收记录见 [docs/ACCEPTANCE_P2.md](docs/ACCEPTANCE_P2.md)，
日历与日结指标口径见 [docs/CALENDAR_METRICS.md](docs/CALENDAR_METRICS.md)。

**P3 已可用**：资产 K 线（蜡烛图 + 均线 + MACD/RSI + 回撤曲线 + 事件打点，
长区间**自动降周期**并明确告知）、指标口径说明页。口径见
[docs/KLINE_METRICS.md](docs/KLINE_METRICS.md)。

**P4 已可用**：存钱罐（液面填充动画、里程碑庆祝、六种自动归集策略、
**线性 + 加权双口径**预计达成日、达成后一键生成购买支出）、
储蓄目标（进度来自关联账户的实时余额或手工注入）。
验收记录见 [docs/ACCEPTANCE_P4.md](docs/ACCEPTANCE_P4.md)。

**P1–P3 的收尾**（本轮补齐）：流水批量编辑与批量删除、列表与时间轴的
**虚拟滚动**、回收站集中页面（12 类软删除实体）、流水附件（魔数校验 +
体积上限 + 路径穿越防护）、私人卡面图片上传、列表 FLIP 动效、
K 线区间框选对比、应用内全局快捷键（`Ctrl/Cmd+K`）。

**P5 已可用**：台账（期初 + 逐笔滚动余额 + 期末，**余额连续性校验**与试算平衡，
对账可生成调整分录，可打印）、报告引擎（`ReportDocument` 单一 Schema，
日/周/月/年/自定义区间，同比环比、结构分解、异常洞察）、
四种导出（PDF 内嵌中文 / 自包含 HTML / Markdown / PNG 摘要图）、
AI 分析（SSE 流式，**没配 key 或断网时自动回落到离线规则并明确标注来源**）。
验收记录见 [docs/ACCEPTANCE_P5.md](docs/ACCEPTANCE_P5.md)。

**P6 已可用**：薪酬（多来源、X 日发薪 + 周末/节假日分别调整、组成项支持固定/比例/
**JSON 表达式树公式**、两趟计算保证个税与代扣基于最终应发、工资收录表存快照、
填写入账幂等、**跳过必须给原因**这一合规出口）、
五险一金（险种字典、逐月缴纳幂等 + 比例快照 + 保底封顶**报出收敛原因**、
个人账户余额派生、提取、年度对账给出差异）、
统计可视化（应发实发**瀑布**、构成环形、**单位 vs 个人**、逐月累积）、
定时任务与提醒中心（四种频率、三种错过策略并把**补办**留痕标出、
稍后提醒有次数上限、跳过必须给原因、通知中心）。
报表里 P5 留白的 `payroll` 一节已变成真实内容。
验收记录见 [docs/ACCEPTANCE_P6.md](docs/ACCEPTANCE_P6.md)。

> **两个刻意的"不预置"**：法定节假日日期表**不内置**（由国务院办公厅每年发布，
> 写死会静默过期，而**一个错的发薪日比没有更糟**），
> 五险一金比例**不预置**（因城市与年份而异）。
> 两者都由用户录入，界面明确标注"待配置"而不是显示成一个看起来权威的数字。
> 发薪日因此带 `exact` / `assumed` / `inferred` 三态置信度并显式展示。

界面截图见 [docs/screenshots](docs/screenshots)。

---

## 许可

本项目为个人使用工具。随包分发的第三方资源（字体、图标）各自遵循其原始许可，
详见 `docs/` 中的说明；应用图标与内置卡面均为**程序化自绘**，不含任何第三方商标素材。
