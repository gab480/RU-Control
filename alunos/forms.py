from django import forms
from .models import Carteira, ComprovantePix


class CarteiraForm(forms.ModelForm):
    """Form para upload/edição da carteirinha do aluno (QR Code)"""

    class Meta:
        model = Carteira
        fields = ['arquivo']
        widgets = {
            'arquivo': forms.ClearableFileInput(attrs={
                'accept': 'image/*',
                'class': 'hidden',
                'id': 'id_carteira_arquivo',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Se já existe instância (edição), arquivo não é obrigatório
        if self.instance.pk:
            self.fields['arquivo'].required = False

    def clean_arquivo(self):
        arquivo = self.cleaned_data.get('arquivo')
        # Em edição, arquivo pode ser None (manter atual)
        if not arquivo and not self.instance.pk:
            raise forms.ValidationError("Selecione uma imagem do QR Code.")

        if arquivo:
            # Valida extensão
            ext = arquivo.name.lower().split('.')[-1]
            if ext not in ['png', 'jpg', 'jpeg']:
                raise forms.ValidationError("Apenas imagens .png, .jpg ou .jpeg são permitidas.")

            # Valida tamanho (2MB)
            if arquivo.size > 2 * 1024 * 1024:
                raise forms.ValidationError("Arquivo deve ter no máximo 2MB.")

            # Valida MIME type
            if hasattr(arquivo, 'content_type') and arquivo.content_type not in ['image/png', 'image/jpeg']:
                raise forms.ValidationError("Arquivo deve ser imagem válida (PNG ou JPEG).")

        return arquivo


class ComprovantePixForm(forms.ModelForm):
    """Form para upload de comprovante PIX (aluno)"""

    class Meta:
        model = ComprovantePix
        fields = ['arquivo']
        widgets = {
            'arquivo': forms.ClearableFileInput(attrs={
                'accept': '.pdf',
                'class': 'hidden',
                'id': 'id_arquivo',
            }),
        }

    def __init__(self, *args, aluno=None, tipo_refeicao=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.aluno = aluno
        self.tipo_refeicao = tipo_refeicao

    def clean_arquivo(self):
        arquivo = self.cleaned_data.get('arquivo')
        if not arquivo:
            raise forms.ValidationError("Selecione um arquivo PDF.")

        # Valida extensão
        if not arquivo.name.lower().endswith('.pdf'):
            raise forms.ValidationError("Apenas arquivos PDF são permitidos.")

        # Valida tamanho (2MB)
        if arquivo.size > 2 * 1024 * 1024:
            raise forms.ValidationError("Arquivo deve ter no máximo 2MB.")

        # Valida MIME type básico
        if hasattr(arquivo, 'content_type') and arquivo.content_type != 'application/pdf':
            raise forms.ValidationError("Arquivo deve ser PDF válido.")

        return arquivo

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.aluno = self.aluno
        instance.tipo_refeicao = self.tipo_refeicao
        instance.nome_original = self.cleaned_data['arquivo'].name
        instance.tamanho_bytes = self.cleaned_data['arquivo'].size
        if commit:
            instance.save()
        return instance