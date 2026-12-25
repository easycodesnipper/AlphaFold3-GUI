"""新任务页的视觉层（主题 / hero / 交互样式）。

* 设计语言与结果页（result_view.py）一致：浅色底 + 白色卡片 + 蓝色渐变强调色 + 深色 hero；
* 支持「浅色 / 深色」主题切换（侧栏 🎨 主题）：深色通过往主区塞一个 ``.af-theme-dark`` 标记、
  CSS 用 ``body:has(.af-theme-dark)`` 覆盖变量实现，不动 Streamlit 自带主题；
* CSS 变量同时覆盖页面底色、卡片（expander）、输入框、按钮、代码块、侧栏（历史列表/品牌区）；
* 所有文案都走 ``_L(en, zh)``（跟着侧栏「语言」切换）。
"""

from __future__ import annotations

import os

import streamlit as st

from afusion.i18n import _zh_enabled

THEME_KEY = 'ui_theme'
THEME_LIGHT = 'light'
THEME_DARK = 'dark'


def _L(en: str, zh: str) -> str:
    return zh if _zh_enabled() else en


def is_dark() -> bool:
    return st.session_state.get(THEME_KEY, THEME_LIGHT) == THEME_DARK


# ---------------------------------------------------------------------------
# 样式表
# ---------------------------------------------------------------------------
_CSS_VARS = """
:root{
  --af-bg:#f2f6fc; --af-bg2:#eaf1fa;
  --af-surface:#ffffff; --af-surface-2:#f7faff;
  --af-line:#e2eaf6; --af-line-2:#eef3fa;
  --af-ink:#0f172a; --af-ink-2:#334155; --af-mut:#64748b;
  --af-accent:#2563eb; --af-accent-2:#0ea5e9;
  --af-ring:rgba(37,99,235,.18);
  --af-hero-1:#0a1020; --af-hero-2:#0e2440; --af-hero-3:#0a3a63;
  --af-code-bg:#0f172a; --af-code-ink:#e2e8f0;
  --af-shadow:0 1px 2px rgba(15,23,42,.04),0 18px 36px -28px rgba(15,23,42,.45);
  --af-shadow-hover:0 2px 6px rgba(15,23,42,.06),0 22px 42px -26px rgba(37,99,235,.38);
}
body:has(.af-theme-dark){
  --af-bg:#0b1220; --af-bg2:#080e19;
  --af-surface:#111b2d; --af-surface-2:#0e1727;
  --af-line:#1e2c44; --af-line-2:#16233a;
  --af-ink:#e6edf7; --af-ink-2:#c7d3e3; --af-mut:#8fa3bd;
  --af-accent:#38bdf8; --af-accent-2:#818cf8;
  --af-ring:rgba(56,189,248,.22);
  --af-hero-1:#050a14; --af-hero-2:#0a1a30; --af-hero-3:#0a2f52;
  --af-code-bg:#0a1220; --af-code-ink:#dbe7f5;
  --af-shadow:0 1px 2px rgba(0,0,0,.35),0 18px 36px -26px rgba(0,0,0,.8);
  --af-shadow-hover:0 2px 8px rgba(0,0,0,.4),0 22px 42px -24px rgba(56,189,248,.35);
}
"""

_CSS_BASE = """
/* ---- 页面底色 / 版心 ---- */
.stApp, [data-testid="stAppViewContainer"]{background:linear-gradient(180deg,var(--af-bg) 0%,var(--af-bg2) 100%)!important}
[data-testid="stMain"]{background:transparent!important}
[data-testid="stMainBlockContainer"]{padding-top:1.1rem!important;padding-bottom:3.2rem!important;max-width:1180px!important}
[data-testid="stHeading"] h2{font-size:20px!important;font-weight:780!important;color:var(--af-ink)!important;letter-spacing:-.01em}
[data-testid="stHeading"] h3{color:var(--af-ink)!important}
[data-testid="stMain"] [data-testid="stHeading"]{position:relative;padding-left:14px;margin-top:20px}
[data-testid="stMain"] [data-testid="stHeading"]::before{
  content:"";position:absolute;left:0;top:5px;bottom:5px;width:4px;border-radius:4px;
  background:linear-gradient(180deg,var(--af-accent),var(--af-accent-2));
}
/* 顶部工具栏（Deploy / ⋮）默认隐藏；保留「展开侧栏」按钮（侧栏收起时它挂在 stToolbar 里） */
[data-testid="stToolbar"]:not(:has([data-testid="stExpandSidebarButton"])){display:none!important}
[data-testid="stToolbarActions"],[data-testid="stMainMenu"]{display:none!important}
footer{display:none!important}
"""

_CSS_CARDS = """
/* ---- 卡片（expander）/ 响应式交互 ---- */
[data-testid="stExpander"]{
  background:var(--af-surface)!important;border:1px solid var(--af-line)!important;border-radius:16px!important;
  box-shadow:var(--af-shadow);overflow:hidden;
  transition:box-shadow .18s ease,border-color .18s ease,transform .18s ease;
}
[data-testid="stExpander"]:hover{border-color:var(--af-accent)!important;box-shadow:var(--af-shadow-hover)}
[data-testid="stExpander"] details{border:none!important;background:transparent!important}
[data-testid="stExpander"] summary{padding:.65rem 1rem!important;background:transparent!important;border-radius:14px!important}
[data-testid="stExpander"] summary:hover,[data-testid="stExpander"] summary:focus{background:transparent!important;box-shadow:none!important}
[data-testid="stExpander"] summary p,[data-testid="stExpander"] summary span{font-weight:700!important;color:var(--af-ink)!important}
[data-testid="stExpanderDetails"]{border-top:1px solid var(--af-line-2)!important;padding:1rem 1.1rem 1.1rem!important}

/* ---- 输入控件 ---- */
[data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label{color:var(--af-ink-2)!important;font-weight:650!important;font-size:13px!important}
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea, [data-testid="stSelectbox"] [data-baseweb="select"]>div{
  background:var(--af-surface)!important;color:var(--af-ink)!important;
  border:1px solid var(--af-line)!important;border-radius:11px!important;
  transition:border-color .15s ease,box-shadow .15s ease,background .15s ease;
}
[data-testid="stTextInput"] input:focus, [data-testid="stNumberInput"] input:focus,
[data-testid="stTextArea"] textarea:focus, [data-testid="stSelectbox"] [data-baseweb="select"]>div:focus-within{
  border-color:var(--af-accent)!important;box-shadow:0 0 0 3px var(--af-ring)!important;
}
[data-testid="stTextArea"] textarea{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13px}
[data-testid="stSelectbox"] div:has(> input){background:var(--af-surface)!important;border:1px solid var(--af-line)!important;border-radius:11px!important;color:var(--af-ink)!important}
[data-testid="stSelectbox"] input{color:var(--af-ink)!important}
[data-testid="stCheckbox"] label p{color:var(--af-ink-2)!important;font-weight:600!important}
[data-testid="stMarkdownContainer"] a{color:var(--af-accent)!important}
[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li{color:var(--af-ink-2)}
hr{border-color:var(--af-line-2)!important}

/* ---- 按钮 ---- */
.stButton>button, [data-testid="stDownloadButton"] button{
  border-radius:12px!important;border:1px solid var(--af-line)!important;background:var(--af-surface)!important;
  color:var(--af-ink)!important;font-weight:650!important;
  transition:transform .12s ease,box-shadow .15s ease,border-color .15s ease,background .15s ease;
}
.stButton>button:hover, [data-testid="stDownloadButton"] button:hover{
  border-color:var(--af-accent)!important;color:var(--af-accent)!important;
  box-shadow:0 8px 18px -10px var(--af-ring);transform:translateY(-1px);
}
.stButton>button:active{transform:translateY(0) scale(.99)}
[data-testid="stBaseButton-primary"]{
  background:linear-gradient(135deg,var(--af-accent) 0%,var(--af-accent-2) 100%)!important;
  border:none!important;color:#fff!important;font-weight:760!important;font-size:15px!important;
  padding:.62rem 1.1rem!important;box-shadow:0 14px 28px -14px rgba(37,99,235,.75)!important;
}
[data-testid="stBaseButton-primary"]:hover{filter:brightness(1.05);color:#fff!important}
[data-testid="stBaseButton-primary"]:focus{box-shadow:0 0 0 3px var(--af-ring),0 14px 28px -14px rgba(37,99,235,.75)!important}

/* ---- 代码块 / 提示条 ---- */
[data-testid="stCode"] pre{background:var(--af-code-bg)!important;color:var(--af-code-ink)!important;border-radius:12px!important;border:1px solid var(--af-line)}
[data-testid="stCode"] code{color:inherit!important}
[data-testid="stAlert"]{border-radius:14px!important;border:1px solid var(--af-line)!important;background:var(--af-surface-2)!important}
[data-testid="stAlert"] p{color:var(--af-ink-2)!important}
"""

_CSS_HERO = """
/* ---- 顶部 hero ---- */
.af-hero{position:relative;overflow:hidden;border-radius:22px;padding:26px 28px 22px;color:#e6eefb;
  background:radial-gradient(900px 320px at 10% -40%,rgba(56,189,248,.45),transparent 60%),
             linear-gradient(118deg,var(--af-hero-1) 0%,var(--af-hero-2) 55%,var(--af-hero-3) 100%);
  box-shadow:0 26px 54px -34px rgba(2,6,23,.9);margin:0 0 18px}
.af-hero *{box-sizing:border-box}
.af-hero p{color:#c3d4ea!important}
.af-hero-kicker{font-size:11.5px;letter-spacing:.16em;text-transform:uppercase;color:#7dd3fc;font-weight:700}
.af-hero h1{margin:8px 0 6px;font-size:27px;line-height:1.25;font-weight:800;color:#f8fbff;letter-spacing:-.01em}
.af-hero-sub{margin:0 0 14px;font-size:13.5px;line-height:1.65;color:#c3d4ea;max-width:820px}
.af-chips{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px}
.af-chip{display:inline-flex;align-items:center;gap:6px;padding:5px 11px;border-radius:999px;
  font-size:12px;color:#dbeafe;background:rgba(148,197,255,.14);border:1px solid rgba(148,197,255,.28);
  transition:background .15s ease,transform .15s ease}
.af-chip:hover{background:rgba(148,197,255,.26);transform:translateY(-1px)}
.af-steps{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
.af-step{display:flex;align-items:center;gap:10px;padding:10px 12px;border-radius:13px;
  background:rgba(255,255,255,.07);border:1px solid rgba(148,197,255,.18);font-size:12.5px;color:#dbeafe}
.af-step b{display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;
  border-radius:8px;background:linear-gradient(135deg,var(--af-accent),var(--af-accent-2));color:#fff;font-size:12px}
@media (max-width:900px){.af-steps{grid-template-columns:1fr}}
"""

_CSS_DARK = """
/* ---- 深色主题下需要单独处理的（CSS 变量覆盖不到的） ---- */
body:has(.af-theme-dark) .af-hero{box-shadow:0 26px 54px -30px rgba(0,0,0,.9)}
body:has(.af-theme-dark) [data-testid="stSidebar"] .af-hist{background:#111c2e!important;border-color:#1e2c44!important;color:var(--af-ink)!important}
body:has(.af-theme-dark) [data-testid="stSidebar"] .af-hist:hover{background:#13233a!important;border-color:#38bdf8!important}
body:has(.af-theme-dark) [data-testid="stSidebar"] .af-hist.active{background:#12233d!important;border-color:#38bdf8!important}
body:has(.af-theme-dark) [data-testid="stSidebar"] .af-hist .m{color:var(--af-mut)!important}
body:has(.af-theme-dark) [data-testid="stSidebar"] .af-hist-h{color:var(--af-ink)!important}
body:has(.af-theme-dark) [data-testid="stSidebar"] .stButton>button{background:#111c2e!important;border-color:#1e2c44!important;color:var(--af-ink)!important}
body:has(.af-theme-dark) [data-testid="stSidebar"] .stButton>button:hover{border-color:#38bdf8!important;color:#38bdf8!important}
body:has(.af-theme-dark) [data-testid="stSidebar"] .st-key-hist_filter input{background:#0e1727!important;color:var(--af-ink)!important;border-color:#1e2c44!important}
body:has(.af-theme-dark) [data-testid="stSidebar"]{background:#111b2d!important;border-right:1px solid #1e2c44!important}
body:has(.af-theme-dark) [data-testid="stSidebar"] [data-testid="stSidebarContent"]{background:#111b2d!important}
body:has(.af-theme-dark) [data-testid="stSelectbox"] [data-baseweb="select"]>div{background:#111b2d!important;color:#e6edf7!important;border-color:#1e2c44!important}
body:has(.af-theme-dark) [data-testid="stSelectbox"] [data-baseweb="select"] span{color:#e6edf7!important}
body:has(.af-theme-dark) [data-testid="stAlert"]{background:#0e1727!important;border-color:#1e2c44!important}
body:has(.af-theme-dark) [data-testid="stAlert"] p, body:has(.af-theme-dark) [data-testid="stAlert"] span{color:#c7d3e3!important}
body:has(.af-theme-dark) [data-testid="stSelectbox"] div:has(> input){background:#111b2d!important;border-color:#1e2c44!important;color:#e6edf7!important}
body:has(.af-theme-dark) [data-testid="stSelectbox"] input{color:#e6edf7!important}
body:has(.af-theme-dark) [data-testid="stAlertContainer"]{background:transparent!important}
body:has(.af-theme-dark) [data-testid="stExpander"] summary p, body:has(.af-theme-dark) [data-testid="stExpander"] summary span{color:#e6edf7!important}
"""


# ---------------------------------------------------------------------------
# 注入 / 渲染
# ---------------------------------------------------------------------------
def apply_styles() -> None:
    """把新任务页的整套 CSS 注进页面（只在新建任务页调用；结果页有自己的一套）。"""
    css = _CSS_VARS + _CSS_BASE + _CSS_CARDS + _CSS_HERO + _CSS_DARK
    st.markdown(f'<style>{css}</style>', unsafe_allow_html=True)


def render_theme_marker() -> None:
    """深色主题标记：CSS 用 ``body:has(.af-theme-dark)`` 据此切配色（浅色时不输出任何东西）。"""
    if is_dark():
        st.markdown('<div class="af-theme-dark" style="display:none"></div>', unsafe_allow_html=True)


def theme_radio() -> None:
    """侧栏里的主题切换（☀️ 浅色 / 🌙 深色）。"""
    st.radio(
        'theme',
        options=[THEME_LIGHT, THEME_DARK],
        format_func=lambda v: (_L('☀️ Light', '☀️ 浅色') if v == THEME_LIGHT
                               else _L('🌙 Dark', '🌙 深色')),
        key=THEME_KEY,
        label_visibility='collapsed',
        horizontal=True,
    )


def brand_html() -> str:
    """侧栏顶部的品牌块（用 class 而不是 inline style，方便深色主题换色）。"""
    return (
        '<div class="af-brand">'
        '<div class="af-brand-badge">🧬</div>'
        '<div><div class="af-brand-title">AlphaFold 3</div>'
        '<div class="af-brand-sub">AFusion console</div></div></div>'
    )


def _chip(icon: str, label: str, value: str) -> str:
    return f'<span class="af-chip">{icon} {label} <b style="font-weight:700">{value}</b></span>'


def render_hero() -> None:
    """新任务页顶部的 hero（标题 + 说明 + 环境 chips + 三步提示）。"""
    from afusion import examples_ui  # 延迟 import，避免模块级循环依赖

    image = os.environ.get('AF3_IMAGE') or 'alphafold3:v3.0.5'
    engine = image.rsplit('/', 1)[-1]          # 去掉 registry/namespace，只留 af3:v3.0.5
    gpus = os.environ.get('AF3_GPUS', '0')
    out_dir = os.environ.get('AF3_OUTPUT_DIR') or os.path.join(
        os.environ.get('AF3_HOME', '/mnt/data1/alphafold3'), 'af_output')
    n_examples = len(examples_ui.example_ids())

    chips = ''.join([
        _chip('⚙️', _L('engine', '引擎'), engine),
        _chip('🎮', 'GPU', gpus),
        _chip('📁', _L('output', '输出'), out_dir),
        _chip('🧪', _L('examples', '内置示例'), str(n_examples)),
    ])
    steps = [
        _L('Pick an example above the Sequences section, or paste your own sequence',
           '在「📄 序列」右上角选一个示例（自动填表），或直接贴自己的序列'),
        _L('Review the form and press “Run AlphaFold 3 Now ▶️”',
           '检查一下表单，点「开始运行 AlphaFold 3 ▶️」'),
        _L('Open the job in the sidebar “📂 History” for 3D / PAE / pLDDT',
           '结果出现在左侧「📂 历史任务」，点进去看 3D / PAE / pLDDT'),
    ]
    steps_html = ''.join(
        f'<div class="af-step"><b>{i}</b><span>{s}</span></div>'
        for i, s in enumerate(steps, start=1)
    )
    html = (
        '<div class="af-hero">'
        f'<div class="af-hero-kicker">{_L("ALPHAFOLD 3 · PREDICTION CONSOLE", "ALPHAFOLD 3 · 结构预测控制台")}</div>'
        '<h1>' + _L('Prediction console for proteins, nucleic acids and ligands',
                    'AlphaFold 3 结构预测控制台') + '</h1>'
        f'<p class="af-hero-sub">{_L("Fill in the sequences (or start from a built-in example) and press Run. Results are saved and shown in the sidebar History with 3D, PAE, pLDDT and confidence metrics.", "填好序列（或直接选一个内置示例）点「开始运行」，结果会保存在服务器并在左侧「历史任务」里展示：3D 结构、PAE、pLDDT 与置信度指标。")}</p>'
        f'<div class="af-chips">{chips}</div>'
        f'<div class="af-steps">{steps_html}</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)
