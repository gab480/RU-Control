"""
Utilitários para envio de emails do sistema de aprovação de cadastros.
"""
import logging
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse

logger = logging.getLogger(__name__)


def get_fiscal_user():
    """Retorna o usuário fiscal configurado no settings."""
    from django.contrib.auth import get_user_model
    User = get_user_model()
    try:
        return User.objects.get(username=settings.RU_FISCAL_USERNAME)
    except User.DoesNotExist:
        logger.warning(f'Usuário fiscal "{settings.RU_FISCAL_USERNAME}" não encontrado.')
        return None


def get_fiscal_email():
    """Retorna o email do fiscal (do settings ou do user)."""
    # Se configurado no settings, usa ele
    if hasattr(settings, 'RU_FISCAL_EMAIL') and settings.RU_FISCAL_EMAIL:
        return settings.RU_FISCAL_EMAIL

    # Senão pega do user fiscal
    fiscal = get_fiscal_user()
    if fiscal and fiscal.email:
        return fiscal.email

    return None


def send_pending_registration_email(pending, request=None):
    """
    Envia email para o fiscal notificando nova solicitação pendente.
    """
    fiscal_email = get_fiscal_email()
    if not fiscal_email:
        logger.warning('Email do fiscal não configurado. Pulando notificação.')
        return False

    # Gera URL de aprovação
    approve_url = None
    if request:
        approve_url = request.build_absolute_uri(
            reverse('gestao_ru:aprovacao_detail', kwargs={'token': pending.token})
        )
    else:
        # Fallback sem request (ex: testes)
        from django.contrib.sites.models import Site
        domain = Site.objects.get_current().domain
        protocol = 'https' if not settings.DEBUG else 'http'
        approve_url = f'{protocol}://{domain}{reverse("gestao_ru:aprovacao_detail", kwargs={"token": pending.token})}'

    context = {
        'pending': pending,
        'approve_url': approve_url,
        'expiry_days': getattr(settings, 'RU_REGISTRATION_EXPIRY_DAYS', 7),
        'site_name': 'RU Control',
    }

    subject = f'[RU Control] Nova solicitação de acesso: {pending.full_name} — {pending.get_profissao_display()}'

    # Renderiza templates
    text_content = render_to_string('emails/pending_registration_notify.txt', context)
    html_content = render_to_string('emails/pending_registration_notify.html', context)

    try:
        send_mail(
            subject=subject,
            message=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else None,
            recipient_list=[fiscal_email],
            html_message=html_content,
            fail_silently=False,
        )
        logger.info(f'Email de notificação enviado para {fiscal_email} (pending: {pending.token})')
        return True
    except Exception as e:
        logger.exception(f'Falha ao enviar email para fiscal: {e}')
        return False


def send_approval_email(pending, user, request=None):
    """
    Envia email para o usuário informando que sua solicitação foi aprovada.
    """
    if not pending.email:
        return False

    login_url = None
    if request:
        login_url = request.build_absolute_uri(reverse('account_login'))
    else:
        from django.contrib.sites.models import Site
        domain = Site.objects.get_current().domain
        protocol = 'https' if not settings.DEBUG else 'http'
        login_url = f'{protocol}://{domain}{reverse("account_login")}'

    context = {
        'pending': pending,
        'user': user,
        'login_url': login_url,
        'site_name': 'RU Control',
    }

    subject = '[RU Control] Sua solicitação de acesso foi APROVADA!'

    text_content = render_to_string('emails/registration_approved.txt', context)
    html_content = render_to_string('emails/registration_approved.html', context)

    try:
        send_mail(
            subject=subject,
            message=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else None,
            recipient_list=[pending.email],
            html_message=html_content,
            fail_silently=False,
        )
        logger.info(f'Email de aprovação enviado para {pending.email}')
        return True
    except Exception as e:
        logger.exception(f'Falha ao enviar email de aprovação: {e}')
        return False


def send_rejection_email(pending, request=None):
    """
    Envia email para o usuário informando que sua solicitação foi rejeitada.
    """
    if not pending.email:
        return False

    context = {
        'pending': pending,
        'site_name': 'RU Control',
    }

    subject = '[RU Control] Sua solicitação de acesso não foi aprovada'

    text_content = render_to_string('emails/registration_rejected.txt', context)
    html_content = render_to_string('emails/registration_rejected.html', context)

    try:
        send_mail(
            subject=subject,
            message=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else None,
            recipient_list=[pending.email],
            html_message=html_content,
            fail_silently=False,
        )
        logger.info(f'Email de rejeição enviado para {pending.email}')
        return True
    except Exception as e:
        logger.exception(f'Falha ao enviar email de rejeição: {e}')
        return False


def send_novo_comprovante_notify(comprovante):
    """
    Envia email para a equipe fiscal notificando novo comprovante PIX.
    Fire-and-forget: falha silenciosamente para não travar o upload do aluno.
    """
    fiscal_email = get_fiscal_email()
    if not fiscal_email:
        logger.warning('Email do fiscal não configurado. Pulando notificação de novo comprovante PIX.')
        return False

    # Determinar valor baseado no tipo de refeição
    valor = 'R$ 2,50' if comprovante.tipo_refeicao == 'almoco' else 'R$ 2,00'

    # URL do admin para o comprovante
    from django.contrib.sites.models import Site
    from django.urls import reverse
    domain = Site.objects.get_current().domain
    protocol = 'https' if not settings.DEBUG else 'http'
    admin_url = f'{protocol}://{domain}{reverse("admin:alunos_comprovantepix_change", args=[comprovante.pk])}'

    context = {
        'comprovante': comprovante,
        'valor': valor,
        'admin_url': admin_url,
        'site_name': 'RU Control',
    }

    subject = f'[RU Control] Novo comprovante PIX: {comprovante.aluno.get_full_name() or comprovante.aluno.username} — {comprovante.get_tipo_refeicao_display()}'

    text_content = render_to_string('emails/novo_comprovante_pix_notify.txt', context)
    html_content = render_to_string('emails/novo_comprovante_pix_notify.html', context)

    try:
        send_mail(
            subject=subject,
            message=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else None,
            recipient_list=[fiscal_email],
            html_message=html_content,
            fail_silently=True,  # Fire-and-forget: não quebrar fluxo do aluno
        )
        logger.info(f'Email de novo comprovante PIX enviado para {fiscal_email} (comprovante: {comprovante.pk})')
        return True
    except Exception as e:
        logger.exception(f'Falha ao enviar email de novo comprovante PIX: {e}')
        return False