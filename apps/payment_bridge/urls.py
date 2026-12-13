"""Route authenticated bridge requests and browser payment handoff."""

from django.urls import path

from . import views

urlpatterns = [
    path("requests/", views.create, name="bridge-create"),
    path("status/", views.status, name="bridge-status"),
    path("start/<uuid:authority>/", views.start, name="bridge-start"),
    path("callback/", views.callback, name="bridge-callback"),
]
