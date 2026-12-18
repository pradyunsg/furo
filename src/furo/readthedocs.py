"""Read the Docs integration, derived from its build environment.

See https://docs.readthedocs.com/platform/stable/reference/environment-variables.html
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import sphinx.application

_FORGES = ("https://github.com/", "https://gitlab.com/", "https://bitbucket.org/")


def repository_url(clone_url: str) -> str | None:
    """Turn a git clone URL into a web URL that sphinx-basic-ng can link into."""
    if clone_url.startswith("git@"):
        host, _, path = clone_url.removeprefix("git@").partition(":")
        clone_url = f"https://{host}/{path}"
    url = clone_url.rstrip("/").removesuffix(".git")
    return url if url.startswith(_FORGES) else None


def add_context(app: sphinx.application.Sphinx, context: dict[str, Any]) -> None:
    """Add Read the Docs links to a page's template context."""
    env = os.environ
    if "READTHEDOCS" not in env:
        return
    context["furo_readthedocs"] = True
    if (domain := env.get("READTHEDOCS_PRODUCTION_DOMAIN")) and (
        project := env.get("READTHEDOCS_PROJECT")
    ):
        context["furo_readthedocs_project_url"] = (
            f"https://{domain}/projects/{project}/"
        )

    repo = repository_url(env.get("READTHEDOCS_GIT_CLONE_URL", ""))
    if repo is None:
        return
    context["furo_readthedocs_repository_url"] = repo

    # Fill in the edit/view link options, unless configured.
    # On pull request builds, the identifier is the PR number, not a ref.
    if (
        any(
            context.get(f"theme_source_{opt}")
            for opt in ("repository", "edit_link", "view_link")
        )
        or env.get("READTHEDOCS_VERSION_TYPE") not in {"branch", "tag"}
        or not (ref := env.get("READTHEDOCS_GIT_IDENTIFIER"))
        or not (checkout := env.get("READTHEDOCS_REPOSITORY_PATH"))
    ):
        return
    try:
        subdir = Path(app.srcdir).resolve().relative_to(Path(checkout).resolve())
    except ValueError:  # docs outside of the checkout
        return
    context["theme_source_repository"] = repo
    context["theme_source_branch"] = context.get("theme_source_branch") or ref
    if not context.get("theme_source_directory") and subdir != Path():
        context["theme_source_directory"] = subdir.as_posix()
