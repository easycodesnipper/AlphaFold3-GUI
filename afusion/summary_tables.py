"""把 AFusion 的「Summary of Confidence Metrics」表格换成带 tooltip 的版本。

上游 `afusion.visualization.display_summary_data` 用 `st.table` 打表格，没有字段解释。
这里改成 HTML <table>：表头/字段名上带 `title` 悬停提示（写「含义 + 怎么用」），底部再给一个
「字段说明」折叠区（不悬停也能查）。字段定义来源：AF3 `docs/output.md` 的
“Metrics in Confidences JSON”。

用法：包装层里把 `afusion.app.display_summary_data` 与本模块的同名函数替换即可。
"""

from __future__ import annotations

import html
import json

import streamlit as st

from afusion.i18n import _zh_enabled

# 字段 -> ((中文名, 含义, 怎么用), (English name, what, how))
DOCS: dict[str, tuple[tuple[str, str, str], tuple[str, str, str]]] = {
    'ptm': (
        ('ptm — predicted TM-score',
         '模型对整体拓扑的自信度（0–1），考虑全局相对位置',
         '>0.8 很好；0.6–0.8 中等；<0.5 低；单链也看它'),
        ('ptm — predicted TM-score', 'confidence in the overall topology (0–1)',
         '>0.8 high, 0.6–0.8 medium, <0.5 low'),
    ),
    'iptm': (
        ('iptm — interface pTM',
         '所有链间“界面”的置信度（0–1）；单链为 null（没有界面）',
         '多链/复合物看它：>0.8 界面可信，<0.5 别信'),
        ('iptm — interface pTM', 'confidence in all interfaces (0–1); null for single chain',
         '>0.8 trustworthy, <0.5 unreliable'),
    ),
    'chain_ids': (
        ('chain_ids', '链的顺序；后面所有按链的数组都按这个顺序', '单链就是 ["A"]'),
        ('chain_ids', 'order of chains used by all per-chain arrays', 'single chain → ["A"]'),
    ),
    'chain_ptm': (
        ('chain_ptm', '每条链各自的 pTM（只算这条链）', '只看某条链折叠得好不好时用（>0.8 很好；<0.5 低）'),
        ('chain_ptm', 'pTM restricted to each chain', 'use when you care about one chain only'),
    ),
    'chain_iptm': (
        ('chain_iptm',
         '每条链与“其余所有链”界面的平均置信度',
         '看某条链（尤其配体）到底跟谁结合得靠谱；单链为 null'),
        ('chain_iptm', 'average interface confidence of each chain with all other chains',
         'use to see which chain (ligand) binds reliably; null for single chain'),
    ),
    'chain_pair_iptm': (
        ('chain_pair_iptm',
         '矩阵：对角 (i,i)=链 i 的 pTM；非对角 (i,j)=只看链 i+j 的 ipTM',
         '抗体-抗原/双链界面看非对角元素；越大越可信'),
        ('chain_pair_iptm',
         'matrix: diagonal = pTM of chain i; off-diagonal = ipTM of chains i+j only',
         'look at off-diagonal for a specific interface'),
    ),
    'chain_pair_pae_min': (
        ('chain_pair_pae_min',
         '矩阵：元素 (i,j)=行限链 i、列限链 j 范围内的最小 PAE（Å）',
         '判断两链是否真接触：越小越像互作（常 <5 Å），>10 Å 多半没结合'),
        ('chain_pair_pae_min', 'matrix: min PAE (Å) over rows of chain i × cols of chain j',
         'smaller = more likely in contact (<5 Å interacting, >10 Å likely not)'),
    ),
    'fraction_disordered': (
        ('fraction_disordered',
         '按可及表面积（rASA>0.581）估计的无序残基比例（0–1）',
         '1=整条像无序/柔性；0=没有无序残基'),
        ('fraction_disordered',
         'fraction of protein residues classified disordered by rASA (0–1)',
         '1 = fully disordered; 0 = none'),
    ),
    'has_clash': (
        ('has_clash',
         '是否有明显原子冲突（某链 >100 个原子对 <1.1Å 或 >50% 原子重叠 -> true）',
         '正常应为 false；true 要检查输入/重跑'),
        ('has_clash', 'whether the structure has significant atom clashes',
         'should be false; true → check input / rerun'),
    ),
    'ranking_score': (
        ('ranking_score',
         '排序分 = 0.8×ipTM + 0.2×pTM + 0.5×disorder − 100×clash；单链用 pTM 代替 ipTM',
         '只在多个采样之间排序用（越大越好），不是绝对精度'),
        ('ranking_score',
         'ranking metric = 0.8*ipTM + 0.2*pTM + 0.5*disorder - 100*clash (pTM for single chain)',
         'only for ranking samples within a run, not accuracy'),
    ),
}
_CSS = (
    '<style>'
    '/* 统一的数据表格组件：等宽 + 外框 + 表头底色 + 斑马纹 + hover */'
    '.af-sect{display:flex;align-items:baseline;gap:10px;margin:10px 0 4px 0}'
    '.af-sect .t{font-size:13px;font-weight:700;color:#0f172a}'
    '.af-sect .s{font-size:11px;color:#64748b}'
    'body:has(.af-theme-dark) .af-sect .t{color:#e6edf7}'
    'body:has(.af-theme-dark) .af-sect .s{color:#8fa3bd}'
    'table.af3t{width:100%;border-collapse:separate;border-spacing:0;font-size:13px;'
    'border:1px solid #e2e8f0;border-radius:12px;overflow:hidden;background:#fff}'
    'table.af3t thead th{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:#475569;'
    'font-weight:650;text-align:left;padding:9px 12px;background:#f1f5f9;border-bottom:1px solid #e2e8f0}'
    'table.af3t td{padding:9px 12px;border-bottom:1px solid #eef2f8;font-variant-numeric:tabular-nums}'
    'table.af3t tbody tr:nth-child(even) td{background:#f5f8fd}'
    'table.af3t tbody tr:hover td{background:#e9f2ff}'
    'table.af3t tbody tr:last-child td{border-bottom:0}'
    'table.af3t td.num{text-align:right;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}'
    'table.af3t th[title],table.af3t td[title]{cursor:help;text-decoration:underline dotted;text-underline-offset:3px}'
    '/* 定义列表（整体指标）：同宽同款 */'
    '.af-mlist{display:grid;grid-template-columns:minmax(170px,1fr) auto;width:100%;'
    'border:1px solid #e2e8f0;border-radius:12px;overflow:hidden;background:#fff;margin-top:2px}'
    '.af-mrow{display:contents}'
    '.af-mrow .n{padding:9px 12px;border-bottom:1px solid #eef2f8;font-size:13px;color:#334155;cursor:help}'
    '.af-mrow .v{padding:9px 12px;border-bottom:1px solid #eef2f8;text-align:right;'
    'font:600 13px/1.2 ui-monospace,SFMono-Regular,Menlo,monospace;color:#0f172a}'
    '.af-mrow:nth-child(even) .n,.af-mrow:nth-child(even) .v{background:#f5f8fd}'
    '.af-mrow:hover .n,.af-mrow:hover .v{background:#e9f2ff}'
    '.af-mrow:last-child .n,.af-mrow:last-child .v{border-bottom:0}'
    '/* 深色主题（body:has(.af-theme-dark)） */'
    'body:has(.af-theme-dark) table.af3t{background:#111b2d;border-color:#1e2c44}'
    'body:has(.af-theme-dark) table.af3t thead th{background:#0e1727;color:#a9bbd4;border-bottom-color:#1e2c44}'
    'body:has(.af-theme-dark) table.af3t td{color:#c7d3e3;border-bottom-color:#16233a}'
    'body:has(.af-theme-dark) table.af3t tbody tr:nth-child(even) td{background:#0e1727}'
    'body:has(.af-theme-dark) table.af3t tbody tr:hover td{background:#13233a}'
    'body:has(.af-theme-dark) .af-mlist{background:#111b2d;border-color:#1e2c44}'
    'body:has(.af-theme-dark) .af-mrow .n{color:#c7d3e3;border-bottom-color:#16233a}'
    'body:has(.af-theme-dark) .af-mrow .v{color:#e6edf7}'
    'body:has(.af-theme-dark) .af-mrow:nth-child(even) .n,body:has(.af-theme-dark) .af-mrow:nth-child(even) .v{background:#0e1727}'
    'body:has(.af-theme-dark) .af-mrow:hover .n,body:has(.af-theme-dark) .af-mrow:hover .v{background:#13233a}'
    '</style>'
)


def _doc(field: str) -> str:
    entry = DOCS.get(field)
    if not entry:
        return ''
    name, what, how = entry[0] if _zh_enabled() else entry[1]
    if _zh_enabled():
        return f'{name}\n含义：{what}\n怎么用：{how}'
    return f'{name}\nWhat: {what}\nHow: {how}'


def _tip(text: str, field: str | None = None) -> str:
    tip = _doc(field) if field else ''
    return f' title="{html.escape(tip, quote=True)}"' if tip else ''


def _fmt(v) -> str:
    if isinstance(v, float):
        return f'{v:.3f}'
    if v is None:
        return 'null'
    if isinstance(v, (list, tuple)):
        return json.dumps(v, ensure_ascii=False)
    return str(v)


def _esc(v) -> str:
    return html.escape(_fmt(v))


def display_summary_data(summary_data: dict, chain_ids: list) -> None:
    """置信度摘要（HTML；字段带 hover「含义+怎么用」）。"""
    zh = _zh_enabled()
    st.markdown(_CSS, unsafe_allow_html=True)

    def sec(title_en: str, title_zh: str, sub_en: str = '', sub_zh: str = '') -> None:
        sub = (sub_zh if zh else sub_en)
        st.markdown(
            f'<div class="af-sect">'
            f'<span class="t">{title_zh if zh else title_en}</span>'
            + (f'<span class="s">{sub}</span>' if sub else '')
            + '</div>',
            unsafe_allow_html=True)

    # ---- 整体指标 ----
    overall = [k for k in ('ptm', 'iptm', 'ranking_score', 'fraction_disordered',
                           'has_clash', 'chain_ids') if k in summary_data]
    if overall:
        sec('Overall metrics', '整体指标', 'structure-level', '结构级')
        rows = ''.join(
            f'<div class="af-mrow"><div class="n"{_tip(k, k)}>{html.escape(k)}</div>'
            f'<div class="v">{_esc(summary_data[k])}</div></div>'
            for k in overall
        )
        st.markdown(f'<div class="af-mlist">{rows}</div>', unsafe_allow_html=True)

    # ---- 链级（chain_ptm / chain_iptm 合成一张表）----
    chain_keys = [k for k in ('chain_ptm', 'chain_iptm')
                  if isinstance(summary_data.get(k), list) and len(summary_data[k]) == len(chain_ids)]
    if chain_keys:
        sec('Per-chain', '按链', 'one row per chain', '每链一行')
        head = ('<thead><tr><th>chain</th>'
                + ''.join(f'<th{_tip(k, k)} style="text-align:right">{html.escape(k)}</th>' for k in chain_keys)
                + '</tr></thead>')
        body = ''
        for i, cid in enumerate(chain_ids):
            cells = ''.join(f'<td class="num"{_tip(k, k)}>{_esc(summary_data[k][i])}</td>' for k in chain_keys)
            body += f'<tr><td>{html.escape(str(cid))}</td>{cells}</tr>'
        st.markdown(f'<table class="af3t">{head}<tbody>{body}</tbody></table>',
                    unsafe_allow_html=True)

    # ---- 链对矩阵 ----
    for key in ('chain_pair_iptm', 'chain_pair_pae_min'):
        mat = summary_data.get(key)
        if not isinstance(mat, list) or len(mat) != len(chain_ids):
            continue
        sec(key, key, '', '')
        head = f'<thead><tr><th{_tip(key, key)}>{html.escape(key)}</th>' + ''.join(
            f'<th style="text-align:right">{html.escape(str(c))}</th>' for c in chain_ids) + '</tr></thead>'
        body = ''
        for i, cid in enumerate(chain_ids):
            row = mat[i] if isinstance(mat[i], list) else []
            body += (f'<tr><td>{html.escape(str(cid))}</td>'
                     + ''.join(f'<td class="num"{_tip(key, key)}>{_esc(v)}</td>' for v in row) + '</tr>')
        st.markdown(f'<table class="af3t">{head}<tbody>{body}</tbody></table>',
                    unsafe_allow_html=True)

    # ---- 字段说明 ----
    with st.expander('📖 字段说明（含义 + 怎么用）' if zh else '📖 Field legend (what + how)',
                     expanded=False):
        lines = []
        for k in ('ptm', 'iptm', 'chain_ptm', 'chain_iptm', 'chain_pair_iptm', 'chain_pair_pae_min',
                  'fraction_disordered', 'has_clash', 'ranking_score', 'chain_ids'):
            e = DOCS[k][0 if zh else 1]
            lines.append(f'- **{e[0]}** — {e[1]}；**用法**：{e[2]}' if zh
                         else f'- **{e[0]}** — {e[1]}; **how**: {e[2]}')
        st.markdown('\n'.join(lines))
