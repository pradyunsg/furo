"""Verify which source buttons Furo renders for each page."""

from pathlib import Path

from bs4 import BeautifulSoup
from sphinx.application import Sphinx


def test_page_metadata_hides_selected_source_buttons(tmp_path: Path) -> None:
    """Each metadata flag hides only the corresponding button."""
    source = tmp_path / "source"
    source.mkdir()
    (source / "conf.py").write_text(
        "html_theme = 'furo'\n"
        "html_theme_options = {\n"
        "    'source_edit_link': 'https://example.com/edit/{filename}',\n"
        "    'source_view_link': 'https://example.com/view/{filename}',\n"
        "}\n",
        encoding="utf-8",
    )
    (source / "index.rst").write_text(
        "Docs\n====\n\n.. toctree::\n\n   hide-edit\n   hide-view\n   hide-both\n",
        encoding="utf-8",
    )
    for name, fields in {
        "hide-edit": ":hide-edit-this-page:",
        "hide-view": ":hide-view-this-page:",
        "hide-both": ":hide-edit-this-page:\n:hide-view-this-page:",
    }.items():
        (source / f"{name}.rst").write_text(
            f"{fields}\n\nExample\n=======\n", encoding="utf-8"
        )

    output = tmp_path / "html"
    app = Sphinx(source, source, output, tmp_path / "doctrees", "html")
    app.build()

    for name, expected in {
        "index": {"edit-this-page", "view-this-page"},
        "hide-edit": {"view-this-page"},
        "hide-view": {"edit-this-page"},
        "hide-both": set(),
    }.items():
        page = BeautifulSoup(
            (output / f"{name}.html").read_text(encoding="utf-8"), "html.parser"
        )
        buttons = page.select(".edit-this-page, .view-this-page")
        assert {cls for button in buttons for cls in button["class"]} == expected
