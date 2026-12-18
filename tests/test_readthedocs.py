"""Tests for RTD integration."""

import pytest

from furo.readthedocs import repository_url


@pytest.mark.parametrize(
    ("clone_url", "expected"),
    [
        pytest.param(
            "https://github.com/pradyunsg/furo",
            "https://github.com/pradyunsg/furo",
            id="https",
        ),
        pytest.param(
            "https://gitlab.com/a/b.git/",
            "https://gitlab.com/a/b",
            id="https-dotgit",
        ),
        pytest.param(
            "git@github.com:pradyunsg/furo.git",
            "https://github.com/pradyunsg/furo",
            id="ssh",
        ),
        pytest.param("https://codeberg.org/a/b", None, id="unsupported-forge"),
        pytest.param("", None, id="unset"),
    ],
)
def test_repository_url(clone_url: str, expected: str | None) -> None:
    assert repository_url(clone_url) == expected
