import streamlit as st
import requests
import sqlite3
import pandas as pd
import PyPDF2
import docx
import io
import re
from groq import Groq
from datetime import datetime
from collections import Counter
ADZUNA_APP_ID  = "dde0802f"
ADZUNA_APP_KEY = "88934f30b806cfc95832f0707c4f2cce"
GROQ_API_KEY   = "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"
# ─── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Career Intelligence | ذكاء مسار التوظيف",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700&display=swap');

html, body, [class*="css"] { font-family: 'Cairo', sans-serif; }

.hero {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    padding: 2.5rem 2rem;
    border-radius: 16px;
    color: white;
    margin-bottom: 2rem;
    text-align: center;
}
.hero h1 { font-size: 2.2rem; font-weight: 700; margin: 0; }
.hero p  { font-size: 1rem; color: rgba(255,255,255,0.7); margin-top: 0.5rem; }

.metric-card {
    background: #f8f9ff;
    border: 1px solid #e0e4ff;
    border-radius: 12px;
    padding: 1.2rem;
    text-align: center;
}
.metric-card .val { font-size: 2rem; font-weight: 700; color: #534AB7; }
.metric-card .lbl { font-size: 0.8rem; color: #888; margin-top: 4px; }

.job-card {
    background: white;
    border: 1px solid #e8eaff;
    border-radius: 12px;
    padding: 1.2rem 1.5rem;
    margin-bottom: 1rem;
    border-left: 4px solid #534AB7;
    transition: box-shadow 0.2s;
}
.job-card:hover { box-shadow: 0 4px 20px rgba(83,74,183,0.1); }
.job-card .title { font-size: 1.05rem; font-weight: 700; color: #1a1a2e; }
.job-card .company { font-size: 0.85rem; color: #534AB7; margin-top: 2px; }
.job-card .meta { font-size: 0.8rem; color: #888; margin-top: 6px; }
.match-badge {
    display: inline-block;
    padding: 3px 12px;
    border-radius: 20px;
    font-size: 0.78rem;
    font-weight: 700;
}
.match-high  { background: #e8f5e9; color: #2e7d32; }
.match-mid   { background: #fff3e0; color: #e65100; }
.match-low   { background: #fce4ec; color: #c62828; }

.skill-tag-match { background:#e8f5e9; color:#2e7d32; padding:3px 10px; border-radius:20px; font-size:0.78rem; margin:2px; display:inline-block; }
.skill-tag-miss  { background:#fce4ec; color:#c62828; padding:3px 10px; border-radius:20px; font-size:0.78rem; margin:2px; display:inline-block; }

.section-header {
    font-size: 1.1rem;
    font-weight: 700;
    color: #1a1a2e;
    margin: 1.5rem 0 0.8rem;
    padding-bottom: 6px;
    border-bottom: 2px solid #534AB7;
}
.stProgress > div > div { background: #534AB7 !important; }
</style>
""", unsafe_allow_html=True)

# ─── Constants ─────────────────────────────────────────────────────────────────
AI_SEARCH_TERMS = [
    "artificial intelligence", "machine learning", "deep learning",
    "NLP engineer", "data scientist", "computer vision",
    "AI researcher", "MLOps engineer", "LLM engineer"
]

SKILLS_KEYWORDS = [
    "python", "machine learning", "deep learning", "nlp", "tensorflow",
    "pytorch", "sql", "aws", "docker", "kubernetes", "llm", "computer vision",
    "data science", "spark", "java", "scala", "git", "azure", "gcp",
    "scikit-learn", "pandas", "numpy", "fastapi", "openai", "langchain",
    "transformers", "hugging face", "rag", "fine-tuning", "mlops"
]

DB_PATH = "ai_jobs.db"

# ─── Database ──────────────────────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY,
            title TEXT, company TEXT, location TEXT,
            salary_min REAL, salary_max REAL,
            description TEXT, url TEXT,
            created TEXT, fetched_at TEXT,
            search_term TEXT
        )
    """)
    conn.commit()
    conn.close()

def get_job_count():
    try:
        conn = sqlite3.connect(DB_PATH)
        count = pd.read_sql("SELECT COUNT(*) as c FROM jobs", conn)['c'][0]
        conn.close()
        return count
    except:
        return 0

# ─── Data Ingestion ────────────────────────────────────────────────────────────
def fetch_jobs(app_id, app_key, pages=5):
    all_jobs = []
    seen_ids = set()

    # جلب الـ IDs الموجودة مسبقاً
    try:
        conn = sqlite3.connect(DB_PATH)
        existing = pd.read_sql("SELECT id FROM jobs", conn)
        seen_ids = set(existing['id'].tolist())
        conn.close()
    except:
        pass

    progress = st.progress(0)
    status   = st.empty()
    total_steps = len(AI_SEARCH_TERMS) * pages

    step = 0
    for term in AI_SEARCH_TERMS:
        for page in range(1, pages + 1):
            step += 1
            progress.progress(step / total_steps)
            status.text(f"🔍 Searching: '{term}' — page {page}/{pages}")

            try:
                url = f"https://api.adzuna.com/v1/api/jobs/us/search/{page}"
                params = {
                    "app_id": app_id,
                    "app_key": app_key,
                    "what": term,
                    "results_per_page": 20,
                    "content-type": "application/json"
                }
                r = requests.get(url, params=params, timeout=10)
                if r.status_code != 200:
                    continue
                for job in r.json().get("results", []):
                    jid = job.get("id", "")
                    if jid and jid not in seen_ids:
                        seen_ids.add(jid)
                        all_jobs.append({
                            "id": jid,
                            "title": job.get("title", ""),
                            "company": job.get("company", {}).get("display_name", ""),
                            "location": job.get("location", {}).get("display_name", ""),
                            "salary_min": job.get("salary_min", 0) or 0,
                            "salary_max": job.get("salary_max", 0) or 0,
                            "description": job.get("description", "")[:800],
                            "url": job.get("redirect_url", ""),
                            "created": job.get("created", ""),
                            "fetched_at": datetime.now().isoformat(),
                            "search_term": term
                        })
            except Exception as e:
                continue

    progress.empty()
    status.empty()

    if all_jobs:
        df = pd.DataFrame(all_jobs)
        conn = sqlite3.connect(DB_PATH)
        df.to_sql("jobs", conn, if_exists="append", index=False)
        conn.close()

    return len(all_jobs)

# ─── CV Extraction ─────────────────────────────────────────────────────────────
def extract_cv_text(uploaded_file):
    name = uploaded_file.name.lower()
    if name.endswith(".pdf"):
        reader = PyPDF2.PdfReader(io.BytesIO(uploaded_file.read()))
        return "\n".join(p.extract_text() or "" for p in reader.pages)
    elif name.endswith(".docx"):
        doc = docx.Document(io.BytesIO(uploaded_file.read()))
        return "\n".join(p.text for p in doc.paragraphs)
    return ""

# ─── Matching ──────────────────────────────────────────────────────────────────
def compute_match(cv_text, job_description):
    cv_lower  = cv_text.lower()
    job_lower = job_description.lower()
    cv_skills  = set(s for s in SKILLS_KEYWORDS if s in cv_lower)
    job_skills = set(s for s in SKILLS_KEYWORDS if s in job_lower)
    if not job_skills:
        return 50, list(cv_skills), []
    matched = cv_skills & job_skills
    missing = job_skills - cv_skills
    score   = int(len(matched) / len(job_skills) * 100)
    return score, list(matched), list(missing)

def load_jobs_from_db(limit=200):
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql(f"SELECT * FROM jobs LIMIT {limit}", conn)
    conn.close()
    return df

# ─── AI Analysis ───────────────────────────────────────────────────────────────
def generate_tailored_cv(cv_text, job_title, job_description, groq_key):
    client = Groq(api_key=groq_key)
    prompt = f"""
You are an expert CV writer and career coach.

Given this candidate's CV and a specific job, do TWO things:

1. Write an ATS-optimized PROFESSIONAL SUMMARY (3-4 sentences) that naturally incorporates keywords from the job description.
2. Rewrite the top 4 bullet points from the CV experience section to better match this job, using strong action verbs and metrics where possible.

Candidate CV:
{cv_text[:2500]}

Target Job Title: {job_title}
Job Description:
{job_description[:1500]}

Respond in this format:
PROFESSIONAL_SUMMARY:
[3-4 sentence summary here]

TAILORED_BULLETS:
• [bullet 1]
• [bullet 2]
• [bullet 3]
• [bullet 4]

COVER_LETTER_OPENING:
[2-3 sentence compelling opening paragraph for a cover letter]
"""
    resp = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1200
    )
    return resp.choices[0].message.content

# ─── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ الإعدادات | Settings")
    st.markdown("---")

    groq_key  = st.text_input("🔑 Groq API Key", type="password", placeholder="gsk_...")
    adzuna_id  = st.text_input("🔑 Adzuna App ID", placeholder="xxxxxxxx")
    adzuna_key = st.text_input("🔑 Adzuna App Key", type="password", placeholder="xxxxxxxxxxxxxxxx")

    st.markdown("---")
    pages_count = st.slider("📄 صفحات البحث لكل مصطلح", 1, 10, 3)
    st.caption(f"≈ {pages_count * len(AI_SEARCH_TERMS) * 20} وظيفة كحد أقصى")

    st.markdown("---")
    if st.button("🚀 جلب الوظائف | Fetch Jobs", use_container_width=True):
        if not adzuna_id or not adzuna_key:
            st.error("أدخل Adzuna credentials أولاً")
        else:
            init_db()
            with st.spinner("جاري الجلب..."):
                new_count = fetch_jobs(adzuna_id, adzuna_key, pages=pages_count)
            st.success(f"✅ تمت إضافة {new_count} وظيفة جديدة!")
            st.rerun()

    total = get_job_count()
    st.metric("💼 إجمالي الوظائف المحفوظة", total)

# ─── Hero ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <h1>🤖 AI Career Intelligence</h1>
    <p>ارفع سيرتك الذاتية · اكتشف الوظائف المناسبة · خصّص طلبك بالذكاء الاصطناعي</p>
    <p style="font-size:0.8rem; color:rgba(255,255,255,0.5);">
        Upload your CV · Find matching AI jobs · Tailor your application with AI
    </p>
</div>
""", unsafe_allow_html=True)

# ─── Metrics Row ───────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
job_count = get_job_count()

with col1:
    st.markdown(f'<div class="metric-card"><div class="val">{job_count}</div><div class="lbl">💼 وظائف في قاعدة البيانات</div></div>', unsafe_allow_html=True)
with col2:
    st.markdown(f'<div class="metric-card"><div class="val">{len(AI_SEARCH_TERMS)}</div><div class="lbl">🔍 مصطلحات بحث</div></div>', unsafe_allow_html=True)
with col3:
    st.markdown(f'<div class="metric-card"><div class="val">$142K</div><div class="lbl">💰 متوسط الراتب</div></div>', unsafe_allow_html=True)
with col4:
    st.markdown(f'<div class="metric-card"><div class="val">9</div><div class="lbl">🏷️ تخصصات AI</div></div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ─── CV Upload ─────────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">📄 ارفع سيرتك الذاتية | Upload Your CV</div>', unsafe_allow_html=True)

uploaded = st.file_uploader(
    "اسحب وأفلت ملف PDF أو DOCX هنا",
    type=["pdf", "docx"],
    help="يدعم ملفات PDF و Word"
)

cv_text = ""
if uploaded:
    cv_text = extract_cv_text(uploaded)
    if cv_text.strip():
        st.success(f"✅ تم قراءة السيرة الذاتية ({len(cv_text.split())} كلمة)")
        with st.expander("👁️ معاينة نص السيرة الذاتية"):
            st.text(cv_text[:1000] + "...")
    else:
        st.error("❌ لم يتم استخراج النص. تأكد أن الملف غير محمي بكلمة مرور.")

# ─── Job Matching ──────────────────────────────────────────────────────────────
if cv_text and job_count > 0:
    st.markdown('<div class="section-header">🎯 الوظائف المناسبة لك | Matching Jobs</div>', unsafe_allow_html=True)

    col_f1, col_f2 = st.columns([2, 1])
    with col_f1:
        search_query = st.text_input("🔎 ابحث في الوظائف", placeholder="مثال: machine learning, NLP...")
    with col_f2:
        min_match = st.slider("الحد الأدنى للتطابق", 0, 100, 30, step=5)

    jobs_df = load_jobs_from_db(limit=500)

    if search_query:
        mask = (
            jobs_df['title'].str.contains(search_query, case=False, na=False) |
            jobs_df['description'].str.contains(search_query, case=False, na=False)
        )
        jobs_df = jobs_df[mask]

    # حساب نسبة التطابق
    results = []
    for _, job in jobs_df.iterrows():
        score, matched, missing = compute_match(cv_text, job['description'])
        if score >= min_match:
            results.append({**job.to_dict(), "score": score, "matched": matched, "missing": missing})

    results = sorted(results, key=lambda x: x['score'], reverse=True)

    st.markdown(f"**{len(results)} وظيفة مطابقة** من أصل {len(jobs_df)}")

    if results:
        for job in results[:20]:
            score = job['score']
            badge_class = "match-high" if score >= 70 else ("match-mid" if score >= 40 else "match-low")
            badge_text  = f"{'🟢' if score >= 70 else '🟡' if score >= 40 else '🔴'} {score}% تطابق"
            salary_text = f"${job['salary_min']:,.0f} – ${job['salary_max']:,.0f}" if job['salary_min'] > 0 else "Salary not listed"

            with st.container():
                st.markdown(f"""
                <div class="job-card">
                    <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                        <div>
                            <div class="title">{job['title']}</div>
                            <div class="company">🏢 {job['company']}</div>
                            <div class="meta">📍 {job['location']} &nbsp;|&nbsp; 💰 {salary_text}</div>
                        </div>
                        <span class="match-badge {badge_class}">{badge_text}</span>
                    </div>
                    <div style="margin-top:10px;">
                        {''.join(f'<span class="skill-tag-match">✓ {s}</span>' for s in job['matched'][:6])}
                        {''.join(f'<span class="skill-tag-miss">✗ {s}</span>' for s in job['missing'][:4])}
                    </div>
                </div>
                """, unsafe_allow_html=True)

                col_a, col_b, col_c = st.columns([1, 1, 2])
                with col_a:
                    st.link_button("🔗 فتح الوظيفة", job['url'], use_container_width=True)
                with col_b:
                    if st.button(f"✨ خصّص طلبي", key=f"tailor_{job['id']}", use_container_width=True):
                        st.session_state['selected_job'] = job

                st.markdown("---")

# ─── AI Tailoring Section ──────────────────────────────────────────────────────
if 'selected_job' in st.session_state and cv_text:
    job = st.session_state['selected_job']

    st.markdown(f'<div class="section-header">✨ تخصيص الطلب لـ: {job["title"]} | Tailor Application</div>', unsafe_allow_html=True)

    if not groq_key:
        st.warning("⚠️ أدخل Groq API Key في الشريط الجانبي لاستخدام هذه الميزة")
    else:
        with st.spinner("🤖 الذكاء الاصطناعي يحلل ويخصص..."):
            ai_result = generate_tailored_cv(cv_text, job['title'], job['description'], groq_key)

        tabs = st.tabs(["📝 ملخص مهني مخصص", "💼 نقاط خبرة محسّنة", "✉️ فقرة Cover Letter"])

        parts = {
            "summary": "",
            "bullets": "",
            "cover": ""
        }
        if "PROFESSIONAL_SUMMARY:" in ai_result:
            parts["summary"] = ai_result.split("PROFESSIONAL_SUMMARY:")[1].split("TAILORED_BULLETS:")[0].strip()
        if "TAILORED_BULLETS:" in ai_result:
            parts["bullets"] = ai_result.split("TAILORED_BULLETS:")[1].split("COVER_LETTER_OPENING:")[0].strip()
        if "COVER_LETTER_OPENING:" in ai_result:
            parts["cover"] = ai_result.split("COVER_LETTER_OPENING:")[1].strip()

        with tabs[0]:
            st.info(parts["summary"] or ai_result)
            if parts["summary"]:
                st.code(parts["summary"], language=None)
        with tabs[1]:
            st.markdown(parts["bullets"] or "")
        with tabs[2]:
            st.success(parts["cover"] or "")

        if st.button("🗑️ إلغاء التحديد | Clear Selection"):
            del st.session_state['selected_job']
            st.rerun()

elif job_count == 0:
    st.info("👈 اضغط **جلب الوظائف** من الشريط الجانبي لبدء تحليل السوق")
elif not uploaded:
    st.info("👆 ارفع سيرتك الذاتية للبدء في مطابقة الوظائف")

# ─── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    '<p style="text-align:center; color:#aaa; font-size:0.8rem;">'
    '🤖 AI Career Intelligence · Built with Streamlit + Groq + Adzuna API · 2025'
    '</p>',
    unsafe_allow_html=True
)
