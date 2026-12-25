"""结果查看页（历史任务）视觉层 v2 —— 自定义 CSS 设计系统。

信息结构（自上而下）：
  1. Hero（深色渐变 + 标题 + 路径 + 关键指标 chips）
  2. KPI 卡（pLDDT / pTM / ranking_score / clash / disorder，顶部色条按质量着色）
  3. 双卡：3D 结构（py3Dmol，图例做成画布内浮层）+ PAE（透明底图 + 统计条）
  4. 逐残基 pLDDT 柱状图（四档配色 + 质量色带 + 参考线 + 低置信残基 chips）
  5. 置信度指标（HTML 列表/表格，字段带 hover 说明）
  6. 采样排序（名次徽章 + 分数条）
"""

from __future__ import annotations

import csv
import html
import json
import os
import pathlib

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from afusion import summary_tables
from afusion.utils import compress_output_folder
from afusion.i18n import _zh_enabled
from afusion.visualization import (
    extract_pae_from_json,
    extract_residue_bfactors,
    extract_summary_confidences,
    read_cif_file,
)

# ---- pLDDT 四档（与 3D 上色/图例同色）----
TIERS = [(90, '#106dff'), (70, '#10cff1'), (50, '#f6ed12'), (0, '#ef821e')]

_CSS = """
<style>
:root{
  --af-bg:#f3f6fb;--af-card:#ffffff;--af-line:#e5eaf3;--af-line2:#eef2f8;
  --af-ink:#0f172a;--af-ink2:#334155;--af-ink-2:#334155;--af-mut:#64748b;--af-accent:#2563eb;
  --af-surface:#ffffff;--af-surface-2:#f7faff;--af-ring:rgba(37,99,235,.18);--af-rank-best:#eff6ff;
}
[data-testid="stAppViewContainer"]{background:var(--af-bg)}
/* 工具栏（Deploy / ⋮ 菜单）默认隐藏；但侧栏收起时「展开侧栏」按钮就在 stToolbar 里，
   所以只能在没有展开按钮时才整块隐藏，否则收起后再也打不开侧栏 */
[data-testid="stToolbar"]:not(:has([data-testid="stExpandSidebarButton"])){display:none!important}
[data-testid="stToolbarActions"],[data-testid="stMainMenu"]{display:none!important}
footer{display:none!important}
.block-container{padding-top:1.0rem!important;padding-bottom:2.6rem!important;max-width:1400px!important}
[data-testid="stSidebar"]{background:var(--af-surface);border-right:1px solid var(--af-line)}
[data-testid="stSidebar"] .block-container{padding-top:1.1rem!important}
/* Streamlit bordered container -> 卡片 */
[data-testid="stVerticalBlockBorderWrapper"]{
  border:1px solid var(--af-line)!important;border-radius:18px!important;background:var(--af-card)!important;
  box-shadow:0 1px 2px rgba(15,23,42,.04),0 20px 40px -30px rgba(15,23,42,.5);
  padding:14px 18px 18px!important;
}
/* 并排的卡片等高（3D 结构 / PAE 底部对齐） */
[data-testid="stHorizontalBlock"]{align-items:stretch}
[data-testid="stColumn"]{display:flex;flex-direction:column}
[data-testid="stColumn"]>[data-testid="stVerticalBlock"]{flex:1 1 auto}
[data-testid="stColumn"] [data-testid="stVerticalBlockBorderWrapper"]{height:100%}
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stElementContainer"]{margin-bottom:.2rem!important}
.stDownloadButton button{border-radius:11px!important;border:1px solid var(--af-line)!important;
  background:var(--af-surface)!important;color:var(--af-ink)!important;font-weight:650!important;
  min-height:42px!important;justify-content:center!important}
.stDownloadButton button:hover{border-color:var(--af-accent)!important;color:var(--af-accent)!important}

/* hero */
.af-hero{position:relative;overflow:hidden;border-radius:20px;padding:20px 24px 18px;color:#e2e8f0;
  background:radial-gradient(900px 320px at 12% -30%,rgba(56,189,248,.5),transparent 62%),
             linear-gradient(118deg,#0a1020 0%,#0e2440 55%,#0a3a63 100%);
  box-shadow:0 22px 48px -30px rgba(2,6,23,.85);margin-bottom:14px}
.af-hero .row1{display:flex;align-items:center;gap:12px}
.af-hero .ico{width:42px;height:42px;border-radius:13px;display:flex;align-items:center;justify-content:center;
  font-size:21px;background:linear-gradient(135deg,#2563eb,#0ea5e9);box-shadow:0 8px 20px -8px rgba(37,99,235,.95)}
.af-hero h1{font-size:1.62rem;font-weight:760;letter-spacing:.2px;margin:0;color:#f8fafc}
.af-hero .path{margin-top:8px;font:12px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;color:#8fa3bd;word-break:break-all}
.af-chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:13px}
.af-chip{display:inline-flex;align-items:center;gap:6px;font-size:12px;padding:4px 10px;border-radius:999px;
  background:rgba(148,163,184,.15);border:1px solid rgba(148,163,184,.26);cursor:help}
.af-chip .d{width:7px;height:7px;border-radius:50%}
.af-hero .af-chip{color:#cbd5e1}.af-hero .af-chip b{color:#f8fafc}

/* KPI */
.af-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:0 0 12px}
.af-kpi{position:relative;background:var(--af-surface);border:1px solid var(--af-line);border-radius:15px;padding:13px 14px 11px;
  box-shadow:0 1px 2px rgba(15,23,42,.05)}
.af-kpi::before{content:"";position:absolute;left:14px;right:14px;top:-1px;height:3px;border-radius:3px;background:var(--c,#cbd5e1)}
.af-kpi .lab{font-size:10.5px;letter-spacing:.09em;text-transform:uppercase;color:var(--af-mut);cursor:help}
.af-kpi .val{font-size:1.72rem;font-weight:760;line-height:1.15;margin-top:5px;color:var(--af-ink);
  font-variant-numeric:tabular-nums}
.af-kpi .sub{font-size:11px;color:var(--af-mut);margin-top:2px}
.af-kpi.ok{--c:#2563eb}.af-kpi.good{--c:#0e7490}.af-kpi.warn{--c:#d97706}.af-kpi.bad{--c:#dc2626}
.af-kpi.ok .val{color:#1d4ed8}.af-kpi.good .val{color:#0e7490}
.af-kpi.warn .val{color:#b45309}.af-kpi.bad .val{color:#b91c1c}
</style>
"""
_CSS += """
<style>
/* 卡片内小标题 */
.af-sec{display:flex;align-items:baseline;gap:9px;margin:1px 0 8px}
.af-sec .t{font-size:14.5px;font-weight:700;color:var(--af-ink)}
.af-sec .s{font-size:12px;color:var(--af-mut)}

/* 3D 画布 + 浮层图例 */
.af-view{position:relative;border-radius:14px;overflow:hidden;background:#0a1020}
.af-view .lg{position:absolute;left:12px;top:12px;display:flex;flex-wrap:wrap;gap:6px;z-index:5;max-width:80%}
.af-view .lg span{display:inline-flex;align-items:center;gap:5px;font-size:11px;padding:2px 8px;border-radius:999px;
  background:rgba(2,6,23,.55);border:1px solid rgba(148,163,184,.22);color:#e2e8f0}
.af-view .lg i{width:8px;height:8px;border-radius:2px;display:inline-block}

/* PAE / pLDDT 统计小条 */
.af-stats{display:flex;flex-wrap:wrap;gap:20px;margin:6px 2px 0}
.af-stat .k{font-size:10.5px;letter-spacing:.07em;text-transform:uppercase;color:var(--af-mut)}
.af-stat .v{font-size:15px;font-weight:700;color:var(--af-ink);font-variant-numeric:tabular-nums}

/* 低置信 chips */
.af-lowchips{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 6px}
.af-lowchip{font-size:12px;padding:2px 9px;border-radius:999px;border:1px solid rgba(217,119,6,.35);
  background:rgba(251,191,36,.14);color:#92400e;cursor:help}

/* 采样排序：名次徽章 + 分数条 */
.af-rank{display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;border-radius:50%;
  font-size:11px;font-weight:700;background:var(--af-line2);color:var(--af-mut)}
.af-rank.p1{background:linear-gradient(135deg,#fbbf24,#f59e0b);color:#3b2400}
.af-rank.p2{background:linear-gradient(135deg,#e2e8f0,#cbd5e1);color:#334155}
.af-rank.p3{background:linear-gradient(135deg,#fcd9b6,#f1b183);color:#5b2d00}
.af-bar{display:inline-block;height:6px;border-radius:3px;background:linear-gradient(90deg,#93c5fd,#2563eb);
  vertical-align:middle;margin-right:7px}
</style>
"""

_CSS += """
<style>
/* ---- 深色主题（body:has(.af-theme-dark)，标记由 webui 在结果页渲染） ---- */
body:has(.af-theme-dark){
  --af-bg:#0b1220;--af-card:#111b2d;--af-line:#1e2c44;--af-line2:#16233a;
  --af-ink:#e6edf7;--af-ink2:#c7d3e3;--af-ink-2:#c7d3e3;--af-mut:#8fa3bd;--af-accent:#38bdf8;
  --af-surface:#111b2d;--af-surface-2:#0e1727;--af-ring:rgba(56,189,248,.22);--af-rank-best:#12233d;
}
body:has(.af-theme-dark) [data-testid="stSidebar"]{background:#111b2d!important;border-right-color:#1e2c44!important}
body:has(.af-theme-dark) [data-testid="stVerticalBlockBorderWrapper"]{
  box-shadow:0 1px 2px rgba(0,0,0,.4),0 20px 40px -28px rgba(0,0,0,.85)}
body:has(.af-theme-dark) .af-kpi{box-shadow:0 1px 2px rgba(0,0,0,.4)}
body:has(.af-theme-dark) .af-kpi.ok .val{color:#60a5fa}
body:has(.af-theme-dark) .af-kpi.good .val{color:#22d3ee}
body:has(.af-theme-dark) .af-kpi.warn .val{color:#fbbf24}
body:has(.af-theme-dark) .af-kpi.bad .val{color:#f87171}
body:has(.af-theme-dark) .af-lowchip{background:rgba(251,191,36,.16);color:#fcd34d}
body:has(.af-theme-dark) .af-hero{box-shadow:0 22px 48px -26px rgba(0,0,0,.9)}
body:has(.af-theme-dark) [data-testid="stSidebar"] .af-hist{background:#111c2e!important;border-color:#1e2c44!important}
body:has(.af-theme-dark) [data-testid="stSidebar"] .af-hist:hover{background:#13233a!important;border-color:#38bdf8!important}
body:has(.af-theme-dark) [data-testid="stSidebar"] .af-hist.active{background:#12233d!important;border-color:#38bdf8!important}
body:has(.af-theme-dark) [data-testid="stSidebar"] .stButton>button{background:#111c2e!important;
  border-color:#1e2c44!important;color:#e6edf7!important}
body:has(.af-theme-dark) [data-testid="stSidebar"] .stButton>button:hover{border-color:#38bdf8!important;color:#38bdf8!important}
body:has(.af-theme-dark) [data-testid="stAlertContainer"]{background:transparent!important}
body:has(.af-theme-dark) [data-testid="stAlert"]{background:#0e1727!important;border-color:#1e2c44!important}
body:has(.af-theme-dark) [data-testid="stAlert"] p, body:has(.af-theme-dark) [data-testid="stAlert"] span{color:#c7d3e3!important}
body:has(.af-theme-dark) [data-testid="stExpander"] summary p, body:has(.af-theme-dark) [data-testid="stExpander"] summary span{color:#e6edf7!important}
</style>
"""

_FONT = 'Inter, system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans SC", sans-serif'


def _t(en: str, cn: str) -> str:
    return cn if _zh_enabled() else en


def plddt_color(v: float) -> str:
    for th, c in TIERS:
        if v >= th:
            return c
    return TIERS[-1][1]


def _esc(x) -> str:
    return html.escape(str(x))


def _chip(inner: str, color: str | None = None, tip: str = '') -> str:
    d = f'<span class="d" style="background:{color}"></span>' if color else ''
    a = f' title="{html.escape(tip, quote=True)}"' if tip else ''
    return f'<span class="af-chip"{a}>{d}{inner}</span>'


def _sec(icon: str, title: str, sub: str = '') -> str:
    s = f'<span class="s">{_esc(sub)}</span>' if sub else ''
    return f'<div class="af-sec"><span class="t">{icon} {_esc(title)}</span>{s}</div>'


_PLDDT_TIP = ('pLDDT — 逐原子置信度(0-100)\n'
              '含义：模型对每个原子局部几何（侧链朝向/骨架）的自信度\n'
              '用法：>90 很高；70-90 可信；50-70 低；<50 很低（多为无序/柔性）')


def _dot_tip(field: str) -> str:
    return summary_tables._doc(field)


def _kpi(label: str, value: str, sub: str, tip: str, cls: str) -> str:
    a = f' title="{html.escape(tip, quote=True)}"' if tip else ''
    return (f'<div class="af-kpi {cls}"><div class="lab"{a}>{_esc(label)}</div>'
            f'<div class="val">{_esc(value)}</div><div class="sub">{_esc(sub)}</div></div>')
_LEGEND_ITEMS = [('#106dff', 'pLDDT &gt; 90'), ('#10cff1', '90–70'), ('#f6ed12', '70–50'), ('#ef821e', '&lt; 50')]


def _structure_html(residue_bfactors: dict, ligands: list, cif_content: str, height: int = 470) -> str:
    """py3Dmol 视图 + 画布内浮层图例（重置 body margin，消除白边；zoomTo 让模型完整入画）。"""
    import py3Dmol
    from afusion.visualization import get_color_from_bfactor

    view = py3Dmol.view(width='100%', height=height)
    view.addModel(cif_content, 'cif')
    view.setStyle({'model': -1}, {'cartoon': {'color': '#94a3b8'}})
    for (chain_id, resseq), info in residue_bfactors.items():
        view.addStyle({'chain': chain_id, 'resi': resseq},
                      {'cartoon': {'color': get_color_from_bfactor(info['avg_bfactor'])}})
    for lig in ligands:
        view.addStyle({'chain': lig['chain_id'], 'resi': lig['resseq'], 'atom': lig['atom_name']},
                      {'stick': {'color': get_color_from_bfactor(lig['bfactor'])}})
    view.setBackgroundColor('#0a1020')
    view.zoomTo()
    inner = view._make_html()
    lg = ''.join(f'<span><i style="background:{c}"></i>{lab}</span>' for c, lab in _LEGEND_ITEMS)
    # 注意：components.html 是独立 iframe 文档，页面级 CSS 不生效 → 图例样式必须写在这里
    return (
        '<style>'
        'html,body{margin:0;padding:0;background:#0a1020;overflow:hidden}'
        '*{box-sizing:border-box}'
        '.af-view{position:relative;width:100%;height:100%;overflow:hidden;background:#0a1020}'
        '.af-view .lg{position:absolute;left:12px;top:12px;display:flex;flex-wrap:wrap;gap:6px;z-index:9;max-width:80%}'
        '.af-view .lg span{display:inline-flex;align-items:center;gap:5px;font:500 11px/1.2 Inter,system-ui,-apple-system,'
        '"Segoe UI",Roboto,"Noto Sans SC",sans-serif;padding:3px 9px;border-radius:999px;'
        'background:rgba(2,6,23,.62);border:1px solid rgba(148,163,184,.28);color:#e2e8f0}'
        '.af-view .lg i{width:8px;height:8px;border-radius:2px;display:inline-block}'
        '</style>'
        f'<div class="af-view">{inner}<div class="lg">{lg}</div></div>'
    )


_PAE_SCALE = [[0.0, '#0b2e4a'], [0.25, '#0e6b8f'], [0.55, '#6cc4d8'],
              [0.8, '#d6eef5'], [1.0, '#f8fbfd']]


def _pae_figure(pae_matrix, token_chain_ids, height: int = 430):
    from afusion.main_view import is_dark
    _ink = '#94a3b8' if is_dark() else '#475569'
    _axis = '#334155' if is_dark() else '#cbd5e1'
    fig = px.imshow(pae_matrix, color_continuous_scale=_PAE_SCALE,
                    labels=dict(x='', y='', color='PAE (Å)'), zmin=0.0, zmax=31.75)
    if token_chain_ids:
        prev = token_chain_ids[0]
        for i, cid in enumerate(token_chain_ids):
            if cid != prev:
                for (x0, y0, x1, y1) in ((i - .5, 0, i - .5, len(token_chain_ids)),
                                         (0, i - .5, len(token_chain_ids), i - .5)):
                    fig.add_shape(type='line', x0=x0, y0=y0, x1=x1, y1=y1,
                                  line=dict(color='#ef4444', width=1.2))
                prev = cid
    fig.update_layout(
        height=height, margin=dict(l=4, r=2, t=2, b=4),
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family=_FONT, size=11, color=_ink),
        coloraxis_colorbar=dict(thickness=10, len=0.82, outlinewidth=0, ticks='outside',
                                title=dict(text='Å', side='top'),
                                tickfont=dict(size=10, color=_ink)),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=_axis, ticks='outside')
    fig.update_yaxes(showgrid=False, zeroline=False, linecolor=_axis, ticks='outside')
    return fig


def _plddt_figure(xs: list, ys: list, height: int = 230):
    from afusion.main_view import is_dark
    _ink = '#94a3b8' if is_dark() else '#475569'
    _axis = '#334155' if is_dark() else '#e2e8f0'
    fig = go.Figure()
    for y0, y1, col in ((0, 50, 'rgba(239,130,30,.10)'), (50, 70, 'rgba(246,237,18,.10)'),
                        (70, 90, 'rgba(16,207,241,.07)')):
        fig.add_hrect(y0=y0, y1=y1, fillcolor=col, line_width=0, layer='below')
    fig.add_trace(go.Bar(
        x=xs, y=ys, width=0.84, marker=dict(color=[plddt_color(v) for v in ys], line=dict(width=0)),
        hovertemplate='%{x}<br>pLDDT %{y:.1f}<extra></extra>'))
    for y, col in ((90, '#94a3b8'), (70, '#f59e0b')):
        fig.add_hline(y=y, line=dict(color=col, width=1, dash='dot'))
    fig.update_layout(
        height=height, margin=dict(l=6, r=6, t=6, b=4), showlegend=False,
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', bargap=0.18,
        font=dict(family=_FONT, size=11, color=_ink),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=_axis, ticks='outside',
                     tickfont=dict(size=10), nticks=14)
    fig.update_yaxes(range=[0, 100], tickvals=[0, 50, 70, 90, 100], showgrid=False, zeroline=False,
                     linecolor=_axis, ticks='outside', tickfont=dict(size=10))
    return fig


def find_file_by_suffix(directory: pathlib.Path, suffix: str) -> pathlib.Path | None:
    for root, _dirs, files in os.walk(directory):
        for name in sorted(files):
            if name.endswith(suffix):
                return pathlib.Path(root) / name
    return None


def per_residue_plddt(cif_text: str):
    """从 model.cif 的 _atom_site 取每残基平均 pLDDT（B-factor 列）。"""
    cols: list[str] = []
    rows: list[list[str]] = []
    in_loop = False
    for line in cif_text.splitlines():
        s = line.strip()
        if s == 'loop_':
            in_loop = True
            cols = []
            continue
        if in_loop and s.startswith('_atom_site.'):
            cols.append(s.split('.', 1)[1])
            continue
        if in_loop and s.startswith('ATOM'):
            rows.append(s.split())
    if not rows or not cols:
        return None
    idx = {c: i for i, c in enumerate(cols)}
    seq_col = 'label_seq_id' if 'label_seq_id' in idx else ('auth_seq_id' if 'auth_seq_id' in idx else None)
    bf_col = next((c for c in ('B_iso_or_equiv', 'b_iso_or_equiv') if c in idx), None)
    ch_col = 'label_asym_id' if 'label_asym_id' in idx else ('auth_asym_id' if 'auth_asym_id' in idx else None)
    comp_col = 'label_comp_id' if 'label_comp_id' in idx else ('auth_comp_id' if 'auth_comp_id' in idx else None)
    if seq_col is None or bf_col is None:
        return None
    agg: dict[tuple[str, int], list[float]] = {}
    comp: dict[tuple[str, int], str] = {}
    for r in rows:
        try:
            key = (r[idx[ch_col]] if ch_col else '', int(float(r[idx[seq_col]])))
            v = float(r[idx[bf_col]])
        except (ValueError, IndexError, KeyError):
            continue
        a = agg.setdefault(key, [0.0, 0])
        a[0] += v
        a[1] += 1
        if comp_col:
            comp[key] = r[idx[comp_col]]
    return sorted(((k[0], k[1], v[0] / v[1], comp.get(k, '')) for k, v in agg.items()),
                  key=lambda x: (x[0], x[1]))


def load_ranking(job_dir: pathlib.Path):
    path = next(job_dir.glob('*ranking_scores.csv'), None)
    if not path:
        return None
    try:
        with open(path, newline='') as f:
            rows = list(csv.DictReader(f))
        return rows or None
    except Exception:
        return None


def _pae_stats(pae_matrix):
    n = len(pae_matrix)
    if not n:
        return None
    # 注意：pae_matrix 是 np.float16，直接 sum() 会在 fp16 里累加丢精度(2.633→2.27)
    flat = [float(v) for row in pae_matrix for v in row]
    off = [float(pae_matrix[i][j]) for i in range(n) for j in range(n) if abs(i - j) > 5]
    return {'min': min(flat), 'mean': sum(flat) / len(flat),
            'off_mean': (sum(off) / len(off)) if off else None, 'max': max(flat)}


def _ranking_html(rows: list[dict]) -> str:
    def val(r):
        try:
            return float(r.get('ranking_score', 0))
        except (TypeError, ValueError):
            return 0.0

    rows = sorted(rows, key=val, reverse=True)
    tip = _dot_tip('ranking_score')
    body = ''
    for i, r in enumerate(rows[:10], start=1):
        v = val(r)
        cls = f' p{i}' if i <= 3 else ''
        best = ' style="background:var(--af-rank-best)"' if i == 1 else ''
        body += (
            f'<tr{best}><td><span class="af-rank{cls}">{i}</span></td>'
            f'<td class="num">{_esc(r.get("seed", ""))}</td>'
            f'<td class="num">{_esc(r.get("sample", ""))}</td>'
            f'<td class="num" style="font-weight:{"700" if i == 1 else "400"}">{v:.3f}</td></tr>')
    head = ('<thead><tr><th style="width:46px">#</th><th style="text-align:right">seed</th>'
            f'<th style="text-align:right">sample</th>'
            f'<th{_tip_attr(tip)} style="text-align:right">ranking_score</th></tr></thead>')
    return f'<table class="af3t">{head}<tbody>{body}</tbody></table>'


def _tip_attr(tip: str) -> str:
    return f' title="{html.escape(tip, quote=True)}"' if tip else ''


def render_job(job_dir: pathlib.Path) -> None:
    """历史任务结果页。"""
    required = {
        'model.cif': find_file_by_suffix(job_dir, 'model.cif'),
        'confidences.json': find_file_by_suffix(job_dir, 'confidences.json'),
        'summary_confidences.json': find_file_by_suffix(job_dir, 'summary_confidences.json'),
    }
    missing = [k for k, v in required.items() if v is None]
    if missing:
        st.error(_t(f"Missing files: {', '.join(missing)}", f"目录里缺文件：{', '.join(missing)}"))
        return

    st.markdown(_CSS, unsafe_allow_html=True)

    summary = extract_summary_confidences(str(required['summary_confidences.json']))
    structure, cif_content = read_cif_file(str(required['model.cif']))
    residue_bfactors, ligands = extract_residue_bfactors(structure)
    pae_matrix, token_chain_ids = extract_pae_from_json(str(required['confidences.json']))
    chain_ids = sorted(set(token_chain_ids))

    conf = json.loads(pathlib.Path(required['confidences.json']).read_text())
    atoms = conf.get('atom_plddts') or []
    plddt_mean = sum(atoms) / len(atoms) if atoms else None
    ptm = summary.get('ptm')
    rank_score = summary.get('ranking_score')

    # ---------------- Hero ----------------
    chips = []
    if plddt_mean is not None:
        chips.append(_chip(f'mean pLDDT <b>{plddt_mean:.1f}</b>', plddt_color(plddt_mean), _PLDDT_TIP))
    if isinstance(ptm, (int, float)):
        chips.append(_chip(f'pTM <b>{ptm:.2f}</b>', '#2563eb' if ptm >= .8 else '#d97706', _dot_tip('ptm')))
    if isinstance(rank_score, (int, float)):
        chips.append(_chip(f'ranking_score <b>{rank_score:.2f}</b>', None, _dot_tip('ranking_score')))
    chips.append(_chip(_t(f'{len(chain_ids)} chain(s) · {len(token_chain_ids)} tokens',
                          f'{len(chain_ids)} 条链 · {len(token_chain_ids)} 个 token')))
    if summary.get('has_clash'):
        chips.append(_chip('<b>⚠️ clash</b>', '#dc2626', _dot_tip('has_clash')))
    st.markdown(
        '<div class="af-hero"><div class="row1"><div class="ico">🧬</div>'
        f'<h1>{_esc(job_dir.name)}</h1></div>'
        f'<div class="path">{_esc(job_dir)}</div>'
        f'<div class="af-chips">{"".join(chips)}</div></div>',
        unsafe_allow_html=True)

    # ---------------- KPI ----------------
    kpis = []
    if plddt_mean is not None:
        cls = ('ok' if plddt_mean >= 90 else 'good' if plddt_mean >= 70
               else 'warn' if plddt_mean >= 50 else 'bad')
        kpis.append(_kpi('mean pLDDT', f'{plddt_mean:.1f}',
                         _t('per-atom mean · >90 high', '逐原子均值 · >90 很高'), _PLDDT_TIP, cls))
    if isinstance(ptm, (int, float)):
        cls = 'ok' if ptm >= .8 else 'warn' if ptm >= .6 else 'bad'
        kpis.append(_kpi('ptm', f'{ptm:.2f}', _t('topology confidence', '拓扑置信度'),
                         _dot_tip('ptm'), cls))
    if isinstance(rank_score, (int, float)):
        kpis.append(_kpi('ranking_score', f'{rank_score:.2f}', _t('rank samples only', '仅用于采样排序'),
                         _dot_tip('ranking_score'), 'ok' if rank_score >= .8 else 'good'))
    if 'has_clash' in summary:
        kpis.append(_kpi('has_clash', str(summary.get('has_clash')), _t('should be 0', '应为 0'),
                         _dot_tip('has_clash'), 'ok' if not summary.get('has_clash') else 'bad'))
    if 'fraction_disordered' in summary:
        fd = summary.get('fraction_disordered') or 0
        kpis.append(_kpi('fraction_disordered', f'{fd:.2f}', _t('disordered residues', '无序残基比例'),
                         _dot_tip('fraction_disordered'), 'ok' if fd < .2 else 'warn' if fd < .5 else 'bad'))
    st.markdown(f'<div class="af-kpis">{"".join(kpis)}</div>', unsafe_allow_html=True)

    # ---------------- 下载（通栏一行，占满内容区宽度） ----------------
    st.download_button(label=_t('⬇️ Download ZIP', '⬇️ 下载结果 ZIP'),
                       data=compress_output_folder(str(job_dir), job_dir.name),
                       file_name=f'{job_dir.name}.zip', mime='application/zip', width='stretch')

    # ---------------- 3D + PAE ----------------
    # 高度用 Streamlit 定高容器（height=560）强制两张卡等高（纯 CSS height:100% 嵌套下不稳）
    CARD_H = 560
    left, right = st.columns([1.4, 1], gap='small')
    with left:
        with st.container(border=True, height=CARD_H):
            st.markdown(_sec('🧬', _t('3D structure', '3D 结构'),
                             _t('cartoon, colored by pLDDT', 'cartoon，按 pLDDT 上色')), unsafe_allow_html=True)
            if residue_bfactors or ligands:
                components.html(_structure_html(residue_bfactors, ligands, cif_content, 470),
                                height=471, scrolling=False)
            else:
                st.error(_t('Failed to extract atom data.', '解析原子数据失败'))
    with right:
        with st.container(border=True, height=CARD_H):
            st.markdown(_sec('📐', 'PAE', _t('lower = better (Å)', '越小越好（Å）')), unsafe_allow_html=True)
            st.plotly_chart(_pae_figure(pae_matrix, token_chain_ids, 400), width='stretch',
                            config={'displayModeBar': False})
            ps = _pae_stats(pae_matrix)
            if ps:
                off = f'{ps["off_mean"]:.2f}' if ps['off_mean'] is not None else '–'
                st.markdown(
                    '<div class="af-stats">'
                    + ''.join(f'<div class="af-stat"><div class="k">{k}</div><div class="v">{v}</div></div>'
                              for k, v in ((_t('min', '最小'), f'{ps["min"]:.2f}'),
                                           (_t('mean', '均值'), f'{ps["mean"]:.2f}'),
                                           (_t('|i-j|>5 mean', '|i-j|>5 均值'), off),
                                           (_t('max', '最大'), f'{ps["max"]:.1f}')))
                    + '</div>', unsafe_allow_html=True)


    # ---------------- 逐残基 pLDDT ----------------
    per_res = per_residue_plddt(cif_content)
    if per_res:
        with st.container(border=True):
            st.markdown(_sec('📈', _t('Per-residue pLDDT', '逐残基 pLDDT'),
                             _t('blue >90 · cyan 70-90 · yellow 50-70 · orange <50',
                                '蓝 >90 · 青 70–90 · 黄 50–70 · 橙 <50')), unsafe_allow_html=True)
            multi = len({r[0] for r in per_res}) > 1
            xs = [f'{r[0]}:{r[1]}' if multi else str(r[1]) for r in per_res]
            ys = [r[2] for r in per_res]
            st.plotly_chart(_plddt_figure(xs, ys, 225), width='stretch',
                            config={'displayModeBar': False})
            lows = [r for r in per_res if r[2] < 70]
            if lows:
                chips_low = ''.join(
                    f'<span class="af-lowchip" title="{html.escape(f"{r[3]}{r[1]} · pLDDT {r[2]:.1f}", quote=True)}">'
                    f'{_esc(r[3])}{r[1]} <b>{r[2]:.0f}</b></span>' for r in lows[:40])
                st.markdown(
                    f'<div style="font-size:12px;color:var(--af-mut)">'
                    f'{_t("Low-confidence residues (pLDDT < 70):", "低置信残基（pLDDT < 70）")}</div>'
                    f'<div class="af-lowchips">{chips_low}</div>', unsafe_allow_html=True)

    # ---------------- 置信度指标 ----------------
    with st.container(border=True):
        st.markdown(_sec('📊', _t('Confidence metrics', '置信度指标'),
                         _t('hover a field for what / how', '悬停字段看「含义 + 怎么用」')),
                    unsafe_allow_html=True)
        summary_tables.display_summary_data(summary, chain_ids)

    # ---------------- 采样排序 ----------------
    ranking_rows = load_ranking(job_dir)
    if ranking_rows:
        with st.container(border=True):
            st.markdown(_sec('🏆', _t('Sample ranking', '采样排序'),
                             _t(f'{len(ranking_rows)} samples · top 10 by ranking_score',
                                f'{len(ranking_rows)} 个采样 · 按 ranking_score 取前 10')),
                        unsafe_allow_html=True)
            st.markdown(_ranking_html(ranking_rows), unsafe_allow_html=True)
