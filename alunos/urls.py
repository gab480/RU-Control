from django.urls import path
from . import views

app_name = 'alunos'

urlpatterns = [
    path('home/', views.home, name='home'),
    path('cardapios/', views.menu, name='menu'),
    path('info/', views.info, name='info'),
    path('pix', views.fazer_pix, name='fazer_pix'),
    path('horarios', views.hours, name='hours')
]