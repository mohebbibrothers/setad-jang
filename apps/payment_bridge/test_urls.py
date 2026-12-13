"""Minimal URL configuration used only by isolated bridge tests."""

from django.urls import include, path

urlpatterns = [path("api/v1/payment-bridge/", include("apps.payment_bridge.urls"))]
