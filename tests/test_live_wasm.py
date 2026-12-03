import pathlib

DEMO = pathlib.Path(__file__).resolve().parent.parent / "demo"


def test_browser_engine_is_shipped_and_wired():
    assert (DEMO / "relate" / "relate_bg.wasm").stat().st_size > 1_000_000
    assert (DEMO / "relate" / "relate.js").exists() and (DEMO / "relate" / "live.js").exists()
    app = (DEMO / "app.html").read_text()
    assert 'src="relate/live.js"' in app and "RelateLive.run(" in app and "RelateLive.removeEdge(" in app and "RelateLive.whatif(" in app and "RelateLive.nameSearch(" in app


def test_browser_write_guard_matches_the_server_guard():
    import re
    from vestigium.graphlab import _WRITE
    js = (DEMO / "relate" / "live.js").read_text()
    assert _WRITE.pattern in js.replace("const WRITE = /", "").replace("/i;", "") or re.search(re.escape(_WRITE.pattern), js)
