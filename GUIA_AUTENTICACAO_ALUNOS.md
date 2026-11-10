# Guia de Implementação: Autenticação Diferenciada (Equipe RU vs Alunos)

> **Objetivo**: Separar acessos por tipo de usuário usando django-allauth
> - **Equipe RU**: Login com email/usuário + senha (credenciais locais)
> - **Alunos**: Login social (Google) apenas com email `@alunos.ufersa.edu.br`

---

## 📋 Visão Geral da Arquitetura

```
┌─────────────────────────────────────────────────────────────────┐
│                        DJANGO-ALLAUTH                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   ┌──────────────────┐         ┌──────────────────────────┐   │
│   │   EQUIPE RU      │         │        ALUNOS            │   │
│   │  (Staff Local)   │         │   (Social - Google)      │   │
│   ├──────────────────┤         ├──────────────────────────┤   │
│   │ • Username/Email │         │ • Google OAuth2          │   │
│   │ • Senha local    │         │ • Email @alunos.ufersa   │   │
│   │ • is_staff=True  │         │ • is_staff=False         │   │
│   │ • Acesso: /gestao/*     │   │ • Acesso: /aluno/*       │   │
│   └──────────────────┘         └──────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🎯 Conceitos Fundamentais (Para Leigos)

### O que é django-allauth?
É uma biblioteca Django que gerencia **autenticação completa**:
- Cadastro, login, logout, recuperação de senha
- **Social login** (Google, GitHub, Microsoft, etc.)
- Verificação de email
- Gerenciamento de contas

### O que é OAuth2 / Social Login?
O usuário clica em "Entrar com Google" → Google confirma a identidade → Google devolve o email → Django cria/loga o usuário automaticamente. **Nenhuma senha fica no seu banco.**

### Diferença: `User` vs `SocialAccount`
| Conceito | Explicação Simples |
|----------|-------------------|
| `User` (Django) | A pessoa no seu sistema (tem id, username, email, is_staff, senha hash) |
| `SocialAccount` (allauth) | O vínculo "este User entrou via Google" (guarda provider, uid, token, extra_data) |
| `EmailAddress` (allauth) | Emails verificados do usuário (pode ter vários, um é `primary`) |

---

## 🔧 Passo a Passo da Implementação

### 1. Configuração Básica do allauth (settings.py)

```python
# settings.py
INSTALLED_APPS = [
    # ... seus apps
    'django.contrib.sites',          # OBRIGATÓRIO para allauth
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',  # Provider Google
]

SITE_ID = 1  # OBRIGATÓRIO

# URLs de redirecionamento após login/logout
LOGIN_REDIRECT_URL = '/'           # Para onde vai após login bem-sucedido
LOGOUT_REDIRECT_URL = '/'          # Para onde vai após logout
ACCOUNT_LOGOUT_ON_GET = True       # Permite logout via GET (opcional)

# Configurações de conta (Equipe RU)
ACCOUNT_AUTHENTICATION_METHOD = 'username_email'  # Login com user OU email
ACCOUNT_EMAIL_REQUIRED = True
ACCOUNT_EMAIL_VERIFICATION = 'mandatory'  # Exige verificação de email
ACCOUNT_USERNAME_REQUIRED = True
ACCOUNT_UNIQUE_EMAIL = True

# Configurações sociais (Alunos)
SOCIALACCOUNT_AUTO_SIGNUP = True           # Cria usuário automaticamente
SOCIALACCOUNT_EMAIL_VERIFICATION = 'none'  # Google já verificou
SOCIALACCOUNT_STORE_TOKENS = True          # Guarda tokens (opcional)

# Provider Google
SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'SCOPE': ['profile', 'email'],
        'AUTH_PARAMS': {'access_type': 'online'},
        'OAUTH_PKCE_ENABLED': True,
    }
}
```

### 2. Google Cloud Console - Credenciais OAuth2

**Você precisa criar no Google Cloud Console:**
1. Acesse: https://console.cloud.google.com/
2. Crie um projeto ou selecione existente
3. **APIs & Services** → **Credentials** → **Create Credentials** → **OAuth client ID**
4. **Application type**: Web application
5. **Authorized redirect URIs**: 
   - `http://localhost:8000/accounts/google/login/callback/` (desenvolvimento)
   - `https://seu-dominio.com/accounts/google/login/callback/` (produção)
6. Copie **Client ID** e **Client Secret**

**No Django Admin** (após `python manage.py migrate`):
- Acesse `/admin/socialaccount/socialapp/`
- **Add Social Application**:
  - Provider: Google
  - Name: "Google UFERSA"
  - Client ID: [do console]
  - Secret: [do console]
  - Sites: selecione seu site (example.com ou localhost)

---

### 3. O Coração da Validação: Adapter Personalizado

**Aqui está a mágica** — criar um `adapter.py` para **bloquear emails não-UFERSA no login social**:

```python
# gestao_ru/adapters.py
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.exceptions import ImmediateHttpResponse
from django.shortcuts import redirect
from django.contrib import messages
from django.urls import reverse

class UFERSASocialAccountAdapter(DefaultSocialAccountAdapter):
    """
    Permite login social APENAS para emails @alunos.ufersa.edu.br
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
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        user = super().save_user(request, sociallogin, form)
        
        # Garante configurações de aluno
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
```

**Registrar no settings.py:**
```python
# settings.py
SOCIALACCOUNT_ADAPTER = 'gestao_ru.adapters.UFERSASocialAccountAdapter'
```

---

### 4. Middleware de Proteção de Rotas (Separação de Acesso)

Crie um middleware que **redireciona baseado no tipo de usuário**:

```python
# gestao_ru/middleware.py
from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages

class UsuarioAcessoMiddleware:
    """
    Middleware para separar acessos:
    - /gestao/* → apenas is_staff=True (Equipe RU)
    - /aluno/* → apenas is_staff=False (Alunos)
    - /accounts/* → livre (login, logout, cadastro)
    """
    
    # Rotas que NÃO precisam de verificação
    ROTAS_LIVRES = [
        '/accounts/',      # allauth (login, logout, social)
        '/admin/',         # Django admin
        '/static/',        # Arquivos estáticos
        '/media/',         # Uploads
        '/health/',        # Health checks
    ]
    
    # Prefixos protegidos
    GESTAO_PREFIX = '/gestao/'
    ALUNO_PREFIX = '/aluno/'
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Ignora rotas livres
        if any(request.path.startswith(r) for r in self.ROTAS_LIVRES):
            return self.get_response(request)
        
        # Usuário não autenticado → redireciona para login
        if not request.user.is_authenticated:
            login_url = reverse('account_login')
            return redirect(f'{login_url}?next={request.path}')
        
        # Verifica acesso às áreas
        if request.path.startswith(self.GESTAO_PREFIX):
            return self._verificar_equipe_ru(request)
        
        if request.path.startswith(self.ALUNO_PREFIX):
            return self._verificar_aluno(request)
        
        # Outras rotas: permite (ex: home pública)
        return self.get_response(request)
    
    def _verificar_equipe_ru(self, request):
        """Apenas staff acessa /gestao/"""
        if request.user.is_staff or request.user.is_superuser:
            return self.get_response(request)
        
        # Aluno tentando acessar área da equipe
        messages.warning(
            request,
            'Área restrita à equipe do RU. '
            'Você será redirecionado para a área do aluno.'
        )
        return redirect(reverse('aluno_dashboard'))  # Crie essa view
    
    def _verificar_aluno(self, request):
        """Apenas não-staff acessa /aluno/"""
        if not request.user.is_staff and not request.user.is_superuser:
            return self.get_response(request)
        
        # Equipe tentando acessar área do aluno
        messages.info(
            request,
            'Você é da equipe do RU. Redirecionando para painel administrativo.'
        )
        return redirect(reverse('home'))  # Ou 'gestao_dashboard'
```

**Registrar no settings.py (ORDEN IMPORTA!):**
```python
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    
    # allauth middleware (DEVE vir após AuthenticationMiddleware)
    'allauth.account.middleware.AccountMiddleware',
    
    # SEU MIDDLEWARE PERSONALIZADO (por último)
    'gestao_ru.middleware.UsuarioAcessoMiddleware',
]
```

---

### 5. Views para Área do Aluno (`/aluno/`)

```python
# gestao_ru/views_aluno.py
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views import View
from gestao_ru.models import CardapioAlmoco, CardapioJantar, HorarioFuncionamento, ChavePix

@method_decorator(login_required, name='dispatch')
class AlunoDashboardView(View):
    """Página inicial do aluno - cards de acesso rápido"""
    
    def get(self, request):
        # Verificação extra (middleware já faz, mas garantia)
        if request.user.is_staff:
            return redirect('home')
        
        # Busca dados publicados mais recentes
        almoco = CardapioAlmoco.objects.filter(publicado=True).first()
        jantar = CardapioJantar.objects.filter(publicado=True).first()
        horarios = HorarioFuncionamento.objects.filter(publicado=True).order_by('dia_semana')
        pix = ChavePix.get_chave_ativa()
        
        context = {
            'almoco': almoco,
            'jantar': jantar,
            'horarios': horarios,
            'pix': pix,
        }
        return render(request, 'aluno/dashboard.html', context)


@method_decorator(login_required, name='dispatch')
class AlunoCardapioView(View):
    """Visualização de cardápio (read-only)"""
    
    def get(self, request, tipo):  # tipo = 'almoco' ou 'jantar'
        if request.user.is_staff:
            return redirect('home')
        
        if tipo == 'almoco':
            cardapio = CardapioAlmoco.objects.filter(publicado=True).first()
            template = 'aluno/cardapio_almoco.html'
            url_name = 'aluno_almoco'
        else:
            cardapio = CardapioJantar.objects.filter(publicado=True).first()
            template = 'aluno/cardapio_jantar.html'
            url_name = 'aluno_jantar'
        
        # Reutiliza lógica de parsing das views de gestão
        from gestao_ru.views import ler_planilha_almoco, ler_planilha_jantar
        
        dias = []
        if cardapio and cardapio.arquivo:
            try:
                if tipo == 'almoco':
                    dias = ler_planilha_almoco(cardapio.arquivo)
                else:
                    dias = ler_planilha_jantar(cardapio.arquivo)
            except Exception:
                pass  # Template trata lista vazia
        
        context = {
            'cardapio': cardapio,
            'dias': dias,
            'tipo': tipo,
            'url_name': url_name,
        }
        return render(request, template, context)
```

---

### 6. URLs da Área do Aluno

```python
# gestao_ru/urls_aluno.py
from django.urls import path
from .views_aluno import AlunoDashboardView, AlunoCardapioView

urlpatterns = [
    path('', AlunoDashboardView.as_view(), name='aluno_dashboard'),
    path('almoco/', AlunoCardapioView.as_view(), {'tipo': 'almoco'}, name='aluno_almoco'),
    path('jantar/', AlunoCardapioView.as_view(), {'tipo': 'jantar'}, name='aluno_jantar'),
    # path('horarios/', ..., name='aluno_horarios'),
    # path('pix/', ..., name='aluno_pix'),
]
```

**No urls.py principal:**
```python
# ru_control/urls.py
from django.urls import path, include

urlpatterns = [
    # ... suas urls existentes
    path('gestao/', include('gestao_ru.urls')),      # Área da equipe
    path('aluno/', include('gestao_ru.urls_aluno')), # Área dos alunos
    path('accounts/', include('allauth.urls')),      # allauth (login, social, etc)
]
```

---

### 7. Templates da Área do Aluno

**Estrutura sugerida:**
```
templates/
├── aluno/
│   ├── base_aluno.html          # Base com nav do aluno
│   ├── dashboard.html           # Cards: Cardápio, Horários, PIX
│   ├── cardapio_almoco.html     # Tabela read-only (estilo lunch.html)
│   ├── cardapio_jantar.html     # Tabela read-only (estilo dinner.html)
│   └── componentes/
│       ├── card_cardapio.html   # Card resumo no dashboard
│       └── badge_status.html    # Badge aberto/fechado
└── accounts/                    # Templates allauth (customizados)
    ├── login.html
    ├── signup.html
    └── socialaccount/
        └── login.html           # Botão "Entrar com Google"
```

**Exemplo: `templates/accounts/socialaccount/login.html`**
```html
{% extends 'aluno/base_aluno.html' %}
{% load socialaccount %}

{% block content %}
<div class="max-w-md mx-auto mt-10 p-6 bg-white dark:bg-gray-800 rounded-xl shadow-lg">
    <h2 class="text-2xl font-bold text-center mb-6">Acesso do Aluno</h2>
    
    <p class="text-center text-gray-600 dark:text-gray-400 mb-6">
        Use seu email institucional <strong>@alunos.ufersa.edu.br</strong>
    </p>
    
    <a href="{% provider_login_url 'google' %}" 
       class="block w-full flex items-center justify-center gap-3 px-4 py-3 
              bg-white border border-gray-300 rounded-lg 
              hover:bg-gray-50 dark:bg-gray-700 dark:border-gray-600 dark:hover:bg-gray-600
              transition-colors">
        <svg class="w-5 h-5" viewBox="0 0 24 24">
            <!-- ícone Google SVG -->
            <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
            <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
            <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
            <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
        </svg>
        <span class="font-medium text-gray-700 dark:text-gray-200">
            Entrar com Google (@alunos.ufersa.edu.br)
        </span>
    </a>
    
    <p class="text-center text-sm text-gray-500 dark:text-gray-500 mt-4">
        <a href="{% url 'account_login' %}" class="text-primary-500 hover:underline">
            Sou da equipe do RU → Login com senha
        </a>
    </p>
</div>
{% endblock %}
```

---

### 8. Customização do User Model (Opcional, Mas Recomendado)

Se quiser campos extras (matrícula, curso, campus), **faça ANTES da primeira migração**:

```python
# usuarios/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models

class Funcionario(AbstractUser):
    """Equipe RU - herda tudo do User + campos extras"""
    MATRICULA_MAX = 20
    matricula = models.CharField(max_length=MATRICULA_MAX, unique=True, blank=True, null=True)
    cargo = models.CharField(max_length=100, blank=True)
    campus = models.CharField(max_length=100, default='Caraúbas')
    telefone = models.CharField(max_length=20, blank=True)
    
    class Meta:
        verbose_name = "Funcionário"
        verbose_name_plural = "Funcionários"
    
    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.cargo})"


class Aluno(AbstractUser):
    """Aluno - herda tudo do User + campos acadêmicos"""
    MATRICULA_MAX = 20
    matricula = models.CharField(max_length=MATRICULA_MAX, unique=True, blank=True, null=True)
    curso = models.CharField(max_length=100, blank=True)
    campus = models.CharField(max_length=100, default='Caraúbas')
    periodo = models.IntegerField(null=True, blank=True)
    
    class Meta:
        verbose_name = "Aluno"
        verbose_name_plural = "Alunos"
    
    def __str__(self):
        return f"{self.get_full_name() or self.username} - {self.curso}"
```

**settings.py:**
```python
AUTH_USER_MODEL = 'usuarios.Funcionario'  # Ou 'usuarios.Aluno' se preferir
# IMPORTANTE: Defina ANTES de rodar migrate inicial!
```

> ⚠️ **Nota**: Se já rodou migrações, mudar `AUTH_USER_MODEL` é complexo. Nesse caso, use **Profile** (OneToOne com User) ao invés de herdar.

---

### 9. Sinais para Preenchimento Automático (Opcional)

```python
# gestao_ru/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from allauth.socialaccount.models import SocialAccount
from django.contrib.auth import get_user_model

User = get_user_model()

@receiver(post_save, sender=SocialAccount)
def popular_dados_aluno(sender, instance, created, **kwargs):
    """
    Quando conta social é criada/conectada, preenche dados do Google.
    """
    if not created:
        return
    
    if instance.provider != 'google':
        return
    
    user = instance.user
    extra = instance.extra_data
    
    # Preenche nome se vazio
    if not user.first_name and extra.get('given_name'):
        user.first_name = extra['given_name']
    if not user.last_name and extra.get('family_name'):
        user.last_name = extra['family_name']
    
    # Foto do perfil (opcional)
    # user.avatar_url = extra.get('picture')
    
    user.save(update_fields=['first_name', 'last_name'])
```

**Registrar no apps.py:**
```python
# gestao_ru/apps.py
class GestaoRuConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'gestao_ru'
    
    def ready(self):
        import gestao_ru.signals  # noqa
```

---

### 10. Testes Manuais (Checklist)

| Cenário | Esperado |
|---------|----------|
| Equipe acessa `/gestao/` logado como staff | ✅ Acesso permitido |
| Equipe acessa `/aluno/` logado como staff | 🔄 Redireciona para `/gestao/` |
| Aluno acessa `/aluno/` logado via Google (@alunos.ufersa) | ✅ Acesso permitido |
| Aluno acessa `/gestao/` logado via Google | 🔄 Redireciona para `/aluno/` |
| Login Google com email @gmail.com | ❌ Bloqueado com mensagem |
| Login Google com email @alunos.ufersa.edu.br | ✅ Cria usuário, loga, redireciona |
| Usuário não logado acessa `/gestao/almoco/` | 🔄 Redireciona para login com `?next=` |
| Logout limpa sessão corretamente | ✅ Volta para home |

---

## 🛡️ Boas Práticas de Segurança

### 1. Variáveis de Ambiente (NUNCA hardcode secrets)
```python
# settings.py
import os

SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'APP': {
            'client_id': os.environ.get('GOOGLE_OAUTH_CLIENT_ID'),
            'secret': os.environ.get('GOOGLE_OAUTH_SECRET'),
        },
        # ...
    }
}
```

### 2. HTTPS Obrigatório em Produção
```python
# settings.py (produção)
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
```

### 3. Rate Limiting no Login (evita brute force)
```python
# settings.py
# pip install django-ratelimit
# Ou use django-allauth config:
ACCOUNT_LOGIN_ATTEMPTS_LIMIT = 5
ACCOUNT_LOGIN_ATTEMPTS_TIMEOUT = 300  # 5 min
```

### 4. Content Security Policy
```python
# settings.py
# pip install django-csp
MIDDLEWARE += ['csp.middleware.CSPMiddleware']
CSP_DEFAULT_SRC = ["'self'"]
CSP_SCRIPT_SRC = ["'self'", 'accounts.google.com', 'apis.google.com']
CSP_FRAME_SRC = ["'self'", 'accounts.google.com']
```

---

## 📁 Resumo dos Arquivos a Criar/Modificar

| Arquivo | Ação | Descrição |
|---------|------|-----------|
| `settings.py` | Modificar | Config allauth, providers, middleware, adapter |
| `gestao_ru/adapters.py` | **Criar** | Validação domínio @alunos.ufersa.edu.br |
| `gestao_ru/middleware.py` | **Criar** | Separação de rotas /gestao/ vs /aluno/ |
| `gestao_ru/views_aluno.py` | **Criar** | Views read-only para alunos |
| `gestao_ru/urls_aluno.py` | **Criar** | URLs da área do aluno |
| `ru_control/urls.py` | Modificar | Inclui urls_aluno + allauth |
| `templates/aluno/*.html` | **Criar** | Templates área do aluno |
| `templates/accounts/*.html` | **Criar** | Customização login social |
| `gestao_ru/signals.py` | **Criar** (opcional) | Preenche nome do Google |
| `gestao_ru/apps.py` | Modificar | Registra signals |

---

## 🚀 Ordem de Implementação Sugerida

1. **Configure allauth básico** (settings + migrate + admin SocialApp)
2. **Teste login Google** (qualquer email) → deve funcionar
3. **Crie `adapters.py`** → teste bloqueio email inválido
4. **Crie `middleware.py`** → teste separação /gestao/ vs /aluno/
5. **Crie views/urls/templates aluno** → teste fluxo completo
6. **Customize templates allauth** → UX final
7. **Configure variáveis de ambiente** → produção

---

## ❓ Perguntas Frequentes

### "O aluno pode acessar o Django Admin?"
**Não.** `is_staff=False` impede. O middleware também bloqueia `/admin/`.

### "E se o aluno já tem cadastro local (username/senha)?"
O adapter `_conectar_usuario_existente` conecta a conta social ao usuário existente pelo email. Ele loga com Google da próxima vez.

### "Posso permitir outros domínios (docentes, servidores)?"
Sim, adicione em `DOMINIOS_PERMITIDOS` no adapter. Crie grupos/permissões diferentes se precisar.

### "Como testar localmente sem HTTPS?"
Google permite `http://localhost` em **Authorized redirect URIs**. Para testar em celular na mesma rede, use `http://SEU_IP:8000`.

### "O que acontece se o aluno troca o email no Google?"
O `SocialAccount` fica dessincronizado. O allauth usa o `uid` (id único do Google), não o email, para identificar. O email no `User` pode ser atualizado via signal ou manualmente.

---

## 📚 Referências Oficiais

- **django-allauth docs**: https://docs.allauth.org/
- **SocialAccount Adapter**: https://docs.allauth.org/en/latest/socialaccount/advanced.html#custom-adapters
- **Google OAuth2 Setup**: https://docs.allauth.org/en/latest/socialaccount/providers/google.html
- **Custom User Model**: https://docs.djangoproject.com/en/stable/topics/auth/customizing/#substituting-a-custom-user-model

---

*Guia criado para o projeto RU Control — UFERSA Campus Caraúbas*
*Use este documento como referência durante a implementação.*