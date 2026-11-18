from django.urls import path
from . import views

app_name = 'alunos'

urlpatterns = [
    path('home/', views.home, name='home'),
    path('cardapio_almoco/', views.menu_lunch, name='menu_lunch'),
    path('cardapio_jantar', views.menu_dinner, name='menu_dinner'),
    path('info/', views.info, name='info'),
    path('adicionar_carteira/', views.upload_carteira, name='upload_carteira'),
    path('remover_carteira/', views.delete_carteira, name='delete_carteira'),
    path('pix/', views.fazer_pix, name='fazer_pix'),
    path('horarios/', views.hours, name='hours'),
    path('comprovante_almoco/', views.comprovante_almoco, name='comprovante_almoco'),
    path('comprovante_jantar/', views.comprovante_jantar, name='comprovante_jantar'),
]