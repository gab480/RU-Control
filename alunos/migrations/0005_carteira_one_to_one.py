# Generated migration to replace global Carteira with per-user OneToOne
from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        ('alunos', '0004_comprovantepix_pagamentodiario_and_more'),
    ]

    operations = [
        # Create new table with proper schema and final name
        migrations.CreateModel(
            name='Carteira',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('arquivo', models.ImageField(upload_to='carteiras/%Y/%m/%d/', verbose_name='QR Code da carteirinha')),
                ('criado_em', models.DateTimeField(auto_now_add=True, verbose_name='Criado em')),
                ('atualizado_em', models.DateTimeField(auto_now=True, verbose_name='Atualizado em')),
                ('aluno', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='carteira', to=settings.AUTH_USER_MODEL, verbose_name='Aluno')),
            ],
            options={
                'verbose_name': 'Carteirinha',
                'verbose_name_plural': 'Carteirinhas',
                'db_table': 'alunos_carteira',
            },
        ),
        # Drop old empty table (was created by old Carteira model with db_table='gestao_ru_qrcode_aluno')
        migrations.RunSQL(
            sql='DROP TABLE IF EXISTS "gestao_ru_qrcode_aluno";',
            reverse_sql='''
                CREATE TABLE "gestao_ru_qrcode_aluno" (
                    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
                    "carteira" varchar(100) NOT NULL
                );
            ''',
        ),
    ]