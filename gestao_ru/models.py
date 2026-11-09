from django.db import models
import pandas as pd


class CardapioAlmoco(models.Model):
    # Identificação
    semana_inicio = models.DateField(
        verbose_name="Início da semana (segunda-feira)",
        help_text="Data da segunda-feira desta semana"
    )

    # Arquivo original (auditoria + reimportação)
    arquivo = models.FileField(
        upload_to='cardapios/almoco/%Y/%m/',
        verbose_name="Planilha de cardápio",
        help_text="Arquivo .xlsx, .xls ou .csv"
    )

    # Controle
    publicado = models.BooleanField(default=False, verbose_name="Publicado")
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'gestao_ru_cardapio_almoco'
        verbose_name = "Cardápio de Almoço"
        verbose_name_plural = "Cardápios de Almoço"
        ordering = ['-semana_inicio']

    def __str__(self):
        return f"Almoço - Semana de {self.semana_inicio.strftime('%d/%m/%Y')}"


class CardapioJantar(models.Model):
    # Identificação
    semana_inicio = models.DateField(
        verbose_name="Início da semana (segunda-feira)",
        help_text="Data da segunda-feira desta semana"
    )

    # Arquivo original (auditoria + reimportação)
    arquivo = models.FileField(
        upload_to='cardapios/jantar/%Y/%m/',
        verbose_name="Planilha de cardápio",
        help_text="Arquivo .xlsx, .xls ou .csv"
    )

    # Controle
    publicado = models.BooleanField(default=False, verbose_name="Publicado")
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'gestao_ru_cardapio_jantar'
        verbose_name = "Cardápio de Jantar"
        verbose_name_plural = "Cardápios de Jantar"
        ordering = ['-semana_inicio']

    def __str__(self):
        return f"Jantar - Semana de {self.semana_inicio.strftime('%d/%m/%Y')}"


class HorarioFuncionamento(models.Model):
    """Horários de funcionamento por dia da semana"""
    DIAS_SEMANA = [
        (0, 'Segunda-feira'),
        (1, 'Terça-feira'),
        (2, 'Quarta-feira'),
        (3, 'Quinta-feira'),
        (4, 'Sexta-feira'),
        (5, 'Sábado'),
        (6, 'Domingo'),
    ]

    STATUS_CHOICES = [
        ('aberto', 'Aberto'),
        ('apenas_almoco', 'Apenas Almoço'),
        ('apenas_jantar', 'Apenas Jantar'),
        ('fechado', 'Fechado'),
    ]

    # Identificação
    dia_semana = models.IntegerField(choices=DIAS_SEMANA, unique=True, verbose_name="Dia da Semana")

    # Horários de Almoço
    almoco_inicio = models.TimeField(null=True, blank=True, verbose_name="Início do Almoço")
    almoco_fim = models.TimeField(null=True, blank=True, verbose_name="Fim do Almoço")

    # Horários de Jantar
    jantar_inicio = models.TimeField(null=True, blank=True, verbose_name="Início do Jantar")
    jantar_fim = models.TimeField(null=True, blank=True, verbose_name="Fim do Jantar")

    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='aberto', verbose_name="Status")

    # Controle
    publicado = models.BooleanField(default=False, verbose_name="Publicado")
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'gestao_ru_horario_funcionamento'
        verbose_name = "Horário de Funcionamento"
        verbose_name_plural = "Horários de Funcionamento"
        ordering = ['dia_semana']

    def __str__(self):
        return f"{self.get_dia_semana_display()} - {self.get_status_display()}"

    def get_almoco_display(self):
        # Se status é fechado ou apenas jantar, não mostra almoço
        if self.status in ['fechado', 'apenas_jantar']:
            return "—"
        if self.almoco_inicio and self.almoco_fim:
            return f"{self.almoco_inicio.strftime('%H:%M')} - {self.almoco_fim.strftime('%H:%M')}"
        return "—"

    def get_jantar_display(self):
        # Se status é fechado ou apenas almoço, não mostra jantar
        if self.status in ['fechado', 'apenas_almoco']:
            return "—"
        if self.jantar_inicio and self.jantar_fim:
            return f"{self.jantar_inicio.strftime('%H:%M')} - {self.jantar_fim.strftime('%H:%M')}"
        return "—"