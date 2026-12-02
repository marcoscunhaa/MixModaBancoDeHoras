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

## Observações
- O campo de horas usa formato decimal: `1,50` representa 1 hora e 30 minutos; `0,50` representa 30 minutos.
- Funcionários com lançamentos não podem ser excluídos para preservar o histórico. O cadastro pode ser editado.
- Faça cópias de segurança periódicas da pasta `data`.
