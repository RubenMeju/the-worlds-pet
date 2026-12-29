from django.urls import path
from drf_spectacular.views import SpectacularAPIView

from worldpet.views import ask_view, health_view, pet_view

urlpatterns = [
    path("health", health_view, name="health"),
    path("api/pet", pet_view, name="pet"),
    path("api/ask", ask_view, name="ask"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
]
