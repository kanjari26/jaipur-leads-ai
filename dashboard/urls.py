from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_index, name='dashboard-index'),
    path('leads/', views.dashboard_leads, name='dashboard-leads'),
    path('companies/', views.dashboard_companies, name='dashboard-companies'),
    path('outreach/', views.dashboard_outreach, name='dashboard-outreach'),
]
