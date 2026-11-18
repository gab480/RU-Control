from django import forms
from .models import ChavePix
from alunos.models import ComprovantePix


class ChavePixForm(forms.ModelForm):
    """Formulário para criar/editar chave PIX"""

    class Meta:
        model = ChavePix
        fields = ['tipo', 'valor', 'descricao']
        widgets = {
            'tipo': forms.Select(attrs={
                'class': 'w-full px-4 py-3 bg-primary-100 dark:bg-gray-700 border border-primary-300 dark:border-gray-600 rounded-lg text-primary-900 dark:text-gray-100 focus:outline-none focus:ring-2 focus:ring-primary-400 focus:border-transparent transition-all'
            }),
            'valor': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 bg-primary-100 dark:bg-gray-700 border border-primary-300 dark:border-gray-600 rounded-lg text-primary-900 dark:text-gray-100 focus:outline-none focus:ring-2 focus:ring-primary-400 focus:border-transparent transition-all font-mono',
                'placeholder': 'Digite a chave PIX'
            }),
            'descricao': forms.Textarea(attrs={
                'class': 'w-full px-4 py-3 bg-primary-100 dark:bg-gray-700 border border-primary-300 dark:border-gray-600 rounded-lg text-primary-900 dark:text-gray-100 focus:outline-none focus:ring-2 focus:ring-primary-400 focus:border-transparent transition-all',
                'rows': 3,
                'placeholder': 'Descrição opcional'
            }),
        }
        labels = {
            'tipo': 'Tipo da Chave',
            'valor': 'Chave Pix',
            'descricao': 'Descrição',
        }

    def clean_valor(self):
        valor = self.cleaned_data['valor']
        # Remove formatação para salvar apenas números/caracteres
        return valor.strip()

    def clean(self):
        cleaned_data = super().clean()
        tipo = cleaned_data.get('tipo')
        valor = cleaned_data.get('valor')

        if tipo and valor:
            # Remove formatação para validação (inclui parênteses do telefone)
            valor_limpo = valor.replace('.', '').replace('/', '').replace('-', '').replace(' ', '').replace('(', '').replace(')', '')

            if tipo == 'cnpj' and len(valor_limpo) != 14:
                raise forms.ValidationError({'valor': 'CNPJ deve ter 14 dígitos'})
            elif tipo == 'cpf' and len(valor_limpo) != 11:
                raise forms.ValidationError({'valor': 'CPF deve ter 11 dígitos'})
            elif tipo == 'telefone' and len(valor_limpo) not in [10, 11]:
                raise forms.ValidationError({'valor': 'Telefone deve ter 10 ou 11 dígitos'})
            elif tipo == 'email' and '@' not in valor:
                raise forms.ValidationError({'valor': 'E-mail inválido'})

            # Salva valor limpo
            cleaned_data['valor'] = valor_limpo

        return cleaned_data


class ComprovanteDecisaoForm(forms.ModelForm):
    """Form para aprovar/recusar comprovante (gestão)"""

    ACAO_CHOICES = [
        ('aprovar', 'Aprovar'),
        ('recusar', 'Recusar'),
    ]

    acao = forms.ChoiceField(
        choices=ACAO_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'sr-only'}),  # Hidden, usamos botões no template
        label="Ação"
    )
    observacao = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3,
            'placeholder': 'Motivo da recusa (obrigatório se recusar)',
            'class': 'w-full px-4 py-2 bg-primary-100 dark:bg-gray-700 border border-primary-300 dark:border-gray-600 rounded-lg text-primary-900 dark:text-gray-100 focus:outline-none focus:ring-2 focus:ring-primary-400 focus:border-transparent transition-all'
        }),
        label="Observação / Motivo da recusa"
    )

    class Meta:
        model = ComprovantePix
        fields = []  # Não editamos campos do model diretamente

    def clean(self):
        cleaned = super().clean()
        acao = cleaned.get('acao')
        observacao = cleaned.get('observacao', '').strip()

        if acao == 'recusar' and not observacao:
            raise forms.ValidationError("Motivo da recusa é obrigatório.")

        return cleaned