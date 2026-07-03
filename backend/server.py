"""ASGI entrypoint: serves the GraphQL API (+ GraphiQL) on /graphql.

Run with:
    python -m backend.server
or:
    uvicorn backend.server:app --port 4000 --reload
"""
from __future__ import annotations

import os
import sys

from starlette.middleware.cors import CORSMiddleware
from starlette.responses import RedirectResponse, Response
from strawberry.asgi import GraphQL

try:
    from . import db
    from .gql_schema import schema
except ImportError:  # pragma: no cover - running as a plain script
    import db  # type: ignore
    from gql_schema import schema  # type: ignore

if not db.DB_PATH.exists():
    sys.stderr.write(
        f"\n[server] Database not found at {db.DB_PATH}\n"
        f"        Run `python -m backend.seed` first.\n\n"
    )
    raise SystemExit(1)

# Strawberry's ASGI app renders GraphiQL for browser GETs and answers POST queries.
graphql_app = GraphQL(schema, graphql_ide="graphiql")


class GraphQLRouter:
    """Serve the GraphQL app at exactly /graphql (no trailing-slash redirect),
    and bounce the root URL to it. Keeps the endpoint clean for the web app and
    the Vite proxy, which both target /graphql."""

    def __init__(self, app, path: str = "/graphql") -> None:
        self.app = app
        self.path = path

    async def __call__(self, scope, receive, send):
        if scope["type"] in ("http", "websocket"):
            request_path = scope.get("path", "")
            if request_path in (self.path, self.path + "/"):
                # Hand the request to Strawberry at its own root path.
                scope = {**scope, "path": "/", "raw_path": b"/"}
                return await self.app(scope, receive, send)
            if scope["type"] == "http" and request_path == "/":
                return await RedirectResponse(url=self.path)(scope, receive, send)
            if scope["type"] == "http":
                return await Response("Not Found", status_code=404)(scope, receive, send)
        return await self.app(scope, receive, send)


app = CORSMiddleware(
    GraphQLRouter(graphql_app),
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", "4000"))
    uvicorn.run("backend.server:app", host="0.0.0.0", port=port, reload=True)
