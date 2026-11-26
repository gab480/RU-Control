from django.urls import path
from . import views

app_name = 'gestao_ru'

urlpatterns = [
    path('home/', views.home, name='home'),
    path('horarios/', views.hours, name='hours'),
    path('horarios/upload/', views.hours_upload, name='hours_upload'),
    path('horarios/excluir/<int:dia_semana>/', views.hours_delete_dia, name='hours_delete_dia'),
    path('horarios/editar/<int:dia_semana>/', views.hours_edit_dia, name='hours_edit_dia'),
    path('pix/', views.pix, name='pix'),
    path('pix/cadastrar/', views.pix_upload, name='pix_upload'),
    path('pix/editar/', views.pix_edit, name='pix_edit'),
    path('pix/excluir/', views.pix_delete, name='pix_delete'),
    path('almoco/', views.lunch, name='lunch'),
    path('almoco/upload/', views.lunch_upload, name='lunch_upload'),
    path('almoco/excluir/', views.lunch_delete, name='lunch_delete'),
    path('almoco/editar/<int:dia_index>/', views.lunch_edit_dia, name='lunch_edit_dia'),
    path('jantar/', views.dinner, name='dinner'),
    path('jantar/upload/', views.dinner_upload, name='dinner_upload'),
    path('jantar/excluir/', views.dinner_delete, name='dinner_delete'),
    path('jantar/editar/<int:dia_index>/', views.dinner_edit_dia, name='dinner_edit_dia'),
    path('aprovar/', views.aprovacao_list, name='aprovacao_list'),
    path('aprovar/<uuid:token>/', views.aprovacao_detail, name='aprovacao_detail'),
    path('aprovar_comprovantes_almoco/', views.aprovar_comprovantes_almoco, name='aprovar_comprovantes_almoco'),
    path('aprovar_comprovantes_jantar/', views.aprovar_comprovantes_jantar, name='aprovar_comprovantes_jantar'),
]