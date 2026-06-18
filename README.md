# 🤖 AI Career Intelligence Platform

> ارفع سيرتك الذاتية · اكتشف الوظائف المناسبة · خصّص طلبك بالذكاء الاصطناعي

## 🚀 تشغيل المشروع

```bash
pip install -r requirements.txt
streamlit run app.py
```

## ✨ المميزات

| الميزة | الوصف |
|--------|-------|
| 📄 رفع الـ CV | يدعم PDF و DOCX بالسحب والإفلات |
| 🔍 بحث واسع | يبحث في 9 مصطلحات AI مختلفة |
| 🎯 مطابقة ذكية | يحسب نسبة تطابق CV مع كل وظيفة |
| ✨ تخصيص بـ AI | Groq يكتب ملخص مهني + نقاط خبرة مخصصة |
| 🔗 روابط مباشرة | رابط مباشر لكل وظيفة |

## 🔑 الـ APIs المطلوبة (مجانية)

- **Adzuna API**: https://developer.adzuna.com (مجاني 100%)
- **Groq API**: https://console.groq.com (مجاني)

## 📂 هيكل المشروع

```
ai-career-intelligence/
├── app.py              # التطبيق الرئيسي
├── requirements.txt    # المكتبات
├── .streamlit/
│   └── config.toml    # إعدادات الثيم
└── README.md
```

## 🛠️ Tech Stack

- **Frontend**: Streamlit
- **Data**: Adzuna API + SQLite
- **AI**: Groq (Llama 3.3 70B)
- **CV Parsing**: PyPDF2 + python-docx
- **Language**: Python 3.10+
