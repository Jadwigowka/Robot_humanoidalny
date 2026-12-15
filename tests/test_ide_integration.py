from pathlib import Path

import pytest

from desktop_app.ide_integration import get_ide_asset, ide_status


def test_ide_status_reports_missing_build(tmp_path):
    status = ide_status(tmp_path)
    assert status["available"] is False
    assert len(status["upstream_commit"]) == 40


def test_ide_root_resolves_to_index(tmp_path):
    index = tmp_path / "index.html"
    index.write_text("<html>IDE</html>", encoding="utf-8")
    assert get_ide_asset("/ide/", tmp_path) == index


def test_ide_static_file_is_served(tmp_path):
    (tmp_path / "index.html").write_text("shell", encoding="utf-8")
    asset = tmp_path / "static" / "js" / "app.js"
    asset.parent.mkdir(parents=True)
    asset.write_text("console.log('ide')", encoding="utf-8")
    assert get_ide_asset("/ide/static/js/app.js", tmp_path) == asset


def test_missing_ide_route_falls_back_to_spa_index(tmp_path):
    index = tmp_path / "index.html"
    index.write_text("shell", encoding="utf-8")
    assert get_ide_asset("/ide/projects/example", tmp_path) == index


def test_ide_path_traversal_is_rejected(tmp_path):
    (tmp_path / "index.html").write_text("shell", encoding="utf-8")
    with pytest.raises(ValueError):
        get_ide_asset("/ide/../../outside.txt", tmp_path)


def test_non_ide_path_is_rejected(tmp_path):
    (tmp_path / "index.html").write_text("shell", encoding="utf-8")
    with pytest.raises(ValueError):
        get_ide_asset("/private/file", tmp_path)
