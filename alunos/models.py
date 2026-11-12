from django.db import models


class Carteira(models.Model):

    carteira = models.FileField(upload_to='carteiras/', verbose_name='QR code da carteirinha', help_text='Arquivo de imagem (.png, .jpg)')

    class Meta:
        db_table = 'gestao_ru_qrcode_aluno'
        verbose_name = "QR Code do Aluno"
        verbose_name_plural = "QR Codes dos Alunos"

    def __str__(self):
        return f"QR Code - #{self.id}"