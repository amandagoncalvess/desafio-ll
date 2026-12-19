# LeadFlow AI — protótipo demonstrativo

## Requisitos
- Python 3.10 ou superior
- Conexão com a internet para instalar as bibliotecas

## Instalação
Abra o terminal dentro desta pasta e execute:

```bash
python -m venv .venv
```

Windows:
```bash
.venv\Scripts\activate
```

macOS/Linux:
```bash
source .venv/bin/activate
```

Instale as dependências:
```bash
pip install -r requirements.txt
```

Execute:
```bash
streamlit run app.py
```

O navegador abrirá o protótipo localmente.

## O que demonstrar
1. Dashboard com conversão por criativo, CAC de mídia e receita bruta estimada.
2. Fila de leads priorizada por regras explicáveis.
3. Cadastro de lead e detecção de WhatsApp duplicado.
4. Normalização dos dois formatos de webhook do desafio.

## Limitações intencionais
É uma demonstração local com dados fictícios. Não envia WhatsApp, não acessa CRM nem Meta Ads. A classificação é baseada em regras simples, não em IA treinada. Para produção, seria necessário backend, banco de dados, autenticação, integrações oficiais, consentimento e controles de privacidade.
