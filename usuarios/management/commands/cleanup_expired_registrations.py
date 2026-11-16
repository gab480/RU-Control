"""
Management command para limpar solicitações de cadastro expiradas.
Pode ser executado via cron diário: python manage.py cleanup_expired_registrations
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from usuarios.models import PendingRegistration


class Command(BaseCommand):
    help = 'Marca como expiradas as solicitações de cadastro que passaram do prazo e remove as muito antigas'

    def add_arguments(self, parser):
        parser.add_argument(
            '--delete-old',
            action='store_true',
            help='Remove solicitações expiradas há mais de 30 dias (limpeza profunda)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Mostra o que seria feito sem alterar o banco',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        delete_old = options['delete_old']

        now = timezone.now()

        # 1. Marcar pendentes expirados como EXPIRADO
        expirados = PendingRegistration.objects.filter(
            status=PendingRegistration.Status.PENDENTE,
            expires_at__lt=now
        )
        count_expirados = expirados.count()

        if count_expirados > 0:
            if not dry_run:
                for p in expirados:
                    p.status = PendingRegistration.Status.EXPIRADO
                    p.save(update_fields=['status'])
            self.stdout.write(
                self.style.SUCCESS(
                    f'{"[DRY-RUN] " if dry_run else ""}{count_expirados} solicitação(ões) marcada(s) como EXPIRADA(s)'
                )
            )
        else:
            self.stdout.write('Nenhuma solicitação pendente expirada encontrada.')

        # 2. Opcional: remover expirados antigos (mais de 30 dias)
        if delete_old:
            cutoff = now - timezone.timedelta(days=30)
            antigos = PendingRegistration.objects.filter(
                status=PendingRegistration.Status.EXPIRADO,
                expires_at__lt=cutoff
            )
            count_antigos = antigos.count()

            if count_antigos > 0:
                if not dry_run:
                    # Deleta também arquivos se houver (não tem no modelo atual)
                    antigos.delete()
                self.stdout.write(
                    self.style.SUCCESS(
                        f'{"[DRY-RUN] " if dry_run else ""}{count_antigos} solicitação(ões) antiga(s) removida(s) (expiradas há >30 dias)'
                    )
                )
            else:
                self.stdout.write('Nenhuma solicitação antiga para remover.')

        if dry_run:
            self.stdout.write(
                self.style.WARNING('DRY-RUN: Nenhuma alteração foi feita no banco de dados.')
            )