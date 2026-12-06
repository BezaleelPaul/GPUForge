from __future__ import annotations

from gpuforge.compatibility.matrix import evaluate, find
from gpuforge.core.schema import GpuInfo


def test_find_intel_hd620():
    entry = find("intel", "HD Graphics 620", "8086:5916")
    assert entry["vendor"] == "intel"
    assert any("FSR" in item for item in entry["supported"])


def test_find_unknown_vendor_falls_back():
    entry = find("mystery", "Unknown", "ffff:ffff")
    assert entry["vendor"] == "generic"


def test_evaluate_gpu():
    gpu = GpuInfo(vendor="intel", name="HD Graphics 620", pci_id="8086:5916")
    result = evaluate(gpu)
    assert result["matched_model"] == "HD Graphics 620"
    assert result["pci_id"] == "8086:5916"


def test_evaluate_no_gpu():
    result = evaluate(None)
    assert result["vendor"] == "generic"
    assert "no GPU" in result["matched_model"]
