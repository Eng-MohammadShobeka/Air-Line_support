# منصة خدمة عملاء الطيران

## التشغيل
    Copy-Item .env.example .env
    # غيّر JWT_SECRET إلى قيمة عشوائية خاصة بك
    docker compose up --build
- الواجهة: http://localhost:3000
- توثيق API: http://localhost:8000/docs
- مراقبة Prometheus: http://localhost:9090
- تخزين MinIO المحلي: http://localhost:9001

يبدأ Compose مع MinIO وKeycloak وPrometheus وDocling مفعّلة. أثناء بدء الـAPI
تُنقل مستندات ومرفقات التخزين المحلي الموجودة إلى MinIO وتُتحقق بصمتها قبل
تحديث قاعدة البيانات؛ تبقى النسخ المحلية دون حذف. بيانات اعتماد MinIO وKeycloak
الاحتياطية مخصصة للتطوير المحلي فقط، وغيّرها قبل أي نشر.

## تسجيل الدخول الموحد وOTP
تسجيل الدخول المحلي يبقى متاحاً. عيّن `KEYCLOAK_ADMIN_PASSWORD` إلى كلمة مرور
محلية خاصة ثم شغّل `docker compose up --build`. المستخدمون الجدد يُسجّلون
كمسافرين ويُطلب منهم ضبط TOTP في أول دخول.

## OCR للمستندات المصورة
يبني Compose الصورة مع
`backend/requirements-ocr.txt` ويستخدم Docling عند عدم وجود نص قابل للاستخراج من PDF.
قد يستغرق البناء الأول وقتاً أطول بسبب اعتماديات OCR. يمكن إيقافه بتعيين
`DOCLING_ENABLED=false` قبل البناء.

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
    backend/app/api/          مسارات HTTP وSSE وWebSocket
    backend/app/services/     منطق العمل: rag, content, ingest, llm
    backend/app/repositories.py  استعلامات البحث وتصفية الصلاحيات
    backend/app/core/         الإعدادات، قاعدة البيانات، الأمان
    backend/migrations/       Alembic
    backend/tests/            الصلاحيات ومسارات العمل الأساسية
    web/app/                  customer, employee, admin (الدخول بكلمة مرور)

تعديل قاعدة البيانات: غيّر models.py ثم `alembic revision --autogenerate -m "..."` وراجع الملف الناتج.
الاختبارات تمسح بيانات قاعدة app_test فقط: لا توجهها إلى قاعدة حقيقية.

مسودات الموظفين تُحفظ بين الجلسات. البحث يمزج الترتيب الدلالي والكلمات المفتاحية
(RRF)، مع فحص تداخل التعاميم، وسجل تقييم CSV في `backend/evaluate.py`.
شغّل التقييم بـ `python evaluate.py cases.csv --minimum-accuracy 0.8` من مجلد `backend`.
الواجهة تحتفظ بأنماطها الحالية وتوفر إعداد Tailwind ومكوّن Button متوافقاً مع shadcn/ui
للتطوير التدريجي دون تغيير تصميم الصفحات الحالية.

أول أدمن: `docker compose exec api python -m app.create_admin admin`
