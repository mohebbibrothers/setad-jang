"""Isolated SQLite test harness, never imported by production settings."""

SECRET_KEY = "isolated-tests-not-a-deployment-key"
INSTALLED_APPS = ["apps.payment_bridge"]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
ROOT_URLCONF = "apps.payment_bridge.test_urls"
MIDDLEWARE = ["django.middleware.csrf.CsrfViewMiddleware"]
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}]
ALLOWED_HOSTS = ["testserver"]
USE_TZ = True
PAYMENT_BRIDGE_ENABLED = True
PAYMENT_BRIDGE_KEYS = {"test-v1": "only-for-tests-" + "k" * 32}
PAYMENT_BRIDGE_ZIBAL_MERCHANT = "zibal"
PAYMENT_BRIDGE_PUBLIC_ORIGIN = "https://besat.me"
PAYMENT_BRIDGE_RESULT_URL = "https://alavi-fars.ir/payment/result"

TESTING = True
