# واسط مستقل پرداخت همسهم — بعثت

## وضعیت و دامنه

اپ `apps.payment_bridge` از مدل‌ها، موجودی و رسیدهای مددکار مستقل است. اتصال زرین‌پال و رفتار فعلی بعثت را عوض نمی‌کند. provider زیبال فقط به‌صورت صریح توسط این اپ ساخته می‌شود؛ در factory مددکار ثبت نشده است.

تمام مسیرها پیش‌فرض غیرفعال‌اند. داشتن merchant به‌تنهایی تأیید مجازبودن این شیوهٔ پذیرندگی نیست. تأیید زیبال و پذیرش عملیاتی لازم است. هیچ کلید عملیاتی در کد یا مثال‌ها نیست.

## قرارداد سروربه‌سرور

- `POST /api/v1/payment-bridge/requests/`: ورودی `order_id` (UUID مشارکت همسهم) و `amount_rial` (عدد صحیح، مضرب ۱۰، ۱۰٬۰۰۰ تا ۴٬۰۰۰٬۰۰۰٬۰۰۰).
- `POST /api/v1/payment-bridge/status/`: ورودی `authority` (UUID صادرشده توسط پل).
- پاسخ هر دو: `authority`, `order_id`, `amount_rial`, `state`, `ref_id`, `redirect_url`, `expires_at`.
- `order_id` در DB یکتاست. تکرار همان سفارش/مبلغ همان شناسه را می‌دهد؛ مبلغ متفاوت ۴۰۹ است.
- این API خصوصی جداگانه با قرارداد `docs/payment-bridge.openapi.yaml` مستند شده است؛ نماهای Django آن جزو schema عمومی DRF مددکار نیستند.

### HMAC v1

هدرها: `X-Bridge-Key`, `X-Bridge-Time` (Unix seconds), `X-Bridge-Nonce` (۳۲ نویسه hex تصادفی)، `X-Bridge-Signature` (HMAC-SHA256 hex).

امضا روی UTF-8 متن زیر با newline بین سطرها محاسبه می‌شود؛ پس از سطر آخر newline اضافه نیست:

```text
TIMESTAMP
NONCE
POST
/api/v1/payment-bridge/requests/
SHA256_HEX_OF_EXACT_BODY_BYTES
```

برای status، مسیر status امضا می‌شود. رشتهٔ query پذیرفته نیست. ساعت دو سرور باید با NTP همگام باشد؛ تلورانس ۹۰ ثانیه است. nonce معتبر پس از بررسی امضا در DB ذخیره و از بازپخش بین workerها جلوگیری می‌شود. هر تلاش مجدد، nonce تازه ولی همان order ID دارد. کلیدهای متعدد برای چرخش تدریجی پشتیبانی می‌شوند؛ حذف کلید قدیمی پس از به‌روزرسانی طرف مقابل و پایان پنجرهٔ زمانی انجام شود.

## مسیر مرورگر و ماشین حالت

`GET /start/<authority>/` فقط صفحهٔ شفاف‌سازی مبلغ و نقش بعثت را نشان می‌دهد. `POST` همان نشانی، با CSRF، ایجاد درگاه را شروع می‌کند. نقش بعثت پیش از ورود اطلاعات کارت به کاربر گفته می‌شود. مقدار مبلغ و مقصد نتیجه از مرورگر خوانده نمی‌شوند.

`new → creating → pending → paid/failed`

`creating → unknown` در خطای مبهم. `new → expired` برای درخواست شروع‌نشدهٔ منقضی.

قصد `creating` پیش از ارتباط شبکه ذخیره می‌شود. نمای start با `non_atomic_requests` از تراکنش سراسری درخواست خارج است تا این ذخیره واقعاً پیش از I/O commit شود. درخواست جدیدِ Zibal پس از timeout/crash خودکار تکرار نمی‌شود. از دست‌رفتن track ID به بررسی انسانی گزارش درگاه بر اساس order ID نیاز دارد.

callback تنها با track ID موجود کار می‌کند؛ `success`, `status`, `orderId` مرورگر مدرک پرداخت نیستند. تأیید و استعلام سروری، مبلغ و شماره مرجع کنترل می‌شوند. کد ۲۰۱ تنها با inquiry معتبر پذیرفته می‌شود. فقط decline صریح در استعلامِ با مبلغ یکسان به failed تبدیل می‌شود؛ وضعیت نامعلوم، خطای شبکه و وضعیت‌های استرداد، موفقیت یا عدم دریافت پول فرض نمی‌شوند.

`paid` در این مدل یعنی تأیید تراکنش درگاه، نه اثبات تسویه به حساب بانکی یا انجام موضوع خیریه. مغایرت و تسویه باید با گزارش پذیرنده کنترل شود. مدیریت وضعیت استرداد پس از پرداخت در عملیات مالی همسهم و پنل پذیرنده انجام می‌شود؛ این نسخه API استرداد خودکار ندارد.

## استقرار و تنظیمات

1. بکاپ DB و تنظیمات؛ انتشار کد در شاخهٔ بررسی و اجرای CI/MariaDB.
2. نصب اپ و `python manage.py migrate` با `PAYMENT_BRIDGE_ENABLED=false`.
3. اطمینان از رسیدن مسیر `/api/v1/payment-bridge/` روی `besat.me` به Django. تنظیم HTTPS پشت reverse proxy و CSRF باید درست باشد؛ محافظ CSRF را غیرفعال نکنید.
4. تزریق merchant تعویض‌شده از secret manager و یک کلید HMAC **جداگانه**. کلید HMAC همان کلید تنظیم‌شده روی همسهم است، نه merchant و نه audit key.
5. تست استیجینگ و تأیید شرایط پذیرندگی، سپس فعال‌سازی هماهنگ.

```dotenv
PAYMENT_BRIDGE_ENABLED=false
PAYMENT_BRIDGE_ACCEPT_NEW=true
PAYMENT_BRIDGE_KEYS_JSON={}
PAYMENT_BRIDGE_ZIBAL_MERCHANT=
PAYMENT_BRIDGE_PUBLIC_ORIGIN=https://besat.me
PAYMENT_BRIDGE_RESULT_URL=https://alavi-fars.ir/payment/result
```

شکل دیکشنری کلیدها: شناسهٔ کلید به secret تصادفی با حداقل ۳۲ نویسه. مقدار واقعی فقط در محیط امن سرور باشد. سیستم‌چک، فعال‌سازی بدون merchant و HMAC مناسب را رد می‌کند و merchant تست `zibal` را خارج از DEBUG/TESTING نمی‌پذیرد.

کرون هر دقیقه، با Python محیط واقعی پروژه:

```bash
python manage.py reconcile_bridge_payments --limit 100
```

کرون روزانه:

```bash
python manage.py prune_bridge_nonces
```

پنل مدیریت این اپ صرفاً برای مشاهده است؛ ایجاد، حذف و تغییر فیلدهای مالی از پنل مجاز نیست. ثبت موفقیت دستی جای تأیید درگاه نیست. برای rollout/rollback، جدول‌ها را حذف نکنید و callback/status تراکنش‌های در جریان را در دسترس نگه دارید. خاموش‌کردن کل bridge، استعلام را نیز خاموش می‌کند و روش مناسبی برای توقف صرفاً پرداخت‌های جدید نیست.

## آزمون‌های قابل تکرار

```bash
DJANGO_SETTINGS_MODULE=tools.bridge_test_settings python -m django test apps.payment_bridge.tests tests.test_zibal_transport_isolated
DJANGO_SETTINGS_MODULE=tools.bridge_test_settings python -m django makemigrations --check --dry-run
```

تست‌ها از SQLite و HTTP شبیه‌سازی‌شده استفاده می‌کنند. برای آزمون قرارداد دو بک‌اند، `python tools/bridge_demo.py` را فقط در توسعه اجرا کنید و سپس اسکریپت `scripts/test_besat_roundtrip.py` در همسهم را اجرا کنید. این harness بانک جعلی تزریق می‌کند و هیچ‌گاه نباید در سرور تولید اجرا شود.

تست هم‌زمانی واقعی DB، اعتبار merchant، مسیریابی هاست، محدودیت‌های پذیرندگی، بازپرداخت واقعی و تسویه بانکی با این تست‌ها اثبات نشده‌اند.

### توقف اضطراری پرداخت‌های جدید

برای توقف درخواست‌های جدید بدون مختل‌شدن استعلام، `PAYMENT_BRIDGE_ACCEPT_NEW=false` بگذارید و workerها را بازراه‌اندازی کنید. `PAYMENT_BRIDGE_ENABLED` را روشن نگه دارید تا callback/status و تطبیق تراکنش‌های قبلی کار کنند. درخواست‌های دارای track ID می‌توانند همان جلسهٔ موجود را ادامه دهند؛ این کلید، تراکنش قبلاً ایجادشده در بانک را لغو نمی‌کند.
