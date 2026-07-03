from __future__ import annotations

import argparse
from pathlib import Path
from urllib.request import urlretrieve

# Endereço oficial dos arquivos do GAP na OR-Library.
BASE_URL = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files"

# Arquivos usados na validação principal do trabalho.
DEFAULT_FILES = [f"gap{i}.txt" for i in range(1, 13)]

# Arquivos extras da biblioteca. Eles existem, mas têm outro sentido de objetivo.
ALL_FILES = DEFAULT_FILES + ["gapa.txt", "gapb.txt", "gapc.txt", "gapd.txt"]


def download_files(output_dir: str | Path, files: list[str]) -> None:
    """Baixa os arquivos da OR-Library para a pasta indicada."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    for filename in files:
        url = f"{BASE_URL}/{filename}"
        target = output_dir / filename
        print(f"Baixando {url} -> {target}")
        urlretrieve(url, target)


def main() -> None:
    """Lê os argumentos do terminal e executa o download."""
    parser = argparse.ArgumentParser(description="Baixa instâncias GAP da OR-Library.")
    parser.add_argument("--output-dir", default="data", help="Pasta onde os arquivos serão salvos.")
    parser.add_argument(
        "--all",
        action="store_true",
        help="Baixa também gapa, gapb, gapc e gapd. Por padrão baixa gap1,...,gap12.",
    )
    args = parser.parse_args()

    files = ALL_FILES if args.all else DEFAULT_FILES
    download_files(args.output_dir, files)
    print("Download concluído.")


if __name__ == "__main__":
    main()
