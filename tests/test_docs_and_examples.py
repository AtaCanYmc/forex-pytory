import importlib.util
from pathlib import Path

from forex_pytory.core.indicators import IndicatorRegistry
from forex_pytory.core.surprise import compute_historical_surprise_stats


def test_docs_intelligence_examples_offline():
    reg = IndicatorRegistry()
    res = reg.resolve("Core CPI m/m")
    assert res.status == "resolved"
    assert res.indicator_id == "CORE_CPI_MOM"

    stats = compute_historical_surprise_stats(
        "0.4%",
        "0.1%",
        [("0.2%", "0.1%"), ("0.3%", "0.1%"), ("0.4%", "0.1%")],
        higher_is_better=True,
    )
    assert stats.status == "ok"


def test_sync_wiki_reproducible(tmp_path):
    spec = importlib.util.spec_from_file_location(
        "sync_wiki",
        Path(__file__).resolve().parent.parent / "scripts" / "sync_wiki.py",
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    written = mod.sync_wiki(Path(__file__).resolve().parent.parent, tmp_path)
    assert "Home.md" in written
    assert "_Sidebar.md" in written
    assert (tmp_path / "Economic-Intelligence.md").exists()
    assert (tmp_path / "Operations.md").exists()
