from django.contrib import messages
from django.shortcuts import render, redirect
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from gestao_ru.models import CardapioAlmoco, CardapioJantar, HorarioFuncionamento, ChavePix
from gestao_ru.views import ler_planilha_almoco, ler_planilha_jantar
from .models import Carteira, ComprovantePix
from .forms import CarteiraForm, ComprovantePixForm
from usuarios.utils import send_novo_comprovante_notify


@login_required
def home(request):
    """View que exibe o cardápio do dia atual (almoço e jantar)"""
    today = timezone.now().date()
    weekday = today.weekday()  # 0=Segunda, 6=Domingo

    # Nomes dos dias da semana
    DIAS_SEMANA = [
        'Segunda-feira', 'Terça-feira', 'Quarta-feira',
        'Quinta-feira', 'Sexta-feira', 'Sábado', 'Domingo'
    ]

    dia_nome = DIAS_SEMANA[weekday]

    # Buscar cardápios publicados
    cardapio_almoco = CardapioAlmoco.objects.filter(publicado=True).first()
    cardapio_jantar = CardapioJantar.objects.filter(publicado=True).first()

    almoco_dia = None
    jantar_dia = None
    semana_inicio_almoco = None
    semana_inicio_jantar = None

    # Processar almoço
    if cardapio_almoco and cardapio_almoco.arquivo:
        try:
            dias_almoco = ler_planilha_almoco(cardapio_almoco.arquivo)
            if weekday < len(dias_almoco):
                almoco_dia = dias_almoco[weekday]
            semana_inicio_almoco = cardapio_almoco.semana_inicio
        except Exception:
            pass

    # Processar jantar
    if cardapio_jantar and cardapio_jantar.arquivo:
        try:
            dias_jantar = ler_planilha_jantar(cardapio_jantar.arquivo)
            if weekday < len(dias_jantar):
                jantar_dia = dias_jantar[weekday]
            semana_inicio_jantar = cardapio_jantar.semana_inicio
        except Exception:
            pass


    horarios = list(HorarioFuncionamento.objects.filter(publicado=True).order_by('dia_semana'))
    horario_hoje = horarios[weekday] if horarios and weekday < len(horarios) else None

    context = {
        'current_page': 'home',
        'hoje': today,
        'dia_nome': dia_nome,
        'weekday': weekday,
        'almoco_dia': almoco_dia,
        'jantar_dia': jantar_dia,
        'semana_inicio_almoco': semana_inicio_almoco,
        'semana_inicio_jantar': semana_inicio_jantar,
        'horario_hoje' : horario_hoje,
    }

    return render(request, 'alunos/home.html', context)

@login_required
def menu_lunch(request):
    #Pega o cardápio publicado mais recente
    cardapio = CardapioAlmoco.objects.filter(publicado=True).first()

    context = {'cardapio': cardapio, 'dias': [], 'current_page': 'menu_lunch'}

    if cardapio and cardapio.arquivo:
        try:
            context['dias'] = ler_planilha_almoco(cardapio.arquivo)
        except Exception as e:
            context['erro_importacao'] = str(e)

    return render(request, 'alunos/menu_lunch.html', context)

@login_required
def menu_dinner(request):
    # Pega o cardápio publicado mais recente
    cardapio = CardapioJantar.objects.filter(publicado=True).first()

    context = {'cardapio': cardapio, 'dias': [], 'current_page': 'menu_dinner'}

    if cardapio and cardapio.arquivo:
        try:
            context['dias'] = ler_planilha_jantar(cardapio.arquivo)
        except Exception as e:
            context['erro_importacao'] = str(e)

    return render(request, 'alunos/menu_dinner.html', context)


@login_required
def info(request):
    """Exibe a carteirinha do aluno logado"""
    try:
        carteira = request.user.carteira
    except Carteira.DoesNotExist:
        carteira = None
    return render(request, 'alunos/info.html', {'current_page': 'info', 'carteira': carteira})

def hours(request):
    # Pega todos os horários publicados, ordenados por dia da semana
        horarios = HorarioFuncionamento.objects.filter(publicado=True).order_by('dia_semana')
    
        context = {
            'horarios': horarios,
            'current_page': 'hours'
        }
    
        return render(request, 'alunos/hours.html', context)


@login_required
def fazer_pix(request):
    """Exibe a chave PIX ativa para pagamento antecipado"""
    pix = ChavePix.get_chave_ativa()

    context = {
        'pix': pix,
        'current_page': 'fazer_pix',
    }
    return render(request, 'alunos/fazer_pix.html', context)

@login_required
def upload_carteira(request):
    """Upload ou atualização da carteirinha do aluno logado"""
    # get_or_create garante 1:1 - cria se não existe
    carteira, created = Carteira.objects.get_or_create(aluno=request.user)

    if request.method == 'POST':
        form = CarteiraForm(request.POST, request.FILES, instance=carteira)
        if form.is_valid():
            # ModelForm substitui o arquivo automaticamente
            form.save()
            messages.success(request, 'Carteirinha salva com sucesso!')
            return redirect('alunos:info')
    else:
        form = CarteiraForm(instance=carteira)

    context = {
        'form': form,
        'carteira': carteira,
        'current_page': 'upload_carteira',
    }
    return render(request, 'alunos/upload_carteira.html', context)

    


@login_required
def delete_carteira(request):
    """Exclui a carteirinha do aluno logado"""
    try:
        carteira = request.user.carteira
    except Carteira.DoesNotExist:
        messages.info(request, 'Você não tem carteirinha para excluir.')
        return redirect('alunos:info')

    if request.method == 'POST':
        # Remove arquivo físico
        if carteira.arquivo:
            carteira.arquivo.delete(save=False)
        carteira.delete()
        messages.success(request, 'Carteirinha excluída com sucesso!')
        return redirect('alunos:info')

    context = {
        'carteira': carteira,
        'current_page': 'delete_carteira',
    }
    return render(request, 'alunos/delete_carteira.html', context)

@login_required
def comprovante_almoco(request):
    """Upload comprovante PIX - Almoço"""
    return _comprovante_pix(request, 'almoco')


@login_required
def comprovante_jantar(request):
    """Upload comprovante PIX - Jantar"""
    return _comprovante_pix(request, 'jantar')


def _comprovante_pix(request, tipo_refeicao):
    """Lógica compartilhada para upload de comprovante"""
    from django.utils import timezone
    from datetime import date

    # Verifica se já tem comprovante pendente/aprovado hoje
    hoje = date.today()
    existente = ComprovantePix.objects.filter(
        aluno=request.user,
        tipo_refeicao=tipo_refeicao,
        criado_em__date=hoje,
        status__in=['pendente', 'aprovado']
    ).first()

    if existente:
        messages.info(request, f'Você já enviou comprovante para {tipo_refeicao} hoje ({existente.get_status_display()}).')
        return redirect('alunos:fazer_pix')

    if request.method == 'POST':
        form = ComprovantePixForm(request.POST, request.FILES, aluno=request.user, tipo_refeicao=tipo_refeicao)
        if form.is_valid():
            comprovante = form.save()
            # Notificar equipe (fire-and-forget)
            send_novo_comprovante_notify(comprovante)
            messages.success(request, 'Comprovante enviado com sucesso! Aguardando aprovação da equipe do RU.')
            return redirect('alunos:fazer_pix')
    else:
        form = ComprovantePixForm(aluno=request.user, tipo_refeicao=tipo_refeicao)

    valor = 'R$ 2,50' if tipo_refeicao == 'almoco' else 'R$ 2,00'
    tipo_display = 'Almoço' if tipo_refeicao == 'almoco' else 'Jantar'

    context = {
        'form': form,
        'tipo_refeicao': tipo_refeicao,
        'tipo_display': tipo_display,
        'valor': valor,
        'current_page': f'comprovante_{tipo_refeicao}',
    }
    template = f'alunos/comprovante_{tipo_refeicao}.html'
    return render(request, template, context)
