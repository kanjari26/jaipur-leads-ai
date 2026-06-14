from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/companies/', include('apps.companies.urls')),
    path('api/v1/leads/', include('apps.leads.urls')),
    path('api/v1/outreach/', include('apps.outreach.urls')),
    path('api/v1/scraper/', include('apps.scraper.urls')),
    path('api/v1/ai/', include('apps.ai_engine.urls')),
    path('api/v1/dashboard/', include('dashboard.urls')),
    path('api/v1/auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/v1/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/v1/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/v1/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
]
