from django.contrib import admin
from .models import Carteira, ComprovantePix, PagamentoDiario


@admin.register(ComprovantePix)
class ComprovantePixAdmin(admin.ModelAdmin):
    list_display = ('aluno', 'tipo_refeicao', 'status', 'criado_em', 'decidido_por')
    list_filter = ('status', 'tipo_refeicao', 'criado_em')
    search_fields = ('aluno__username', 'aluno__email', 'aluno__first_name', 'aluno__last_name')
    readonly_fields = ('criado_em', 'atualizado_em', 'arquivo', 'nome_original', 'tamanho_bytes')
    date_hierarchy = 'criado_em'
    ordering = ('-criado_em',)


@admin.register(PagamentoDiario)
class PagamentoDiarioAdmin(admin.ModelAdmin):
    list_display = ('aluno', 'data', 'tipo_refeicao', 'checkin_realizado', 'checkin_em')
    list_filter = ('tipo_refeicao', 'checkin_realizado', 'data')
    search_fields = ('aluno__username', 'aluno__email', 'aluno__first_name', 'aluno__last_name')
    date_hierarchy = 'data'
    ordering = ('-data', 'tipo_refeicao')


@admin.register(Carteira)
class CarteiraAdmin(admin.ModelAdmin):
    list_display = ('aluno', 'arquivo', 'criado_em', 'atualizado_em')
    search_fields = ('aluno__username', 'aluno__email', 'aluno__first_name', 'aluno__last_name')
    readonly_fields = ('criado_em', 'atualizado_em')
    ordering = ('-criado_em',)