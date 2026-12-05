from pathlib import Path

from streamlit.testing.v1 import AppTest

from autodev.config import settings

APP = str(Path(__file__).resolve().parent.parent / "ui" / "app.py")


def make_app(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "db_path", str(tmp_path / "ui.db"))
    monkeypatch.setattr(settings, "output_dir", str(tmp_path / "out"))
    return AppTest.from_file(APP, default_timeout=60)


def test_app_renders_without_exceptions(tmp_path, monkeypatch):
    at = make_app(tmp_path, monkeypatch).run()
    assert not at.exception
    assert len(at.tabs) == 4


def test_example_selection_fills_task(tmp_path, monkeypatch):
    at = make_app(tmp_path, monkeypatch).run()
    at.selectbox(key="example").select("Merge intervals").run()
    assert "merge_intervals" in at.text_area(key="task").value