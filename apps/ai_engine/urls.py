from django.urls import path
from . import views

urlpatterns = [
    path('analyze-company/', views.analyze_company, name='ai-analyze-company'),
    path('generate-outreach/', views.generate_outreach, name='ai-generate-outreach'),
    path('batch-analyze/', views.batch_analyze, name='ai-batch-analyze'),
]
