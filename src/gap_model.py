from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

from .gap_data import GAPInstance


@dataclass
class GurobiGAPResult:
    """Resultado principal devolvido após resolver uma instância."""

    instance: str
    objective_sense: str
    status: str
    objective_value: Optional[float]
    reference_value: Optional[float]
    absolute_gap_to_reference: Optional[float]
    runtime_seconds: float
    mip_gap: Optional[float]
    assignments: list[tuple[int, int]]  # pares (tarefa, agente), começando em 1 para facilitar a leitura


def solve_gap_with_gurobi(
    instance: GAPInstance,
    objective_sense: str = "max",
    time_limit: Optional[float] = None,
    mip_gap: Optional[float] = None,
    threads: Optional[int] = None,
    output_flag: bool = True,
) -> GurobiGAPResult:
    """Monta e resolve o modelo do GAP/PGA no Gurobi."""
    sense = objective_sense.lower().strip()
    if sense not in {"max", "min"}:
        raise ValueError("objective_sense deve ser 'max' ou 'min'.")

    try:
        import gurobipy as gp
        from gurobipy import GRB
    except ImportError as exc:
        raise ImportError(
            "O pacote gurobipy não está instalado. Instale com: pip install gurobipy. "
            "Também é necessário ter licença/ambiente do Gurobi configurado."
        ) from exc

    model = gp.Model(f"GAP_{instance.name}")
    model.Params.OutputFlag = 1 if output_flag else 0

    # Parâmetros opcionais do solver. Se não forem passados, o Gurobi usa o padrão.
    if time_limit is not None:
        model.Params.TimeLimit = float(time_limit)
    if mip_gap is not None:
        model.Params.MIPGap = float(mip_gap)
    if threads is not None:
        model.Params.Threads = int(threads)

    agents = range(instance.m)
    jobs = range(instance.n)

    # x[i,j] = 1 quando a tarefa j é atribuída ao agente i.
    x = model.addVars(agents, jobs, vtype=GRB.BINARY, name="x")

    # Soma dos ganhos/custos das atribuições escolhidas.
    obj = gp.quicksum(instance.costs[i][j] * x[i, j] for i in agents for j in jobs)
    model.setObjective(obj, GRB.MAXIMIZE if sense == "max" else GRB.MINIMIZE)

    # Cada tarefa deve ficar com exatamente um agente.
    model.addConstrs(
        (gp.quicksum(x[i, j] for i in agents) == 1 for j in jobs),
        name="atribuicao_unica",
    )

    # Cada agente só pode receber tarefas até o limite de sua capacidade.
    model.addConstrs(
        (gp.quicksum(instance.resources[i][j] * x[i, j] for j in jobs) <= instance.capacities[i]
         for i in agents),
        name="capacidade",
    )

    start = time.perf_counter()
    model.optimize()
    runtime = time.perf_counter() - start

    status_name = _status_to_name(model.Status, GRB)
    objective_value: Optional[float] = None
    assignments: list[tuple[int, int]] = []
    solver_gap: Optional[float] = None

    # Se o Gurobi encontrou solução, guardo o valor e as atribuições escolhidas.
    if model.SolCount > 0:
        objective_value = float(model.ObjVal)
        solver_gap = float(model.MIPGap) if hasattr(model, "MIPGap") else None
        for j in jobs:
            for i in agents:
                if x[i, j].X > 0.5:
                    assignments.append((j + 1, i + 1))
                    break

    # Comparo com a referência da OR-Library, quando ela existe.
    ref = instance.reference_value
    abs_gap_ref: Optional[float] = None
    if objective_value is not None and ref is not None:
        abs_gap_ref = abs(objective_value - ref)

    return GurobiGAPResult(
        instance=instance.name,
        objective_sense=sense,
        status=status_name,
        objective_value=objective_value,
        reference_value=float(ref) if ref is not None else None,
        absolute_gap_to_reference=abs_gap_ref,
        runtime_seconds=runtime,
        mip_gap=solver_gap,
        assignments=assignments,
    )


def _status_to_name(status_code: int, GRB) -> str:
    """Traduz o código numérico do Gurobi para um texto mais fácil de entender."""
    mapping = {
        GRB.OPTIMAL: "OPTIMAL",
        GRB.INFEASIBLE: "INFEASIBLE",
        GRB.INF_OR_UNBD: "INF_OR_UNBD",
        GRB.UNBOUNDED: "UNBOUNDED",
        GRB.TIME_LIMIT: "TIME_LIMIT",
        GRB.INTERRUPTED: "INTERRUPTED",
        GRB.SUBOPTIMAL: "SUBOPTIMAL",
    }
    return mapping.get(status_code, f"STATUS_{status_code}")
