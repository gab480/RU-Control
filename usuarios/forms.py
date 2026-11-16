from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from .models import Funcionario, PendingRegistration


class FuncionarioForm(forms.ModelForm):
    class Meta:
        model = Funcionario
        fields = ["name", "cpf", "email", "password", "profission"]


class PendingRegistrationForm(forms.ModelForm):
    """
    Form usado no signup convencional (templates/account/signup.html).
    - Herda de ModelForm para PendingRegistration
    - Adiciona validações de senha (confirmação, força)
    - Não salva User — salva PendingRegistration com hash da senha
    """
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

    class Meta:
        model = PendingRegistration
        fields = ['email', 'full_name', 'profissao']
        widgets = {
            'email': forms.EmailInput(attrs={
                'class': 'w-full px-4 py-3 rounded-lg border border-gray-300 dark:border-gray-600 '
                         'bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100 '
                         'focus:ring-2 focus:ring-primary-500 focus:border-transparent transition',
                'placeholder': 'seu@email.com',
                'autocomplete': 'email',
            }),
            'full_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-lg border border-gray-300 dark:border-gray-600 '
                         'bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100 '
                         'focus:ring-2 focus:ring-primary-500 focus:border-transparent transition',
                'placeholder': 'Nome completo',
                'autocomplete': 'name',
            }),
            'profissao': forms.Select(attrs={
                'class': 'w-full px-4 py-3 rounded-lg border border-gray-300 dark:border-gray-600 '
                         'bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100 '
                         'focus:ring-2 focus:ring-primary-500 focus:border-transparent transition',
            }),
        }
        labels = {
            'email': 'E-mail institucional ou pessoal',
            'full_name': 'Nome completo',
            'profissao': 'Profissão / Função no RU',
        }
        help_texts = {
            'profissao': 'Selecione sua função. Isso ajuda o fiscal a identificar seu papel.',
        }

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
        ).exclude(pk=self.instance.pk if self.instance.pk else None).exists():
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

    def save(self, commit=True):
        """
        Salva PendingRegistration com hash da senha.
        NÃO cria User — isso acontece só na aprovação.
        """
        instance = super().save(commit=False)
        instance.password_hash = make_password(self.cleaned_data['password1'])
        # Guarda dados extras para auditoria/recriação
        instance.form_data = {
            'email': self.cleaned_data['email'],
            'full_name': self.cleaned_data['full_name'],
            'profissao': self.cleaned_data['profissao'],
        }
        if commit:
            instance.save()
        return instance

    def signup(self, request, user):
        """
        Método exigido pelo allauth para forms de signup customizados.
        Como nós criamos o PendingRegistration no adapter (save_user),
        este método não precisa fazer nada — o user não é salvo.
        """
        # Não faz nada — o fluxo é controlado pelo adapter
        pass