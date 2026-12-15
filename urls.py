from django.urls import include, path


urlpatterns = [
    path("", include("booking_api.urls")),
]
