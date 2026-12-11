"""Sphinx configuration for the docindex-mcp handbook."""

import os
from importlib.metadata import version as distribution_version

project = "docindex-mcp"
release = distribution_version("docindex-mcp-server")
version = release
language = "en"
root_doc = "index"

html_theme = "pydata_sphinx_theme"
html_title = project
html_theme_options = {
    "navbar_start": ["navbar-logo"],
    "show_prev_next": True,
}
html_sidebars = {"index": []}

published_url = os.environ.get("DOCINDEX_DOCS_URL", "").rstrip("/")
html_baseurl = f"{published_url}/" if published_url else ""
