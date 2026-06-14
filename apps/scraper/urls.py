from django.urls import path
from . import views

urlpatterns = [
    path('run/', views.run_scraper, name='scraper-run'),
    path('jobs/', views.job_list, name='scraper-jobs'),
    path('jobs/<str:task_id>/', views.job_status, name='scraper-job-status'),
]
