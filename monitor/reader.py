"""Leitura de CPU e memória do laptop (DET-01 §5.3 e RQ-7).

Importar este módulo não lê nada. Não há laço nem relógio aqui: quem repete a leitura é o servidor.
Falha do psutil ou valor impossível vira ReadError com o motivo, nunca um número inventado.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime

import psutil

BYTES_PER_MB = 1024 * 1024


class ReadError(Exception):
    """A leitura de CPU ou memória falhou; a mensagem traz o motivo."""


@dataclass(frozen=True)
class Reading:
    """Uma leitura de CPU e memória, com a hora no fuso do laptop."""

    read_at: datetime
    cpu_percent: float
    memory_percent: float
    memory_used_mb: float
    memory_total_mb: float


def _number(name: str, value: object) -> float:
    """Confere que o valor é um número finito; senão, ReadError com o motivo."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ReadError(f"{name} não é numérico: {value!r}")
    number = float(value)
    if not math.isfinite(number):
        raise ReadError(f"{name} não é um número finito: {value!r}")
    return number


def _percent(name: str, value: object) -> float:
    number = _number(name, value)
    if not 0.0 <= number <= 100.0:
        raise ReadError(f"{name} fora de 0 a 100: {number}")
    return number


class Reader:
    """Lê CPU e memória pelo psutil.

    Ao ser criado, faz e descarta a primeira chamada de CPU, que o psutil devolve zerada.
    """

    def __init__(self, psutil_module=None) -> None:
        self._psutil = psutil_module if psutil_module is not None else psutil
        try:
            self._psutil.cpu_percent(interval=None)
        except Exception as exc:
            raise ReadError(f"falha do psutil na primeira leitura de CPU: {exc}") from exc

    def read(self) -> Reading:
        """Devolve uma leitura conferida; levanta ReadError se o psutil falhar ou o valor for impossível."""
        try:
            cpu = self._psutil.cpu_percent(interval=None)
            memory = self._psutil.virtual_memory()
        except Exception as exc:
            raise ReadError(f"falha do psutil: {exc}") from exc
        read_at = datetime.now().astimezone()

        cpu_percent = _percent("cpu_percent", cpu)
        memory_percent = _percent("memory_percent", getattr(memory, "percent", None))
        used = _number("memory_used", getattr(memory, "used", None))
        total = _number("memory_total", getattr(memory, "total", None))
        if total <= 0:
            raise ReadError(f"memory_total precisa ser maior que zero: {total}")
        if used < 0:
            raise ReadError(f"memory_used negativa: {used}")
        if used > total:
            raise ReadError(f"memória usada ({used}) maior que a total ({total})")

        return Reading(
            read_at=read_at,
            cpu_percent=cpu_percent,
            memory_percent=memory_percent,
            memory_used_mb=used / BYTES_PER_MB,
            memory_total_mb=total / BYTES_PER_MB,
        )
