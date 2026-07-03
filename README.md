# Problema Generalizado de Atribuição (PGA/GAP) com Gurobi

Implementação em Python/Gurobi de uma formulação inteira binária para o Problema Generalizado de Atribuição, com base no artigo:

> Senne, E. L. F.; Lorena, L. A. N.; Salomão, S. N. A. **Métodos de geração de colunas para problemas de atribuição**. Produção, 2007.

## Formulação implementada

Variável binária:

```text
x[i,j] = 1 se a tarefa j for atribuída ao agente i; 0 caso contrário.
```

Função objetivo:

```text
max/min sum_i sum_j c[i,j] * x[i,j]
```

Restrições:

```text
sum_i x[i,j] = 1                      para toda tarefa j
sum_j r[i,j] * x[i,j] <= b[i]         para todo agente i
x[i,j] ∈ {0,1}
```

Para `gap1` a `gap12` da OR-Library, usar maximização. Para a formulação de custo mínimo do artigo, usar minimização quando os dados forem de custo.

## Estrutura

```text
src/gap_data.py       Leitura das instâncias da OR-Library e valores ótimos de referência
src/gap_model.py      Modelo matemático em Gurobi
src/download_data.py  Download das instâncias da OR-Library
src/run_gap.py        Script principal de execução
requirements.txt      Dependências
```

## Instalação

```bash
python -m venv .venv
source .venv/bin/activate      # Linux/Mac
# .venv\Scripts\activate       # Windows PowerShell
pip install -r requirements.txt
```

Também é necessário ter o Gurobi instalado e uma licença válida/configurada.

## Baixar dados da OR-Library

```bash
python -m src.download_data --output-dir data
```

## Rodar uma instância

```bash
python -m src.run_gap --file data/gap1.txt --objective max --quiet
```

O arquivo `gap1.txt` possui 5 problemas. O script executa todos eles e compara com os valores ótimos de referência quando disponíveis.

## Rodar em lote

```bash
python -m src.run_gap --batch --data-dir data --objective max --quiet --output results/resultados_gap.csv
```
