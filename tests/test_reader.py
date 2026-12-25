"""Leitura de CPU e memória: Reading, Reader e ReadError (DET-01 §5.3 e RQ-7)."""

import importlib
import math
import sys
import time
from datetime import datetime
from types import SimpleNamespace

import pytest

from monitor.reader import Reader, ReadError, Reading

MB = 1024 * 1024


class FakePsutil:
    """Imita o pedaço do psutil que o Reader usa e anota cada chamada."""

    def __init__(self, cpu_values, percent=50.0, used=4096 * MB, total=8192 * MB):
        self.cpu_values = list(cpu_values)
        self.cpu_calls = 0
        self.memory_calls = 0
        self.percent = percent
        self.used = used
        self.total = total

    def cpu_percent(self, interval=None):
        self.cpu_calls += 1
        value = self.cpu_values.pop(0)
        if isinstance(value, Exception):
            raise value
        return value

    def virtual_memory(self):
        self.memory_calls += 1
        if isinstance(self.percent, Exception):
            raise self.percent
        return SimpleNamespace(percent=self.percent, used=self.used, total=self.total)


def test_first_cpu_call_is_discarded_when_reader_is_created():
    fake = FakePsutil(cpu_values=[0.0, 37.5])
    reader = Reader(psutil_module=fake)
    assert fake.cpu_calls == 1, "a primeira chamada de CPU acontece ao criar o Reader"
    reading = reader.read()
    assert fake.cpu_calls == 2
    assert reading.cpu_percent == 37.5, "read() devolve a segunda chamada, nunca a primeira zerada"


def test_read_returns_reading_with_all_fields():
    fake = FakePsutil(cpu_values=[0.0, 12.0], percent=40.0, used=3000 * MB, total=8000 * MB)
    reading = Reader(psutil_module=fake).read()
    assert isinstance(reading, Reading)
    assert reading.cpu_percent == 12.0
    assert reading.memory_percent == 40.0
    assert reading.memory_used_mb == pytest.approx(3000.0)
    assert reading.memory_total_mb == pytest.approx(8000.0)
    assert isinstance(reading.read_at, datetime)
    assert reading.read_at.tzinfo is not None, "read_at leva o fuso do laptop"
    assert reading.read_at.utcoffset() == datetime.now().astimezone().utcoffset()


def test_psutil_failure_on_first_call_becomes_read_error():
    fake = FakePsutil(cpu_values=[OSError("acesso negado")])
    with pytest.raises(ReadError, match="acesso negado"):
        Reader(psutil_module=fake)


def test_psutil_cpu_failure_on_read_becomes_read_error():
    fake = FakePsutil(cpu_values=[0.0, RuntimeError("falha do psutil")])
    reader = Reader(psutil_module=fake)
    with pytest.raises(ReadError, match="falha do psutil"):
        reader.read()


def test_psutil_memory_failure_becomes_read_error():
    fake = FakePsutil(cpu_values=[0.0, 10.0], percent=OSError("memória indisponível"))
    reader = Reader(psutil_module=fake)
    with pytest.raises(ReadError, match="memória indisponível"):
        reader.read()


@pytest.mark.parametrize(
    "cpu, percent, used, total, motivo",
    [
        (-0.1, 50.0, 1 * MB, 2 * MB, "cpu_percent"),
        (100.1, 50.0, 1 * MB, 2 * MB, "cpu_percent"),
        (math.nan, 50.0, 1 * MB, 2 * MB, "cpu_percent"),
        ("10", 50.0, 1 * MB, 2 * MB, "cpu_percent"),
        (None, 50.0, 1 * MB, 2 * MB, "cpu_percent"),
        (True, 50.0, 1 * MB, 2 * MB, "cpu_percent"),
        (10.0, -1.0, 1 * MB, 2 * MB, "memory_percent"),
        (10.0, 101.0, 1 * MB, 2 * MB, "memory_percent"),
        (10.0, math.inf, 1 * MB, 2 * MB, "memory_percent"),
        (10.0, "50", 1 * MB, 2 * MB, "memory_percent"),
        (10.0, 50.0, 3 * MB, 2 * MB, "maior que a total"),
        (10.0, 50.0, -1, 2 * MB, "memory_used"),
        (10.0, 50.0, 0, 0, "memory_total"),
        (10.0, 50.0, 1 * MB, "2", "memory_total"),
    ],
)
def test_impossible_value_becomes_read_error(cpu, percent, used, total, motivo):
    fake = FakePsutil(cpu_values=[0.0, cpu], percent=percent, used=used, total=total)
    reader = Reader(psutil_module=fake)
    with pytest.raises(ReadError, match=motivo):
        reader.read()


def test_limits_are_accepted():
    fake = FakePsutil(cpu_values=[0.0, 100.0], percent=0.0, used=0, total=1 * MB)
    reading = Reader(psutil_module=fake).read()
    assert reading.cpu_percent == 100.0
    assert reading.memory_percent == 0.0
    assert reading.memory_used_mb == 0.0


def test_importing_module_reads_nothing(monkeypatch):
    import psutil

    calls = []
    monkeypatch.setattr(psutil, "cpu_percent", lambda *a, **k: calls.append("cpu") or 0.0)
    monkeypatch.setattr(psutil, "virtual_memory", lambda *a, **k: calls.append("mem"))
    monkeypatch.delitem(sys.modules, "monitor.reader", raising=False)
    importlib.import_module("monitor.reader")
    assert calls == [], "importar monitor.reader não pode ler CPU nem memória"


def test_real_reading_from_this_laptop_is_within_limits():
    reader = Reader()
    time.sleep(0.2)
    reading = reader.read()
    assert 0.0 <= reading.cpu_percent <= 100.0
    assert 0.0 <= reading.memory_percent <= 100.0
    assert 0.0 < reading.memory_total_mb
    assert 0.0 <= reading.memory_used_mb <= reading.memory_total_mb
    assert reading.read_at.tzinfo is not None
