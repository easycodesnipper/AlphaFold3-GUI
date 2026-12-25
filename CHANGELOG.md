# Changelog

> Fork of [Hanziwww/AlphaFold3-GUI](https://github.com/Hanziwww/AlphaFold3-GUI)

## [1.2.9] - 2026-12-25

### Changed
- 「🧪 示例模板」下拉从「📄 序列」标题右侧改为**通栏一行、放在该标题上方**（说明卡片仍在标题下方）

## [1.2.8] - 2026-12-25

### Changed
- 侧栏「← 返回新建任务」移到 **「📂 历史任务」标题上方**（顺序：返回按钮 → 历史任务标题 → 筛选框 → 任务列表）

## [1.2.7] - 2026-12-25

### Fixed
- **「← 返回新建任务」不再新开标签页**：Streamlit 的 markdown 会给没写 `target` 的 `<a>` 自动补
  `target="_blank"`；返回链接补上 `target="_self"`（历史任务链接原本就有）
- **深色主题对结果页也生效**：
  - `webui.py`：`📂 历史任务` 页也渲染 `.af-theme-dark` 标记，侧栏「🎨 主题」在结果页也显示
  - `result_view.py`：`:root` 补 `--af-surface/--af-surface-2/--af-ring/--af-rank-best` 等变量并
    把硬编码的 `#fff`/`#0f172a` 改成变量；新增 `body:has(.af-theme-dark)` 深色覆盖（背景/卡片/
    KPI 数值色/低置信 chips/侧栏历史项与按钮/提示条）；PAE 与 pLDDT 两张 plotly 图的
    字体/坐标轴颜色随主题切换
  - `summary_tables.py`：表格/定义列表深色样式；小节标题改用 `.af-sect` 类（原来内联颜色在
    深色下看不清）

## [1.2.6] - 2026-12-25

### Changed
- **新建任务页整体视觉重做**（`afusion/main_view.py`，设计语言与结果页一致）：
  - 顶部 hero 卡（标题 + 说明 + 环境 chips：引擎/GPU/输出目录/示例数 + 三步上手指引）
  - 浅色 / 深色**主题切换**（侧栏「🎨 主题」）：深色用 `body:has(.af-theme-dark)` 覆盖 CSS 变量，
    覆盖底色、卡片、输入框、selectbox、按钮、代码块、提示条与侧栏
  - 各 section 标题加渐变左侧条；expander 变卡片（圆角/阴影/悬停浮起）；输入框圆角 + 聚焦光环；
    「Run AlphaFold 3」按钮改 primary 渐变样式；悬停/按压过渡
  - 去掉上游遗留的 `.css-18e3th9` 老样式与「Welcome to AFusion / install AlphaFold 3」文案（由 hero 取代）
- **示例模板选择器移到「📄 Sequences」标题右侧**（同一行，底部对齐）；选中示例的说明卡片仍在下面整行显示
- **「← 返回新建任务」移到「📂 历史任务」标题下方**（任务列表上方，不再滚到底），
  改成带边框/悬停效果的按钮样式；侧栏品牌块改用 class（支持深色主题换色）
- 侧栏历史列表 `.af-hist` 加悬停浮起效果；侧栏小标题/导航链接样式统一

## [1.2.5] - 2026-12-25

### Added
- **内置示例模板（面向第一次用 AlphaFold 3 的人）**：`afusion/examples/*.json`（13 个，来自上游
  `alphafold3/examples`，Apache-2.0）+ `afusion/examples_ui.py`
  - 新任务表单顶部一个「🧪 示例模板」下拉：选一个 → 下面整张表单（任务名 / seeds / 实体数量 /
    类型 / 拷贝数 / 序列 / 修饰 / 配体 / 共价键）**自动填好**，直接点 Run 即可；旁边有「↺ 重新填入」
  - 每个示例带**中文 / 英文讲解**：它演示什么、填表要点、以及涉及的 **CCD 代码全称**
    （TAC = tetracycline 四环素、MOV = sotorasib 索托拉西布、5CM = 5-methylcytosine 5-甲基胞嘧啶 …）
  - 表单字段的 `help` 补全：CCD 代码（含 CA/MG/ZN/CL 与 TAC/MOV/NAG/ATP/HEM 例子）、SMILES、
    `ptmType`（SEP/TPO/PTR）、`modificationType`（PSU/5MC/5CM/OMG）等，含中文翻译
  - 为了让示例能写回表单：`app.py` 的 `job_name` / `model_seeds` / `num_entities` / `add_bonds` /
    `user_ccd` 补上了 widget `key`（值写入走 `on_change` 回调，不触发 Streamlit 警告）

## [1.2.4] - 2026-12-25

### Changed
- 语言 URL 参数改用短代码：`?lang=zh` / `?lang=en`（之前是 `?lang=%E4%B8%AD%E6%96%87` / `?lang=English`，
  把界面标签直接塞进了 URL）。session_state 里仍存显示用标签（`afusion.i18n._zh_enabled` 依赖它）；
  旧链接 `?lang=中文` / `?lang=English` 仍能打开，只是会被规范化成 `zh`/`en`。

## [1.2.3] - 2026-12-24

### Added
- `afusion/webui.py` — Streamlit 入口（`afusion run` 现在启动它；上游界面作为「没有选历史任务」时的分支保留）
  - 侧栏 **📂 历史任务**：`?job=<name>&lang=…` 链接列表（当前任务高亮、`月-日 时:分 · 体积`、按名筛选、
    列表内限高滚动、每条右侧 🗑 删除 + 二次确认；「← 返回新建任务」回到上游表单）
  - 侧栏 **🌐 语言 / Language**：中英文切换（`afusion/i18n.py`，只改显示不改值）
  - 历史任务结果页（`afusion/result_view.py`）：深色 hero → KPI 卡 → 通栏「下载结果 ZIP」→ 3D 结构 / PAE
    等高双卡 → 逐残基 pLDDT 柱状图 → 置信度指标 → 采样排序
- `afusion/summary_tables.py` — 置信度摘要表（字段/表头 hover 说明 + 「📖 字段说明」折叠区），
  主页与结果页共用（`afusion/app.py` 直接 `from afusion.summary_tables import display_summary_data`）
- `setup.py` 依赖补 `scipy` / `numpy-stl`（`visualization.py` 已 import）与 `requests`

### Changed
- `afusion/app.py`：`--gpus device=$AF3_GPUS`（默认 `0`）、AF3 镜像读 `AF3_IMAGE`（默认 `alphafold3:v3.0.5`）、
  取消勾选时显式传 `--run_data_pipeline=false` / `--run_inference=false`、4 个默认路径读
  `AF3_HOME` / `AF3_MODEL_DIR` / `AF3_DB_DIR`（不再用 `~/af_input`、`/path/to/...` 占位符）
- `afusion/utils.py`：`log_to_ga()` 直接 return（原来无 timeout 的 POST 在无外网环境会挂住页面）
- `afusion/cli.py`：`afusion run` 启动 `afusion/webui.py`

## [2.0.0] - 2024-02-12

### Added
- Advanced 3D visualization controls
  - Multiple visualization styles (cartoon, stick, line, sphere)
  - Different coloring schemes (confidence, chain, secondary structure, rainbow, custom)
  - Residue selection and highlighting functionality
  - Chain sequence viewer in sidebar
- Export capabilities
  - Added support for multiple 3D file formats (CIF, PDB, STL)
  - New CAD/3D printing export functionality with customizable resolution
  - Improved mesh generation for 3D models
- Enhanced error handling
  - Robust CSV parsing with improved error messages
  - Better handling of different PAE data formats
  - Comprehensive logging system

### Changed
- Improved UI/UX
  - Added sidebar navigation
  - Reorganized visualization controls
  - Enhanced layout with better column ratios
  - Added interactive sequence selection
- Enhanced visualization performance
  - Optimized memory usage for large structures
  - Improved rendering efficiency
- Updated documentation and code structure
  - Better function organization
  - Improved code comments
  - Added type hints and error handling

### Fixed
- Various bug fixes in PAE matrix visualization
- Improved handling of missing or malformed data
- Fixed issues with chain boundary visualization
- Resolved memory leaks in 3D visualization

## [1.0.0] - Original Release

- Initial release with basic visualization features
- Basic structure visualization
- PAE matrix display
- Confidence metrics visualization
