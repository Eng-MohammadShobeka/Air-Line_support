# منصة خدمة عملاء الطيران (هيكل أولي)

## التشغيل
    cp .env.example .env
    # غيّر JWT_SECRET إلى قيمة عشوائية خاصة بك
    docker compose up --build
- الواجهة: http://localhost:3000
- توثيق API: http://localhost:8000/docs

## الذكاء الاصطناعي المحلي على Windows
1. ثبّت Ollama وشغّله.
2. نزّل النماذج المحلية:
       ollama pull qwen3:1.7b
       ollama pull qwen3-embedding:4b
3. تأكد أن `.env` يستخدم نماذج `ollama/...` وأن `OLLAMA_BASE_URL` يشير إلى خدمة Ollama.
4. أعد تشغيل الـAPI. في وضع التطوير (`APP_ENV=dev`) تُعالج المستندات مباشرة ولا يلزم Redis؛ الإنتاج يحتاج Redis وعامل Celery.
5. ارفع مستندات سياسات شركة الطيران من لوحة الإدارة وانشرها قبل اختبار إجابات السياسات.

عند تشغيل الـAPI داخل Docker على Windows، استخدم `http://host.docker.internal:11434` بدل `localhost` في `OLLAMA_BASE_URL`.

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
