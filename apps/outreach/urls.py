from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'campaigns', views.OutreachCampaignViewSet, basename='campaign')
router.register(r'messages', views.OutreachMessageViewSet, basename='message')

urlpatterns = [
    path('', include(router.urls)),
    path('stats/', views.outreach_stats, name='outreach-stats'),
]
