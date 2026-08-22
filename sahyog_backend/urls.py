from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from sites.views import SiteViewSet
from clients.views import ClientViewSet
from screenings.views import ScreeningViewSet
from services.views import ServiceLogViewSet
from accounts.views import MeView

router = DefaultRouter()
router.register(r"sites", SiteViewSet, basename="site")
router.register(r"clients", ClientViewSet, basename="client")
router.register(r"screenings", ScreeningViewSet, basename="screening")
router.register(r"service-logs", ServiceLogViewSet, basename="servicelog")

urlpatterns = [
    path("admin/", admin.site.urls),

    path("api/auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),

    path("api/accounts/me/", MeView.as_view(), name="me"),

    path("api/", include(router.urls)),
]
