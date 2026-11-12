from django.contrib import admin
from django.urls import path, include
from gestao_ru import views
from alunos import views
from django.views.generic import RedirectView
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path('admin/', admin.site.urls),
    path('gestao/', include('gestao_ru.urls')),
    path('', RedirectView.as_view(url='/gestao/home/'), name='index'),
    path('accounts/', include('allauth.urls')),
    path('alunos/', include('alunos.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
