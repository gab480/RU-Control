# RU Control

Sistema de gestão do Restaurante Universitário (RU) para controle de cardápios, horários, pagamentos via PIX, check-in de refeições e aprovação de cadastros de funcionários.

---

## 📋 Funcionalidades

### 🍽️ **Gestão de Cardápios**
- Upload de planilhas Excel/CSV para almoço e jantar
- Edição inline por dia da semana
- Visualização semanal para equipe e alunos

### ⏰ **Horários de Funcionamento**
- Configuração por dia da semana (segunda a domingo)
- Status: Aberto, Apenas Almoço, Apenas Jantar, Fechado
- Publicação controlada

### 💳 **Pagamentos PIX**
- Chave PIX institucional (apenas uma ativa)
- Upload de comprovantes pelos alunos (PDF, máx 2MB)
- Aprovação/rejeição pela equipe com registro automático de check-in
- Expiração automática após 15 dias

### 👥 **Controle de Acesso**
- **Equipe RU** (`/gestao/`): staff/superuser — cardápios, horários, PIX, aprovações
- **Alunos** (`/alunos/`): não-staff — cardápio do dia, carteirinha, comprovantes
- **Middleware** separa automaticamente as áreas

### ✅ **Aprovação de Cadastros**
- Cadastro convencional (email/senha) → vai para fila de aprovação
- Login social **apenas** `@alunos.ufersa.edu.br` (Google OAuth) → ativa direto no grupo `AlunosRU`
- Fiscal (`nutricionista_fiscal`) aprova/rejeita com notificação por email
- Expiração automática de solicitações pendentes (7 dias)

### 📱 **Carteirinha Digital**
- Upload de QR Code da carteirinha (PNG/JPG, máx 2MB)
- Visualização na área do aluno

---

## 🛠️ Stack Tecnológica

| Camada | Tecnologia |
|---|---|
| **Backend** | Django 5.2, Python 3.12+ |
| **Auth** | django-allauth (local + Google OAuth) |
| **Frontend** | Tailwind CSS 3.4 + Bootstrap 5.3 + Bootstrap Icons |
| **Banco** | SQLite (dev) / PostgreSQL (prod) |
| **Planilhas** | pandas + openpyxl |
| **Email** | Console (dev) / SMTP (prod) |

---

## 🚀 Instalação

### Pré-requisitos
- Python 3.12+
- Node.js 18+ (para Tailwind)
- Git

### 1. Clone o repositório
```bash
git clone https://github.com/seu-usuario/RU-Control.git
cd ru_control
```

### 2. Backend (Django)
```bash
# Criar e ativar virtualenv
python -m venv venv_ruc
source venv_ruc/bin/activate  # Linux/Mac
# venv_ruc\Scripts\activate   # Windows

# Instalar dependências
pip install -r requirements.txt

# Configurar variáveis de ambiente (opcional)
cp .env.example .env  # edite se necessário

# Migrations e superuser
python manage.py migrate
python manage.py createsuperuser  # crie o fiscal: username=nutricionista_fiscal

# Rodar servidor
python manage.py runserver
```

### 3. Frontend (Tailwind CSS)
```bash
# Instalar dependências
npm install

# Build único
npx tailwindcss -i static/css/input.css -o static/css/output.css

# Ou modo watch (desenvolvimento)
npm run tailwind-watch
```

### 4. Desenvolvimento integrado (opcional)
```bash
# Roda Django + Tailwind watch juntos
make dev
```

---

## ⚙️ Configurações Importantes

### Variáveis de Ambiente (`.env`)
```env
DEBUG=True
SECRET_KEY=sua-chave-secreta
ALLOWED_HOSTS=localhost,127.0.0.1

# Google OAuth (configure no Django Admin > Social Applications)
# SOCIAL_AUTH_GOOGLE_CLIENT_ID=...
# SOCIAL_AUTH_GOOGLE_SECRET=...

# Email (produção)
# EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
# EMAIL_HOST=smtp.gmail.com
# EMAIL_PORT=587
# EMAIL_USE_TLS=True
# EMAIL_HOST_USER=seu@email.com
# EMAIL_HOST_PASSWORD=sua-senha-app
```

### Criar usuário fiscal
```bash
python manage.py createsuperuser --username nutricionista_fiscal --email fiscal@ufersa.edu.br
```
> O username **deve ser** `nutricionista_fiscal` (configurado em `RU_FISCAL_USERNAME` no settings).

### Google OAuth (para alunos)
1. Acesse [Google Cloud Console](https://console.cloud.google.com/)
2. Crie credenciais OAuth 2.0
3. No Django Admin: **Social Applications** → **Add** → Provider: Google → Client ID/Secret
4. Adicione o site (Site ID=1)
5. Domínios permitidos: `alunos.ufersa.edu.br` (hardcoded no adapter)

---

## 📁 Estrutura do Projeto

```
ru_control/
├── ru_control_app/          # Settings, URLs, WSGI/ASGI
├── usuarios/                # Auth, aprovação, middleware, adapters allauth
├── gestao_ru/               # Área da equipe: cardápios, horários, PIX, aprovações
├── alunos/                  # Área do aluno: home, cardápios, carteirinha, comprovantes
├── previsao/                # (futuro) Previsão de demanda
├── templates/               # Templates organizados por app
│   ├── gestao/
│   ├── alunos/
│   ├── account/             # allauth overrides
│   ├── socialaccount/       # Google OAuth templates
│   └── emails/              # Templates de email
├── static/
│   ├── css/                 # input.css + output.css (Tailwind)
│   ├── js/                  # main.js (tema) + table-full-width.js
│   └── img/                 # Logo, etc.
├── media/                   # Uploads (cardápios, comprovantes, carteirinhas)
├── manage.py
├── requirements.txt
├── package.json
├── tailwind.config.js
└── makefile
```

---

## 🔐 Permissões e Grupos

| Grupo | Permissões | Acesso |
|---|---|---|
| `EquipeRU` | is_staff=True | `/gestao/*` |
| `AlunosRU` | is_staff=False | `/alunos/*` |

> Criados automaticamente ao aprovar cadastro / login social.

---

## 📧 Emails do Sistema

Templates em `templates/emails/`:
- `pending_registration_notify` → Fiscal: nova solicitação
- `registration_approved` → Usuário: aprovado
- `registration_rejected` → Usuário: rejeitado
- `novo_comprovante_pix_notify` → Fiscal: novo comprovante PIX

---

## 🧪 Testes

```bash
python manage.py test
```

---

## 📦 Deploy (Produção)

1. `DEBUG=False`
2. `ALLOWED_HOSTS=seu-dominio.com`
3. `SECRET_KEY` forte (gere com `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`)
4. Banco PostgreSQL
5. `EMAIL_BACKEND=smtp`
6. `python manage.py collectstatic`
7. Configure proxy reverso (Nginx) + Gunicorn/uWSGI
8. HTTPS obrigatório (Google OAuth exige)

---

## 📄 Licença

Projeto acadêmico — TCC. Uso interno UFERSA.

---

## 👨‍💻 Autor

**Luan** — Desenvolvido como Trabalho de Conclusão de Curso.
