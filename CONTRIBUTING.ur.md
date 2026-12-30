# LA MASCOTA DEL MUNDO میں تعاون

**پڑھیں:**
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

> **بنیادی زبان: ہسپانوی۔** یہ مستند نسخہ ہے؛ اگر کوئی ترجمہ مختلف ہو تو
> یہی نسخہ حاوی ہوگا۔

پوری دنیا کے واحد مشترکہ ماسکوٹ کی تعمیر میں مدد کے لیے شکریہ۔

حصہ لینے کے دو آزاد طریقے ہیں — براہِ کرم انہیں نہ ملائیں:

- **ماسکوٹ کو سکھانا** *ایپلیکیشن کے اندر* ہوتا ہے، GitHub پر نہیں۔ اس کے
  لیے GitHub اکاؤنٹ یا Pull Requests درکار نہیں۔ مقامی پروٹوٹائپ پہلے ہی
  گفتگو، تدریس اور دیکھ بھال کی اجازت دیتا ہے؛ عوامی تدریس کا انتظار
  throttling، تصدیقِ شناخت اور مکمل موڈریشن پر ہے۔
- **پروجیکٹ کو بہتر بنانا** (کوڈ، دستاویزات، خیالات) یہاں GitHub پر ہوتا
  ہے۔ یہ رہنما صرف اسی راستے کا احاطہ کرتا ہے۔

## شروع کرنے سے پہلے

1. [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.6) پڑھیں — یہ بنیادی دستاویز
   ہے۔ اس کے اصول (§3)، طے شدہ ٹیکنالوجیز (§4) اور ڈویلپمنٹ قواعد (§18)
   یک طرفہ طور پر تبدیل نہیں ہوتے؛ زیرِ التوا سوالات §17 میں ہیں اور انہیں
   خاموشی سے ایجاد نہیں کرنا چاہیے۔
2. آپریشنل فیصلوں (ورژنز، ٹولنگ، ڈھانچہ) کے لیے
   [`docs/implementation-decisions.md`](./docs/implementation-decisions.md)
   پڑھیں۔
3. [`README.ur.md`](./README.ur.md) کے جدول میں موجودہ حالت ایمانداری سے
   دیکھیں: مراحل S0–S4 (اکاؤنٹس، قدرتی گفتگو، نجی یادداشت، تجسس، دیکھ بھال،
   اینیمیشن ڈائریکٹر) مقامی طور پر نافذ اور آزمائے جا چکے ہیں؛ خود زیر
   انتظام آواز (S5–S6)، مکمل موڈریشن اور ڈیپلائمنٹ اب بھی زیرِ التوا ہیں۔

## مقامی سیٹ اپ

ضروریات: [uv](https://docs.astral.sh/uv/) کے ذریعے **Python 3.13**،
**Node.js 24 + pnpm** اور **Docker** (ڈویلپمنٹ میں PostgreSQL)۔

تیز آغاز (ڈیٹا بیس، migrations، seed، API اور web شروع کرتا ہے):

```bash
cp .env.example .env        # rellena POSTGRES_PASSWORD, DJANGO_SECRET_KEY y DATABASE_URL
pnpm install
uv --directory apps/api sync
pnpm dev:local
```

یا دستی آغاز:

```bash
openssl rand -hex 24        # contraseña local de PostgreSQL (mismo valor en ambas variables)
openssl rand -hex 32        # DJANGO_SECRET_KEY
pnpm db:migrate
pnpm db:seed                # siembra la mascota provisional (idempotente)
pnpm dev:api                # terminal 1: Django en 127.0.0.1:8001
pnpm dev:web                # terminal 2: Vite en localhost:5173
```

نوٹس:

- AI کی اسناد صرف بیک اینڈ کے `.env` میں رہتی ہیں، فرنٹ اینڈ میں کبھی
  نہیں۔ `AI_PROVIDER=mock` ڈیفالٹ قدر ہے (deterministic، بغیر نیٹ، بغیر
  لاگت)۔ حقیقی فراہم کنندہ صرف مقامی تجربے کے لیے ہے (P-03)۔
- اگر پورٹ `5433` مصروف ہو تو `POSTGRES_PORT` اور `DATABASE_URL` کا پورٹ
  بیک وقت بدلیں۔

## تبدیلیاں کرنا

1. ریپوزٹری کا fork کریں اور `main` سے موضوعی برانچ بنائیں۔
2. تبدیلیاں قریبی کوڈ اور spec کے مطابق رکھیں:
   - بیک اینڈ: models/سروسز (ڈومین) DRF views سے الگ؛ بیک اینڈ یادداشت کا
     واحد مصنف ہے؛ AI پرت (`apps/api/worldpet/ai.py`) کو کبھی ڈیٹا بیس تک
     رسائی نہیں کرنی چاہیے اور نہ مستقل شناختیں تفویض کرنی چاہیے۔
   - فرنٹ اینڈ: حالت بیک اینڈ سے `PetViewport` کی props میں بہتی ہے؛
     rendering پرت کو ڈومین منطق سے آزاد رہنا چاہیے۔
   - ماسکوٹ کو **ہمیشہ اس کی مقررہ شناخت (`id = 1`) سے مخاطب کیا جاتا
     ہے** — کبھی «پہلا ماسکوٹ» نہیں (`first()`/`LIMIT 1` ڈیزائن کے طور
     پر ممنوع ہیں)۔
3. رویے کی تبدیلیوں کے لیے ٹیسٹ شامل یا تازہ کریں۔
4. pull request کھولنے سے پہلے جانچیں چلائیں:

   ```bash
   pnpm test          # Vitest (frontend) + pytest (backend, BD de test aislada)
   pnpm typecheck     # TypeScript
   pnpm build         # build de producción del frontend
   pnpm api:check     # comprobación de sistema de Django
   ```

5. pull request ایک واضح وضاحت کے ساتھ کھولیں کہ *کیا* اور *کیوں*۔
   Maintainer جائزہ لیتا ہے؛ جائزے کے بغیر کچھ merge نہیں ہوتا۔

## Contributor License Agreement

ارادہ یہ ہے کہ کوڈ اور دستاویزات کے تعاون پروجیکٹ کے Contributor License
Agreement کے تحت ہوں: آپ اپنا copyright برقرار رکھتے ہیں اور پروجیکٹ کو
قبول شدہ شراکتوں کے استعمال، ترمیم، شمولیت، دیکھ بھال اور تجارتی استحصال کے
لیے درکار اجازتیں دیتے ہیں۔ موجودہ متن ایک **تصوراتی مسودہ** ہے جو پیشہ
ورانہ قانونی جائزے کا منتظر ہے:
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md)۔

جب تک CLA کا حتمی متن اور قبولیت کا طریقہ شائع نہ ہو، شراکتوں کو maintainer
ہر کیس کے حساب سے سنبھالتا ہے — مسودے کو دستخط شدہ مت سمجھیں اور ایسا کام
جمع نہ کروائیں جس کے حقوق آپ کے پاس نہ ہوں۔

## خیالات، غلطیاں اور مباحثہ

غلطیوں، تجاویز اور رویے، شخصیت، سیکھنے، یادداشت، آرکیٹیکچر یا ارتقا کے
بارے میں سوالات کے لیے issue کھولیں۔ issue میں شیئر کیے گئے عمومی خیالات
کسی کی خصوصی ملکیت نہیں بنتے اور نہ پروجیکٹ کو انہیں نافذ کرنے کا پابند
کرتے ہیں۔

## پختہ قواعد

- **کبھی بھی** خفیہ معلومات، اصل `.env`، ڈیٹا بیس کے dumps/backups یا ذاتی
  ڈیٹا اپ لوڈ نہ کریں۔ `.env.example` میں صرف محفوظ مثالی قدریں ہیں۔
- پروجیکٹ کو OSI open source کے طور پر پیش نہ کریں اور اس کے کوڈ کو
  [کوڈ استعمال کی شرائط](./docs/legal/CODE_USE_TERMS.md) سے آگے دوبارہ
  استعمال نہ کریں۔
- یہ دعویٰ نہ کریں کہ spec کا کوئی زیرِ التوا فیصلہ (فہرست
  `PROJECT_SPEC.md` §17 میں) کوڈ، دستاویزات یا تبصروں میں حل ہو چکا ہے۔
- [ضابطۂ اخلاق](./CODE_OF_CONDUCT.ur.md) کی پیروی کریں؛ سیکیورٹی مسائل کی
  اطلاع [`SECURITY.md`](./SECURITY.md) کے ذریعے دیں، کبھی عوامی issues میں
  نہیں۔
- اگر آپ دستاویزات کا ترجمہ کرتے ہیں تو
  [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md) کی
  پیروی کریں اور اندرونی لنکس اور کمانڈز کو برقرار رکھیں۔

## گورننس

فیصلوں کا جائزہ اور قبولیت
[`GOVERNANCE.md`](./GOVERNANCE.md) میں بیان کی گئی ہے (عارضی واحد maintainer
ماڈل)۔
