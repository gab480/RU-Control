from django.contrib import messages
from django.shortcuts import render, redirect
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from gestao_ru.models import CardapioAlmoco, CardapioJantar, HorarioFuncionamento, ChavePix
from gestao_ru.views import ler_planilha_almoco, ler_planilha_jantar
from .models import Carteira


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


    horarios = HorarioFuncionamento.objects.filter(publicado=True).order_by('dia_semana')
    horario_hoje = horarios[weekday]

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
    carteira_atual = Carteira.objects.order_by('-id').first()
    return render(request, 'alunos/info.html', {'current_page': 'info', 'carteira_atual': carteira_atual})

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
    # Busca a carteirinha existente (mais recente)
    carteira_atual = Carteira.objects.order_by('-id').first()

    if request.method == 'POST':
        arquivo = request.FILES.get('carteira')

        if not arquivo and not carteira_atual:
            messages.error(request, 'Selecione um arquivo')
        else:
            if carteira_atual:
                # Atualiza a existente
                if arquivo:
                    # Remove arquivo antigo se houver novo
                    if carteira_atual.carteira:
                        carteira_atual.carteira.delete(save=False)
                    carteira_atual.carteira = arquivo
                carteira_atual.save()
                messages.success(request, 'QR Code atualizado com sucesso')
            else:
                # Cria nova
                Carteira.objects.create(carteira=arquivo)
                messages.success(request, 'Carteirinha anexada com sucesso')
            return redirect('alunos:info')

    context = {
        'carteira_atual': carteira_atual,
        'current_page': 'upload_carteira',
    }
    return render(request, 'alunos/upload_carteira.html', context)

    


@login_required
def delete_carteira(request):
    carteira_atual = Carteira.objects.order_by('-id').first()

    if request.method == 'POST':
        if carteira_atual:
            # Remove arquivo físico
            if carteira_atual.carteira:
                carteira_atual.carteira.delete(save=False)
            carteira_atual.delete()
            messages.success(request, 'Carteirinha excluída com sucesso!')
        return redirect('alunos:info')

    context = {
        'carteira_atual': carteira_atual,
        'current_page': 'delete_carteira',
    }
    return render(request, 'alunos/delete_carteira.html', context)

def comprovante_almoco(request):
    return render(request, 'alunos/comprovante_almoco.html')

def comprovante_jantar(request):
    return render(request, 'alunos/comprovante_jantar.html')
