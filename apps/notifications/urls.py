"""
Notifications URL configuration.
"""
from django.urls import path
from . import views

urlpatterns = [
    # Notifications
    path('', views.NotificationListCreateView.as_view(), name='notification-list'),
    path('<int:pk>/', views.NotificationDetailView.as_view(), name='notification-detail'),
    
    # Notification Templates
    path('templates/', views.NotificationTemplateListCreateView.as_view(), name='notification-template-list'),
    path('templates/<int:pk>/', views.NotificationTemplateDetailView.as_view(), name='notification-template-detail'),
    
    # Notification Preferences
    path('preferences/', views.NotificationPreferenceListCreateView.as_view(), name='notification-preference-list'),
    path('preferences/<int:pk>/', views.NotificationPreferenceDetailView.as_view(), name='notification-preference-detail'),
    
    # Notification Queue
    path('queue/', views.NotificationQueueListView.as_view(), name='notification-queue-list'),
    path('queue/<int:pk>/', views.NotificationQueueDetailView.as_view(), name='notification-queue-detail'),
    
    # Send Notifications
    path('send/', views.send_notification, name='send-notification'),
    path('send-bulk/', views.send_bulk_notifications, name='send-bulk-notifications'),
]
