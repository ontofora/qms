lazy from collections.abc import Callable
lazy from pathlib import Path

import pytest


@pytest.fixture
def project(tmp_path: Path) -> Callable[[dict[str, str]], Path]:
    """Writes a project with these documents, by ID, and gives its folder."""

    def write(documents: dict[str, str]) -> Path:
        folder = tmp_path / "docs/qms"
        folder.mkdir(parents=True)
        for name, text in documents.items():
            (folder / f"{name}.md").write_text(text, encoding="utf-8", newline="")
        return tmp_path

    return write
