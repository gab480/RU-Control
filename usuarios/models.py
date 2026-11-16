import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Funcionario(models.Model):

    profissoes = (('Nut', 'Nutricionista'), ('Aux', 'Auxiliar de serviços gerais'),
                  ('Ate', 'Atendente'), ('Coz', 'Cozinheiro'))

    name = models.CharField(max_length=255, blank=False, null=False)
    cpf = models.CharField(max_length=11, blank=False, null=False)
    email = models.CharField(max_length=255, blank=False, null=False)
    password = models.CharField(max_length=50, blank=False, null=False)
    profission = models.CharField(choices=profissoes, blank=False, null=False)


class PendingRegistration(models.Model):
    """
    Solicitação de cadastro aguardando aprovação do fiscal.
    - Usuário preenche form convencional (email, senha, nome, profissão)
    - Salva aqui com status='pendente' + hash da senha
    - Fiscal aprova → cria User ativo; Rejeita → marca rejeitado com motivo
    - Expira automaticamente após RU_REGISTRATION_EXPIRY_DAYS
    """

    class Status(models.TextChoices):
        PENDENTE = 'pendente', _('Pendente')
        APROVADO = 'aprovado', _('Aprovado')
        REJEITADO = 'rejeitado', _('Rejeitado')
        EXPIRADO = 'expirado', _('Expirado')

    class Profissao(models.TextChoices):
        NUTRICIONISTA_FISCAL = 'nutricionista_fiscal', _('Nutricionista - Fiscalização')
        NUTRICIONISTA_OPERACIONAL = 'nutricionista_operacional', _('Nutricionista - Operacional/Cardápios')
        CHEFE_COZINHA = 'chefe_cozinha', _('Chefe de Cozinha')
        COZINHEIRO = 'cozinheiro', _('Cozinheiro')
        AUXILIAR_COZINHA = 'auxiliar_cozinha', _('Auxiliar de Cozinha')
        GESTOR_RU = 'gestor_ru', _('Gestor do RU')
        OUTRO = 'outro', _('Outro')

    # --- Dados do solicitante ---
    email = models.EmailField(_('E-mail'), max_length=254)
    full_name = models.CharField(_('Nome completo'), max_length=150)
    profissao = models.CharField(
        _('Profissão'), max_length=30, choices=Profissao.choices,
        default=Profissao.OUTRO
    )
    # Senha já hasheada (make_password) — NÃO guarde senha em texto puro!
    password_hash = models.CharField(_('Hash da senha'), max_length=128)

    # --- Controle do fluxo ---
    token = models.UUIDField(
        _('Token único'), default=uuid.uuid4, unique=True, editable=False,
        help_text=_('Link de aprovação: /gestao/aprovar/<token>/')
    )
    status = models.CharField(
        _('Status'), max_length=12, choices=Status.choices,
        default=Status.PENDENTE, db_index=True
    )
    created_at = models.DateTimeField(_('Criado em'), auto_now_add=True, db_index=True)
    expires_at = models.DateTimeField(_('Expira em'), db_index=True)

    # --- Decisão do fiscal (preenchido na aprovação/rejeição) ---
    decided_at = models.DateTimeField(_('Decidido em'), null=True, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('Decidido por'),
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='approved_registrations',
        limit_choices_to={'username': settings.RU_FISCAL_USERNAME}
    )
    rejection_reason = models.TextField(_('Motivo da rejeição'), blank=True)

    # --- Dados auxiliares (para recriar user se aprovado) ---
    form_data = models.JSONField(_('Dados do formulário'), default=dict, blank=True)

    class Meta:
        db_table = 'usuarios_pending_registration'
        verbose_name = _('Cadastro Pendente')
        verbose_name_plural = _('Cadastros Pendentes')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'expires_at'], name='pendente_expira_idx'),
        ]

    def __str__(self):
        return f"{self.full_name} ({self.email}) — {self.get_status_display()}"

    def save(self, *args, **kwargs):
        # Define expiração automática se não informada
        if not self.expires_at:
            from django.conf import settings
            dias = getattr(settings, 'RU_REGISTRATION_EXPIRY_DAYS', 7)
            self.expires_at = timezone.now() + timezone.timedelta(days=dias)
        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        return timezone.now() > self.expires_at

    @property
    def can_be_decided(self):
        return self.status == self.Status.PENDENTE and not self.is_expired

    def approve(self, fiscal_user):
        """Aprova: ativa User existente (criado no signup) no grupo EquipeRU e marca como aprovado."""
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Group
        from django.db import transaction

        User = get_user_model()

        with transaction.atomic():
            # Busca o user inativo criado durante o signup
            try:
                user = User.objects.get(email__iexact=self.email, is_active=False)
            except User.DoesNotExist:
                # Fallback: cria novo se não existir (caso edge)
                user = User.objects.create_user(
                    username=self.email,
                    email=self.email,
                    password=None,
                    first_name=self.full_name.split()[0] if self.full_name else '',
                    last_name=' '.join(self.full_name.split()[1:]) if len(self.full_name.split()) > 1 else '',
                    is_active=True,
                    is_staff=True,
                )
            else:
                # Ativa o user existente
                user.is_active = True
                user.is_staff = True  # equipe RU acessa /gestao/
                user.first_name = self.full_name.split()[0] if self.full_name else ''
                user.last_name = ' '.join(self.full_name.split()[1:]) if len(self.full_name.split()) > 1 else ''

            # Define o hash da senha que o usuário escolheu
            user.password = self.password_hash
            user.save(update_fields=['password', 'is_active', 'is_staff', 'first_name', 'last_name'])

            # Adiciona ao grupo operacional
            grupo, _ = Group.objects.get_or_create(name='EquipeRU')
            user.groups.add(grupo)

            # Atualiza pendente
            self.status = self.Status.APROVADO
            self.decided_at = timezone.now()
            self.decided_by = fiscal_user
            self.save(update_fields=['status', 'decided_at', 'decided_by'])

            return user

    def reject(self, fiscal_user, reason):
        """Rejeita: marca como rejeitado com motivo obrigatório."""
        if not reason.strip():
            raise ValueError('Motivo da rejeição é obrigatório.')
        self.status = self.Status.REJEITADO
        self.decided_at = timezone.now()
        self.decided_by = fiscal_user
        self.rejection_reason = reason.strip()
        self.save(update_fields=['status', 'decided_at', 'decided_by', 'rejection_reason'])