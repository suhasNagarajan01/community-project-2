from django.contrib import admin
<<<<<<< HEAD
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
=======
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
>>>>>>> 69da4992fba8ae83075dc60b719a756f317daf10
from accounts.views import home_view

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home_view, name='home'),
    path('accounts/', include('accounts.urls')),
    path('dashboard/', include('dashboard.urls')),
    path('jobs/', include('jobs.urls')),
    path('chat/', include('chat.urls')),
    path('notifications/', include('notifications.urls')),
<<<<<<< HEAD
    # Serve uploaded media files reliably for user avatars, job site photos, and chat attachments
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
=======
>>>>>>> 69da4992fba8ae83075dc60b719a756f317daf10
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
