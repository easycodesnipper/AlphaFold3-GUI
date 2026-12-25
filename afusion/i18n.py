"""AFusion 界面中文化（不修改上游代码）。

原理：在脚本开头对 streamlit 的「展示类」API（markdown/header/text_input/selectbox/…）做
一层 monkeypatch，把英文标签、提示、按钮文字按下面词典换成中文。

原则：
  * 只改「显示」不改「值」——selectbox 的选项用 format_func 换显示，上游代码里
    `if msa_option == "Don't use MSA 🚫":` 拿到仍是英文原值，逻辑不受影响；
  * 专有名词保留英文（MSA / CCD / SMILES / mmCIF / JSON / ZIP / pLDDT / PAE / pTM /
    bucket / seed / GPU / Templates / ptmType …），只翻周围说明；
  * 词典里没有的字符串原样返回（未知文案保持英文，不会报错）。
"""

from __future__ import annotations

import re

import streamlit as st

# --------------------------------------------------------------------------
# 精确匹配（原文 -> 中文）
# --------------------------------------------------------------------------
ZH: dict[str, str] = {
    # 顶部 / 导航
    'Navigation': '导航',
    'Job Settings': '任务设置',
    'Sequences': '序列',
    'Bonded Atom Pairs': '化学键',
    'User Provided CCD': '自定义 CCD',
    'Generated JSON': '生成的 JSON',
    'Execution Settings': '运行设置',
    'Run AlphaFold 3': '运行',
    '### Welcome to AFusion!': '### 欢迎使用 AFusion',
    '**First Atom**': '**原子 1**',
    '**Second Atom**': '**原子 2**',

    # 任务设置
    '📝 Job Settings': '📝 任务设置',
    'Configure Job Settings': '配置任务设置',
    'Job Name': '任务名',
    'Enter a descriptive name for your job.':
        '给这次预测起个名字（建议英文/数字/下划线，结果会放到 af_output/<任务名>/）',
    'Model Seeds (comma-separated)': 'modelSeeds 随机种子（逗号分隔）',
    'Provide integer seeds separated by commas.':
        '填整数、逗号分隔。每个 seed 生成一组结构（默认 1,2,3 → 3 组）',
    'Please provide at least one valid model seed.': '请至少填一个合法的整数种子',
    'No valid model seeds provided.': '没有合法的 modelSeeds',

    # 序列
    '📄 Sequences': '📄 序列（要预测的分子）',
    'Number of Entities': '实体数量',
    'Select the number of entities you want to add.':
        '要预测的分子个数：一条蛋白链填 1；蛋白 + 配体填 2，以此类推',
    'Select Entity Type': '实体类型',
    'Protein 🧬': '蛋白 Protein 🧬',
    'RNA 🧫': 'RNA 🧫',
    'DNA 🧬': 'DNA 🧬',
    'Ligand 💊': '小分子/离子 Ligand 💊',
    'Copy Number': '拷贝数',
    'Specify the number of copies of this sequence.': '这条序列出现几次（同源多聚体填 >1）',
    'Copy number must be at least 1.': '拷贝数必须 ≥ 1',
    'Entity ID(s) (comma-separated)': '实体 ID（逗号分隔）',
    'Provide entity ID(s), separated by commas if multiple.':
        '给每条链起 ID（字母/数字，如 A、B）；拷贝数 >1 时要用逗号给对应多个 ID',
    'Entity ID is required.': '必须填实体 ID（如 A）',
    'Entity ID missing.': '缺少实体 ID',
    'Protein Sequence (Entity {x})': '蛋白序列（实体 {x}）',
    'Enter the protein sequence.': '填单字母氨基酸序列（如 MKTAYIAK...），不要加 FASTA 的 ">" 行',
    'RNA Sequence (Entity {x})': 'RNA 序列（实体 {x}）',
    'Enter the RNA sequence.': '填单字母 RNA 序列（A/C/G/U）',
    'DNA Sequence (Entity {x})': 'DNA 序列（实体 {x}）',
    'Enter the DNA sequence.': '填单字母 DNA 序列（A/C/G/T）',

    # MSA / 模板 / 修饰
    'MSA Option': 'MSA 选项',
    'Auto-generate 🛠️': '自动搜索生成 MSA 🛠️',
    "Don't use MSA 🚫": '不使用 MSA 🚫',
    'Upload MSA 📄': '手动上传 MSA 📄',
    'Unpaired MSA': 'unpairedMsa（单链 MSA，A3M 格式）',
    'Paired MSA': 'pairedMsa（配对 MSA，A3M 格式）',
    'Add Templates': '添加模板 Templates',
    'Number of Templates': '模板数量',
    'mmCIF Content': '模板 mmCIF 内容',
    'Query Indices List (comma-separated)': '查询序列对应位置（逗号分隔）',
    'Template Indices List (comma-separated)': '模板序列对应位置（逗号分隔）',
    'Indices lists should be integers separated by commas.': '位置列表必须是逗号分隔的整数',
    'Error parsing indices lists.': '位置列表解析失败',
    'Add Modifications': '添加修饰 Modifications',
    'Number of Modifications': '修饰数量',
    'Modification Type (ptmType)': '修饰类型 ptmType',
    'Modification Position (ptmPosition)': '修饰位置 ptmPosition',
    'Modification Type (modificationType)': '修饰类型 modificationType',
    'Modification Position (basePosition)': '修饰位置 basePosition',
    'PDB CCD code of the modified residue, e.g. SEP = phosphoserine, TPO = phosphothreonine, '
    'PTR = phosphotyrosine.':
        '修饰残基的 PDB CCD 代码：SEP=磷酸丝氨酸、TPO=磷酸苏氨酸、PTR=磷酸酪氨酸 等',
    'Position of the modified residue in the sequence (1-based).':
        '被修饰的残基在第几位（从 1 开始）',
    'PDB CCD code of the modified nucleotide, e.g. PSU = pseudouridine, 5MC = 5-methylcytidine, '
    "5CM = 5-methylcytosine, OMG = 2'-O-methylguanosine.":
        "修饰碱基的 PDB CCD 代码：PSU=假尿苷、5MC=5-甲基胞苷、5CM=5-甲基胞嘧啶、OMG=2'-O-甲基鸟苷 等",
    'Position of the modified nucleotide in the sequence (1-based).':
        '被修饰的碱基在第几位（从 1 开始）',
    # 配体
    'CCD Codes (comma-separated)': 'CCD 代码（逗号分隔）',
    'PDB CCD code(s), comma separated. Ions are ligands too (CA = calcium, MG = magnesium, '
    'ZN = zinc, CL = chloride). Examples: TAC = tetracycline, MOV = sotorasib, '
    'NAG = N-acetylglucosamine, ATP = adenosine triphosphate, HEM = heme. '
    'Use either CCD Codes or SMILES, not both.':
        'PDB CCD 代码，逗号分隔。离子也按配体填（CA=钙离子、MG=镁离子、ZN=锌离子、CL=氯离子）；'
        '例子：TAC=四环素、MOV=索托拉西布、NAG=N-乙酰葡糖胺、ATP=三磷酸腺苷、HEM=血红素。'
        'CCD 代码和 SMILES 二选一，别同时填',
    'SMILES String': 'SMILES 字符串',
    'SMILES string of the ligand, e.g. biotin '
    'OC(=O)CCCC[C@@H]1SC[C@@H]2NC(=O)N[C@H]12. Use either CCD Codes or SMILES, not both.':
        '配体的 SMILES（例：生物素 OC(=O)CCCC[C@@H]1SC[C@@H]2NC(=O)N[C@H]12）；'
        '与 CCD 代码二选一，别同时填',
    'Please provide only one of CCD Codes or SMILES String.': 'CCD 代码和 SMILES 只能填一个',
    'Ligand requires either CCD Codes or SMILES String.': '配体必须填 CCD 代码或 SMILES 之一',
    'Ligand missing CCD Codes or SMILES String.': '配体既没有 CCD 代码也没有 SMILES',

    # 化学键
    '🔗 Bonded Atom Pairs (Optional)': '🔗 成键原子对（可选，如二硫键/配位键）',
    'Add Bonded Atom Pairs': '添加成键原子对',
    'Number of Bonds': '键数量',
    'Entity ID 1': '实体 ID 1',
    'Residue ID 1': '残基编号 1',
    'Atom Name 1': '原子名 1',
    'Entity ID 2': '实体 ID 2',
    'Residue ID 2': '残基编号 2',
    'Atom Name 2': '原子名 2',
    'All fields are required for defining a bond.': '定义一条键需要 6 个字段都填上',

    # 自定义 CCD
    '🧩 User Provided CCD (Optional)': '🧩 自定义化学组分 CCD（可选）',
    'User CCD (mmCIF format)': '自定义 CCD（mmCIF 文本）',

    # 生成 JSON / 运行设置
    '📄 Generated JSON Content': '📄 生成的输入 JSON（预览）',
    '⚙️ AlphaFold 3 Execution Settings': '⚙️ AlphaFold 3 运行设置',
    'Configure Execution Settings': '配置运行参数',
    'AF Input Path': '输入目录（宿主机绝对路径）',
    'Path to AlphaFold input directory.': '放 fold_input.json 的目录，填宿主机绝对路径',
    'AF Output Path': '输出目录（宿主机绝对路径）',
    'Path to AlphaFold output directory.':
        '结果写入的目录，填宿主机绝对路径（任务名会成为它的子目录）',
    'Model Parameters Directory': '模型权重目录',
    'Path to model parameters directory.': '放 af3.bin 的目录（绝对路径）',
    'Databases Directory': '数据库目录',
    'Path to databases directory.': '放 mmcif_files/、uniref90_* 等数据库的目录（绝对路径）',
    'Run Data Pipeline (CPU only, time-consuming)': '运行数据管线（搜索 MSA/模板，只用 CPU，较慢）',
    'Run Inference (requires GPU)': '运行推理（需要 GPU）',
    'Specify Custom Compilation Buckets': '自定义编译 bucket（进阶）',
    'Bucket Sizes (comma-separated)': 'bucket 大小（逗号分隔）',
    'Specify bucket sizes separated by commas. Example: 256,512,768,...':
        '逗号分隔的整数，如 256,512,768,...；长度越小越省显存越快',
    'Please provide at least one valid bucket size.': '请至少提供一个合法的 bucket 大小',
    'No valid bucket sizes provided.': '没有合法的 bucket 大小',
    # 提交 / 结果
    '🚀 Run AlphaFold 3': '🚀 提交任务',
    'Run AlphaFold 3 Now ▶️': '开始运行 AlphaFold 3 ▶️',
    "Click the 'Run AlphaFold 3 Now ▶️' button to execute the command.":
        '点上面的「开始运行 AlphaFold 3 ▶️」即可提交任务',
    '#### Docker Command:': '#### 实际执行的 docker 命令',
    '#### Command Output:': '#### 命令输出',
    'Show Command Output 📄': '查看命令输出 📄',
    'Command Output': '命令输出',
    'AlphaFold 3 execution completed successfully.': 'AlphaFold 3 运行完成 ✅',
    'AlphaFold 3 execution did not complete successfully. Please check the logs.':
        'AlphaFold 3 没有成功跑完，请查看下方日志',
    '### Download Results 📥': '### 下载结果 📥',
    'Download ZIP': '下载结果 ZIP',
    '### Visualize Your Results': '### 结果可视化',
    'The prediction results are visualized below.': '预测结果可视化如下：',
    'Missing files: {x}': '缺少文件：{x}',
    'Missing files: {x} in the output directory or its subdirectories.':
        '输出目录（含子目录）里缺少文件：{x}',
    'All required files are found.': '所需文件齐全',
    'Failed to extract atom data.': '解析原子数据失败',
    '### 3D Model Visualization': '### 3D 结构',
    '### Download Log File 📥': '### 下载日志 📥',
    'Download Log File': '下载日志文件',
    'Show Log Content 📄': '查看日志内容 📄',
    'Log Content': '日志内容',
    'Results are saved in: {x}': '结果保存在：{x}',
    'JSON file saved to {x}': 'JSON 已保存到 {x}',
    'Error saving JSON file: {x}': '保存 JSON 失败：{x}',
    'Please provide {x} ID(s) separated by commas.': '请按拷贝数提供 {x} 个 ID，用逗号分隔',
    'Number of IDs provided does not match copy number for Entity {x}.':
        '实体 {x} 的 ID 数量与拷贝数不一致',
    'Unknown entity type: {x}': '未知实体类型：{x}',
}

# --------------------------------------------------------------------------
# 动态模板 + monkeypatch 机制
# --------------------------------------------------------------------------
RE_ANCHOR = re.compile(r"<a href='#(\w+)' style='text-decoration: none;'>(.*?)</a>")


def _build_templates() -> list[tuple[re.Pattern[str], str]]:
    """把带 {x} 的词典键变成 (regex, 带 {1}/{2} 的翻译)。"""
    out: list[tuple[re.Pattern[str], str]] = []
    for src, zh in ZH.items():
        if '{x}' not in src:
            continue
        parts = src.split('{x}')
        pat = re.escape(parts[0])
        for p in parts[1:]:
            pat += '(.+?)' + re.escape(p)
        zh_out = zh
        for i in range(1, len(parts)):
            zh_out = zh_out.replace('{x}', '{%d}' % i, 1)
        out.append((re.compile(pat), zh_out))
    return out


_TEMPLATES = _build_templates()


def _anchor_sub(m: re.Match[str]) -> str:
    return "<a href='#%s' style='text-decoration: none;'>%s</a>" % (
        m.group(1), _translate(m.group(2)))


def _zh_enabled() -> bool:
    """当前会话是否中文（补丁是全局常驻的，所以每次渲染都动态判断，切语言立即生效）。"""
    try:
        return st.session_state.get('ui_lang', '中文') == '中文'
    except Exception:
        return True


def _translate(text: str) -> str:
    if not _zh_enabled():
        return text
    if text in ZH:
        return ZH[text]
    for pat, zh in _TEMPLATES:
        m = pat.fullmatch(text)
        if m:
            res = zh
            for i, g in enumerate(m.groups(), start=1):
                res = res.replace('{%d}' % i, g)
            return res
    if '<a href=' in text:
        return RE_ANCHOR.sub(_anchor_sub, text)
    return text


_TEXT_FUNCS = (
    'markdown', 'header', 'subheader', 'write', 'title', 'caption',
    'info', 'warning', 'error', 'success', 'expander', 'text',
)
_LABEL_FUNCS = (
    'text_input', 'text_area', 'number_input', 'checkbox', 'button',
    'download_button', 'metric', 'file_uploader', 'slider',
)
_OPTION_FUNCS = ('selectbox', 'multiselect', 'radio')


def _wrap_text(name: str) -> None:
    orig = getattr(st, name)

    def wrapper(*args, **kwargs):
        args = [_translate(a) if isinstance(a, str) else a for a in args]
        for k in ('help', 'placeholder'):
            if isinstance(kwargs.get(k), str):
                kwargs[k] = _translate(kwargs[k])
        return orig(*args, **kwargs)

    setattr(st, name, wrapper)


def _wrap_label(name: str) -> None:
    orig = getattr(st, name)

    def wrapper(*args, **kwargs):
        args = list(args)
        if args and isinstance(args[0], str):
            args[0] = _translate(args[0])
        for k in ('help', 'placeholder'):
            if isinstance(kwargs.get(k), str):
                kwargs[k] = _translate(kwargs[k])
        return orig(*args, **kwargs)

    setattr(st, name, wrapper)


def _wrap_options(name: str) -> None:
    orig = getattr(st, name)

    def wrapper(label, options, *args, **kwargs):
        if isinstance(label, str):
            label = _translate(label)
        # 选项只换「显示」（format_func），返回值仍是英文原值 —— 上游靠原值比较，不能动
        if (not args and kwargs.get('format_func') is None
                and isinstance(options, (list, tuple))
                and any(isinstance(o, str) and _translate(o) != o for o in options)):
            kwargs['format_func'] = _translate
        if isinstance(kwargs.get('help'), str):
            kwargs['help'] = _translate(kwargs['help'])
        return orig(label, options, *args, **kwargs)

    setattr(st, name, wrapper)


def install() -> None:
    """给 streamlit 展示类 API 打补丁（幂等）。

    补丁装上后每次都按 st.session_state['ui_lang'] 决定翻不翻（`_zh_enabled()`），
    所以在页面上把语言切回 English 会立刻恢复英文，不需要重启。
    """
    if getattr(st, '_afusion_i18n_installed', False):
        return
    for n in _TEXT_FUNCS:
        if hasattr(st, n):
            _wrap_text(n)
    for n in _LABEL_FUNCS:
        if hasattr(st, n):
            _wrap_label(n)
    for n in _OPTION_FUNCS:
        if hasattr(st, n):
            _wrap_options(n)
    st._afusion_i18n_installed = True


install_zh = install  # 兼容旧名字
