"""
Comando para expirar comprovantes PIX com mais de 15 dias pendentes
e remover seus arquivos físicos do storage.
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from alunos.models import ComprovantePix


class Command(BaseCommand):
    help = 'Expira comprovantes PIX pendentes com mais de 15 dias e remove arquivos físicos'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dias',
            type=int,
            default=15,
            help='Número de dias para considerar comprovante como expirado (padrão: 15)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Apenas mostra o que seria feito, sem alterar o banco',
        )
        parser.add_argument(
            '--apagar-arquivos',
            action='store_true',
            help='Remove também os arquivos físicos dos comprovantes expirados',
        )

    def handle(self, *args, **options):
        dias = options['dias']
        dry_run = options['dry_run']
        apagar_arquivos = options['apagar_arquivos']

        cutoff = timezone.now() - timedelta(days=dias)

        # Buscar comprovantes pendentes antigos
        expirados = ComprovantePix.objects.filter(
            status='pendente',
            criado_em__lt=cutoff
        ).select_related('aluno')

        count = expirados.count()

        if count == 0:
            self.stdout.write(
                self.style.SUCCESS(f'✓ Nenhum comprovante pendente com mais de {dias} dias encontrado.')
            )
            return

        self.stdout.write(f'Encontrados {count} comprovante(s) pendente(s) com mais de {dias} dias:')

        for comp in expirados:
            arquivo_info = ''
            if comp.arquivo:
                try:
                    tamanho = comp.arquivo.size
                    arquivo_info = f' (arquivo: {comp.nome_original}, {tamanho} bytes)'
                except Exception:
                    arquivo_info = ' (arquivo: erro ao ler)'
            self.stdout.write(
                f'  - PK={comp.pk} | Aluno={comp.aluno.username} | '
                f'Tipo={comp.get_tipo_refeicao_display()} | '
                f'Criado={comp.criado_em.strftime("%d/%m/%Y %H:%M")}{arquivo_info}'
            )

        if dry_run:
            self.stdout.write(
                self.style.WARNING('\n[DRY-RUN] Nenhuma alteração realizada. Rode sem --dry-run para aplicar.')
            )
            return

        # Atualizar status para expirado
        atualizados = 0
        arquivos_removidos = 0
        arquivos_erro = 0

        for comp in expirados:
            # Remover arquivo físico se solicitado
            if apagar_arquivos and comp.arquivo:
                try:
                    comp.arquivo.delete(save=False)
                    arquivos_removidos += 1
                    self.stdout.write(f'  🗑 Arquivo removido: {comp.nome_original}')
                except Exception as e:
                    arquivos_erro += 1
                    self.stdout.write(
                        self.style.ERROR(f'  ✗ Erro ao remover arquivo {comp.nome_original}: {e}')
                    )

            # Atualizar status
            comp.status = 'expirado'
            comp.decidido_em = timezone.now()
            comp.save(update_fields=['status', 'decidido_em', 'atualizado_em'])
            atualizados += 1

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS(f'✓ {atualizados} comprovante(s) marcado(s) como EXPIRADO'))
        if apagar_arquivos:
            self.stdout.write(self.style.SUCCESS(f'✓ {arquivos_removidos} arquivo(s) físico(s) removido(s)'))
            if arquivos_erro:
                self.stdout.write(self.style.ERROR(f'✗ {arquivos_erro} erro(s) ao remover arquivos'))