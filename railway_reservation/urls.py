# D:\indian_railway_project\railway_reservation\urls.py

from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('', include('trains.urls')), # This directs root URL to trains app URLs
    # Removed: path('trains/', include('trains.urls')), This was the duplicate entry.
]


