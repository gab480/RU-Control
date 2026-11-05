from django.contrib import admin
from django.urls import path, include
from gestao_ru import views
from django.views.generic import RedirectView 



urlpatterns = [
    path('admin/', admin.site.urls),
    path('home/', views.home, name='home'),
    path('hours', views.hours, name='hours'),
    path('pix', views.pix, name='pix'),
    path('lunch', views.lunch, name='lunch'),
    path('dinner', views.dinner, name='dinner'),
    path('login', views.login, name='login'),
    path('register', views.register, name='register'),
    path('', RedirectView.as_view(url='/home/'), name='index'),
    path('accounts/', include('allauth.urls')),
]
