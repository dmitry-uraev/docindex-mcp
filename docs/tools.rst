MCP tools
=========

List documents
--------------

Call ``list_documents`` to list pages in document-name order. Each result
includes a name, title, and URL. Pass the last name as ``after`` to get the
next page. The default ``limit`` is 50 and the maximum is 100.

Search documentation
--------------------

Call ``search_docs(query, limit=10)`` to find a case-insensitive phrase in
document names, section titles, and section text. Results include the page
name, section anchor, title, excerpt, and URL. Pass between 1 and 100 as
the limit.

Read a page outline
-------------------

Call ``get_document(docname)`` to retrieve a page's metadata and ordered
section outline. Use the document name returned by ``list_documents`` or
``search_docs``. An unknown document returns null.

Read a section
--------------

Call ``get_section(docname, anchor)`` to retrieve the section's text, title,
parent anchor, level, and URL. Pass the anchor returned by
``get_document`` or ``search_docs``. Use an empty anchor for page-level text.
An unknown page or section returns null.
