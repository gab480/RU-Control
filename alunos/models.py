from django.db import models
from django.conf import settings
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from datetime import timedelta


class Carteira(models.Model):
    """Carteirinha do aluno com QR Code (1:1 com User)"""
    aluno = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='carteira',
        verbose_name="Aluno"
    )
    arquivo = models.ImageField(
        upload_to='carteiras/%Y/%m/%d/',
        verbose_name='QR Code da carteirinha',
        help_text='Imagem do QR Code (.png, .jpg, .jpeg) - máx 2MB'
    )
    criado_em = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    atualizado_em = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        db_table = 'alunos_carteira'
        verbose_name = "Carteirinha"
        verbose_name_plural = "Carteirinhas"

    def __str__(self):
        return f"Carteirinha - {self.aluno.get_full_name() or self.aluno.username}"


class ComprovantePix(models.Model):
    """Comprovante de pagamento PIX enviado pelo aluno"""
    TIPO_REFEICAO = [
        ('almoco', 'Almoço'),
        ('jantar', 'Jantar'),
    ]

    STATUS_CHOICES = [
        ('pendente', 'Pendente'),
        ('aprovado', 'Aprovado'),
        ('recusado', 'Recusado'),
        ('expirado', 'Expirado'),
    ]

    # Relacionamentos
    aluno = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='comprovantes_pix',
        verbose_name="Aluno"
    )

    # Dados do comprovante
    tipo_refeicao = models.CharField(max_length=10, choices=TIPO_REFEICAO, verbose_name="Tipo de Refeição")
    arquivo = models.FileField(
        upload_to='comprovantes/pix/%Y/%m/%d/',
        verbose_name="Comprovante (PDF)",
        help_text="Apenas PDF, máx 2MB"
    )
    nome_original = models.CharField(max_length=255, verbose_name="Nome original do arquivo")
    tamanho_bytes = models.PositiveIntegerField(verbose_name="Tamanho (bytes)")

    # Status e controle
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='pendente', db_index=True)
    criado_em = models.DateTimeField(auto_now_add=True, db_index=True)
    data_criacao = models.DateField(db_index=True, null=True, blank=True, verbose_name="Data de Criação")  # Para constraint unique
    atualizado_em = models.DateTimeField(auto_now=True)

    # Decisão da gestão
    decidido_em = models.DateTimeField(null=True, blank=True, verbose_name="Decidido em")
    decidido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='comprovantes_decididos',
        verbose_name="Decidido por"
    )
    observacao = models.TextField(blank=True, default="", verbose_name="Observação (motivo recusa)")

    class Meta:
        db_table = 'alunos_comprovante_pix'
        verbose_name = "Comprovante PIX"
        verbose_name_plural = "Comprovantes PIX"
        ordering = ['-criado_em']
        constraints = [
            models.UniqueConstraint(
                fields=['aluno', 'tipo_refeicao', 'data_criacao'],
                condition=models.Q(status__in=['pendente', 'aprovado']),
                name='unique_comprovante_por_dia_tipo'
            )
        ]
        indexes = [
            models.Index(fields=['status', 'criado_em'], name='comp_pix_status_criado_idx'),
            models.Index(fields=['aluno', 'status'], name='comp_pix_aluno_status_idx'),
        ]

    def __str__(self):
        return f"{self.aluno.get_full_name() or self.aluno.username} - {self.get_tipo_refeicao_display()} - {self.get_status_display()}"

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.arquivo and self.tamanho_bytes:
            if self.tamanho_bytes > 2 * 1024 * 1024:
                raise ValidationError("Arquivo deve ter no máximo 2MB")

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        if self.arquivo and not self.tamanho_bytes:
            self.tamanho_bytes = self.arquivo.size
        if self.arquivo and not self.nome_original:
            self.nome_original = self.arquivo.name
        super().save(*args, **kwargs)
        # Atualizar data_criacao apenas na primeira criação (quando pk era None)
        if is_new and not self.data_criacao and self.criado_em:
            self.data_criacao = self.criado_em.date()
            super().save(update_fields=['data_criacao'])

    @property
    def esta_expirado(self):
        """Expira após 15 dias"""
        return timezone.now() > self.criado_em + timedelta(days=15)

    @property
    def pode_ser_decidido(self):
        return self.status == 'pendente' and not self.esta_expirado


class PagamentoDiario(models.Model):
    """Registro de pagamento/check-in diário por refeição (1:1 aluno/dia/tipo)"""
    TIPO_REFEICAO = [
        ('almoco', 'Almoço'),
        ('jantar', 'Jantar'),
    ]

    aluno = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='pagamentos_diarios',
        verbose_name="Aluno"
    )
    data = models.DateField(db_index=True, verbose_name="Data")
    tipo_refeicao = models.CharField(max_length=10, choices=TIPO_REFEICAO, verbose_name="Tipo de Refeição")

    # Origem do pagamento
    comprovante = models.OneToOneField(
        'ComprovantePix',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='pagamento_gerado',
        verbose_name="Comprovante Origem"
    )

    # Status do check-in
    checkin_realizado = models.BooleanField(default=False, verbose_name="Check-in Realizado")
    checkin_em = models.DateTimeField(null=True, blank=True, verbose_name="Check-in em")

    # Controle
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'alunos_pagamento_diario'
        verbose_name = "Pagamento Diário"
        verbose_name_plural = "Pagamentos Diários"
        ordering = ['-data', 'tipo_refeicao']
        constraints = [
            models.UniqueConstraint(
                fields=['aluno', 'data', 'tipo_refeicao'],
                name='unique_pagamento_aluno_dia_tipo'
            )
        ]
        indexes = [
            models.Index(fields=['data', 'tipo_refeicao', 'checkin_realizado'], name='pag_diario_dt_tp_ck_idx'),
        ]

    def __str__(self):
        status = "✓" if self.checkin_realizado else "✗"
        return f"{self.aluno.get_full_name() or self.aluno.username} - {self.data} - {self.get_tipo_refeicao_display()} {status}"

    @classmethod
    def criar_ou_atualizar_checkin(cls, comprovante):
        """Criado quando comprovante é APROVADO"""
        pagamento, created = cls.objects.get_or_create(
            aluno=comprovante.aluno,
            data=comprovante.criado_em.date(),
            tipo_refeicao=comprovante.tipo_refeicao,
            defaults={
                'comprovante': comprovante,
                'checkin_realizado': True,
                'checkin_em': timezone.now(),
            }
        )
        if not created:
            pagamento.comprovante = comprovante
            pagamento.checkin_realizado = True
            pagamento.checkin_em = timezone.now()
            pagamento.save(update_fields=['comprovante', 'checkin_realizado', 'checkin_em', 'atualizado_em'])
        return pagamento