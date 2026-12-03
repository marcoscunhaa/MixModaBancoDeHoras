# Mix Moda — Banco de Horas

Aplicativo desktop em Python para cadastrar funcionários, registrar movimentações de banco de horas e exportar relatórios Excel por loja.

## Requisitos
- Python 3.10 ou superior
- Windows ou Linux
- PyCharm (opcional)

## Instalação
Abra o terminal na pasta do projeto e execute:

```bash
python -m venv .venv
```

Windows:
```bash
.venv\Scripts\activate
```

Linux:
```bash
source .venv/bin/activate
```

Instale as dependências:
```bash
pip install -r requirements.txt
```

## Executar
```bash
python app.py
```

## Como funciona
- Cadastre funcionários com nome e loja.
- Registre horas positivas para crédito (horas extras) e negativas para desconto/compensação.
- Os dados são salvos automaticamente em `data/banco_horas.json`.
- Exporte um arquivo `.xlsx` com uma aba para cada loja.
- Na planilha, cada funcionário possui sua própria coluna e o saldo é calculado com fórmula `SUM`.

## Estrutura
- `app.py` — interface (menu lateral, painel, lançamentos e funcionários) e armazenamento em JSON.
- `theme.py` — cores da Mix Moda (vermelho e amarelo) e o estilo (QSS) de toda a interface.
- `exporter.py` — geração da planilha Excel, sem dependência de Qt.
- `tests/` — testes da exportação: `pip install pytest` e `python -m pytest tests`.

## Observações
- Lojas sem funcionários também entram na planilha (com um aviso), em vez de interromper a exportação.
- Se o Excel estiver com o arquivo aberto, o app avisa para fechá-lo antes de salvar de novo.
- O campo de horas usa formato decimal: `1,50` representa 1 hora e 30 minutos; `0,50` representa 30 minutos.
- Funcionários com lançamentos não podem ser excluídos para preservar o histórico. O cadastro pode ser editado.
- Faça cópias de segurança periódicas da pasta `data`.
