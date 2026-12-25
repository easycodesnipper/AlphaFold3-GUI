"""AFusion 网页端 + 「历史任务」+ 中英文切换（不改上游代码的包装层）。

上游 AFusion 的主页面只在「本次会话点了 Run 并跑完」时才展示结果，刷新页面后看不到以前
跑过的任务（它没有任务列表），界面也只有英文。这里在它前面加一层包装：

  * 有选中的历史任务（session_state['history_job']）→ 复用 afusion.visualization 的
    函数渲染该任务的结果（3D 结构 + PAE + summary + zip 下载）；
  * 没选 → 原样调用 afusion.app.main()，界面与上游一致（中文模式下由 afusion.i18n
    给 streamlit 展示 API 打补丁，把标签/提示翻成中文，见 afusion/i18n.py）；
  * 侧栏顶部有「语言 / Language」单选（中文 / English），选择存 session_state。

任务根目录来自环境变量 AF3_OUTPUT_DIR（默认 $AF3_HOME/af_output，即 compose 里同路径
挂载的 /mnt/data1/alphafold3/af_output），所以网页里填的 AF Output Path 只要和它对上就能看到。
"""

import html
import json
import os
import pathlib
import shutil
import time
from urllib.parse import quote

import streamlit as st
import streamlit.components.v1 as components

from afusion import main_view
from afusion import i18n
from afusion import result_view
from afusion.utils import compress_output_folder
from afusion.visualization import (
    display_visualization_header,
    extract_pae_from_json,
    extract_residue_bfactors,
    extract_summary_confidences,
    read_cif_file,
    visualize_pae,
    visualize_structure,
)

JOB_DIR_KEY = 'history_job'
LANG_KEY = 'ui_lang'
LANG_ZH = '中文'
LANG_EN = 'English'
# URL 里用短代码（?lang=zh / ?lang=en）；session_state 里仍存显示用标签
# （afusion.i18n._zh_enabled 依赖 'ui_lang' == '中文'）。旧链接 ?lang=中文/English 仍兼容。
LANG_CODE = {LANG_ZH: 'zh', LANG_EN: 'en'}
LANG_BY_CODE = {'zh': LANG_ZH, 'en': LANG_EN, LANG_ZH: LANG_ZH, LANG_EN: LANG_EN}
CONFIRM_DEL_KEY = 'history_confirm_del'


def is_zh() -> bool:
    return st.session_state.get(LANG_KEY, LANG_ZH) == LANG_ZH


def L(en: str, zh: str) -> str:
    """本网页层自己的文案（上游文案由 afusion.i18n 负责）。"""
    return zh if is_zh() else en


def output_root() -> pathlib.Path:
    if os.environ.get('AF3_OUTPUT_DIR'):
        return pathlib.Path(os.environ['AF3_OUTPUT_DIR'])
    home = os.environ.get('AF3_HOME', '/mnt/data1/alphafold3')
    return pathlib.Path(home) / 'af_output'


def _human_size(n: int) -> str:
    v = float(n)
    for unit in ('B', 'KB', 'MB', 'GB'):
        if v < 1024 or unit == 'GB':
            return f'{v:.0f} {unit}' if unit == 'B' else f'{v:.1f} {unit}'
        v /= 1024
    return f'{v:.1f} GB'


def _scan_jobs(root: pathlib.Path) -> list[dict]:
    """扫描 root 下的任务目录（含 *model.cif + *confidences.json），单次 os.walk 统计体积与 mtime。"""
    jobs: list[dict] = []
    if not root.is_dir():
        return jobs
    for entry in os.scandir(root):
        if not entry.is_dir() or entry.name.startswith('.'):
            continue
        has_model = has_conf = False
        total = 0
        newest = 0.0
        for dirpath, _dirs, files in os.walk(entry.path):
            for fn in files:
                fp = os.path.join(dirpath, fn)
                try:
                    st_ = os.stat(fp)
                except OSError:
                    continue
                total += st_.st_size
                if st_.st_mtime > newest:
                    newest = st_.st_mtime
                if fn.endswith('model.cif'):
                    has_model = True
                elif fn.endswith('confidences.json') and not fn.endswith('summary_confidences.json'):
                    has_conf = True
        if has_model and has_conf:
            jobs.append({'name': entry.name, 'path': entry.path,
                         'size_bytes': total, 'mtime': newest or entry.stat().st_mtime})
    jobs.sort(key=lambda j: j['mtime'], reverse=True)
    return jobs


@st.cache_data(ttl=20, show_spinner=False)
def _scan_jobs_cached(root_str: str) -> list[dict]:
    # 任务多时每次刷新都扫目录会拖慢页面（每个 job 有十几个文件），缓存 20s
    return _scan_jobs(pathlib.Path(root_str))


def list_jobs(root: pathlib.Path) -> list[dict]:
    jobs = []
    for j in _scan_jobs_cached(str(root)):
        jobs.append({'name': j['name'], 'path': pathlib.Path(j['path']),
                     'size_bytes': j['size_bytes'], 'size': _human_size(j['size_bytes']),
                     'mtime': j['mtime']})
    return jobs


def find_file_by_suffix(directory: pathlib.Path, suffix: str) -> pathlib.Path | None:
    """与上游 app.py 里的同名逻辑一致：os.walk 顺序返回第一个后缀匹配的文件
    （根目录文件优先 → 命中 <job>_model.cif 这个 ranked 结果）。"""
    for root, _dirs, files in os.walk(directory):
        for name in sorted(files):
            if name.endswith(suffix):
                return pathlib.Path(root) / name
    return None


def mean_plddt(confidences_path: pathlib.Path) -> float | None:
    try:
        with open(confidences_path) as f:
            data = json.load(f)
        vals = data.get('atom_plddts') or []
        return sum(vals) / len(vals) if vals else None
    except Exception:
        return None


def render_job(job_dir: pathlib.Path) -> None:
    """历史任务结果页：视觉层在 afusion/result_view.py（hero/指标卡/图表/摘要/排序）。"""
    result_view.render_job(job_dir)


def delete_job(name: str) -> tuple[bool, str]:
    """删除一个任务目录（只允许删 output_root 下的直接子目录，防越权/防符号链接）。"""
    root = output_root().resolve()
    target = (root / name)
    try:
        target = target.resolve()
        if target.parent != root or not target.is_dir():
            return False, 'not a job directory'
    except OSError as e:
        return False, str(e)
    try:
        shutil.rmtree(target)
    except OSError as e:
        return False, str(e)
    _scan_jobs_cached.clear()
    return True, str(target)


_SIDEBAR_CSS = (
    '<style>'
    '.af-brand{display:flex;align-items:center;gap:10px;padding:2px 0 12px}'
    '.af-brand-badge{width:36px;height:36px;border-radius:12px;display:flex;align-items:center;justify-content:center;'
    'font-size:18px;line-height:1;color:#fff;background:linear-gradient(135deg,#2563eb,#0ea5e9);'
    'box-shadow:0 10px 22px -12px rgba(37,99,235,.95)}'
    '.af-brand-title{font-size:15px;font-weight:780;color:var(--af-ink,#0f172a);line-height:1.2}'
    '.af-brand-sub{font-size:11px;color:var(--af-mut,#64748b);line-height:1.35}'
    '.af-hist-h{display:flex;align-items:baseline;justify-content:space-between;font-size:14px;font-weight:700;'
    'color:var(--af-ink,#0f172a);margin:2px 0 8px}'
    '.st-key-hist_list{max-height:46vh;overflow-y:auto;padding-right:2px;scrollbar-width:thin}'
    '[data-testid="stSidebar"] .st-key-hist_filter input{border-radius:9px;font-size:12px;'
    'background:var(--af-surface-2,#f7faff)!important;color:var(--af-ink,#0f172a)!important;'
    'border-color:var(--af-line,#e5eaf3)!important}'
    '.af-hist{display:block;padding:8px 10px;border-radius:10px;border:1px solid var(--af-line,#e8eef7);'
    'text-decoration:none!important;color:var(--af-ink,#0f172a)!important;background:var(--af-surface,#fff);'
    'line-height:1.25;transition:border-color .15s ease,background .15s ease,transform .15s ease,box-shadow .15s ease}'
    '.af-hist:hover{border-color:#bfd4f2;background:var(--af-surface-2,#f7fbff);transform:translateY(-1px);'
    'box-shadow:0 8px 18px -14px var(--af-ring,rgba(37,99,235,.35))}'
    '.af-hist.active{border-color:var(--af-accent,#2563eb);background:var(--af-surface-2,#eff6ff);'
    'box-shadow:0 8px 18px -14px var(--af-ring,rgba(37,99,235,.45))}'
    '.af-hist .n{display:block;font-size:13px;font-weight:650;word-break:break-word}'
    '.af-hist .m{display:block;font-size:11px;color:var(--af-mut,#64748b);margin-top:2px}'
    '.af-back{display:flex;align-items:center;gap:7px;padding:9px 12px;margin:2px 0 12px;border-radius:11px;'
    'border:1px solid var(--af-line,#e5eaf3);'
    'background:linear-gradient(180deg,var(--af-surface,#fff),var(--af-surface-2,#f7faff));'
    'color:var(--af-accent,#2563eb)!important;font-size:12.5px;font-weight:680;text-decoration:none!important;'
    'box-shadow:0 1px 2px rgba(15,23,42,.05);'
    'transition:border-color .15s ease,box-shadow .15s ease,transform .15s ease,background .15s ease}'
    '.af-back:hover{border-color:var(--af-accent,#2563eb);transform:translateY(-1px);text-decoration:none!important;'
    'box-shadow:0 10px 22px -14px var(--af-ring,rgba(37,99,235,.45))}'
    '.af-back:active{transform:translateY(0) scale(.995)}'
    '[data-testid="stSidebar"] .stButton>button{width:100%;border-radius:10px;'
    'border:1px solid var(--af-line,#e5eaf3);background:var(--af-surface,#fff)!important;'
    'color:var(--af-ink,#0f172a)!important;font-weight:600}'
    '[data-testid="stSidebar"] .stButton>button:hover{border-color:var(--af-accent,#2563eb);'
    'color:var(--af-accent,#2563eb)}'
    '[data-testid="stSidebar"] h5{font-size:12.5px!important;letter-spacing:.02em;'
    'color:var(--af-mut,#64748b)!important;font-weight:700!important;margin:.2rem 0 .1rem}'
    '[data-testid="stSidebar"] h2{font-size:13px!important;font-weight:740!important;'
    'color:var(--af-ink,#0f172a)!important;margin:.35rem 0 .1rem}'
    '[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] a{color:var(--af-accent,#2563eb)!important;font-size:12.5px}'
    '[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{color:var(--af-mut,#64748b)!important;font-size:12px}'
    '[data-testid="stSidebar"] .stRadio label p{color:var(--af-ink-2,#334155)!important;font-size:13px}'
    '[data-testid="stSidebar"] hr{margin:14px 0!important;border-color:var(--af-line-2,#eef2f8)!important}'
    '[data-testid="stSidebar"] [data-testid="stHorizontalBlock"]{gap:.2rem!important;align-items:center}'
    '[data-testid="stSidebar"] div[class*="st-key-hdel_"] button{width:26px!important;height:26px!important;min-height:0!important;'
    'padding:0!important;border:none!important;background:transparent!important;'
    'color:#94a3b8!important;font-size:13px!important;box-shadow:none!important}'
    '[data-testid="stSidebar"] div[class*="st-key-hdel_"] button:hover{color:#dc2626!important;background:#fef2f2!important}'
    '[data-testid="stSidebar"] div[class*="st-key-hdel_"] button:focus{box-shadow:none!important}'
    '</style>'
)


def _lang_query() -> dict:
    return {'lang': LANG_CODE.get(st.session_state.get(LANG_KEY, LANG_ZH), 'zh')}


def _href(**kw) -> str:
    parts = [f'{k}={quote(str(v))}' for k, v in kw.items() if v]
    return ('?' + '&'.join(parts)) if parts else '?'


def job_from_query(jobs: list[dict]) -> dict | None:
    q = st.query_params.get('job')
    if not q:
        return None
    name = q if isinstance(q, str) else q[0]
    for j in jobs:
        if j['name'] == name:
            return j
    return None


def history_sidebar(jobs: list[dict], current_name: str | None = None) -> None:
    lang_q = _lang_query()
    with st.sidebar:
        st.markdown('---')
        # 「← 返回新建任务」放在「历史任务」标题上方（列表太长时不用滚到底），做成按钮样式
        if current_name:
            st.markdown(
                f'<a class="af-back" href="{_href(**lang_q)}" target="_self">'
                f'<span style="font-size:14px;line-height:1">←</span>'
                f'<span>{L("New job", "返回新建任务")}</span></a>',
                unsafe_allow_html=True)
        st.markdown(f'<div class="af-hist-h">{L("📂 History", "📂 历史任务")}</div>',
                    unsafe_allow_html=True)
        if not jobs:
            st.caption(L('No jobs yet', '还没有跑过的任务'))
            return

        # 任务多了：按名字筛选 + 列表自身滚动（不把整个侧栏顶下去）
        q = ''
        if len(jobs) > 6:
            q = (st.text_input('filter', key='hist_filter',
                               placeholder=L('Filter by name…', '按任务名筛选…'),
                               label_visibility='collapsed') or '').strip()
        shown = [j for j in jobs if q.lower() in j['name'].lower()] if q else jobs
        if not shown:
            st.caption(L('No match', '没有匹配的任务'))
        with st.container(key='hist_list'):
            for j in shown:
                active = ' active' if j['name'] == current_name else ''
                c1, c2 = st.columns([0.82, 0.18])
                with c1:
                    st.markdown(
                        f'<a class="af-hist{active}" href="{_href(job=j["name"], **lang_q)}" target="_self">'
                        f'<span class="n">{html.escape(j["name"])}</span>'
                        f'<span class="m">{time.strftime("%m-%d %H:%M", time.localtime(j["mtime"]))}'
                        f' · {j["size"]}</span></a>',
                        unsafe_allow_html=True)
                with c2:
                    if st.button('🗑', key=f'hdel_{j["name"]}',
                                 help=L(f'Delete {j["name"]}', f'删除 {j["name"]}')):
                        st.session_state[CONFIRM_DEL_KEY] = j['name']

        pending = st.session_state.get(CONFIRM_DEL_KEY)
        if pending and any(j['name'] == pending for j in jobs):
            st.warning(L(f'Delete "{pending}"? All files will be removed.',
                         f'确认删除「{pending}」？其全部文件都会被删除。'))
            if st.button(L('Yes, delete', '确认删除'), key='history_del_yes', type='primary',
                         width='stretch'):
                ok, msg = delete_job(pending)
                st.session_state.pop(CONFIRM_DEL_KEY, None)
                if ok:
                    if current_name == pending:
                        st.query_params.clear()
                    st.toast(L(f'Deleted {pending}', f'已删除 {pending}'))
                else:
                    st.error(L(f'Delete failed: {msg}', f'删除失败：{msg}'))
                st.rerun()
            if st.button(L('Cancel', '取消'), key='history_del_no', width='stretch'):
                st.session_state.pop(CONFIRM_DEL_KEY, None)
                st.rerun()



def main() -> None:
    # 语言：可从 URL ?lang=zh|en 带入（点了历史任务链接是整页跳转，session 会重置）；
    # 兼容旧链接 ?lang=中文 / ?lang=English
    q_lang = st.query_params.get('lang')
    if LANG_KEY not in st.session_state and q_lang in LANG_BY_CODE:
        st.session_state[LANG_KEY] = LANG_BY_CODE[q_lang]

    root = output_root()
    jobs = list_jobs(root)
    cur = job_from_query(jobs)

    with st.sidebar:
        st.markdown(main_view.brand_html() + _SIDEBAR_CSS, unsafe_allow_html=True)
        st.markdown('##### 🌐 语言 / Language')
        st.radio(
            '语言 / Language',
            options=[LANG_ZH, LANG_EN],
            key=LANG_KEY,
            label_visibility='collapsed',
        )
        chosen_lang_code = LANG_CODE.get(st.session_state.get(LANG_KEY, LANG_ZH), 'zh')
        if st.query_params.get('lang') != chosen_lang_code:
            st.query_params['lang'] = chosen_lang_code
        # 主题切换（浅色/深色）：新建任务页 + 结果页都生效
        st.markdown('##### 🎨 ' + L('Theme', '主题'))
        main_view.theme_radio()
    i18n.install()   # 补丁常驻；翻不翻由 session_state['ui_lang'] 在每次渲染时决定

    history_sidebar(jobs, cur['name'] if cur else None)

    if cur:
        # 注意：set_page_config 只能在本次脚本运行里调用一次；走历史分支时由我们调，
        # 走上游 main() 时由上游调。
        st.set_page_config(page_title=f'AlphaFold 3 · {cur["name"]}', page_icon='🧬', layout='wide')
        main_view.render_theme_marker()
        render_job(cur['path'])
        return

    import afusion.app as afusion_app


    afusion_app.main()


if __name__ == '__main__':
    main()
