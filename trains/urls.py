# D:\indian_railway_project\trains\urls.py

from django.urls import path
from . import views

app_name = 'trains'

urlpatterns = [
    path('', views.home, name='home'),
    path('search/', views.train_search, name='train_search'),
    path('get-station-suggestions/', views.get_station_suggestions, name='station_suggestions'),
    path('book-ticket/<str:train_id>/<str:journey_date>/<int:source_id>/<int:destination_id>/', views.book_ticket, name='book_ticket'),
    # MODIFIED: URL for confirm_booking now takes booking_transaction_id
    path('confirm-booking/<int:booking_transaction_id>/', views.confirm_booking, name='confirm_booking'),
    # MODIFIED: URL for cancel_ticket now takes booking_transaction_id
    path('cancel-ticket/<int:booking_transaction_id>/', views.cancel_ticket, name='cancel_ticket'),
    path('pnr-status/', views.pnr_status_inquiry, name='pnr_status_inquiry'),
]
