from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional

# Bom dia, Guido! Aqui estou extraindo os valores ótimos
# informados pela OR-Library para as instâncias gap1,...,gap12.
# Eles são usados apenas para comparar se o resultado encontrado pelo Gurobi está correto.

ORLIB_MAX_OPTIMA: dict[str, int] = {
    "c515-1": 336, "c515-2": 327, "c515-3": 339, "c515-4": 341, "c515-5": 326,
    "c520-1": 434, "c520-2": 436, "c520-3": 420, "c520-4": 419, "c520-5": 428,
    "c525-1": 580, "c525-2": 564, "c525-3": 573, "c525-4": 570, "c525-5": 564,
    "c530-1": 656, "c530-2": 644, "c530-3": 673, "c530-4": 647, "c530-5": 664,
    "c824-1": 563, "c824-2": 558, "c824-3": 564, "c824-4": 568, "c824-5": 559,
    "c832-1": 761, "c832-2": 759, "c832-3": 758, "c832-4": 752, "c832-5": 747,
    "c840-1": 942, "c840-2": 949, "c840-3": 968, "c840-4": 945, "c840-5": 951,
    "c848-1": 1133, "c848-2": 1134, "c848-3": 1141, "c848-4": 1117, "c848-5": 1127,
    "c1030-1": 709, "c1030-2": 717, "c1030-3": 712, "c1030-4": 723, "c1030-5": 706,
    "c1040-1": 958, "c1040-2": 963, "c1040-3": 960, "c1040-4": 947, "c1040-5": 947,
    "c1050-1": 1139, "c1050-2": 1178, "c1050-3": 1195, "c1050-4": 1171, "c1050-5": 1171,
    "c1060-1": 1451, "c1060-2": 1449, "c1060-3": 1433, "c1060-4": 1447, "c1060-5": 1446,
}


@dataclass(frozen=True)
class GAPInstance:
    """Guarda todos os dados de uma instância do problema.

    m: número de agentes.
    n: número de tarefas.
    costs: ganho/custo de colocar uma tarefa em um agente.
    resources: recurso consumido por essa escolha.
    capacities: limite de recurso de cada agente.
    """

    name: str
    m: int
    n: int
    costs: List[List[int]]
    resources: List[List[int]]
    capacities: List[int]
    reference_value: Optional[int] = None

    def validate(self) -> None:
        """Confere se as matrizes têm o tamanho esperado."""
        if self.m <= 0 or self.n <= 0:
            raise ValueError(f"Instância inválida {self.name}: m e n devem ser positivos.")
        if len(self.costs) != self.m or any(len(row) != self.n for row in self.costs):
            raise ValueError(f"Instância inválida {self.name}: matriz de custos deve ter dimensão m x n.")
        if len(self.resources) != self.m or any(len(row) != self.n for row in self.resources):
            raise ValueError(f"Instância inválida {self.name}: matriz de recursos deve ter dimensão m x n.")
        if len(self.capacities) != self.m:
            raise ValueError(f"Instância inválida {self.name}: vetor de capacidades deve ter tamanho m.")


def _read_ints(path: Path) -> list[int]:
    """Lê todos os números inteiros de um arquivo de instância."""
    text = path.read_text(encoding="utf-8", errors="ignore")
    values: list[int] = []

    for token in text.split():
        try:
            values.append(int(token))
        except ValueError as exc:
            raise ValueError(f"Token não inteiro encontrado em {path}: {token!r}") from exc

    return values


def infer_orlib_name(file_stem: str, m: int, n: int, set_index: int) -> str:
    """Monta o nome usado pela OR-Library para buscar o valor ótimo de referência.

    Exemplo: no arquivo gap1, a primeira instância com m=5 e n=15 vira c515-1.
    """
    stem = file_stem.lower().replace(".txt", "")
    if stem.startswith("gap") and stem[3:].isdigit():
        return f"c{m}{n}-{set_index}"
    return f"{stem}-{set_index}"


def parse_orlib_gap_file(path: str | Path) -> list[GAPInstance]:
    """Lê um arquivo GAP da OR-Library e devolve uma lista de instâncias.

    Cada arquivo pode ter mais de uma instância. Para cada uma, são lidos:
    quantidade de agentes e tarefas, matriz de custos, matriz de recursos e capacidades.
    """
    path = Path(path)
    tokens = _read_ints(path)
    if not tokens:
        raise ValueError(f"Arquivo vazio: {path}")

    pos = 0
    p = tokens[pos]  # quantidade de instâncias dentro do arquivo
    pos += 1
    instances: list[GAPInstance] = []

    for set_index in range(1, p + 1):
        if pos + 2 > len(tokens):
            raise ValueError(f"Arquivo {path} terminou antes de ler m e n do conjunto {set_index}.")
        m = tokens[pos]
        n = tokens[pos + 1]
        pos += 2

        # Matriz de custos: quanto se ganha/custa ao atribuir cada tarefa a cada um dos agentes.
        need = m * n
        if pos + need > len(tokens):
            raise ValueError(f"Arquivo {path} terminou antes de ler a matriz de custos do conjunto {set_index}.")
        flat_costs = tokens[pos:pos + need]
        pos += need
        costs = [flat_costs[i * n:(i + 1) * n] for i in range(m)]

        # Matriz de recursos: quanto cada tarefa consome em cada agente.
        if pos + need > len(tokens):
            raise ValueError(f"Arquivo {path} terminou antes de ler a matriz de recursos do conjunto {set_index}.")
        flat_resources = tokens[pos:pos + need]
        pos += need
        resources = [flat_resources[i * n:(i + 1) * n] for i in range(m)]

        # Capacidade máxima disponível em cada agente.
        if pos + m > len(tokens):
            raise ValueError(f"Arquivo {path} terminou antes de ler as capacidades do conjunto {set_index}.")
        capacities = tokens[pos:pos + m]
        pos += m

        name = infer_orlib_name(path.stem, m, n, set_index)
        instance = GAPInstance(
            name=name,
            m=m,
            n=n,
            costs=costs,
            resources=resources,
            capacities=capacities,
            reference_value=ORLIB_MAX_OPTIMA.get(name),
        )
        instance.validate()
        instances.append(instance)

    if pos != len(tokens):
        raise ValueError(f"Arquivo {path} possui {len(tokens) - pos} inteiros extras após a leitura das {p} instâncias.")

    return instances


def iter_gap_files(data_dir: str | Path, prefix: str = "gap") -> Iterable[Path]:
    """Lista os arquivos gap*.txt de uma pasta, em ordem alfabética."""
    data_dir = Path(data_dir)
    yield from sorted(data_dir.glob(f"{prefix}*.txt"))
