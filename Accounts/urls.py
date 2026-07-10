"""URL patterns for the Accounts application."""

from django.urls import path

from . import views

urlpatterns = [
    path("", views.AuthSignIn, name="signin"),
    path("logout", views.SignOut, name="logout"),
]
