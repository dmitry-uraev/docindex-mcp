"""Extract searchable sections from a Sphinx documentation tree."""

import logging
from pathlib import Path
from threading import Lock
from typing import Iterable

from sphinx.application import Sphinx
from sphinx.util.docutils import docutils_namespace, patch_docutils
from sphinx.util.matching import Matcher

from .parser import DocumentDTO, SphinxParser


logger = logging.getLogger(__name__)


_SPHINX_LOCK = Lock()


def read_documents(
    source: Path,
    work_dir: Path,
    *,
    conf_dir: Path | None,
    exclude: Iterable[str],
    language: str | None,
    strict: bool,
    resolve_references: bool,
    include_preamble: bool,
) -> tuple[list[DocumentDTO], str]:
    if not source.is_dir():
        raise ValueError(f"Source directory does not exist: {source}")
    if conf_dir is None and (source / "conf.py").is_file():
        conf_dir = source
    if conf_dir is not None and not (conf_dir / "conf.py").is_file():
        raise ValueError(f"No conf.py in {conf_dir}")

    excluded = Matcher(exclude)
    overrides = {}
    if language is not None:
        overrides["language"] = language
    if conf_dir is None:
        files = [
            file.relative_to(source).as_posix()[:-4]
            for file in source.rglob("*.rst")
            if file.is_file() and not excluded(file.relative_to(source).as_posix())
        ]
        if not files:
            raise ValueError(f"No reStructuredText documents in {source}")
        overrides["root_doc"] = "index" if "index" in files else min(files)
        overrides["suppress_warnings"] = ["toc.not_included"]

    logger.debug("Reading Sphinx project with configuration directory %s", conf_dir)
    # Sphinx uses process-global docutils registries.
    with _SPHINX_LOCK, patch_docutils(conf_dir), docutils_namespace():
        app = Sphinx(
            srcdir=source,
            confdir=conf_dir,
            outdir=work_dir / "output",
            doctreedir=work_dir / "doctrees",
            buildername="dummy",
            confoverrides=overrides,
            tags=["html", "format_html", "builder_html"],
            status=None,
            warningiserror=strict,
            exception_on_warning=strict,
        )
        app.config.exclude_patterns = [*app.config.exclude_patterns, *exclude]
        app.build()
        if app.statuscode:
            raise ValueError(f"Sphinx exited with status {app.statuscode}")

        docnames = []
        for name in sorted(app.env.found_docs):
            filename = app.env.doc2path(name, base=False).as_posix()
            if filename.endswith(".rst") and not excluded(filename):
                docnames.append(name)
        if not docnames:
            raise ValueError(f"No reStructuredText documents in {source}")
        return (
            SphinxParser().parse(
                app,
                docnames,
                resolve_references=resolve_references,
                include_preamble=include_preamble,
            ),
            app.config.html_baseurl or "",
        )
