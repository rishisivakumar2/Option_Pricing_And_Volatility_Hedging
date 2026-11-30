"""Execute and save the validation notebook using this Python interpreter.

Run from the repository root with:
    .venv/Scripts/python.exe scripts/run_validation_notebook.py
"""

import os
from pathlib import Path
import sys

import nbformat
from nbclient import NotebookClient


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    notebook_path = root / "notebooks" / "01_black_scholes_validation.ipynb"
    # Keep plotting's font cache within the workspace during headless execution.
    os.environ.setdefault("MPLCONFIGDIR", str(root / ".pytest_cache" / "matplotlib"))
    notebook = nbformat.read(notebook_path, as_version=4)
    nbformat.validate(notebook)
    client = NotebookClient(notebook, timeout=180, kernel_name="python3", allow_errors=False)
    manager = client.create_kernel_manager()
    # Set only the in-memory kernel command; no user kernelspec is installed.
    manager.kernel_spec.argv = [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"]
    client.execute(cwd=str(root))
    nbformat.validate(notebook)
    nbformat.write(notebook, notebook_path)
    count = sum(cell.cell_type == "code" for cell in notebook.cells)
    print(f"Executed {count} code cells successfully: {notebook_path.name}")


if __name__ == "__main__":
    main()
