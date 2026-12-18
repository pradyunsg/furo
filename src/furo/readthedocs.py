"""Read the Docs integration, derived from its build environment.

See https://docs.readthedocs.com/platform/stable/reference/environment-variables.html
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple

if TYPE_CHECKING:
    import sphinx.application

_FORGES = ("https://github.com/", "https://gitlab.com/", "https://bitbucket.org/")


class _ReadTheDocs(NamedTuple):
    project_url: str | None
    repository: str | None
    show_repository: bool
    branch: str | None
    directory: str | None


def repository_url(clone_url: str) -> str | None:
    """Turn a git clone URL into a web URL that sphinx-basic-ng can link into."""
    if clone_url.startswith("git@"):
        host, _, path = clone_url.removeprefix("git@").partition(":")
        clone_url = f"https://{host}/{path}"
    url = clone_url.rstrip("/").removesuffix(".git")
    return url if url.startswith(_FORGES) else None


def _from_environment(app: sphinx.application.Sphinx) -> _ReadTheDocs:
    env = os.environ
    domain = env.get("READTHEDOCS_PRODUCTION_DOMAIN")
    project = env.get("READTHEDOCS_PROJECT")
    branch = directory = None
    # On pull request builds, the identifier is the PR number, not a ref.
    if env.get("READTHEDOCS_VERSION_TYPE") in {"branch", "tag"} and (
        checkout := env.get("READTHEDOCS_REPOSITORY_PATH")
    ):
        try:
            subdir = Path(app.srcdir).resolve().relative_to(Path(checkout).resolve())
        except ValueError:  # docs outside of the checkout
            pass
        else:
            branch = env.get("READTHEDOCS_GIT_IDENTIFIER")
            directory = subdir.as_posix() if subdir != Path() else None
    return _ReadTheDocs(
        project_url=f"https://{domain}/projects/{project}/"
        if domain and project
        else None,
        repository=repository_url(env.get("READTHEDOCS_GIT_CLONE_URL", "")),
        show_repository=True,
        branch=branch,
        directory=directory,
    )


def _from_html_context(context: dict[str, Any]) -> _ReadTheDocs:
    """Backwards compatibility: the `html_context` Read the Docs used to inject."""
    user, repo = context.get("github_user"), context.get("github_repo")
    slug = context.get("slug")
    return _ReadTheDocs(
        project_url=f"https://readthedocs.org/projects/{slug}" if slug else None,
        repository=f"https://github.com/{user}/{repo}"
        if user not in {None, "None"} and repo not in {None, "None"}
        else None,
        show_repository=bool(context.get("display_github")),
        branch=context.get("github_version") or None,
        directory=(context.get("conf_py_path") or "").strip("/") or None,
    )


def add_context(app: sphinx.application.Sphinx, context: dict[str, Any]) -> None:
    """Add Read the Docs links to a page's template context."""
    if context.get("READTHEDOCS"):
        rtd = _from_html_context(context)
    elif "READTHEDOCS" in os.environ:
        rtd = _from_environment(app)
    else:
        return

    context["furo_readthedocs"] = True
    if rtd.project_url:
        context["furo_readthedocs_project_url"] = rtd.project_url
    if rtd.repository and rtd.show_repository:
        context["furo_readthedocs_repository_url"] = rtd.repository

    # Fill in the edit/view link options, unless configured.
    if (
        not rtd.repository
        or not rtd.branch
        or any(
            context.get(f"theme_source_{opt}")
            for opt in ("repository", "edit_link", "view_link")
        )
    ):
        return
    context["theme_source_repository"] = rtd.repository
    context["theme_source_branch"] = context.get("theme_source_branch") or rtd.branch
    if not context.get("theme_source_directory") and rtd.directory:
        context["theme_source_directory"] = rtd.directory
