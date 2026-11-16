from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from .models import PendingRegistration

class PendingRegistrationForm(forms.Form):
    """
    Form usado no signup convencional (templates/account/signup.html).
    - Form puro (não ModelForm) compatível com allauth
    - Adiciona validações de senha (confirmação, força)
    - Não salva User — o adapter cria PendingRegistration + User inativo
    """
    email = forms.EmailField(
        label='E-mail institucional ou pessoal',
        widget=forms.EmailInput(attrs={
            'class': 'w-full px-4 py-3 rounded-lg border border-gray-300 dark:border-gray-600 '
                     'bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100 '
                     'focus:ring-2 focus:ring-primary-500 focus:border-transparent transition',
            'placeholder': 'seu@email.com',
            'autocomplete': 'email',
        }),
    )
    full_name = forms.CharField(
        label='Nome completo',
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 rounded-lg border border-gray-300 dark:border-gray-600 '
                     'bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100 '
                     'focus:ring-2 focus:ring-primary-500 focus:border-transparent transition',
            'placeholder': 'Nome completo',
            'autocomplete': 'name',
        }),
    )
    profissao = forms.ChoiceField(
        label='Profissão / Função no RU',
        choices=PendingRegistration.Profissao.choices,
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-3 rounded-lg border border-gray-300 dark:border-gray-600 '
                     'bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100 '
                     'focus:ring-2 focus:ring-primary-500 focus:border-transparent transition',
        }),
        help_text='Selecione sua função. Isso ajuda o fiscal a identificar seu papel.',
    )
    password1 = forms.CharField(
        label='Senha',
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-3 rounded-lg border border-gray-300 dark:border-gray-600 '
                     'bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100 '
                     'focus:ring-2 focus:ring-primary-500 focus:border-transparent transition',
            'placeholder': 'Crie uma senha forte',
            'autocomplete': 'new-password',
        }),
        help_text='Mínimo 8 caracteres, com maiúscula, minúscula e número.'
    )
    password2 = forms.CharField(
        label='Confirmar senha',
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-3 rounded-lg border border-gray-300 dark:border-gray-600 '
                     'bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100 '
                     'focus:ring-2 focus:ring-primary-500 focus:border-transparent transition',
            'placeholder': 'Repita a senha',
            'autocomplete': 'new-password',
        }),
        strip=False,
    )

    # Para compatibilidade com allauth
    _signup_fields = ['email', 'password1', 'password2', 'full_name', 'profissao']
    by_passkey = False

    def clean_email(self):
        email = self.cleaned_data['email'].lower().strip()
        # Bloqueia domínios de alunos (eles usam Google OAuth)
        if email.endswith('@alunos.ufersa.edu.br'):
            raise forms.ValidationError(
                'Estudantes devem usar "Entrar com Google" (email @alunos.ufersa.edu.br).'
            )
        # Verifica se já existe user ativo com este email
        User = get_user_model()
        if User.objects.filter(email__iexact=email, is_active=True).exists():
            raise forms.ValidationError('Já existe uma conta ativa com este e-mail.')
        # Verifica se já há pendente para este email
        if PendingRegistration.objects.filter(
            email__iexact=email, status=PendingRegistration.Status.PENDENTE
        ).exclude(pk=self.instance.pk if hasattr(self, 'instance') and self.instance.pk else None).exists():
            raise forms.ValidationError('Já existe uma solicitação pendente para este e-mail.')
        return email

    def clean_password1(self):
        password = self.cleaned_data.get('password1')
        if password:
            # Validação básica de força
            if len(password) < 8:
                raise forms.ValidationError('A senha deve ter pelo menos 8 caracteres.')
            if not any(c.isupper() for c in password):
                raise forms.ValidationError('A senha deve conter pelo menos uma letra maiúscula.')
            if not any(c.islower() for c in password):
                raise forms.ValidationError('A senha deve conter pelo menos uma letra minúscula.')
            if not any(c.isdigit() for c in password):
                raise forms.ValidationError('A senha deve conter pelo menos um número.')
        return password

    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError('As senhas não conferem.')
        return password2

    # Métodos exigidos pelo allauth
    def signup(self, request, user):
        """Método exigido pelo allauth — não faz nada, adapter controla o fluxo."""
        pass

    def try_save(self, request):
        """Método exigido pelo allauth SignupView.form_valid()."""
        from allauth.account.internal import flows
        from allauth.account.adapter import get_adapter
        from allauth.account.models import EmailAddress
        from allauth.account.utils import setup_user_email

        if getattr(self, 'account_already_exists', False):
            email = self.cleaned_data.get('email')
            phone = None
            resp = flows.signup.prevent_enumeration(request, email=email, phone=phone)
            return None, resp

        adapter = get_adapter()
        user = adapter.new_user(request)
        saved_user = adapter.save_user(request, user, self)
        if saved_user is not None:
            user = saved_user
        self.custom_signup(request, user)
        setup_user_email(request, user, [EmailAddress(email=user.email)] if user.email else [])
        return user, None

    def custom_signup(self, request, user):
        self.signup(request, user)

    def save(self, commit=True):
        """
        Compatibilidade: não usado no fluxo allauth (adapter.save_user cria o PendingRegistration).
        Mantido para compatibilidade se chamado diretamente.
        """
        # Cria PendingRegistration com hash da senha
        instance = PendingRegistration(
            email=self.cleaned_data['email'],
            full_name=self.cleaned_data['full_name'],
            profissao=self.cleaned_data['profissao'],
            password_hash=make_password(self.cleaned_data['password1']),
            form_data={
                'email': self.cleaned_data['email'],
                'full_name': self.cleaned_data['full_name'],
                'profissao': self.cleaned_data['profissao'],
            }
        )
        if commit:
            instance.save()
        return instance


