# Simulador Financeiro de Investimentos

Aplicação web em Python + Flask para simulação de investimentos com juros compostos,
gráficos, comparação de cenários, histórico em SQLite e exportação em PDF.

## Tecnologias
- Python 3, Flask
- HTML5, CSS3, Bootstrap 5, JavaScript
- SQLite
- Matplotlib (gráficos estáticos) + Chart.js (gráfico interativo)
- ReportLab (PDF)

## Estrutura
```
simulador-investimentos/
├── app.py
├── database.db          (criado automaticamente na 1ª execução)
├── requirements.txt
├── templates/
│   ├── index.html
│   ├── resultado.html
│   └── historico.html
├── static/
│   ├── css/style.css
│   ├── js/script.js
│   └── graficos/        (gráficos PNG gerados)
└── README.md
```

## Instalação

```bash
pip install -r requirements.txt
python app.py
```

Abra: http://127.0.0.1:5000

## Funcionalidades
- Simulação com juros compostos (valor inicial, aporte, taxa, tempo)
- **Simulação em tempo real** via AJAX (sem recarregar a página)
- Gráfico de crescimento (Matplotlib + Chart.js interativo)
- Comparação de cenários Conservador (5%), Moderado (10%), Agressivo (15%)
- Histórico salvo em SQLite
- Exportação em **PDF** com gráfico
- **Modo escuro**, animações suaves, barra de progresso, indicador de lucro %
- Validações de campos (negativos, vazios, taxa/tempo zero)
