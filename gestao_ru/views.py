from django.shortcuts import render, redirect, get_object_or_404
from usuarios.models import PendingRegistration
from gestao_ru.models import CardapioAlmoco, CardapioJantar, HorarioFuncionamento, ChavePix
from gestao_ru.forms import ChavePixForm, ComprovanteDecisaoForm
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import Group
from django.contrib import messages
from django.conf import settings
from django.utils import timezone
import pandas as pd
from datetime import timedelta
import unicodedata
from django.core.cache import cache
from django.db import transaction
from alunos.models import ComprovantePix, PagamentoDiario


@login_required
def home(request):

    hoje = timezone.now()

    checkins_almoco = PagamentoDiario.objects.filter(
        tipo_refeicao = 'almoco',
        checkin_realizado = True,
        data = hoje
    ).count


    checkins_jantar = PagamentoDiario.objects.filter(
        tipo_refeicao = 'jantar',
        checkin_realizado = True,
        data = hoje
    ).count()

    contexto = {
        'current_page':'home', 
        'checkins_almoco': checkins_almoco,
        'checkins_jantar': checkins_jantar
    }

    return render(request, 'gestao/home.html', contexto)

@login_required
def hours(request):
    # Pega todos os horários publicados, ordenados por dia da semana
    horarios = HorarioFuncionamento.objects.filter(publicado=True).order_by('dia_semana')

    context = {
        'horarios': horarios,
        'current_page': 'hours'
    }

    return render(request, 'gestao/hours.html', context)

@login_required
def hours_upload(request):
    """Upload/Edição de horários - acessível a usuários autenticados"""
    # Verifica se já existe configuração publicada
    horario_existente = HorarioFuncionamento.objects.filter(publicado=True).first()

    if request.method == 'POST':
        # Dados do formulário
        dia_semana = request.POST.get('dia_semana')
        almoco_inicio = request.POST.get('almoco_inicio')
        almoco_fim = request.POST.get('almoco_fim')
        jantar_inicio = request.POST.get('jantar_inicio')
        jantar_fim = request.POST.get('jantar_fim')
        status = request.POST.get('status')
        publicado = request.POST.get('publicado') == 'on'

        if not dia_semana:
            messages.error(request, 'Selecione o dia da semana.')
        else:
            try:
                dia_semana = int(dia_semana)

                # Valida horários se status não for fechado
                if status != 'fechado':
                    if status in ['aberto', 'apenas_almoco'] and (not almoco_inicio or not almoco_fim):
                        messages.error(request, 'Informe horário de almoço.')
                        raise ValueError()
                    if status in ['aberto', 'apenas_jantar'] and (not jantar_inicio or not jantar_fim):
                        messages.error(request, 'Informe horário de jantar.')
                        raise ValueError()

                # Limpa campos irrelevantes conforme status selecionado
                if status == 'fechado':
                    almoco_inicio = almoco_fim = jantar_inicio = jantar_fim = None
                elif status == 'apenas_almoco':
                    jantar_inicio = jantar_fim = None
                elif status == 'apenas_jantar':
                    almoco_inicio = almoco_fim = None

                # Verifica se já existe horário para este dia
                horario = HorarioFuncionamento.objects.filter(dia_semana=dia_semana, publicado=True).first()

                if horario:
                    # Atualiza existente
                    horario.almoco_inicio = almoco_inicio
                    horario.almoco_fim = almoco_fim
                    horario.jantar_inicio = jantar_inicio
                    horario.jantar_fim = jantar_fim
                    horario.status = status
                    horario.publicado = publicado
                    horario.save()
                    messages.success(request, 'Horário atualizado com sucesso!')
                else:
                    # Cria novo
                    horario = HorarioFuncionamento.objects.create(
                        dia_semana=dia_semana,
                        almoco_inicio=almoco_inicio,
                        almoco_fim=almoco_fim,
                        jantar_inicio=jantar_inicio,
                        jantar_fim=jantar_fim,
                        status=status,
                        publicado=publicado
                    )
                    messages.success(request, 'Horário criado com sucesso!')

                return redirect('gestao_ru:hours')
            except ValueError:
                pass
            except Exception as e:
                messages.error(request, f'Erro ao processar: {str(e)}')

    # Dias da semana para o template
    DIAS_SEMANA = [
        (0, 'Segunda-feira'),
        (1, 'Terça-feira'),
        (2, 'Quarta-feira'),
        (3, 'Quinta-feira'),
        (4, 'Sexta-feira'),
        (5, 'Sábado'),
        (6, 'Domingo'),
    ]

    STATUS_CHOICES = [
        ('aberto', 'Aberto (Almoço e Jantar)'),
        ('apenas_almoco', 'Apenas Almoço'),
        ('apenas_jantar', 'Apenas Jantar'),
        ('fechado', 'Fechado'),
    ]

    context = {
        'horario': horario_existente,
        'current_page': 'hours',
        'is_edit': horario_existente is not None,
        'dias_semana': DIAS_SEMANA,
        'status_choices': STATUS_CHOICES,
    }
    return render(request, 'gestao/hours_upload.html', context)



@login_required
def hours_delete_dia(request, dia_semana):
    """Excluir horário de um dia específico"""
    horario = HorarioFuncionamento.objects.filter(dia_semana=dia_semana, publicado=True).first()

    if not horario:
        messages.error(request, 'Horário não encontrado.')
        return redirect('gestao_ru:hours')

    DIAS_SEMANA = [
        (0, 'Segunda-feira'),
        (1, 'Terça-feira'),
        (2, 'Quarta-feira'),
        (3, 'Quinta-feira'),
        (4, 'Sexta-feira'),
        (5, 'Sábado'),
        (6, 'Domingo'),
    ]

    dia_nome = dict(DIAS_SEMANA)[dia_semana]

    if request.method == 'POST':
        horario.delete()
        messages.success(request, f'Horário de {dia_nome} excluído com sucesso!')
        return redirect('gestao_ru:hours')

    context = {
        'horario': horario,
        'dia_semana': dia_semana,
        'dia_nome': dia_nome,
        'current_page': 'hours',
    }
    return render(request, 'gestao/hours_delete_dia_confirm.html', context)


@login_required
def hours_edit_dia(request, dia_semana):
    """Editar horário de um dia específico"""
    horario = HorarioFuncionamento.objects.filter(dia_semana=dia_semana, publicado=True).first()

    if not horario:
        messages.error(request, 'Horário não encontrado.')
        return redirect('gestao_ru:hours')

    DIAS_SEMANA = [
        (0, 'Segunda-feira'),
        (1, 'Terça-feira'),
        (2, 'Quarta-feira'),
        (3, 'Quinta-feira'),
        (4, 'Sexta-feira'),
        (5, 'Sábado'),
        (6, 'Domingo'),
    ]

    STATUS_CHOICES = [
        ('aberto', 'Aberto (Almoço e Jantar)'),
        ('apenas_almoco', 'Apenas Almoço'),
        ('apenas_jantar', 'Apenas Jantar'),
        ('fechado', 'Fechado'),
    ]

    if request.method == 'POST':
        almoco_inicio = request.POST.get('almoco_inicio')
        almoco_fim = request.POST.get('almoco_fim')
        jantar_inicio = request.POST.get('jantar_inicio')
        jantar_fim = request.POST.get('jantar_fim')
        status = request.POST.get('status')
        publicado = request.POST.get('publicado') == 'on'

        try:
            # Valida horários se status não for fechado
            if status != 'fechado':
                if status in ['aberto', 'apenas_almoco'] and (not almoco_inicio or not almoco_fim):
                    messages.error(request, 'Informe horário de almoço.')
                    raise ValueError()
                if status in ['aberto', 'apenas_jantar'] and (not jantar_inicio or not jantar_fim):
                    messages.error(request, 'Informe horário de jantar.')
                    raise ValueError()

            # Limpa campos irrelevantes conforme status selecionado
            if status == 'fechado':
                almoco_inicio = almoco_fim = jantar_inicio = jantar_fim = None
            elif status == 'apenas_almoco':
                jantar_inicio = jantar_fim = None
            elif status == 'apenas_jantar':
                almoco_inicio = almoco_fim = None

            horario.almoco_inicio = almoco_inicio
            horario.almoco_fim = almoco_fim
            horario.jantar_inicio = jantar_inicio
            horario.jantar_fim = jantar_fim
            horario.status = status
            horario.publicado = publicado
            horario.save()

            dia_nome = dict(DIAS_SEMANA)[dia_semana]
            messages.success(request, f'Horário de {dia_nome} atualizado com sucesso!')
            return redirect('gestao_ru:hours')
        except ValueError:
            pass
        except Exception as e:
            messages.error(request, f'Erro ao salvar: {str(e)}')

    context = {
        'horario': horario,
        'dia_semana': dia_semana,
        'dia_nome': dict(DIAS_SEMANA)[dia_semana],
        'current_page': 'hours',
        'dias_semana': DIAS_SEMANA,
        'status_choices': STATUS_CHOICES,
    }
    return render(request, 'gestao/hours_edit_dia.html', context)

# Categorias da planilha de ALMOÇO (novo formato)
CATEGORIAS_ALMOCO = [
    ('prato_principal_1', 'Prato Principal 1'),
    ('prato_principal_2', 'Prato Principal 2'),
    ('prato_principal_vegetariano', 'Prato Principal Vegetariano'),
    ('salada', 'Salada'),
    ('leguminosa', 'Leguminosa'),
    ('leguminosa_vegetariana', 'Leguminosa Vegetariana'),
    ('acompanhamento_1', 'Acompanhamento 1'),
    ('acompanhamento_2', 'Acompanhamento 2'),
    ('suco', 'Suco'),
    ('sobremesa', 'Sobremesa'),
]

def ler_planilha_almoco(arquivo):
    """Lê Excel/CSV e retorna lista de dicts por dia."""
    if arquivo.name.endswith('.csv'):
        df = pd.read_csv(arquivo, dtype=str, keep_default_na=False)
    else:
        df = pd.read_excel(arquivo, dtype=str, keep_default_na=False)

    # Normaliza colunas (remove acentos, lowercase, underscore)
    df.columns = df.columns.map(_normalizar_texto)

    dias = []
    for idx, row in df.iterrows():
        if idx >= 7:  # máx 7 dias
            break
        itens = {}
        for cat_key, cat_label in CATEGORIAS_ALMOCO:
            # Planilha original TEM prefixo "almoco_"
            col = f'almoco_{cat_key}'
            val = row.get(col, '').strip().capitalize() if col in row else ''
            # Usa a chave interna (cat_key) como chave do dicionário
            itens[cat_key] = val if val else '—'
        dias.append({
            'nome': row.get('dia', f'Dia {idx+1}'),
            'data': row.get('data', ''),
            'itens': itens
        })
    return dias


@login_required
def lunch(request):
    # Pega o cardápio publicado mais recente
    cardapio = CardapioAlmoco.objects.filter(publicado=True).first()

    context = {'cardapio': cardapio, 'dias': [], 'current_page': 'lunch', 'categorias': CATEGORIAS_ALMOCO}

    if cardapio and cardapio.arquivo:
        try:
            context['dias'] = ler_planilha_almoco(cardapio.arquivo)
        except Exception as e:
            context['erro_importacao'] = str(e)

    return render(request, 'gestao/lunch.html', context)


def _extrair_semana_inicio(arquivo):
    """Extrai a data de início da semana (segunda-feira) da primeira linha do arquivo."""
    try:
        if arquivo.name.endswith('.csv'):
            df = pd.read_csv(arquivo, dtype=str, keep_default_na=False, nrows=1)
        else:
            df = pd.read_excel(arquivo, dtype=str, keep_default_na=False, nrows=1)

        # Normaliza colunas (remove acentos, lowercase, underscore)
        df.columns = df.columns.map(_normalizar_texto)

        # Tenta pegar a data da primeira linha
        primeira_data = df.iloc[0].get('data', '').strip()
        if primeira_data:
            # Formato esperado: DD/MM/YYYY
            from datetime import datetime
            data_obj = datetime.strptime(primeira_data, '%d/%m/%Y').date()
            # Calcular a segunda-feira da semana (weekday 0 = segunda)
            dias_para_segunda = data_obj.weekday()
            semana_inicio = data_obj - timedelta(days=dias_para_segunda)
            return semana_inicio
    except Exception:
        pass

    # Fallback: segunda-feira da semana atual
    from datetime import date, timedelta
    hoje = date.today()
    dias_para_segunda = hoje.weekday()
    return hoje - timedelta(days=dias_para_segunda)


@login_required
def lunch_upload(request):
    """Upload ou edição de planilha de almoço - acessível a usuários autenticados"""
    cardapio = CardapioAlmoco.objects.filter(publicado=True).first()

    if request.method == 'POST':
        arquivo = request.FILES.get('arquivo')
        # semana_inicio e publicado agora são automáticos
        publicado = True  # Sempre publicado por padrão

        if not arquivo:
            messages.error(request, 'Selecione um arquivo.')
        else:
            try:
                # Auto-determinar semana_inicio a partir do arquivo
                semana_inicio = _extrair_semana_inicio(arquivo)

                # Resetar ponteiro do arquivo para leitura posterior
                arquivo.seek(0)

                if cardapio:
                    # Editar existente
                    cardapio.arquivo = arquivo
                    cardapio.semana_inicio = semana_inicio
                    cardapio.publicado = publicado
                    cardapio.save()
                    messages.success(request, 'Cardápio atualizado com sucesso!')
                else:
                    # Criar novo
                    cardapio = CardapioAlmoco.objects.create(
                        arquivo=arquivo,
                        semana_inicio=semana_inicio,
                        publicado=publicado
                    )
                    messages.success(request, 'Cardápio criado com sucesso!')

                return redirect('gestao_ru:lunch')
            except Exception as e:
                messages.error(request, f'Erro ao processar: {str(e)}')

    context = {
        'cardapio': cardapio,
        'current_page': 'lunch',
        'is_edit': cardapio is not None,
    }
    return render(request, 'gestao/lunch_upload.html', context)


@login_required
def lunch_delete(request):
    """Excluir cardápio de almoço - acessível a usuários autenticados"""
    cardapio = CardapioAlmoco.objects.filter(publicado=True).first()

    if request.method == 'POST':
        if cardapio:
            # Deletar arquivo físico também
            if cardapio.arquivo:
                cardapio.arquivo.delete(save=False)
            cardapio.delete()
            messages.success(request, 'Cardápio excluído com sucesso!')
        return redirect('gestao_ru:lunch')

    context = {
        'cardapio': cardapio,
        'current_page': 'lunch',
    }
    return render(request, 'gestao/lunch_delete_confirm.html', context)


@login_required
def lunch_edit_dia(request, dia_index):
    """Editar um dia específico do cardápio - edição inline dos itens"""
    cardapio = CardapioAlmoco.objects.filter(publicado=True).first()

    if not cardapio or not cardapio.arquivo:
        messages.error(request, 'Nenhum cardápio disponível para edição.')
        return redirect('gestao_ru:lunch')

    try:
        dias = ler_planilha_almoco(cardapio.arquivo)

        if dia_index < 0 or dia_index >= len(dias):
            messages.error(request, 'Dia inválido.')
            return redirect('gestao_ru:lunch')

        dia = dias[dia_index]

        if request.method == 'POST':
            # Atualizar os itens do dia com os valores do formulário
            novos_itens = {}
            for cat_key, cat_label in CATEGORIAS_ALMOCO:
                valor = request.POST.get(f'item_{cat_key}', '').strip()
                # Usa a chave interna (cat_key) como chave do dicionário
                novos_itens[cat_key] = valor if valor else '—'

            # Atualizar o dia na lista
            dias[dia_index]['itens'] = novos_itens

            # Reescrever o arquivo completo com os dados atualizados
            try:
                salvar_planilha_almoco(cardapio.arquivo, dias, cardapio.semana_inicio)
                messages.success(request, f'Cardápio de {dia["nome"]} atualizado com sucesso!')
                return redirect('gestao_ru:lunch')
            except Exception as e:
                messages.error(request, f'Erro ao salvar: {str(e)}')
                # Manter os valores digitados no template
                dia['itens'] = novos_itens

        context = {
            'cardapio': cardapio,
            'dia': dia,
            'dia_index': dia_index,
            'current_page': 'lunch',
            'categorias': CATEGORIAS_ALMOCO,
        }
        return render(request, 'gestao/lunch_edit_dia.html', context)

    except Exception as e:
        messages.error(request, f'Erro ao ler planilha: {str(e)}')
        return redirect('gestao_ru:lunch')

# Categorias da planilha de ALMOÇO (novo formato)
CATEGORIAS_JANTAR = [
    ('prato_principal_1', 'Prato Principal 1'),
    ('prato_principal_2', 'Prato Principal 2'),
    ('prato_principal_vegetariano', 'Prato Principal Vegetariano'),
    ('salada', 'Salada'),
    ('cafe', 'Cafe'),
    ('pao', 'Pao'),
    ('acompanhamento_1', 'Acompanhamento 1'),
    ('acompanhamento_2', 'Acompanhamento 2'),
    ('suco', 'Suco'),
    ('sobremesa', 'Sobremesa'),
]

import unicodedata

def _normalizar_texto(texto):
    """Remove acentos e normaliza texto para comparação."""
    if not isinstance(texto, str):
        return texto
    # Remove acentos
    texto = unicodedata.normalize('NFKD', texto)
    texto = ''.join(c for c in texto if not unicodedata.combining(c))
    return texto.lower().strip().replace(' ', '_')


def ler_planilha_jantar(arquivo):
    """Lê Excel/CSV e retorna lista de dicts por dia."""
    if arquivo.name.endswith('.csv'):
        df = pd.read_csv(arquivo, dtype=str, keep_default_na=False)
    else:
        df = pd.read_excel(arquivo, dtype=str, keep_default_na=False)

    # Normaliza colunas (remove acentos, lowercase, underscore)
    df.columns = df.columns.map(_normalizar_texto)

    dias = []
    for idx, row in df.iterrows():
        if idx >= 7:  # máx 7 dias
            break
        itens = {}
        for cat_key, cat_label in CATEGORIAS_JANTAR:
            col = f'jantar_{cat_key}'
            val = row.get(col, '').strip() if col in row else ''
            # Usa a chave interna (cat_key) como chave do dicionário
            itens[cat_key] = val if val else '—'
        dias.append({
            'nome': row.get('dia', f'Dia {idx+1}'),
            'data': row.get('data', ''),
            'itens': itens
        })
    return dias


@login_required
def dinner(request):
    # Pega o cardápio publicado mais recente
    cardapio = CardapioJantar.objects.filter(publicado=True).first()

    context = {'cardapio': cardapio,
               'dias': [],
               'current_page': 'dinner',
               'categorias': CATEGORIAS_JANTAR
               }

    if cardapio and cardapio.arquivo:
        try:
            context['dias'] = ler_planilha_jantar(cardapio.arquivo)
        except Exception as e:
            context['erro_importacao'] = str(e)

    return render(request, 'gestao/dinner.html', context)


@login_required
def dinner_upload(request):
    """Upload ou edição de planilha de jantar - acessível a usuários autenticados"""
    cardapio = CardapioJantar.objects.filter(publicado=True).first()

    if request.method == 'POST':
        arquivo = request.FILES.get('arquivo')
        # semana_inicio e publicado agora são automáticos
        publicado = True  # Sempre publicado por padrão

        if not arquivo:
            messages.error(request, 'Selecione um arquivo.')
        else:
            try:
                # Auto-determinar semana_inicio a partir do arquivo
                semana_inicio = _extrair_semana_inicio(arquivo)

                # Resetar ponteiro do arquivo para leitura posterior
                arquivo.seek(0)

                if cardapio:
                    # Editar existente
                    cardapio.arquivo = arquivo
                    cardapio.semana_inicio = semana_inicio
                    cardapio.publicado = publicado
                    cardapio.save()
                    messages.success(request, 'Cardápio atualizado com sucesso!')
                else:
                    # Criar novo
                    cardapio = CardapioJantar.objects.create(
                        arquivo=arquivo,
                        semana_inicio=semana_inicio,
                        publicado=publicado
                    )
                    messages.success(request, 'Cardápio criado com sucesso!')

                return redirect('gestao_ru:dinner')
            except Exception as e:
                messages.error(request, f'Erro ao processar: {str(e)}')

    context = {
        'cardapio': cardapio,
        'current_page': 'dinner',
        'is_edit': cardapio is not None,
    }
    return render(request, 'gestao/dinner_upload.html', context)


@login_required
def dinner_delete(request):
    """Excluir cardápio de jantar - acessível a usuários autenticados"""
    cardapio = CardapioJantar.objects.filter(publicado=True).first()

    if request.method == 'POST':
        if cardapio:
            # Deletar arquivo físico também
            if cardapio.arquivo:
                cardapio.arquivo.delete(save=False)
            cardapio.delete()
            messages.success(request, 'Cardápio excluído com sucesso!')
        return redirect('gestao_ru:dinner')

    context = {
        'cardapio': cardapio,
        'current_page': 'dinner',
    }
    return render(request, 'gestao/dinner_delete_confirm.html', context)


@login_required
def dinner_edit_dia(request, dia_index):
    """Editar um dia específico do cardápio de jantar - edição inline dos itens"""
    cardapio = CardapioJantar.objects.filter(publicado=True).first()

    if not cardapio or not cardapio.arquivo:
        messages.error(request, 'Nenhum cardápio disponível para edição.')
        return redirect('gestao_ru:dinner')

    try:
        dias = ler_planilha_jantar(cardapio.arquivo)

        if dia_index < 0 or dia_index >= len(dias):
            messages.error(request, 'Dia inválido.')
            return redirect('gestao_ru:dinner')

        dia = dias[dia_index]

        if request.method == 'POST':
            # Atualizar os itens do dia com os valores do formulário
            novos_itens = {}
            for cat_key, cat_label in CATEGORIAS_JANTAR:
                valor = request.POST.get(f'item_{cat_key}', '').strip()
                # Usa a chave interna (cat_key) como chave do dicionário
                novos_itens[cat_key] = valor if valor else '—'

            # Atualizar o dia na lista
            dias[dia_index]['itens'] = novos_itens

            # Reescrever o arquivo completo com os dados atualizados
            try:
                salvar_planilha_jantar(cardapio.arquivo, dias, cardapio.semana_inicio)
                messages.success(request, f'Cardápio de {dia["nome"]} atualizado com sucesso!')
                return redirect('gestao_ru:dinner')
            except Exception as e:
                messages.error(request, f'Erro ao salvar: {str(e)}')
                # Manter os valores digitados no template
                dia['itens'] = novos_itens

        context = {
            'cardapio': cardapio,
            'dia': dia,
            'dia_index': dia_index,
            'current_page': 'dinner',
            'categorias': CATEGORIAS_JANTAR,
        }
        return render(request, 'gestao/dinner_edit_dia.html', context)

    except Exception as e:
        messages.error(request, f'Erro ao ler planilha: {str(e)}')
        return redirect('gestao_ru:dinner')


def salvar_planilha_jantar(arquivo_field, dias, semana_inicio):
    """Reescreve o arquivo Excel/CSV com os dias atualizados"""
    import pandas as pd
    from datetime import timedelta

    # Preparar dados para DataFrame
    rows = []
    for idx, dia in enumerate(dias):
        data_dia = (semana_inicio + timedelta(days=idx)).strftime('%d/%m/%Y')
        row = {
            'dia': dia['nome'],
            'data': dia.get('data', data_dia),
        }
        for cat_key, cat_label in CATEGORIAS_JANTAR:
            # itens usa chaves internas (cat_key)
            row[f'jantar_{cat_key}'] = dia['itens'].get(cat_key, '—')
        rows.append(row)

    df = pd.DataFrame(rows)

    # Salvar no mesmo formato do arquivo original
    file_path = arquivo_field.path
    if file_path.endswith('.csv'):
        df.to_csv(file_path, index=False, encoding='utf-8')
    else:
        df.to_excel(file_path, index=False, engine='openpyxl')


def salvar_planilha_almoco(arquivo_field, dias, semana_inicio):
    """Reescreve o arquivo Excel/CSV com os dias atualizados"""
    import pandas as pd
    from datetime import timedelta

    # Preparar dados para DataFrame
    rows = []
    for idx, dia in enumerate(dias):
        data_dia = (semana_inicio + timedelta(days=idx)).strftime('%d/%m/%Y')
        row = {
            'dia': dia['nome'],
            'data': dia.get('data', data_dia),
        }
        for cat_key, cat_label in CATEGORIAS_ALMOCO:
            # itens usa chaves internas (cat_key); planilha TEM prefixo "almoco_"
            row[f'almoco_{cat_key}'] = dia['itens'].get(cat_key, '—')
        rows.append(row)

    df = pd.DataFrame(rows)

    # Salvar no mesmo formato do arquivo original
    file_path = arquivo_field.path
    if file_path.endswith('.csv'):
        df.to_csv(file_path, index=False, encoding='utf-8')
    else:
        df.to_excel(file_path, index=False, engine='openpyxl')

@login_required
def pix(request):
    """Visualizar chave PIX ativa (READ)"""
    chave = ChavePix.get_chave_ativa()

    context = {
        'chave': chave, 
        'current_page': 'pix'
    }

    return render(request, 'gestao/pix.html', context)


@login_required
def pix_upload(request):
    """Criar nova chave PIX (CREATE)"""
    chave_existente = ChavePix.get_chave_ativa()

    if request.method == 'POST':
        form = ChavePixForm(request.POST)
        if form.is_valid():
            chave = form.save(commit=False)
            # Pega o funcionário logado se existir
            if hasattr(request.user, 'funcionario'):
                chave.criado_por = request.user.funcionario
            chave.ativa = True
            chave.save()
            messages.success(request, 'Chave Pix cadastrada com sucesso!')
            return redirect('gestao_ru:pix')
    else:
        form = ChavePixForm()

    context = {
        'form': form,
        'chave': chave_existente,
        'current_page': 'pix',
        'is_edit': False,
    }
    return render(request, 'gestao/pix_upload.html', context)


@login_required
def pix_edit(request):
    """Editar chave PIX ativa (UPDATE)"""
    chave = ChavePix.get_chave_ativa()

    if not chave:
        messages.error(request, 'Nenhuma chave Pix ativa para editar.')
        return redirect('gestao_ru:pix')

    if request.method == 'POST':
        form = ChavePixForm(request.POST, instance=chave)
        if form.is_valid():
            form.save()
            messages.success(request, 'Chave Pix atualizada com sucesso!')
            return redirect('gestao_ru:pix')
    else:
        form = ChavePixForm(instance=chave)

    context = {
        'form': form,
        'chave': chave,
        'current_page': 'pix',
        'is_edit': True,
    }
    return render(request, 'gestao/pix_upload.html', context)


@login_required
def pix_delete(request):
    """Excluir chave PIX ativa (DELETE)"""
    chave = ChavePix.get_chave_ativa()

    if not chave:
        messages.error(request, 'Nenhuma chave Pix ativa para excluir.')
        return redirect('gestao_ru:pix')

    if request.method == 'POST':
        chave.delete()
        messages.success(request, 'Chave Pix excluída com sucesso!')
        return redirect('gestao_ru:pix')

    context = {
        'chave': chave,
        'current_page': 'pix',
    }
    return render(request, 'gestao/pix_delete_confirm.html', context)



def _is_fiscal(user):
    """Verifica se o usuário é o fiscal configurado."""
    return user.username == getattr(settings, 'RU_FISCAL_USERNAME', 'nutricionista_fiscal')


@login_required
@user_passes_test(_is_fiscal, login_url='account_login')
def aprovacao_list(request):
    """Lista de solicitações pendentes de aprovação (apenas fiscal)."""
    pendentes = PendingRegistration.objects.filter(
        status=PendingRegistration.Status.PENDENTE
    ).exclude(
        expires_at__lt=timezone.now()  # exclui expirados
    ).order_by('-created_at')

    # Marcar expirados automaticamente
    expirados = PendingRegistration.objects.filter(
        status=PendingRegistration.Status.PENDENTE,
        expires_at__lt=timezone.now()
    )
    for p in expirados:
        p.status = PendingRegistration.Status.EXPIRADO
        p.save(update_fields=['status'])

    context = {
        'pendentes': pendentes,
        'current_page': 'aprovacao',
    }
    return render(request, 'gestao/aprovacao_list.html', context)


@login_required
@user_passes_test(_is_fiscal, login_url='account_login')
def aprovacao_detail(request, token):
    """Detalhe da solicitação + ações aprovar/rejeitar (apenas fiscal)."""
    pending = get_object_or_404(PendingRegistration, token=token)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'aprovar' and pending.can_be_decided:
            try:
                user = pending.approve(request.user)
                # Enviar email de aprovação
                from usuarios.utils import send_approval_email
                send_approval_email(pending, user, request)
                messages.success(request, f'Solicitação de {pending.full_name} aprovada com sucesso!')
                return redirect('gestao_ru:aprovacao_list')
            except Exception as e:
                messages.error(request, f'Erro ao aprovar: {str(e)}')

        elif action == 'rejeitar' and pending.can_be_decided:
            reason = request.POST.get('rejection_reason', '').strip()
            if not reason:
                messages.error(request, 'Motivo da rejeição é obrigatório.')
            else:
                try:
                    pending.reject(request.user, reason)
                    # Enviar email de rejeição
                    from usuarios.utils import send_rejection_email
                    send_rejection_email(pending, request)
                    messages.success(request, f'Solicitação de {pending.full_name} rejeitada.')
                    return redirect('gestao_ru:aprovacao_list')
                except Exception as e:
                    messages.error(request, f'Erro ao rejeitar: {str(e)}')

        elif not pending.can_be_decided:
            messages.error(request, 'Esta solicitação não pode mais ser decidida (expirada ou já processada).')

    context = {
        'pending': pending,
        'current_page': 'aprovacao',
    }
    return render(request, 'gestao/aprovacao_detail.html', context)

def _check_rate_limit(request, key_prefix, limit=30, window=60):
    """Rate limiting simples via cache (30 req/min)"""
    key = f"ratelimit:{key_prefix}:{request.user.id}"
    current = cache.get(key, 0)
    if current >= limit:
        return False
    cache.set(key, current + 1, window)
    return True


def _aprovar_comprovantes(request, tipo_refeicao):
    """Lista comprovantes por status + ações aprovar/recusar"""
    # Auto-expirar > 15 dias
    ComprovantePix.objects.filter(
        tipo_refeicao=tipo_refeicao,
        status='pendente',
        criado_em__lt=timezone.now() - timedelta(days=15)
    ).update(status='expirado', atualizado_em=timezone.now())

    # Buscar comprovantes
    comprovantes = ComprovantePix.objects.filter(
        tipo_refeicao=tipo_refeicao
    ).select_related('aluno', 'decidido_por').order_by('-criado_em')

    # Separar por status
    pendentes = [c for c in comprovantes if c.status == 'pendente']
    aprovados = [c for c in comprovantes if c.status == 'aprovado']
    recusados = [c for c in comprovantes if c.status == 'recusado']
    expirados = [c for c in comprovantes if c.status == 'expirado']

    # Processar decisão (POST)
    if request.method == 'POST':
        # Rate limiting: 30 aprovações/minuto
        if not _check_rate_limit(request, 'aprovar_comprovante', limit=30, window=60):
            messages.error(request, 'Muitas tentativas. Aguarde um minuto.')
            return redirect(request.path)

        comprovante_id = request.POST.get('comprovante_id')
        acao = request.POST.get('acao')
        observacao = request.POST.get('observacao', '').strip()

        comprovante = get_object_or_404(ComprovantePix, id=comprovante_id, tipo_refeicao=tipo_refeicao)

        if not comprovante.pode_ser_decidido:
            messages.error(request, 'Este comprovante não pode mais ser decidido (expirado ou já processado).')
        else:
            try:
                with transaction.atomic():
                    if acao == 'aprovar':
                        comprovante.status = 'aprovado'
                        comprovante.decidido_em = timezone.now()
                        comprovante.decidido_por = request.user
                        comprovante.save(update_fields=['status', 'decidido_em', 'decidido_por', 'atualizado_em'])

                        # CRIAR/ATUALIZAR PAGAMENTO DIÁRIO (CHECK-IN)
                        PagamentoDiario.criar_ou_atualizar_checkin(comprovante)

                        messages.success(request, f'Comprovante de {comprovante.aluno.get_full_name() or comprovante.aluno.username} APROVADO. Check-in registrado!')

                    elif acao == 'recusar':
                        if not observacao:
                            messages.error(request, 'Motivo da recusa é obrigatório.')
                            return redirect(request.path)

                        comprovante.status = 'recusado'
                        comprovante.decidido_em = timezone.now()
                        comprovante.decidido_por = request.user
                        comprovante.observacao = observacao
                        comprovante.save(update_fields=['status', 'decidido_em', 'decidido_por', 'observacao', 'atualizado_em'])

                        messages.success(request, f'Comprovante de {comprovante.aluno.get_full_name() or comprovante.aluno.username} RECUSADO.')

            except Exception as e:
                messages.error(request, f'Erro ao processar: {str(e)}')

        return redirect(request.path)

    tipo_display = 'Almoço' if tipo_refeicao == 'almoco' else 'Jantar'

    context = {
        'tipo_refeicao': tipo_refeicao,
        'tipo_display': tipo_display,
        'pendentes': pendentes,
        'aprovados': aprovados,
        'recusados': recusados,
        'expirados': expirados,
        'current_page': f'aprovar_comprovantes_{tipo_refeicao}',
    }
    template = f'gestao/aprovar_comprovantes_{tipo_refeicao}.html'
    return render(request, template, context)


@login_required
@user_passes_test(lambda u: u.is_staff, login_url='account_login')
def aprovar_comprovantes_almoco(request):
    """Lista comprovantes de almoço pendentes + ações"""
    return _aprovar_comprovantes(request, 'almoco')


@login_required
@user_passes_test(lambda u: u.is_staff, login_url='account_login')
def aprovar_comprovantes_jantar(request):
    """Lista comprovantes de jantar pendentes + ações"""
    return _aprovar_comprovantes(request, 'jantar')

