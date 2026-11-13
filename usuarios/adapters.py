from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.account.adapter import DefaultAccountAdapter
from allauth.exceptions import ImmediateHttpResponse
from django.shortcuts import redirect
from django.contrib import messages
from django.urls import reverse


class UFERSASocialAccountAdapter(DefaultSocialAccountAdapter):
    """
    Permite login social APENAS para emails @alunos.ufersa.edu.br
    Usuários criados via social login são ALUNOS (is_staff=False)
    """

    # Domínios permitidos para alunos
    DOMINIOS_PERMITIDOS = [
        'alunos.ufersa.edu.br',
        # Adicione outros se necessário: 'ufersa.edu.br', 'docentes.ufersa.edu.br'
    ]

    def is_open_for_signup(self, request, sociallogin):
        """
        Chamado ANTES de criar o usuário.
        Retorna True = permite, False = bloqueia.
        """
        email = self._extrair_email(sociallogin)

        if not email:
            return False  # Sem email = bloqueia

        if not self._email_permitido(email):
            # Adiciona mensagem de erro amigável
            messages.error(
                request,
                f'Acesso restrito: apenas emails institucionais @alunos.ufersa.edu.br '
                f'são permitidos. Seu email: {email}'
            )
            return False

        return True  # Email válido = permite

    def pre_social_login(self, request, sociallogin):
        """
        Chamado APÓS autenticação no Google, ANTES de logar/criar usuário.
        Útil para conectar conta social a usuário existente.
        """
        email = self._extrair_email(sociallogin)

        if not self._email_permitido(email):
            raise ImmediateHttpResponse(
                redirect(f'{reverse("account_login")}?erro=email_invalido')
            )

        # Conecta conta social a usuário existente (se já tiver cadastro local)
        self._conectar_usuario_existente(request, sociallogin, email)

    def _extrair_email(self, sociallogin):
        """Extrai email do sociallogin (funciona para Google e outros)"""
        # extra_data vem do provider (Google)
        email = sociallogin.account.extra_data.get('email')

        # Fallback: EmailAddress verificado
        if not email:
            from allauth.account.models import EmailAddress
            email_addr = EmailAddress.objects.filter(
                user=sociallogin.user, verified=True
            ).first()
            if email_addr:
                email = email_addr.email

        return email.lower() if email else None

    def _email_permitido(self, email):
        """Verifica se email termina com domínio permitido"""
        if not email:
            return False
        return any(email.endswith(f'@{dominio}') for dominio in self.DOMINIOS_PERMITIDOS)

    def _conectar_usuario_existente(self, request, sociallogin, email):
        """
        Se aluno já tem cadastro local (raro), conecta a conta social.
        Evita duplicatas.
        """
        from django.contrib.auth import get_user_model
        User = get_user_model()

        try:
            user = User.objects.get(email__iexact=email)
            # Conecta a conta social a este usuário
            sociallogin.connect(request, user)
        except User.DoesNotExist:
            pass  # Usuário novo, será criado normalmente

    def save_user(self, request, sociallogin, form=None):
        """
        Personaliza criação do usuário aluno.
        Define is_staff=False, username único, etc.
        """
        user = super().save_user(request, sociallogin, form)

        # Garante configurações de ALUNO (não staff)
        user.is_staff = False
        user.is_superuser = False

        # Gera username único baseado no email
        if not user.username:
            base_username = user.email.split('@')[0]
            username = base_username
            counter = 1
            while User.objects.filter(username=username).exists():
                username = f"{base_username}{counter}"
                counter += 1
            user.username = username

        user.save()
        return user


class UFERSAAccountAdapter(DefaultAccountAdapter):
    """
    Adapter para autenticação LOCAL (email/senha tradicional).
    Usuários criados via signup local são EQUIPE RU (is_staff=True).
    """

    def save_user(self, request, user, form, commit=True):
        """
        Personaliza criação do usuário via cadastro local.
        Define is_staff=True para equipe do RU.
        """
        user = super().save_user(request, user, form, commit=False)

        # Garante configurações de EQUIPE RU (staff)
        user.is_staff = True
        user.is_superuser = False  # Apenas superuser manual no admin

        if commit:
            user.save()
        return user

    def is_open_for_signup(self, request):
        """
        Permite cadastro local (equipe RU).
        Pode restringir se necessário no futuro.
        """
        return True