# trips/urls.py

from django.urls import path
from . import views

urlpatterns = [
    path("trips/", views.Trips.as_view(), name="trip-list-create"),
]
