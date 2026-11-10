from django.contrib import admin
from .models import CardapioAlmoco, CardapioJantar, HorarioFuncionamento


@admin.register(CardapioAlmoco)
class CardapioAlmocoAdmin(admin.ModelAdmin):
    list_display = ['semana_inicio', 'publicado', 'criado_em', 'atualizado_em']
    list_filter = ['publicado']
    search_fields = ['semana_inicio']
    readonly_fields = ['criado_em', 'atualizado_em']
    fieldsets = (
        ('Informações da Semana', {
            'fields': ('semana_inicio', 'arquivo')
        }),
        ('Controle', {
            'fields': ('publicado',)
        }),
        ('Auditoria', {
            'fields': ('criado_em', 'atualizado_em'),
            'classes': ('collapse',)
        }),
    )


@admin.register(CardapioJantar)
class CardapioJantarAdmin(admin.ModelAdmin):
    list_display = ['semana_inicio', 'publicado', 'criado_em', 'atualizado_em']
    list_filter = ['publicado']
    search_fields = ['semana_inicio']
    readonly_fields = ['criado_em', 'atualizado_em']
    fieldsets = (
        ('Informações da Semana', {
            'fields': ('semana_inicio', 'arquivo')
        }),
        ('Controle', {
            'fields': ('publicado',)
        }),
        ('Auditoria', {
            'fields': ('criado_em', 'atualizado_em'),
            'classes': ('collapse',)
        }),
    )


@admin.register(HorarioFuncionamento)
class HorarioFuncionamentoAdmin(admin.ModelAdmin):
    list_display = ['dia_semana', 'get_almoco_display', 'get_jantar_display', 'status', 'publicado', 'atualizado_em']
    list_filter = ['status', 'publicado']
    search_fields = ['dia_semana']
    readonly_fields = ['criado_em', 'atualizado_em']
    fieldsets = (
        ('Dia da Semana', {
            'fields': ('dia_semana',)
        }),
        ('Horário de Almoço', {
            'fields': ('almoco_inicio', 'almoco_fim')
        }),
        ('Horário de Jantar', {
            'fields': ('jantar_inicio', 'jantar_fim')
        }),
        ('Status e Controle', {
            'fields': ('status', 'publicado')
        }),
        ('Auditoria', {
            'fields': ('criado_em', 'atualizado_em'),
            'classes': ('collapse',)
        }),
    )