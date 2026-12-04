from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.exceptions import ImmediateHttpResponse
from django.contrib.auth.models import Group
from django.contrib.auth import get_user_model
from django.shortcuts import redirect
from django.contrib import messages
from django.urls import reverse
from django.conf import settings


class UFERSAAccountAdapter(DefaultAccountAdapter):
    """
    Adapter para cadastro CONVENCIONAL (email/senha).
    Intercepta o save_user: cria PendingRegistration + salva User INATIVO (para allauth criar EmailAddress).
    O user só fica ativo após aprovação do fiscal.
    """

    def is_open_for_signup(self, request):
        # Cadastro convencional sempre aberto (vai para aprovação)
        return True

    def save_user(self, request, user, form, commit=True):
        """
        O allauth chama isto após validar o form.
        - user: instância User (pode ser commit=False)
        - form: nosso PendingRegistrationForm (cleaned_data pronto)

        Estratégia:
        1. Cria PendingRegistration com hash da senha
        2. Salva User INATIVO (is_active=False) para allauth poder criar EmailAddress
        3. Envia email para o fiscal
        4. User só será ativado quando fiscal aprovar
        """
        # Extrai dados do form (já validado)
        email = form.cleaned_data['email'].lower().strip()
        full_name = form.cleaned_data['full_name'].strip()
        profissao = form.cleaned_data['profissao']

        # Cria PendingRegistration com hash da senha
        from .models import PendingRegistration
        from django.contrib.auth.hashers import make_password

        pending = PendingRegistration.objects.create(
            email=email,
            full_name=full_name,
            profissao=profissao,
            password_hash=make_password(form.cleaned_data['password1']),
            form_data={
                'email': email,
                'full_name': full_name,
                'profissao': profissao,
            }
        )

        # Envia email para o fiscal (assíncrono ideal, síncrono por simplicidade)
        self._notify_fiscal(pending, request)

        # Salva dados na sessão para mostrar na página /accounts/inactive/
        # Armazena strings já formatadas para o template (evita problema do filtro date com string ISO)
        request.session['pending_registration_email'] = email
        request.session['pending_registration_date'] = pending.created_at.strftime('%d/%m/%Y %H:%M')
        request.session['pending_registration_expiry'] = pending.expires_at.strftime('%d/%m/%Y %H:%M')

        # Verifica se já existe User inativo com este email (cadastro anterior rejeitado/expirado)
        # Reutiliza para evitar UNIQUE constraint failed em username
        User = get_user_model()
        existing_user = User.objects.filter(email__iexact=email, is_active=False).first()

        if existing_user:
            # Reutiliza o user inativo existente
            user = existing_user
            user.first_name = full_name.split()[0] if full_name else ''
            user.last_name = ' '.join(full_name.split()[1:]) if len(full_name.split()) > 1 else ''
            user.is_active = False
            user.is_staff = False
            user.set_unusable_password()
        else:
            # Configura novo user INATIVO (para allauth criar EmailAddress)
            user.email = email
            user.username = email
            user.first_name = full_name.split()[0] if full_name else ''
            user.last_name = ' '.join(full_name.split()[1:]) if len(full_name.split()) > 1 else ''
            user.is_active = False  # IMPORTANTE: inativo até aprovação do fiscal
            user.is_staff = False
            user.set_unusable_password()  # senha real está no PendingRegistration

        if commit:
            user.save()

        return user

    def _notify_fiscal(self, pending, request):
        """Envia email de notificação para o fiscal."""
        from .utils import send_pending_registration_email
        try:
            send_pending_registration_email(pending, request)
        except Exception:
            # Log mas não quebra o fluxo do usuário
            import logging
            logger = logging.getLogger(__name__)
            logger.exception('Falha ao enviar email de notificação para fiscal')

    def get_login_redirect_url(self, request):
        """Redireciona por tipo de usuário após login."""
        if request.user.is_staff or request.user.is_superuser:
            return reverse('gestao_ru:home')
        return reverse('alunos:home')


class UFERSASocialAccountAdapter(DefaultSocialAccountAdapter):
    """
    Adapter para cadastro SOCIAL (Google OAuth).
    APENAS @alunos.ufersa.edu.br — cria User ativo direto no grupo AlunosRU.
    """

    # Domínios permitidos para alunos
    DOMINIOS_PERMITIDOS = [
        'alunos.ufersa.edu.br',
    ]

    def is_open_for_signup(self, request, sociallogin):
        email = self._extrair_email(sociallogin)

        if not email:
            return False

        if not self._email_permitido(email):
            messages.error(
                request,
                f'Acesso restrito: apenas emails institucionais @alunos.ufersa.edu.br '
                f'são permitidos. Seu email: {email}'
            )
            return False

        return True

    def pre_social_login(self, request, sociallogin):
        email = self._extrair_email(sociallogin)

        if not self._email_permitido(email):
            raise ImmediateHttpResponse(
                redirect(f'{reverse("account_login")}?erro=email_invalido')
            )

        # Conecta conta social a usuário existente (se já tiver cadastro local)
        self._conectar_usuario_existente(request, sociallogin, email)

    def _extrair_email(self, sociallogin):
        """Extrai email do sociallogin (funciona para Google e outros)"""
        email = sociallogin.account.extra_data.get('email')

        if not email:
            from allauth.account.models import EmailAddress
            email_addr = EmailAddress.objects.filter(
                user=sociallogin.user, verified=True
            ).first()
            if email_addr:
                email = email_addr.email

        return email.strip().lower() if email else None

    def _email_permitido(self, email):
        """Verifica se email termina com domínio permitido"""
        if not email:
            return False
        email = email.strip().lower()
        return any(email.endswith(f'@{dominio}') for dominio in self.DOMINIOS_PERMITIDOS)

    def _conectar_usuario_existente(self, request, sociallogin, email):
        """Se aluno já tem cadastro local, conecta a conta social."""
        try:
            user = get_user_model().objects.get(email__iexact=email)
            sociallogin.connect(request, user)
        except get_user_model().DoesNotExist:
            pass

    def save_user(self, request, sociallogin, form=None):
        user = super().save_user(request, sociallogin, form)
        # Configura aluno: ativo, não staff, grupo read-only
        user.is_active = True
        user.is_staff = False
        user.is_superuser = False
        user.username = user.email

        grupo, _ = Group.objects.get_or_create(name='AlunosRU')
        user.groups.add(grupo)
        user.save(update_fields=['is_active', 'is_staff', 'is_superuser', 'username'])
        return user