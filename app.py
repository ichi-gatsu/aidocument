from __future__ import annotations

from datetime import datetime
from hashlib import sha256
from html import escape
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import streamlit as st

from config import MAX_DOCUMENT_CHARS, MAX_UPLOAD_SIZE_MB, RIVER_MODEL, get_river_api_key
from core.river_client import analyze_document, check_river_connection
from core.pdf_processor import PDFProcessingError, ExtractedDocument, extract_pdf_text

T = {
 "cs": {"home":"Domů","settings":"Nastavení","language":"Jazyk","theme":"Vzhled","system":"Podle systému","light":"Světlý","dark":"Tmavý","title":"Pracovní prostor","subtitle":"Nahrajte PDF, vytěžte text a najděte důležité informace.","welcome":"Mějte v dokumentech jasno.","welcome_copy":"Shrnutí, odpovědi a klíčové informace. Vše přehledně a s odkazy na stránky.","upload_title":"Nahrajte PDF dokument","upload_hint":"Přetáhněte sem soubor nebo kliknutím vyberte PDF","upload_limit":"Maximální velikost: 20 MB · PDF","choose_file":"Vybrat soubor","recent":"Nedávné dokumenty","empty":"Zatím tu nic není","open":"Otevřít","clear":"Vymazat historii","doc_ready":"Dokument je připraven k analýze.","download":"Stáhnout text","pages":"Stránky","chars":"Znaků","blank":"Stránky bez textu","ocr":"Některé stránky nemají text. OCR není dostupné.","context":"","summary":"Shrnutí","ask":"Otázky","facts":"Informace","risks":"Rizika","conflicts":"Rozpory","text":"Text po stránkách","question":"Vaše otázka","placeholder":"Např. Jaká je výpovědní lhůta?","detail":"Podrobnost odpovědi","lengths":["Velmi stručná","Stručná","Vyvážená","Podrobná","Úplná"],"run":"Spustit analýzu","check":"Ověřit připojení","ok":"Připojení funguje.","key":"Vložte RIVER_API_KEY do .streamlit/secrets.toml","error":"Požadavek selhal: ","model":"Model","status":"Stav API","storage":"Historie se uchovává pouze během této relace.","hint":"Nastavte požadovanou podrobnost a spusťte analýzu.","used":"{chars} znaků · stránky {pages}","page":"Stránka {n}","no_text":"[Bez extrahovaného textu]","clear_q":"Opravdu vymazat historii?","yes":"Ano, vymazat","cancel":"Zrušit","chars_limit":"Limit textu je {n} znaků. Dokument nebyl zkrácen."},
 "en": {"home":"Home","settings":"Settings","language":"Language","theme":"Theme","system":"System","light":"Light","dark":"Dark","title":"Workspace","subtitle":"Upload a PDF, extract its text, and find what matters.","welcome":"Make sense of your documents.","welcome_copy":"Summaries, answers, and key details — organized with page references.","upload_title":"Upload a PDF document","upload_hint":"Drop a file here or click to choose a PDF","upload_limit":"Maximum size: 20 MB · PDF","choose_file":"Choose file","recent":"Recent documents","empty":"Nothing here yet","open":"Open","clear":"Clear history","doc_ready":"Document is ready to analyze.","download":"Download text","pages":"Pages","chars":"Characters","blank":"Pages without text","ocr":"Some pages have no text. OCR is not available.","context":"","summary":"Summary","ask":"Ask","facts":"Key details","risks":"Risks","conflicts":"Conflicts","text":"Page text","question":"Your question","placeholder":"For example: What is the notice period?","detail":"Answer detail","lengths":["Very brief","Brief","Balanced","Detailed","Complete"],"run":"Run analysis","check":"Test connection","ok":"Connection works.","key":"Set RIVER_API_KEY in .streamlit/secrets.toml","error":"Request failed: ","model":"Model","status":"API status","storage":"History is kept only for this session.","hint":"Choose answer detail, then run the analysis.","used":"{chars} chars · pages {pages}","page":"Page {n}","no_text":"[No extracted text]","clear_q":"Clear recent history?","yes":"Yes, clear","cancel":"Cancel","chars_limit":"Text limit is {n} characters. The document was not truncated."},
 "ru": {"home":"Главная","settings":"Настройки","language":"Язык","theme":"Тема","system":"Системная","light":"Светлая","dark":"Тёмная","title":"Рабочее пространство","subtitle":"Загрузите PDF, извлеките текст и найдите главное.","welcome":"Разберитесь в документах.","welcome_copy":"Краткие содержания, ответы и ключевые сведения со ссылками на страницы.","upload_title":"Загрузите PDF-документ","upload_hint":"Перетащите файл сюда или нажмите, чтобы выбрать PDF","upload_limit":"Максимальный размер: 20 МБ · PDF","choose_file":"Выбрать файл","recent":"Недавние документы","empty":"Пока здесь пусто","open":"Открыть","clear":"Очистить историю","doc_ready":"Документ готов к анализу.","download":"Скачать текст","pages":"Страниц","chars":"Символов","blank":"Страниц без текста","ocr":"На некоторых страницах нет текста. OCR недоступен.","context":"","summary":"Обзор","ask":"Вопросы","facts":"Сведения","risks":"Риски","conflicts":"Противоречия","text":"Текст по страницам","question":"Ваш вопрос","placeholder":"Например: Какой срок расторжения?","detail":"Подробность ответа","lengths":["Очень кратко","Кратко","Сбалансированно","Подробно","Полно"],"run":"Запустить анализ","check":"Проверить соединение","ok":"Соединение работает.","key":"Добавьте RIVER_API_KEY в .streamlit/secrets.toml","error":"Ошибка запроса: ","model":"Модель","status":"Статус API","storage":"История хранится только во время текущей сессии.","hint":"Настройте подробность и запустите анализ.","used":"{chars} символов · страницы {pages}","page":"Страница {n}","no_text":"[Текст не извлечён]","clear_q":"Очистить недавние документы?","yes":"Да, очистить","cancel":"Отмена","chars_limit":"Лимит текста — {n} символов. Документ не был усечён."}}

T["cs"].update(ai_result="Výsledek analýzy", processing="Analyzuji dokument…", analysis_settings="NASTAVENÍ ODPOVĚDI", pdf_empty="Nahraný soubor je prázdný.", pdf_large=f"Soubor překračuje maximální velikost {MAX_UPLOAD_SIZE_MB} MB.", pdf_invalid="Nahraný soubor není platné PDF.", pdf_corrupt="PDF nelze otevřít nebo je poškozené.", pdf_password="PDF chráněné heslem nejsou podporovány.", pdf_limit=f"Dokument překračuje limit {MAX_DOCUMENT_CHARS:,} znaků. Text nebyl zkrácen.", pdf_pages="PDF neobsahuje žádné stránky.")
T["en"].update(ai_result="Analysis result", processing="Analyzing document…", analysis_settings="ANSWER SETTINGS", pdf_empty="The uploaded file is empty.", pdf_large=f"The file exceeds the maximum size of {MAX_UPLOAD_SIZE_MB} MB.", pdf_invalid="The uploaded file is not a valid PDF.", pdf_corrupt="The PDF could not be opened or is corrupted.", pdf_password="Password-protected PDFs are not supported.", pdf_limit=f"The document exceeds the {MAX_DOCUMENT_CHARS:,}-character limit. No text was truncated.", pdf_pages="The PDF contains no pages.")
T["ru"].update(ai_result="Результат анализа", processing="Анализирую документ…", analysis_settings="НАСТРОЙКИ ОТВЕТА", pdf_empty="Загруженный файл пуст.", pdf_large=f"Размер файла превышает допустимые {MAX_UPLOAD_SIZE_MB} МБ.", pdf_invalid="Загруженный файл не является корректным PDF.", pdf_corrupt="Не удалось открыть PDF: файл повреждён.", pdf_password="PDF с паролем не поддерживаются.", pdf_limit=f"Документ превышает лимит в {MAX_DOCUMENT_CHARS:,} символов. Текст не был обрезан.", pdf_pages="В PDF нет страниц.")

def localize_pdf_error(error):
    message = str(error)
    if message == "The uploaded file is empty.": return tr["pdf_empty"]
    if message.startswith("File is too large."): return tr["pdf_large"]
    if message == "The uploaded file is not a valid PDF.": return tr["pdf_invalid"]
    if message == "The PDF could not be opened or is corrupted.": return tr["pdf_corrupt"]
    if message == "Password-protected PDFs are not supported.": return tr["pdf_password"]
    if message.startswith("Document exceeds the "): return tr["pdf_limit"]
    if message == "The PDF contains no pages.": return tr["pdf_pages"]
    return message

st.set_page_config(page_title="Document Intelligence", page_icon="📄", layout="wide")
st.session_state.setdefault("preferences", {"language": "cs", "theme": "system"})
st.session_state.setdefault("ui_language", st.session_state.preferences.get("language", "cs"))
st.session_state.setdefault("ui_theme", st.session_state.preferences.get("theme", "system"))
st.session_state.setdefault("view", "home")
st.session_state.setdefault("recent", [])
st.session_state.setdefault("active", None)
st.session_state.setdefault("cache", {})
st.session_state.setdefault("analysis_jobs", {})
st.session_state.setdefault("analysis_errors", {})
tr = T[st.session_state.ui_language]

css = (Path(__file__).parent / "assets" / "styles.css").read_text(encoding="utf-8")
st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
if st.session_state.ui_theme in ("light", "dark"):
    vars = ("color-scheme:light;--canvas:#f5f6fb;--paper:#ffffff;--paper-2:#f0f2f8;--ink:#17233a;--muted:#748099;--line:#e2e7f1;--accent:#5b5de6;--accent-hover:#484bc8;--accent-soft:#eeefff;--glow:rgba(91,93,230,.16);--shadow:0 16px 38px rgba(35,48,82,.07);--shadow-hover:0 20px 46px rgba(35,48,82,.12)" if st.session_state.ui_theme == "light" else "color-scheme:dark;--canvas:#0d1220;--paper:#141b2d;--paper-2:#1b253a;--ink:#f1f5ff;--muted:#a3adc4;--line:#27334a;--accent:#a6a4ff;--accent-hover:#c6c3ff;--accent-soft:#252544;--glow:rgba(166,164,255,.2);--shadow:0 18px 42px rgba(0,0,0,.24);--shadow-hover:0 22px 48px rgba(0,0,0,.34)")
    st.markdown(f"<style>:root{{{vars}}}</style>", unsafe_allow_html=True)

def item():
    return next((d for d in st.session_state.recent if d["id"] == st.session_state.active), None)

@st.cache_resource
def analysis_executor():
    return ThreadPoolExecutor(max_workers=4)

def set_theme(theme):
    st.session_state.ui_theme = theme
    st.session_state.preferences = {**st.session_state.preferences, "theme": theme}

with st.sidebar:
    flags = {"cs": ("🇨🇿", "Čeština"), "en": ("🇬🇧", "English"), "ru": ("🇷🇺", "Русский")}
    st.markdown('<div class="brand"><div class="brand-mark">◈</div><div><div class="brand-name">Document Intelligence</div><div class="brand-caption">PDF WORKSPACE</div></div></div>', unsafe_allow_html=True)
    control_cols = st.columns([5, 1], gap="small")
    with control_cols[0]:
        current_flag, current_language = flags[st.session_state.ui_language]
        with st.popover(f"{current_language}  {current_flag}", key="language_menu", use_container_width=True):
            for code, (flag, language_name) in flags.items():
                if st.button(f"{language_name}  {flag}", key=f"language_{code}", type="primary" if st.session_state.ui_language == code else "secondary", use_container_width=True):
                    st.session_state.ui_language = code
                    st.session_state.preferences = {**st.session_state.preferences, "language": code}
                    st.rerun()
    with control_cols[1]:
        if st.session_state.ui_theme == "system":
            st.button("☼", key="theme_system_dark", help=tr["theme"], on_click=set_theme, args=("light",), use_container_width=True)
            st.button("☾", key="theme_system_light", help=tr["theme"], on_click=set_theme, args=("dark",), use_container_width=True)
        else:
            next_theme = "light" if st.session_state.ui_theme == "dark" else "dark"
            symbol = "☼" if next_theme == "light" else "☾"
            st.button(symbol, key="theme_toggle", help=tr["theme"], on_click=set_theme, args=(next_theme,), use_container_width=True)
    if st.button("⌂  "+tr["home"], key="nav_home", type="primary" if st.session_state.view == "home" else "secondary", use_container_width=True): st.session_state.view="home"
    if st.button("⚙  "+tr["settings"], key="nav_settings", type="primary" if st.session_state.view == "settings" else "secondary", use_container_width=True): st.session_state.view="settings"
    st.divider()
    st.caption(tr["status"]+": River · "+RIVER_MODEL)

def upload(key):
    process_label = {"cs":"Zpracovat PDF", "en":"Process PDF", "ru":"Обработать PDF"}[st.session_state.ui_language]
    with st.container(border=True):
        st.markdown(
            f'<div class="upload-intro"><div class="upload-icon" aria-hidden="true">'
            '<svg viewBox="0 0 24 24" fill="none"><path d="M12 16V4m0 0L7.5 8.5M12 4l4.5 4.5M5 14.5v3A2.5 2.5 0 0 0 7.5 20h9a2.5 2.5 0 0 0 2.5-2.5v-3" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>'
            f'</div><div><div class="upload-title">{escape(tr["upload_title"])}</div>'
            f'<div class="upload-hint">{escape(tr["upload_hint"])}</div>'
            f'<div class="upload-limit">{escape(tr["upload_limit"])}</div></div></div>',
            unsafe_allow_html=True,
        )
        f=st.file_uploader(tr["upload_title"],type=["pdf"],label_visibility="collapsed",key=key)
        if f and st.button(process_label,type="primary",key="process_"+key):
            try: doc=extract_pdf_text(f.getvalue())
            except PDFProcessingError as e: st.error(localize_pdf_error(e)); return
            except Exception as e: st.error(tr["error"]+type(e).__name__); return
            d={"id":uuid4().hex,"name":f.name,"size":f.size,"added":datetime.now().astimezone(),"doc":doc,"answers":{}}
            st.session_state.recent.insert(0,d); st.session_state.recent=st.session_state.recent[:10]; st.session_state.active=d["id"]; st.session_state.view="document"; st.rerun()

def recent():
    heading, actions = st.columns([0.78, 0.22], vertical_alignment="center")
    with heading: st.subheader(tr["recent"])
    if st.session_state.recent:
        with actions:
            if st.button(tr["clear"], key="clear_recent"): st.session_state.confirm=True
        if st.session_state.get("confirm"):
            st.warning(tr["clear_q"]); a,b=st.columns(2)
            if a.button(tr["yes"]): st.session_state.recent=[]; st.session_state.cache={}; st.session_state.active=None; st.session_state.confirm=False; st.rerun()
            if b.button(tr["cancel"]): st.session_state.confirm=False
        for d in st.session_state.recent:
            with st.container(border=True):
                icon, details, action = st.columns([0.09, 0.69, 0.22], vertical_alignment="center")
                with icon: st.markdown('<div class="doc-list-icon">PDF</div>', unsafe_allow_html=True)
                with details:
                    st.markdown(f'<div class="doc-item-name">{escape(d["name"])}</div><div class="doc-item-meta">{d["doc"].page_count} {escape(tr["pages"])} · {d["added"].strftime("%d.%m.%Y · %H:%M")}</div>', unsafe_allow_html=True)
                with action:
                    if st.button(f'{tr["open"]}  →', key="open_"+d["id"], use_container_width=True): st.session_state.active=d["id"]; st.session_state.view="document"; st.rerun()
    else:
        st.markdown(f'<div class="empty-state"><div class="empty-mark">✦</div><div class="empty-title">{escape(tr["empty"])}</div></div>', unsafe_allow_html=True)

def analyze(d,task,question,detail):
    lang=st.session_state.ui_language; norm=" ".join(question.casefold().split()); rkey=f"{task}:{lang}" if task!="question" else f"question:{norm}:{lang}"
    key=sha256("\0".join(("river-v9-full-document",RIVER_MODEL,task,norm,str(detail),lang,d["doc"].full_text)).encode()).hexdigest()
    if key in st.session_state.cache: d["answers"][rkey]=st.session_state.cache[key]; return
    api=get_river_api_key()
    if not api: st.error(tr["key"]); return
    job_id=f'{d["id"]}:{rkey}'
    if job_id in st.session_state.analysis_jobs: return
    ctx=d["doc"].full_text
    pages=[page.page_number for page in d["doc"].pages]
    future=analysis_executor().submit(analyze_document,api,ctx,task=task,question=question,language=lang,detail=detail)
    st.session_state.analysis_errors.pop(rkey,None)
    st.session_state.analysis_jobs[job_id]={"future":future,"doc_id":d["id"],"answer_key":rkey,"cache_key":key,"pages":pages,"chars":len(ctx)}

@st.fragment(run_every="1s")
def render_analysis_progress(doc_id):
    for job_id,job in list(st.session_state.analysis_jobs.items()):
        if job["doc_id"] != doc_id: continue
        future=job["future"]
        if future.done():
            try:
                result={"text":future.result(),"pages":job["pages"],"chars":job["chars"]}
                st.session_state.cache[job["cache_key"]]=result
                document=next((x for x in st.session_state.recent if x["id"]==doc_id),None)
                if document: document["answers"][job["answer_key"]]=result
            except Exception as error:
                st.session_state.analysis_errors[job["answer_key"]]=f"{type(error).__name__}: {error}"
            del st.session_state.analysis_jobs[job_id]
            st.rerun()
        st.markdown(f'<div class="analysis-pending"><span class="analysis-pulse"></span>{escape(tr["processing"])}</div>',unsafe_allow_html=True)

def result(d,task,q=""):
    lang=st.session_state.ui_language; k=f"{task}:{lang}" if task!="question" else f"question:{' '.join(q.casefold().split())}:{lang}"; r=d["answers"].get(k)
    if r:
        with st.container(border=True):
            st.markdown(f'<div class="answer-header"><span class="answer-mark">✦</span><div><div class="answer-kicker">AI · ANALYSIS</div><div class="answer-title">{escape(tr["ai_result"])}</div></div></div>', unsafe_allow_html=True)
            st.markdown(r["text"])
            st.markdown(f'<div class="answer-meta">{escape(tr["used"].format(chars=r["chars"],pages=", ".join(map(str,r["pages"]))))}</div>', unsafe_allow_html=True)

view=st.session_state.view; d=item()
if view=="home":
    st.markdown(
        f"<section class='workspace-intro'><div class='hero-copy'><div class='eyebrow'><span class='eyebrow-dot'></span>PDF · RIVER · DEEPSEEK</div>"
        f"<h1>{escape(tr['welcome'])}</h1><p>{escape(tr['welcome_copy'])}</p></div>"
        "<div class='hero-visual' aria-hidden='true'><div class='hero-orbit'></div><div class='hero-paper hero-paper-back'></div>"
        "<div class='hero-paper hero-paper-front'><span></span><i></i><i></i><i></i><b></b></div>"
        "<div class='hero-spark hero-spark-one'>✦</div><div class='hero-spark hero-spark-two'>✧</div><div class='hero-orb'></div></div></section>",
        unsafe_allow_html=True,
    )
    upload("home_file")
    recent()
elif view=="upload":
    st.markdown(f'<div class="settings-heading"><div class="eyebrow">PDF WORKSPACE</div><h1>{escape(tr["upload_title"])}</h1></div>', unsafe_allow_html=True)
    upload("open_file"); recent()
elif view=="settings":
    st.markdown(f'<div class="settings-heading"><div class="eyebrow">RIVER · API</div><h1>{escape(tr["settings"])}</h1></div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown(f'<div class="settings-model"><div class="settings-model-icon">AI</div><div><div class="settings-model-label">{escape(tr["model"])}</div><div class="settings-model-name">{escape(RIVER_MODEL)}</div></div></div>', unsafe_allow_html=True)
        if st.button(tr["check"],disabled=not bool(get_river_api_key())):
            try:
                if check_river_connection(get_river_api_key())=="RIVER_CONNECTION_OK": st.success(tr["ok"])
                else: st.warning(tr["error"])
            except Exception as e: st.error(tr["error"]+str(e))
        st.caption(tr["storage"])
    st.markdown('<div class="made-by">Made by Bohdan Syzonenko for VŠFS</div>', unsafe_allow_html=True)
elif d:
    back, title = st.columns([0.16, 0.84], vertical_alignment="center")
    with back:
        if st.button("←  "+tr["home"], key="document_back"): st.session_state.view="home"; st.rerun()
    with title:
        st.markdown(f'<div class="document-heading"><div class="eyebrow">PDF · {d["doc"].page_count} {escape(tr["pages"])}</div><h1>{escape(d["name"])}</h1></div>', unsafe_allow_html=True)
    doc=d["doc"]
    if any(not p.text for p in doc.pages): st.warning(tr["ocr"])
    render_analysis_progress(d["id"])
    tabs=st.tabs([tr[x] for x in ("summary","ask","facts","risks","conflicts","text")])
    for tab,task,title in zip(tabs,("summary","question","facts","risks","contradictions","text"),("summary","ask","facts","risks","conflicts","text")):
        with tab:
            if task=="text":
                for p in doc.pages:
                    with st.expander(tr["page"].format(n=p.page_number)): st.text(p.text or tr["no_text"])
                continue
            q=""
            if task=="question": q=st.text_input(tr["question"],placeholder=tr["placeholder"],key="question_input")
            with st.container(border=True):
                st.markdown(f'<div class="analysis-toolbar-label">{escape(tr["analysis_settings"])}</div>', unsafe_allow_html=True)
                slider_col, run_col = st.columns([0.76, 0.24], vertical_alignment="bottom")
                with slider_col:
                    detail=st.slider(tr["detail"],1,5,3,key="detail_"+task,help=tr["lengths"][0]+" → "+tr["lengths"][4])
                    st.caption(tr["lengths"][detail-1])
                with run_col:
                    run_clicked=st.button(tr["run"],type="primary",disabled=not bool(get_river_api_key()),key="run_"+task,use_container_width=True)
            if run_clicked:
                if task!="question" or q.strip():
                    analyze(d,task,q.strip(),detail)
                else: st.warning(tr["question"])
            error_key=f"{task}:{st.session_state.ui_language}" if task!="question" else f'question:{" ".join(q.casefold().split())}:{st.session_state.ui_language}'
            if error_key in st.session_state.analysis_errors:
                st.error(tr["error"]+st.session_state.analysis_errors.pop(error_key))
            result(d,task,q)
else:
    st.session_state.view="home"; st.rerun()
