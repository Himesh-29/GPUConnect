"""URL configuration for the computing module."""
from django.urls import path
from .views import (
    JobSubmissionView, JobDetailView, JobListView,
    ChatSessionListView, ChatSessionDetailView
)

urlpatterns = [
    path('submit-job/', JobSubmissionView.as_view(), name='submit-job'),
    path('jobs/', JobListView.as_view(), name='job-list'),
    path('jobs/<int:job_id>/', JobDetailView.as_view(), name='job-detail'),
    path('sessions/', ChatSessionListView.as_view(), name='session-list'),
    path('sessions/<str:chat_session_id>/', ChatSessionDetailView.as_view(), name='session-detail'),
]
