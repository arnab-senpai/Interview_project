"""The built frontend is served with types browsers accept, whatever the operating system says."""

import mimetypes

import pytest
from fastapi.testclient import TestClient

from backend.app import main


@pytest.fixture
def windows_types():
    """A Windows registry that calls scripts plain text."""
    before = {ext: mimetypes.guess_type(f"a{ext}")[0] for ext in main.WEB_TYPES}
    for ext in main.WEB_TYPES:
        mimetypes.add_type("text/plain", ext)
    yield
    for ext, media_type in before.items():
        if media_type:
            mimetypes.add_type(media_type, ext)


def test_scripts_keep_their_type_on_windows(windows_types, tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "pyodide").mkdir()
    (tmp_path / "index.html").write_text("<!doctype html>")
    (tmp_path / "assets" / "app.js").write_text("1")
    (tmp_path / "pyodide" / "pyodide.mjs").write_text("1")
    (tmp_path / "pyodide" / "pyodide.asm.wasm").write_bytes(b"")
    monkeypatch.setattr(main, "FRONTEND_DIST_DIR", tmp_path)

    client = TestClient(main.create_app())

    def served_as(path: str) -> str:
        return client.get(path).headers["content-type"].split(";")[0]

    assert served_as("/assets/app.js") == "text/javascript"
    assert served_as("/pyodide/pyodide.mjs") == "text/javascript"
    assert served_as("/pyodide/pyodide.asm.wasm") == "application/wasm"
