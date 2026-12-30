# المساهمة في LA MASCOTA DEL MUNDO

**اقرأ بلغات أخرى:**
[Español](./CONTRIBUTING.md) ·
[English](./CONTRIBUTING.en.md) ·
[简体中文](./CONTRIBUTING.zh-Hans.md) ·
[繁體中文](./CONTRIBUTING.zh-Hant.md) ·
[हिन्दी](./CONTRIBUTING.hi.md) ·
[العربية](./CONTRIBUTING.ar.md) ·
[Français](./CONTRIBUTING.fr.md) ·
[বাংলা](./CONTRIBUTING.bn.md) ·
[Português](./CONTRIBUTING.pt.md) ·
[Русский](./CONTRIBUTING.ru.md) ·
[اردو](./CONTRIBUTING.ur.md) ·
[Bahasa Indonesia](./CONTRIBUTING.id.md) ·
[Deutsch](./CONTRIBUTING.de.md) ·
[日本語](./CONTRIBUTING.ja.md)

> **اللغة الأساسية: الإسبانية.** هذه هي النسخة المرجعية (الكَنونية)؛ وإذا اختلفت
> أي ترجمة، فتُعتمد هذه النسخة.

شكرًا لمساعدتك في بناء الحيوان الأليف الوحيد المشترك بين العالم كله.

هناك طريقتان مستقلتان للمشاركة — يُرجى عدم الخلط بينهما:

- **تعليم الحيوان الأليف** يحدث *داخل التطبيق*، لا على GitHub. ولا يتطلب حساب
  GitHub ولا Pull Requests. النموذج الأولي المحلي يتيح بالفعل المحادثة والتعليم
  والرعاية؛ أما التعليم العام فينتظر throttling والمصادقة والإشراف الكامل.
- **تحسين المشروع** (الكود، والوثائق، والأفكار) يحدث هنا على GitHub. وهذا الدليل
  يغطي هذه الطريق فقط.

## قبل البدء

1. اقرأ [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.6) — فهو الوثيقة التأسيسية.
   مبادئه (§3)، والتقنيات المتفق عليها (§4)، وقواعد التطوير (§18) لا تُغيَّر من
   جانب واحد؛ والأسئلة المعلّقة موجودة في §17 ولا يجب اختراعها في صمت.
2. اقرأ [`docs/implementation-decisions.md`](./docs/implementation-decisions.md)
   للقرارات التشغيلية (الإصدارات، والأدوات، والهيكل).
3. اطّلع على الحالة الحالية بصدق في جدول [`README.ar.md`](./README.ar.md):
   المراحل S0–S4 (الحسابات، والمحادثة الطبيعية، والذاكرة الخاصة، والفضول،
   والرعاية، ومخرج الرسوم المتحركة) منفّذة ومُختبرة محليًا؛ ولا يزال الصوت
   المُدار ذاتيًا (S5–S6)، والإشراف الكامل، والنشر معلّقة.

## الإعداد المحلي

المتطلبات: **Python 3.13** عبر [uv](https://docs.astral.sh/uv/)، و**Node.js 24 +
pnpm**، و**Docker** (PostgreSQL في التطوير).

بدء سريع (يشغّل قاعدة البيانات، والترحيلات، والبذرة، وAPI، والويب):

```bash
cp .env.example .env        # rellena POSTGRES_PASSWORD, DJANGO_SECRET_KEY y DATABASE_URL
pnpm install
uv --directory apps/api sync
pnpm dev:local
```

أو بدء يدوي:

```bash
openssl rand -hex 24        # contraseña local de PostgreSQL (mismo valor en ambas variables)
openssl rand -hex 32        # DJANGO_SECRET_KEY
pnpm db:migrate
pnpm db:seed                # siembra la mascota provisional (idempotente)
pnpm dev:api                # terminal 1: Django en 127.0.0.1:8001
pnpm dev:web                # terminal 2: Vite en localhost:5173
```

ملاحظات:

- بيانات اعتماد الذكاء الاصطناعي تعيش فقط في `.env` الخاص بالخادم الخلفي، أبدًا
  في الواجهة الأمامية. و`AI_PROVIDER=mock` هي القيمة الافتراضية (حتمية، بلا شبكة،
  بلا تكلفة). والمزوّد الحقيقي للتجريب المحلي فقط (P-03).
- إذا كان المنفذ `5433` مشغولًا، فغيّر `POSTGRES_PORT` ومنفذ `DATABASE_URL` في
  الوقت نفسه.

## إجراء التغييرات

1. انسخ المستودع (fork) وأنشئ فرعًا موضوعيًا من `main`.
2. أبقِ التغييرات متوافقة مع الكود المجاور ومع spec:
   - الخادم الخلفي: النماذج/الخدمات (النطاق) منفصلة عن عروض DRF؛ والخادم الخلفي
     هو الكاتب الوحيد للذاكرة؛ وطبقة الذكاء الاصطناعي (`apps/api/worldpet/ai.py`)
     يجب ألا تصل أبدًا إلى قاعدة البيانات ولا تُسنِد هويات دائمة.
   - الواجهة الأمامية: تتدفق الحالة من الخادم الخلفي إلى خصائص `PetViewport`؛
     ويجب أن تبقى طبقة العرض مستقلة عن منطق النطاق.
   - يُستهدَف الحيوان الأليف **دائمًا بهويته الثابتة (`id = 1`)** — لا «أول
     حيوان أليف» أبدًا (`first()`/`LIMIT 1` محظوران بالتصميم).
3. أضف أو حدّث الاختبارات لتغييرات السلوك.
4. نفّذ الفحوصات قبل فتح pull request:

   ```bash
   pnpm test          # Vitest (frontend) + pytest (backend, BD de test aislada)
   pnpm typecheck     # TypeScript
   pnpm build         # build de producción del frontend
   pnpm api:check     # comprobación de sistema de Django
   ```

5. افتح pull request مع وصف واضح لـ *ماذا* و*لماذا*. يراجع المشرف؛ ولا يُدمج شيء
   دون مراجعة.

## اتفاقية ترخيص المساهم

يُقصد أن تتم مساهمات الكود والوثائق بموجب اتفاقية ترخيص المساهم الخاصة بالمشروع:
تحتفظ بحقوق النشر وتمنح المشروع الأذونات اللازمة لاستخدام المساهمات المقبولة
وتعديلها وإدماجها وصيانتها واستغلالها تجاريًا. والنص الحالي هو **مسودة مفاهيمية**
بانتظار مراجعة قانونية مهنية:
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md).

حتى يُنشر النص النهائي لـ CLA وآلية القبول، تُدار المساهمات حالة بحالة من قِبل
المشرف — لا تعتبر المسودة موقَّعة، ولا ترسل عملًا لا تملك حقوقه.

## الأفكار والأخطاء والنقاش

افتح issue للأخطاء والمقترحات والأسئلة حول السلوك أو الشخصية أو التعلّم أو الذاكرة
أو الهندسة المعمارية أو التطور. والأفكار العامة التي تشاركها في issue لا تصبح
ملكية حصرية لأحد ولا تُلزم المشروع بتطبيقها.

## قواعد ثابتة

- **أبدًا** لا ترفع أسرارًا، ولا `.env` حقيقيًا، ولا نسخًا/نسخًا احتياطية من قاعدة
  البيانات، ولا بيانات شخصية. يحتوي `.env.example` على قيم مثال آمنة فقط.
- لا تقدّم المشروع كـ open source وفق OSI ولا تُعد استخدام كوده خارج
  [شروط استخدام الكود](./docs/legal/CODE_USE_TERMS.md).
- لا تدّعِ أن قرارًا معلّقًا في spec (القائمة في `PROJECT_SPEC.md` §17) قد حُسم في
  الكود أو الوثائق أو التعليقات.
- اتبع [CODE_OF_CONDUCT.ar.md](./CODE_OF_CONDUCT.ar.md)؛ وأبلغ عن مشكلات الأمان
  عبر [`SECURITY.md`](./SECURITY.md)، وليس في issues عامة أبدًا.
- إذا ترجمت الوثائق، فاتبع
  [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md) وأبقِ
  الروابط الداخلية والأوامر سليمة.

## الحوكمة

كيفية مراجعة القرارات وقبولها موصوفة في [`GOVERNANCE.md`](./GOVERNANCE.md) (نموذج
مشرف واحد مؤقت).
