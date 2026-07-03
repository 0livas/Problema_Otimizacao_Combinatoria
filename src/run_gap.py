from __future__ import annotations

import argparse
import csv
from pathlib import Path

from .gap_data import GAPInstance, iter_gap_files, parse_orlib_gap_file
from .gap_model import solve_gap_with_gurobi


def solve_instances(
    instances: list[GAPInstance],
    objective_sense: str,
    time_limit: float | None,
    mip_gap: float | None,
    threads: int | None,
    output_flag: bool,
) -> list[dict[str, object]]:
    """Resolve uma lista de instâncias e organiza os resultados em linhas."""
    rows: list[dict[str, object]] = []

    for inst in instances:
        print(f"\n=== Resolvendo {inst.name} | m={inst.m}, n={inst.n} | sentido={objective_sense} ===")
        result = solve_gap_with_gurobi(
            inst,
            objective_sense=objective_sense,
            time_limit=time_limit,
            mip_gap=mip_gap,
            threads=threads,
            output_flag=output_flag,
        )

        # Esta linha será salva depois no CSV final.
        row = {
            "instancia": result.instance,
            "sentido": result.objective_sense,
            "status": result.status,
            "valor_objetivo": result.objective_value,
            "valor_referencia": result.reference_value,
            "diferenca_abs_referencia": result.absolute_gap_to_reference,
            "tempo_segundos": result.runtime_seconds,
            "mip_gap_solver": result.mip_gap,
            "num_atribuicoes": len(result.assignments),
        }
        rows.append(row)

        print(f"Status: {result.status}")
        print(f"Valor objetivo: {result.objective_value}")
        if result.reference_value is not None:
            print(f"Referência OR-Library: {result.reference_value}")
            print(f"Diferença absoluta: {result.absolute_gap_to_reference}")
        print(f"Tempo: {result.runtime_seconds:.4f} s")

    return rows


def write_csv(rows: list[dict[str, object]], output_path: str | Path) -> None:
    """Salva os resultados em CSV."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if not rows:
        print("Nenhum resultado para salvar.")
        return

    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nResultados salvos em: {output_path}")


def main() -> None:
    """Ponto de entrada do programa chamado pelo terminal."""
    parser = argparse.ArgumentParser(description="Resolve instâncias GAP/PGA da OR-Library com Gurobi.")
    parser.add_argument("--file", help="Arquivo de instância, ex.: data/gap1.txt.")
    parser.add_argument("--data-dir", default="data", help="Pasta com arquivos gap*.txt para execução em lote.")
    parser.add_argument("--batch", action="store_true", help="Resolve todos os arquivos gap*.txt encontrados em --data-dir.")
    parser.add_argument("--objective", choices=["max", "min"], default="max", help="Sentido da função objetivo.")
    parser.add_argument("--time-limit", type=float, default=None, help="Limite de tempo por instância, em segundos.")
    parser.add_argument("--mip-gap", type=float, default=None, help="Gap relativo aceito pelo Gurobi, ex.: 0.001.")
    parser.add_argument("--threads", type=int, default=None, help="Número de threads do Gurobi.")
    parser.add_argument("--quiet", action="store_true", help="Desativa o log detalhado do Gurobi.")
    parser.add_argument("--output", default="results/resultados_gap.csv", help="CSV de saída.")
    args = parser.parse_args()

    instances: list[GAPInstance] = []

    if args.batch:
        # No lote padrão usamos gap1,...,gap12, que têm valores de referência de maximização.
        for file_path in iter_gap_files(args.data_dir, prefix="gap"):
            if file_path.stem.lower() in {"gapa", "gapb", "gapc", "gapd"}:
                continue
            print(f"Lendo {file_path}")
            instances.extend(parse_orlib_gap_file(file_path))
    else:
        if not args.file:
            raise SystemExit("Use --file data/gap1.txt ou --batch.")
        instances = parse_orlib_gap_file(args.file)

    rows = solve_instances(
        instances,
        objective_sense=args.objective,
        time_limit=args.time_limit,
        mip_gap=args.mip_gap,
        threads=args.threads,
        output_flag=not args.quiet,
    )
    write_csv(rows, args.output)


if __name__ == "__main__":
    main()
