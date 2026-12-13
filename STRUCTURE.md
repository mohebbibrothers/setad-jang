# ساختار پروژه

> این فایل **تولیدشده** است. دستی ویرایشش نکنید.
> بازتولید: `make structure` — بررسی drift در CI: `make structure-check`

نسخهٔ قبلی این سند دستی نگهداری می‌شد و کهنه شده بود: شش اپ در آن غایب
بودند و تعداد مایگریشن‌ها غلط بود. حالا از روی خود مخزن ساخته می‌شود و
یک گیت CI اختلافش با کد را می‌گیرد، پس دیگر نمی‌تواند بی‌صدا کهنه شود.

## اپلیکیشن‌ها

مجموع: **14 اپ** · 91 مدل · 71 مایگریشن · 46 ویو · 280 مسیر

| اپ | مدل | مایگریشن | ویو | مسیر |
|---|---:|---:|---:|---:|
| `activity` | 1 | 1 | 2 | 2 |
| `audit_logs` | 1 | 4 | 3 | 3 |
| `authentication` | 4 | 9 | 0 | 30 |
| `command_center` | 0 | 0 | 1 | 1 |
| `core` | 2 | 3 | 1 | 0 |
| `kindness_wall` | 5 | 7 | 10 | 19 |
| `lms` | 18 | 8 | 0 | 54 |
| `madadkar` | 15 | 10 | 0 | 48 |
| `notifications` | 4 | 3 | 7 | 7 |
| `payment_bridge` | 2 | 1 | 0 | 4 |
| `public_reports` | 3 | 2 | 7 | 7 |
| `r4j` | 15 | 11 | 0 | 36 |
| `support_desk` | 19 | 7 | 0 | 54 |
| `tabyin` | 2 | 5 | 15 | 15 |

## قرارداد لایه‌ها

هر اپ از یک تفکیک ثابت پیروی می‌کند:

| فایل | مسئولیت |
|---|---|
| `models.py` | مدل‌های داده |
| `selectors.py` | خواندن داده (بدون side effect) |
| `services.py` | منطق کسب‌وکار و نوشتن |
| `serializers.py` | اعتبارسنجی ورودی/خروجی |
| `views.py` | لایهٔ HTTP |
| `filters.py` | فیلترهای queryset |
| `permissions.py` | کنترل دسترسی |
| `tasks.py` | تسک‌های Celery |
| `throttles.py` | محدودسازی نرخ |
| `choices.py` | مقادیر ثابت و انتخاب‌ها |
| `export.py` | خروجی اکسل |
| `urls.py` | مسیرها |

قواعدی که با تست معماری (`tests/test_architecture_discipline.py`) اجرا می‌شوند:

- هر ماژول production باید docstring سطح ماژول داشته باشد.
- `views.py` نباید مستقیماً روی manager یا queryset مدل بنویسد؛
  نوشتن از طریق لایهٔ `services.py` انجام می‌شود.
- `TODO`/`FIXME` مجاز است ولی باید شمارهٔ issue داشته باشد و از سقف
  تعیین‌شده بیشتر نشود — بدهی فنی باید ثبت شود، نه پنهان.

## درخت دایرکتوری

```text
setad-jang/
├── activity/
│   ├── migrations/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── choices.py  # مقادیر ثابت و انتخاب‌ها
│   ├── filters.py  # فیلترهای queryset
│   ├── models.py  # مدل‌های داده
│   ├── permissions.py  # کنترل دسترسی
│   ├── selectors.py  # خواندن داده (بدون side effect)
│   ├── serializers.py  # اعتبارسنجی ورودی/خروجی
│   ├── services.py  # منطق کسب‌وکار و نوشتن
│   ├── tasks.py  # تسک‌های Celery
│   ├── throttles.py  # محدودسازی نرخ
│   ├── urls.py  # مسیرها
│   └── views.py  # لایهٔ HTTP
├── audit_logs/
│   ├── management/
│   ├── migrations/
│   ├── tests/
│   ├── __init__.py
│   ├── actions.py
│   ├── admin.py
│   ├── apps.py
│   ├── chain.py
│   ├── exporters.py
│   ├── filters.py  # فیلترهای queryset
│   ├── helpers.py
│   ├── models.py  # مدل‌های داده
│   ├── retention.py
│   ├── selectors.py  # خواندن داده (بدون side effect)
│   ├── serializers.py  # اعتبارسنجی ورودی/خروجی
│   ├── services.py  # منطق کسب‌وکار و نوشتن
│   ├── tasks.py  # تسک‌های Celery
│   ├── urls.py  # مسیرها
│   └── views.py  # لایهٔ HTTP
├── authentication/
│   ├── data/
│   ├── management/
│   ├── migrations/
│   ├── tests/
│   ├── __init__.py
│   ├── admin.py
│   ├── anti_abuse.py
│   ├── apps.py
│   ├── backends.py
│   ├── choices.py  # مقادیر ثابت و انتخاب‌ها
│   ├── constants.py
│   ├── deprecation.py
│   ├── filters.py  # فیلترهای queryset
│   ├── iranpayamak.py
│   ├── jwt_auth.py
│   ├── logging_utils.py
│   ├── managers.py
│   ├── models.py  # مدل‌های داده
│   ├── normalizers.py
│   ├── otp.py
│   ├── password_policy.py
│   ├── permissions.py  # کنترل دسترسی
│   ├── providers.py
│   ├── selectors.py  # خواندن داده (بدون side effect)
│   ├── serializers.py  # اعتبارسنجی ورودی/خروجی
│   ├── services.py  # منطق کسب‌وکار و نوشتن
│   ├── signals.py
│   ├── tasks.py  # تسک‌های Celery
│   ├── throttles.py  # محدودسازی نرخ
│   ├── urls.py  # مسیرها
│   ├── validators.py
│   ├── views.py  # لایهٔ HTTP
│   ├── views_admin_risk.py
│   ├── views_admin_users.py
│   ├── views_common.py
│   ├── views_identifiers.py
│   ├── views_legacy.py
│   ├── views_misc.py
│   ├── views_otp.py
│   ├── views_password.py
│   ├── views_profile.py
│   ├── views_sessions.py
│   └── views_signup.py
├── command_center/
│   ├── tests/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── filters.py  # فیلترهای queryset
│   ├── models.py  # مدل‌های داده
│   ├── permissions.py  # کنترل دسترسی
│   ├── selectors.py  # خواندن داده (بدون side effect)
│   ├── serializers.py  # اعتبارسنجی ورودی/خروجی
│   ├── services.py  # منطق کسب‌وکار و نوشتن
│   ├── throttles.py  # محدودسازی نرخ
│   ├── urls.py  # مسیرها
│   └── views.py  # لایهٔ HTTP
├── core/
│   ├── geo/
│   ├── health/
│   ├── migrations/
│   ├── static/
│   ├── tests/
│   ├── __init__.py
│   ├── admin.py
│   ├── admin_guard.py
│   ├── admin_i18n.py
│   ├── api_cache.py
│   ├── api_contracts.py
│   ├── apps.py
│   ├── browser_headers.py
│   ├── cache.py
│   ├── cache_invalidation.py
│   ├── cache_policy.py
│   ├── cache_signals.py
│   ├── client_ip.py
│   ├── db_performance.py
│   ├── docs_gate.py
│   ├── email_backends.py
│   ├── excel.py
│   ├── exceptions.py
│   ├── fields.py
│   ├── file_security.py
│   ├── frontend_revalidation.py
│   ├── logging.py
│   ├── mailing.py
│   ├── managers.py
│   ├── metrics.py
│   ├── metrics_views.py
│   ├── middleware.py
│   ├── models.py  # مدل‌های داده
│   ├── observability.py
│   ├── pagination.py
│   ├── performance.py
│   ├── performance_contracts.py
│   ├── permissions.py  # کنترل دسترسی
│   ├── provider_readiness.py
│   ├── public_media.py
│   ├── responses.py
│   ├── schemas.py
│   ├── search.py
│   ├── search_indexes.py
│   ├── storage.py
│   ├── tasks.py  # تسک‌های Celery
│   ├── throttling.py
│   └── views.py  # لایهٔ HTTP
├── kindness_wall/
│   ├── management/
│   ├── migrations/
│   ├── static/
│   ├── templates/
│   ├── tests/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── choices.py  # مقادیر ثابت و انتخاب‌ها
│   ├── export.py  # خروجی اکسل
│   ├── filters.py  # فیلترهای queryset
│   ├── managers.py
│   ├── models.py  # مدل‌های داده
│   ├── permissions.py  # کنترل دسترسی
│   ├── selectors.py  # خواندن داده (بدون side effect)
│   ├── serializers.py  # اعتبارسنجی ورودی/خروجی
│   ├── services.py  # منطق کسب‌وکار و نوشتن
│   ├── signals.py
│   ├── tasks.py  # تسک‌های Celery
│   ├── throttles.py  # محدودسازی نرخ
│   ├── urls.py  # مسیرها
│   ├── validators.py
│   ├── views.py  # لایهٔ HTTP
│   ├── views_admin.py
│   └── views_common.py
├── lms/
│   ├── management/
│   ├── migrations/
│   ├── tests/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── certificate.py
│   ├── choices.py  # مقادیر ثابت و انتخاب‌ها
│   ├── export.py  # خروجی اکسل
│   ├── filters.py  # فیلترهای queryset
│   ├── managers.py
│   ├── models.py  # مدل‌های داده
│   ├── pdf_pages.py
│   ├── permissions.py  # کنترل دسترسی
│   ├── selectors.py  # خواندن داده (بدون side effect)
│   ├── serializers.py  # اعتبارسنجی ورودی/خروجی
│   ├── services.py  # منطق کسب‌وکار و نوشتن
│   ├── signals.py
│   ├── tasks.py  # تسک‌های Celery
│   ├── throttles.py  # محدودسازی نرخ
│   ├── urls.py  # مسیرها
│   ├── validators.py
│   ├── views.py  # لایهٔ HTTP
│   ├── views_catalog_admin.py
│   ├── views_certificates.py
│   ├── views_common.py
│   ├── views_discussion.py
│   ├── views_learning.py
│   ├── views_public_catalog.py
│   └── views_quiz.py
├── madadkar/
│   ├── management/
│   ├── migrations/
│   ├── payment_providers/
│   ├── tests/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── choices.py  # مقادیر ثابت و انتخاب‌ها
│   ├── export.py  # خروجی اکسل
│   ├── filters.py  # فیلترهای queryset
│   ├── forms.py
│   ├── managers.py
│   ├── models.py  # مدل‌های داده
│   ├── permissions.py  # کنترل دسترسی
│   ├── reconciliation.py
│   ├── selectors.py  # خواندن داده (بدون side effect)
│   ├── serializers.py  # اعتبارسنجی ورودی/خروجی
│   ├── services.py  # منطق کسب‌وکار و نوشتن
│   ├── signals.py
│   ├── tasks.py  # تسک‌های Celery
│   ├── throttles.py  # محدودسازی نرخ
│   ├── urls.py  # مسیرها
│   ├── validators.py
│   ├── views.py  # لایهٔ HTTP
│   ├── views_admin_campaigns.py
│   ├── views_admin_control.py
│   ├── views_admin_disb.py
│   ├── views_admin_finance.py
│   ├── views_admin_intel.py
│   ├── views_admin_misc.py
│   ├── views_admin_recon.py
│   ├── views_common.py
│   ├── views_participation.py
│   ├── views_public.py
│   └── views_sandbox_gateway.py
├── notifications/
│   ├── migrations/
│   ├── tests/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── choices.py  # مقادیر ثابت و انتخاب‌ها
│   ├── domain.py
│   ├── filters.py  # فیلترهای queryset
│   ├── managers.py
│   ├── models.py  # مدل‌های داده
│   ├── permissions.py  # کنترل دسترسی
│   ├── providers.py
│   ├── selectors.py  # خواندن داده (بدون side effect)
│   ├── serializers.py  # اعتبارسنجی ورودی/خروجی
│   ├── services.py  # منطق کسب‌وکار و نوشتن
│   ├── tasks.py  # تسک‌های Celery
│   ├── throttles.py  # محدودسازی نرخ
│   ├── urls.py  # مسیرها
│   └── views.py  # لایهٔ HTTP
├── payment_bridge/
│   ├── management/
│   ├── migrations/
│   ├── templates/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── checks.py
│   ├── models.py  # مدل‌های داده
│   ├── security.py
│   ├── services.py  # منطق کسب‌وکار و نوشتن
│   ├── test_urls.py
│   ├── tests.py
│   ├── urls.py  # مسیرها
│   └── views.py  # لایهٔ HTTP
├── public_reports/
│   ├── migrations/
│   ├── tests/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── choices.py  # مقادیر ثابت و انتخاب‌ها
│   ├── filters.py  # فیلترهای queryset
│   ├── managers.py
│   ├── models.py  # مدل‌های داده
│   ├── selectors.py  # خواندن داده (بدون side effect)
│   ├── serializers.py  # اعتبارسنجی ورودی/خروجی
│   ├── services.py  # منطق کسب‌وکار و نوشتن
│   ├── signals.py
│   ├── test_admin_ux.py
│   ├── throttles.py  # محدودسازی نرخ
│   ├── urls.py  # مسیرها
│   ├── validators.py
│   └── views.py  # لایهٔ HTTP
├── r4j/
│   ├── management/
│   ├── migrations/
│   ├── tests/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── choices.py  # مقادیر ثابت و انتخاب‌ها
│   ├── field_applicators.py
│   ├── filters.py  # فیلترهای queryset
│   ├── managers.py
│   ├── models.py  # مدل‌های داده
│   ├── permissions.py  # کنترل دسترسی
│   ├── selectors.py  # خواندن داده (بدون side effect)
│   ├── serializers.py  # اعتبارسنجی ورودی/خروجی
│   ├── services.py  # منطق کسب‌وکار و نوشتن
│   ├── signals.py
│   ├── throttles.py  # محدودسازی نرخ
│   ├── urls.py  # مسیرها
│   ├── validators.py
│   ├── views.py  # لایهٔ HTTP
│   ├── views_admin_criminals.py
│   ├── views_admin_misc.py
│   ├── views_admin_records.py
│   ├── views_bounties.py
│   ├── views_common.py
│   ├── views_public.py
│   └── views_reports.py
├── support_desk/
│   ├── migrations/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── choices.py  # مقادیر ثابت و انتخاب‌ها
│   ├── export.py  # خروجی اکسل
│   ├── filters.py  # فیلترهای queryset
│   ├── managers.py
│   ├── models.py  # مدل‌های داده
│   ├── permissions.py  # کنترل دسترسی
│   ├── selectors.py  # خواندن داده (بدون side effect)
│   ├── serializers.py  # اعتبارسنجی ورودی/خروجی
│   ├── services.py  # منطق کسب‌وکار و نوشتن
│   ├── tasks.py  # تسک‌های Celery
│   ├── throttles.py  # محدودسازی نرخ
│   ├── urls.py  # مسیرها
│   ├── validators.py
│   ├── views.py  # لایهٔ HTTP
│   ├── views_admin_config.py
│   ├── views_admin_misc.py
│   ├── views_admin_tickets.py
│   ├── views_common.py
│   ├── views_knowledge.py
│   ├── views_public.py
│   └── views_user.py
└── tabyin/
    ├── management/
    ├── migrations/
    ├── providers/
    ├── sync/
    ├── tests/
    ├── __init__.py
    ├── admin.py
    ├── apps.py
    ├── choices.py  # مقادیر ثابت و انتخاب‌ها
    ├── filters.py  # فیلترهای queryset
    ├── managers.py
    ├── models.py  # مدل‌های داده
    ├── selectors.py  # خواندن داده (بدون side effect)
    ├── serializers.py  # اعتبارسنجی ورودی/خروجی
    ├── services.py  # منطق کسب‌وکار و نوشتن
    ├── signals.py
    ├── tasks.py  # تسک‌های Celery
    ├── throttles.py  # محدودسازی نرخ
    ├── uploading.py
    ├── urls.py  # مسیرها
    └── views.py  # لایهٔ HTTP
```

## زیرساخت مشترک (`apps/core`)

```text
apps/core/
├── geo/
├── health/
├── migrations/
├── static/
├── tests/
├── __init__.py
├── admin.py
├── admin_guard.py
├── admin_i18n.py
├── api_cache.py
├── api_contracts.py
├── apps.py
├── browser_headers.py
├── cache.py
├── cache_invalidation.py
├── cache_policy.py
├── cache_signals.py
├── client_ip.py
├── db_performance.py
├── docs_gate.py
├── email_backends.py
├── excel.py
├── exceptions.py
├── fields.py
├── file_security.py
├── frontend_revalidation.py
├── logging.py
├── mailing.py
├── managers.py
├── metrics.py
├── metrics_views.py
├── middleware.py
├── models.py  # مدل‌های داده
├── observability.py
├── pagination.py
├── performance.py
├── performance_contracts.py
├── permissions.py  # کنترل دسترسی
├── provider_readiness.py
├── public_media.py
├── responses.py
├── schemas.py
├── search.py
├── search_indexes.py
├── storage.py
├── tasks.py  # تسک‌های Celery
├── throttling.py
└── views.py  # لایهٔ HTTP
```
