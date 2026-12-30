# منصة خدمة عملاء الطيران (هيكل أولي)

## التشغيل
    cp .env.example .env
    # عيّن JWT_SECRET إلى قيمة عشوائية، وLLM_MODEL وEMBED_MODEL ومفتاح المزود
    docker compose up --build
- الواجهة: http://localhost:3000
- توثيق API: http://localhost:8000/docs

## البنية
    backend/app/api/          المسارات (HTTP فقط)
    backend/app/services/     منطق العمل: rag, content, ingest, llm
    backend/app/repositories.py  استعلامات البحث وتصفية الصلاحيات
    backend/app/core/         الإعدادات، قاعدة البيانات، الأمان
    backend/migrations/       Alembic
    backend/tests/            الصلاحيات ومسارات العمل الأساسية
    web/app/                  customer, employee, admin (الدخول بكلمة مرور)

تعديل قاعدة البيانات: غيّر models.py ثم `alembic revision --autogenerate -m "..."` وراجع الملف الناتج.
الاختبارات تمسح بيانات قاعدة app_test فقط: لا توجهها إلى قاعدة حقيقية.

## المؤجل
Keycloak (SSO وOTP)، مجموعة تقييم الدقة، Tailwind/shadcn، MinIO، SSE وWebSocket،
OCR وDocling، Reranking، كشف التعارض، مسودات الرد، المراقبة.

أول أدمن: `docker compose exec api python -m app.create_admin admin`
