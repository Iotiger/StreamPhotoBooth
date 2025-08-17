"""
Appointments URL configuration.
"""
from django.urls import path
from . import views

urlpatterns = [
    # Appointments
    path('', views.AppointmentListCreateView.as_view(), name='appointment-list'),
    path('<int:pk>/', views.AppointmentDetailView.as_view(), name='appointment-detail'),
    path('search/', views.AppointmentSearchView.as_view(), name='appointment-search'),
    
    # Appointment Participants
    path('<int:appointment_pk>/participants/', views.AppointmentParticipantListCreateView.as_view(), name='appointment-participant-list'),
    path('<int:appointment_pk>/participants/<int:pk>/', views.AppointmentParticipantDetailView.as_view(), name='appointment-participant-detail'),
    
    # Appointment Slots
    path('slots/', views.AppointmentSlotListCreateView.as_view(), name='appointment-slot-list'),
    path('slots/<int:pk>/', views.AppointmentSlotDetailView.as_view(), name='appointment-slot-detail'),
    path('slots/available/', views.AvailableSlotsView.as_view(), name='available-slots'),
    
    # Appointment Reminders
    path('<int:appointment_pk>/reminders/', views.AppointmentReminderListCreateView.as_view(), name='appointment-reminder-list'),
    path('<int:appointment_pk>/reminders/<int:pk>/', views.AppointmentReminderDetailView.as_view(), name='appointment-reminder-detail'),
    
    # Waitlist
    path('waitlist/', views.AppointmentWaitlistListCreateView.as_view(), name='appointment-waitlist-list'),
    path('waitlist/<int:pk>/', views.AppointmentWaitlistDetailView.as_view(), name='appointment-waitlist-detail'),
    
    # Sync Operations
    path('<int:appointment_pk>/sync/', views.trigger_appointment_sync, name='trigger-appointment-sync'),
    path('<int:appointment_pk>/sync-logs/', views.AppointmentSyncLogListView.as_view(), name='appointment-sync-log-list'),
]














