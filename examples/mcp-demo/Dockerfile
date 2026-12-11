FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src/
RUN python -m pip install --no-cache-dir build \
    && python -m build --wheel \
    && set -- dist/*.whl \
    && python -m pip install --no-cache-dir "$1[docs]"

COPY docs ./docs/
ARG DOCINDEX_DOCS_URL=""
RUN DOCINDEX_DOCS_URL="$DOCINDEX_DOCS_URL" docindex-mcp build docs --index /app/docs.sqlite --strict

USER 10001
EXPOSE 8000
ENTRYPOINT ["docindex-mcp", "serve", "--index", "/app/docs.sqlite", "--transport", "http", "--host", "0.0.0.0"]
