from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages


class UsuarioAcessoMiddleware:
    """
    Middleware para separar acessos por tipo de usuário:
    - /gestao/* → apenas is_staff=True ou is_superuser=True (Equipe RU)
    - /alunos/* → apenas is_staff=False e is_superuser=False (Alunos)
    - /accounts/* → livre (login, logout, social auth)
    - /admin/* → livre (Django admin tem sua própria permissão)
    - /static/*, /media/* → livre (arquivos estáticos/mídia)
    """

    # Rotas que NÃO precisam de verificação de tipo de usuário
    ROTAS_LIVRES = [
        '/accounts/',      # allauth (login, logout, social, signup)
        '/admin/',         # Django admin
        '/static/',        # Arquivos estáticos
        '/media/',         # Uploads de mídia
        '/health/',        # Health checks (se houver)
    ]

    # Prefixos protegidos por tipo de usuário
    GESTAO_PREFIX = '/gestao/'
    ALUNOS_PREFIX = '/alunos/'

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # 1. Verifica se é rota livre (não precisa de autenticação/autorização)
        if any(request.path.startswith(r) for r in self.ROTAS_LIVRES):
            return self.get_response(request)

        # 2. Usuário não autenticado → redireciona para login com ?next=
        if not request.user.is_authenticated:
            login_url = reverse('account_login')
            return redirect(f'{login_url}?next={request.path}')

        # 3. Usuário autenticado - verifica acesso às áreas protegidas
        if request.path.startswith(self.GESTAO_PREFIX):
            return self._verificar_equipe_ru(request)

        if request.path.startswith(self.ALUNOS_PREFIX):
            return self._verificar_aluno(request)

        # 4. Outras rotas (ex: home '/', index) - permite acesso
        return self.get_response(request)

    def _verificar_equipe_ru(self, request):
        """
        Apenas staff/superuser acessa /gestao/
        Alunos (não staff) são redirecionados para /alunos/
        """
        if request.user.is_staff or request.user.is_superuser:
            return self.get_response(request)

        # Aluno tentando acessar área da equipe
        messages.warning(
            request,
            'Área restrita à equipe do RU. '
            'Você será redirecionado para a área do aluno.'
        )
        return redirect(reverse('alunos:home'))

    def _verificar_aluno(self, request):
        """
        Apenas não-staff (alunos) acessa /alunos/
        Equipe (staff) é redirecionada para /gestao/
        """
        if not request.user.is_staff and not request.user.is_superuser:
            return self.get_response(request)

        # Equipe tentando acessar área do aluno
        messages.info(
            request,
            'Você é da equipe do RU. Redirecionando para o painel administrativo.'
        )
        return redirect(reverse('gestao_ru:home'))