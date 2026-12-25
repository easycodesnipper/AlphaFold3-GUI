"""内置示例模板 + 一键填表 + 中英文讲解（面向第一次用 AlphaFold 3 的人）。

* ``afusion/examples/*.json``：来自上游 google-deepmind/alphafold3 的 ``examples/``
  （Apache-2.0），13 个覆盖「单链蛋白 / 蛋白复合物 / 配体 / 共价键 / 修饰 RNA·DNA」的典型输入；
* 在表单顶部选一个示例 → 把它的内容写进 Streamlit widget 的 session_state（在
  ``on_change`` 回调里写，是官方推荐做法，不会触发「默认值 + session_state」告警）→
  下面的表单自动填好，点 Run 就能跑；
* 每个示例都带中英文说明 + 「这个示例教什么」+ 涉及的 CCD 代码全称（TAC = tetracycline 四环素 …）。
"""

from __future__ import annotations

import json
import pathlib

import streamlit as st

from afusion.i18n import _zh_enabled

EXAMPLES_DIR = pathlib.Path(__file__).resolve().parent / 'examples'
EXAMPLE_PICK_KEY = 'example_pick'
NONE_OPTION = '__none__'

# CCD 代码 → (英文全称, 中文名)：表单里到处用得到的「缩写 → 全称」词典
CCD_GLOSSARY: dict[str, tuple[str, str]] = {
    # 本仓库 13 个示例里出现的
    'TAC': ('tetracycline', '四环素'),
    'CA': ('calcium ion (Ca2+)', '钙离子'),
    'MOV': ('sotorasib (AMG-510, covalent KRAS G12C inhibitor)', '索托拉西布（KRAS G12C 共价抑制剂）'),
    'NAG': ('N-acetyl-D-glucosamine', 'N-乙酰葡糖胺'),
    'BMA': ('beta-D-mannose', 'β-D-甘露糖'),
    'MAN': ('alpha-D-mannose', 'α-D-甘露糖'),
    'TPO': ('phosphothreonine', '磷酸苏氨酸'),
    'PTR': ('phosphotyrosine', '磷酸酪氨酸'),
    'SEP': ('phosphoserine', '磷酸丝氨酸'),
    '5CM': ('5-methylcytosine', '5-甲基胞嘧啶'),
    '5MC': ('5-methylcytidine', '5-甲基胞苷'),
    'PSU': ('pseudouridine', '假尿苷'),
    'OMG': ("2'-O-methylguanosine", "2'-O-甲基鸟苷"),
    # 常见、填表时容易遇到的（帮助文案里会举例）
    'ATP': ('adenosine triphosphate', '三磷酸腺苷'),
    'HEM': ('heme', '血红素'),
    'MG': ('magnesium ion (Mg2+)', '镁离子'),
    'ZN': ('zinc ion (Zn2+)', '锌离子'),
    'CL': ('chloride ion (Cl-)', '氯离子'),
}

EXAMPLES: list[dict] = [
    {
        'id': 'ubiquitin_monomer',
        'title_zh': '泛素单体（入门首选）',
        'title_en': 'Ubiquitin monomer (starter)',
        'desc_zh': '76 个残基的单链蛋白：最小的输入，最适合第一次试。实体数量填 1、类型 Protein、'
                   '序列贴进去、Entity ID 填 A，点 Run 即可。',
        'desc_en': 'A single 76-residue chain — the smallest complete input. One entity, type '
                   'Protein, sequence pasted in, Entity ID = A, then press Run.',
        'learn_zh': [
            '实体数量 = 1；实体类型 Protein；Entity ID = A',
            '只填 1 个 seed → 会得到 5 个结构（sample-0…sample-4），按 ranking_score 排序',
            '跑完看 mean pLDDT（>90 很可靠）、pTM 与 PAE 热图',
        ],
        'learn_en': [
            'Entities = 1, type Protein, Entity ID = A',
            '1 seed → 5 structures (sample-0…4) ranked by ranking_score',
            'Check mean pLDDT (>90 = very confident), pTM and the PAE map',
        ],
    },
    {
        'id': 'barnase_barstar',
        'title_zh': '蛋白–蛋白复合物（两条不同的链）',
        'title_en': 'Protein–protein complex (two different chains)',
        'desc_zh': 'Barnase（110 aa）和它的抑制剂 Barstar（89 aa）结合：实体数量 = 2，各 Copy Number = 1，'
                   'Entity ID 分别为 A、B。',
        'desc_en': 'Barnase (110 aa) in complex with its inhibitor barstar (89 aa): 2 entities, '
                   'Copy Number = 1 each, Entity IDs A and B.',
        'learn_zh': [
            '每条不同的链各占一个实体',
            '链间相互作用看 ipTM 与 PAE（跨链区域越亮 = 相对位置越不可靠）',
        ],
        'learn_en': [
            'One entity per distinct chain',
            'Inter-chain confidence: ipTM and the PAE off-diagonal blocks',
        ],
    },
    {
        'id': 'calmodulin_4calcium',
        'title_zh': '蛋白 + 4 个钙离子（离子也是配体）',
        'title_en': 'Protein + 4 calcium ions (ions are ligands too)',
        'desc_zh': '钙调蛋白（149 aa）绑 4 个 Ca²⁺：实体 2 个 → ① Protein，ID = A；② Ligand，'
                   'CCD Codes 填 CA，Copy Number = 4，Entity IDs 写 B,C,D,E。',
        'desc_en': 'Calmodulin (149 aa) with four Ca2+ ions: entity 1 = Protein (ID A); entity 2 = '
                   'Ligand, CCD Codes = CA, Copy Number = 4, IDs = B,C,D,E.',
        'learn_zh': [
            '离子也按 Ligand 填，CCD 代码 CA = 钙离子',
            '拷贝数 > 1 时，Entity IDs 必须写满对应个数（B,C,D,E）',
        ],
        'learn_en': [
            'Ions are specified as Ligand entities; CCD code CA = calcium ion',
            'Copy Number > 1 requires that many comma-separated IDs (B,C,D,E)',
        ],
    },
]

EXAMPLES += [
    {
        'id': 'erk2_phosphorylated',
        'title_zh': '带磷酸化修饰的蛋白（翻译后修饰）',
        'title_en': 'Phosphorylated protein (post-translational modification)',
        'desc_zh': 'ERK2（360 aa）激活环双磷酸化：Protein 上勾 Add Modifications → '
                   'ptmType = TPO @ 185、ptmType = PTR @ 187。',
        'desc_en': 'ERK2 (360 aa) with activation-loop dual phosphorylation: tick Add Modifications '
                   'and add ptmType = TPO @ 185, ptmType = PTR @ 187.',
        'learn_zh': [
            'ptmType 用 CCD 码：TPO = 磷酸苏氨酸、PTR = 磷酸酪氨酸（SEP = 磷酸丝氨酸）',
            'ptmPosition 是第几个残基，从 1 开始数',
        ],
        'learn_en': [
            'ptmType uses CCD codes: TPO = phosphothreonine, PTR = phosphotyrosine '
            '(SEP = phosphoserine)',
            'ptmPosition is a 1-based residue index',
        ],
    },
    {
        'id': 'kras_g12c_sotorasib',
        'title_zh': '蛋白 + 共价抑制剂 + 1 条共价键',
        'title_en': 'Protein + covalent inhibitor + one covalent bond',
        'desc_zh': 'KRAS G12C 与索托拉西布（CCD: MOV）共价结合：除了配体实体，还勾上 Bonded Atom Pairs，'
                   '把蛋白第 12 位 Cys 的 SG 原子和配体第 1 个残基的 C25 原子连起来。',
        'desc_en': 'KRAS G12C bound covalently to sotorasib (CCD: MOV): besides the ligand entity, '
                   'enable Bonded Atom Pairs linking A/12/SG to B/1/C25.',
        'learn_zh': [
            'Ligand 用 CCD 码 MOV = 索托拉西布',
            '共价键写法：实体 ID、残基号（从 1 起）、原子名（PDB 命名，如 SG）',
            '跨实体键很常见：蛋白 Cys 的 SG ↔ 配体上的某个碳原子',
        ],
        'learn_en': [
            'Ligand via CCD code MOV = sotorasib',
            'A bond is [entity, residue index (1-based), atom name (PDB naming, e.g. SG)]',
            'Cross-entity bonds are common: Cys SG ↔ a ligand carbon atom',
        ],
    },
    {
        'id': 'methylated_dna',
        'title_zh': '甲基化双链 DNA（碱基修饰）',
        'title_en': 'Methylated dsDNA (base modifications)',
        'desc_zh': '20 bp 双链 DNA，CpG 位点的胞嘧啶 5-甲基化：2 个 DNA 实体（正链 A / 反链 B），'
                   '各自在对应位置加 modificationType = 5CM。',
        'desc_en': 'A 20 bp duplex with 5-methylcytosine at CpG sites: two DNA entities '
                   '(forward A / reverse B), each with modificationType = 5CM at its sites.',
        'learn_zh': [
            'DNA 实体没有 MSA 选项（只有 Protein / RNA 有）',
            '碱基修饰用 basePosition（从 1 开始）',
            '5CM = 5-甲基胞嘧啶',
        ],
        'learn_en': [
            'DNA entities have no MSA option (only Protein / RNA do)',
            'Base modifications use basePosition (1-based)',
            '5CM = 5-methylcytosine',
        ],
    },
    {
        'id': 'modified_rna',
        'title_zh': '修饰 RNA 发夹',
        'title_en': 'Modified RNA hairpin',
        'desc_zh': '25 nt 的类 tRNA 片段：1 个 RNA 实体 + 3 个修饰（PSU @ 13、5MC @ 18、OMG @ 4）。',
        'desc_en': 'A 25 nt tRNA-like fragment: one RNA entity with three modifications '
                   '(PSU @ 13, 5MC @ 18, OMG @ 4).',
        'learn_zh': [
            'RNA 序列用 U（不是 T）',
            'PSU = 假尿苷、5MC = 5-甲基胞苷、OMG = 2\'-O-甲基鸟苷',
        ],
        'learn_en': [
            'RNA sequences use U instead of T',
            "PSU = pseudouridine, 5MC = 5-methylcytidine, OMG = 2'-O-methylguanosine",
        ],
    },
    {
        'id': 'rnaseb_glycosylated',
        'title_zh': '糖蛋白（N-连接的糖链，多残基配体）',
        'title_en': 'Glycoprotein (N-linked glycan as a multi-residue ligand)',
        'desc_zh': 'RNase B（124 aa）+ N-糖链（Man3GlcNAc2）：Ligand 的 CCD Codes 用逗号把 5 个糖残基'
                   '串起来（NAG,NAG,BMA,MAN,MAN），并用 5 条共价键把糖链接到 Asn34 上。',
        'desc_en': 'RNase B (124 aa) plus a core N-glycan (Man3GlcNAc2): the ligand CCD Codes list '
                   'all five sugars (NAG,NAG,BMA,MAN,MAN) and five bonds attach it to Asn34.',
        'learn_zh': [
            '多残基配体（糖链）：CCD Codes 用逗号把每个残基都写上',
            '键的写法：A/34/ND2 ↔ B/1/C1，以及糖与糖之间 B/1/O4 ↔ B/2/C1 …',
            'NAG = N-乙酰葡糖胺、BMA = β-D-甘露糖、MAN = α-D-甘露糖',
        ],
        'learn_en': [
            'Multi-residue ligands (glycans): list every residue in CCD Codes, comma separated',
            'Bonds: A/34/ND2 ↔ B/1/C1 and sugar-to-sugar bonds like B/1/O4 ↔ B/2/C1 …',
            'NAG = N-acetyl-D-glucosamine, BMA = beta-D-mannose, MAN = alpha-D-mannose',
        ],
    },
    {
        'id': 'streptavidin_biotin_smiles',
        'title_zh': '蛋白 + 用 SMILES 表示的配体',
        'title_en': 'Protein + ligand given as SMILES',
        'desc_zh': '链霉亲和素（126 aa）+ 生物素：这次配体不用 CCD 码，而是直接填 SMILES 字符串'
                   '（OC(=O)CCCC[C@@H]1SC[C@@H]2NC(=O)N[C@H]12）。',
        'desc_en': 'Streptavidin (126 aa) + biotin: the ligand is given as a SMILES string instead '
                   'of a CCD code.',
        'learn_zh': [
            'Ligand 填 CCD Codes 或 SMILES，二选一（不能同时填）',
            'SMILES：OC(=O)CCCC[C@@H]1SC[C@@H]2NC(=O)N[C@H]12 = D-生物素',
        ],
        'learn_en': [
            'Ligand accepts CCD Codes OR SMILES, never both',
            'SMILES OC(=O)CCCC[C@@H]1SC[C@@H]2NC(=O)N[C@H]12 = D-biotin',
        ],
    },
]

EXAMPLES += [
    {
        'id': 'tetr_dimer_dna',
        'title_zh': '蛋白二聚体 + DNA 双链',
        'title_en': 'Protein dimer + dsDNA',
        'desc_zh': 'TetR 同源二聚体 + tetO2 操纵子双链：实体 3 个 → ① Protein（Copy Number = 2，'
                   'Entity IDs = A,B）② DNA 正链 C ③ DNA 反链 D。',
        'desc_en': 'TetR homodimer + tetO2 operator duplex: 3 entities → Protein (Copy Number = 2, '
                   'IDs A,B), DNA forward strand C, DNA reverse strand D.',
        'learn_zh': [
            '同源二聚体用「1 个 Protein 实体 + Copy Number=2」就够了，不必建两个 Protein 实体',
            'DNA 正反链各算一个实体（两条链都属于 DNA 类型）',
        ],
        'learn_en': [
            'A homodimer is one Protein entity with Copy Number = 2 (no need for two entities)',
            'Each DNA strand is its own entity, both of type DNA',
        ],
    },
    {
        'id': 'tetr_dimer_tetracycline',
        'title_zh': '蛋白二聚体 + 2 个四环素（配体拷贝数）',
        'title_en': 'Protein dimer + two tetracyclines (ligand copy number)',
        'desc_zh': 'TetR 二聚体（Copy Number = 2，IDs = A,B）+ 四环素配体（CCD: TAC，'
                   'Copy Number = 2，IDs = C,D）。',
        'desc_en': 'TetR dimer (Copy Number = 2, IDs A,B) + tetracycline ligand '
                   '(CCD TAC, Copy Number = 2, IDs C,D).',
        'learn_zh': [
            '配体也可以有 Copy Number > 1（每个单体一个），ID 要写满：C,D',
            'TAC = 四环素',
        ],
        'learn_en': [
            'Ligands can also have Copy Number > 1 (one per monomer); list all IDs: C,D',
            'TAC = tetracycline',
        ],
    },
    {
        'id': 'tetr_homodimer',
        'title_zh': '同源二聚体（最简多链）',
        'title_en': 'Homodimer (simplest multi-chain case)',
        'desc_zh': '只预测 TetR 二聚体本身：实体数量 = 1，类型 Protein，Copy Number = 2，'
                   'Entity IDs 填 A,B。',
        'desc_en': 'Just the TetR homodimer: one entity, type Protein, Copy Number = 2, '
                   'IDs = A,B.',
        'learn_zh': [
            '拷贝数 > 1 时，Entity IDs 要用逗号写够数量：A,B',
            '两条链序列相同 → 只填一个实体 + 拷贝数',
        ],
        'learn_en': [
            'Copy Number > 1 needs that many comma-separated IDs: A,B',
            'Identical chains → one entity plus copy number',
        ],
    },
    {
        'id': 'u1a_rna_hairpin',
        'title_zh': '蛋白 + RNA 发夹（混合类型）',
        'title_en': 'Protein + RNA hairpin (mixed entity types)',
        'desc_zh': 'U1A 蛋白（101 aa）+ U1 snRNA 发夹（21 nt）：实体 2 个 → Protein（ID = A）+ '
                   'RNA（ID = B）。',
        'desc_en': 'U1A protein (101 aa) + U1 snRNA stem-loop (21 nt): 2 entities → '
                   'Protein (ID A) + RNA (ID B).',
        'learn_zh': [
            '同一个任务可以既有 Protein 又有 RNA / DNA / Ligand',
            'RNA 实体同样默认 Auto-generate MSA（走 RNA 数据库）',
        ],
        'learn_en': [
            'One job can mix Protein, RNA, DNA and Ligand entities',
            'RNA entities also default to Auto-generate MSA (RNA databases)',
        ],
    },
]

_BY_ID: dict[str, dict] = {e['id']: e for e in EXAMPLES}


def _L(en: str, zh: str) -> str:
    return zh if _zh_enabled() else en


def example_ids() -> list[str]:
    return [e['id'] for e in EXAMPLES]


def load_example(example_id: str) -> dict:
    path = EXAMPLES_DIR / f'{example_id}.json'
    return json.loads(path.read_text(encoding='utf-8'))


# ---------------------------------------------------------------------------
# 表单 → session_state
# ---------------------------------------------------------------------------
MAX_ENTITIES = 12     # 清理旧示例残留时扫过的范围（够用即可）
MAX_MODS = 12
MAX_TEMPLATES = 4
MAX_BONDS = 12


def _reset_form_state(ss) -> None:
    """把上一次示例/手填留下的表单状态清空（未渲染的 key 也可以先删，安全）。"""
    for k in ('add_bonds', 'num_bonds', 'user_ccd'):
        ss.pop(k, None)
    for i in range(MAX_ENTITIES):
        for k in (f'entity_type_{i}', f'copy_number_{i}', f'entity_id_{i}', f'sequence_{i}',
                  f'add_modifications_{i}', f'num_modifications_{i}', f'msa_option_{i}',
                  f'unpaired_msa_{i}', f'paired_msa_{i}', f'add_templates_{i}', f'num_templates_{i}',
                  f'ccd_codes_{i}', f'smiles_{i}'):
            ss.pop(k, None)
        for j in range(MAX_MODS):
            ss.pop(f'mod_type_{i}_{j}', None)
            ss.pop(f'mod_position_{i}_{j}', None)
        for k in range(MAX_TEMPLATES):
            ss.pop(f'mmcif_{i}_{k}', None)
            ss.pop(f'query_indices_{i}_{k}', None)
            ss.pop(f'template_indices_{i}_{k}', None)
    for b in range(MAX_BONDS):
        for f in ('bond_entity1_', 'bond_residue1_', 'bond_atom1_',
                  'bond_entity2_', 'bond_residue2_', 'bond_atom2_'):
            ss.pop(f'{f}{b}', None)


def _set_modifications(ss, i: int, mods: list[dict], *, ptm: bool) -> None:
    if not mods:
        ss[f'add_modifications_{i}'] = False
        return
    ss[f'add_modifications_{i}'] = True
    ss[f'num_modifications_{i}'] = len(mods)
    for j, m in enumerate(mods):
        if ptm:
            ss[f'mod_type_{i}_{j}'] = str(m.get('ptmType', ''))
            ss[f'mod_position_{i}_{j}'] = int(m.get('ptmPosition', 1))
        else:
            ss[f'mod_type_{i}_{j}'] = str(m.get('modificationType', ''))
            ss[f'mod_position_{i}_{j}'] = int(m.get('basePosition', 1))


def apply_example(example_id: str) -> None:
    """把某个示例的内容写进表单 widget 的 session_state（在 on_change 回调里调用）。"""
    if example_id not in _BY_ID:
        return
    data = load_example(example_id)
    ss = st.session_state
    _reset_form_state(ss)

    ss['job_name'] = example_id
    seeds = data.get('modelSeeds') or [1]
    ss['model_seeds'] = ','.join(str(s) for s in seeds)

    entries = data.get('sequences', [])
    ss['num_entities'] = max(1, len(entries))
    for i, entry in enumerate(entries):
        (kind, body), = entry.items()
        kind = kind.lower()
        ids = body.get('id')
        ids = ids if isinstance(ids, list) else [ids]
        ss[f'copy_number_{i}'] = max(1, len(ids))
        ss[f'entity_id_{i}'] = ','.join(str(x) for x in ids)

        if kind == 'protein':
            ss[f'entity_type_{i}'] = 'Protein 🧬'
            ss[f'sequence_{i}'] = body.get('sequence', '')
            _set_modifications(ss, i, body.get('modifications') or [], ptm=True)
            ss[f'add_templates_{i}'] = False
        elif kind in ('rna', 'dna'):
            ss[f'entity_type_{i}'] = 'RNA 🧫' if kind == 'rna' else 'DNA 🧬'
            ss[f'sequence_{i}'] = body.get('sequence', '')
            _set_modifications(ss, i, body.get('modifications') or [], ptm=False)
        elif kind == 'ligand':
            ss[f'entity_type_{i}'] = 'Ligand 💊'
            if body.get('ccdCodes'):
                ss[f'ccd_codes_{i}'] = ','.join(body['ccdCodes'])
                ss[f'smiles_{i}'] = ''
            elif body.get('smiles'):
                ss[f'smiles_{i}'] = body['smiles']
                ss[f'ccd_codes_{i}'] = ''

    bonds = data.get('bondedAtomPairs') or []
    ss['add_bonds'] = bool(bonds)
    if bonds:
        ss['num_bonds'] = len(bonds)
        for b, pair in enumerate(bonds):
            (e1, r1, a1), (e2, r2, a2) = pair
            ss[f'bond_entity1_{b}'] = str(e1)
            ss[f'bond_residue1_{b}'] = int(r1)
            ss[f'bond_atom1_{b}'] = str(a1)
            ss[f'bond_entity2_{b}'] = str(e2)
            ss[f'bond_residue2_{b}'] = int(r2)
            ss[f'bond_atom2_{b}'] = str(a2)

    ss['user_ccd'] = data.get('userCCD') or ''


def _on_pick() -> None:
    sel = st.session_state.get(EXAMPLE_PICK_KEY)
    if sel and sel != NONE_OPTION:
        apply_example(sel)


def _ccd_codes_of(data: dict) -> list[str]:
    """从示例 JSON 里收集所有 CCD 码（配体 ccdCodes + 修饰类型），去重后保序。"""
    seen: list[str] = []
    for entry in data.get('sequences', []):
        (_, body), = entry.items()
        for code in body.get('ccdCodes') or []:
            if code not in seen:
                seen.append(code)
        for m in body.get('modifications') or []:
            code = m.get('ptmType') or m.get('modificationType')
            if code and code not in seen:
                seen.append(code)
    return seen


def _render_info(ex: dict, data: dict) -> None:
    zh = _zh_enabled()
    title = ex['title_zh'] if zh else ex['title_en']
    desc = ex['desc_zh'] if zh else ex['desc_en']
    learn = ex.get('learn_zh' if zh else 'learn_en', [])

    lines = [f"**{title}** (`{ex['id']}`) — "
             + _L('from alphafold3/examples', '来自 alphafold3/examples'), '', desc]
    if learn:
        lines += ['', ('**这个示例教什么 / 要点：**' if zh else '**What to learn from it:**')]
        lines += [f'- {x}' for x in learn]

    codes = _ccd_codes_of(data)
    if codes:
        lines += ['', ('**用到的 CCD 代码（缩写 = 全称）：**' if zh
                       else '**CCD codes used (abbreviation = full name):**')]
        for code in codes:
            en, zh_name = CCD_GLOSSARY.get(code, ('?', '?'))
            if zh:
                lines.append(f'- `{code}` = {zh_name}（{en}）')
            else:
                lines.append(f'- `{code}` = {en}')
    st.info('\n'.join(lines))


def render_picker_control() -> str:
    """只渲染「示例模板」下拉本身（放在「📄 序列」标题右边用）。返回当前选中值。"""
    zh = _zh_enabled()
    options = [NONE_OPTION] + example_ids()

    def _label(opt: str) -> str:
        if opt == NONE_OPTION:
            return _L('— (blank: fill the form yourself)', '—（空白：自己从头填）')
        ex = _BY_ID.get(opt, {})
        return f"{opt} · {ex.get('title_zh' if zh else 'title_en', '')}"

    st.selectbox(
        _L('🧪 Example template (auto-fills the form)', '🧪 示例模板（选中自动填表）'),
        options=options,
        format_func=_label,
        key=EXAMPLE_PICK_KEY,
        on_change=_on_pick,
    )
    return st.session_state.get(EXAMPLE_PICK_KEY, NONE_OPTION)


def render_info_card(sel: str | None = None) -> None:
    """渲染选中示例的说明卡片（中文/英文）+ 「重新填入」按钮。"""
    if sel is None:
        sel = st.session_state.get(EXAMPLE_PICK_KEY, NONE_OPTION)
    if not (sel and sel != NONE_OPTION and sel in _BY_ID):
        return
    try:
        data = load_example(sel)
    except Exception as exc:  # noqa: BLE001 — 示例坏了不该让整页崩
        st.warning(f'example load failed / 示例加载失败: {exc}')
        return
    _render_info(_BY_ID[sel], data)
    if st.button(_L('↺ Refill the form from this example', '↺ 重新填入这个示例'),
                 key='example_refill'):
        apply_example(sel)
        st.rerun()


def render_example_picker() -> None:
    """兼容入口：下拉 + 说明卡片一起渲染（未选中时显示一句提示）。"""
    sel = render_picker_control()
    if sel and sel != NONE_OPTION and sel in _BY_ID:
        render_info_card(sel)
    else:
        st.caption(_L('The form below is the original AFusion form — an example only pre-fills it.',
                      '下面的表单与原来的 AFusion 完全一致 —— 示例只是帮你自动填好。'))




