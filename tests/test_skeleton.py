"""Esqueleto do projeto: o pacote e a dependência importam, e a pasta dados fica fora do git."""

import importlib
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_monitor_package_imports():
    module = importlib.import_module("monitor")
    assert Path(module.__file__).resolve().parent == PROJECT_ROOT / "monitor"


def test_psutil_imports():
    psutil = importlib.import_module("psutil")
    assert hasattr(psutil, "cpu_percent")
    assert hasattr(psutil, "virtual_memory")


def test_database_file_is_ignored_by_git():
    # Regra do domínio: a pasta dados, onde fica o banco, nunca vai para o git.
    result = subprocess.run(
        ["git", "check-ignore", "--quiet", "dados/monitor.db"],
        cwd=PROJECT_ROOT,
        capture_output=True,
    )
    assert result.returncode == 0, "dados/monitor.db não está ignorado pelo git"
