"""Synthetic, in-memory contract example; never a production identity provider."""
from __future__ import annotations

import asyncio
import base64
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Annotated, Literal
from uuid import NAMESPACE_URL, uuid4, uuid5

from fastapi import Depends, FastAPI, Header, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from fixtures import load_catalogue


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ItemCreate(Contract):
    name: str = Field(min_length=1, max_length=100)
    metadata: str | None = Field(default=None, max_length=500)


class Item(Contract):
    public_ref: str = Field(pattern=r"^itm_[0-9a-f-]{36}$")
    name: str
    metadata: str | None  # Required and nullable on responses.
    created_at: datetime


class Page(Contract):
    items: list[Item]
    next_cursor: str | None


class Operation(Contract):
    public_ref: str = Field(pattern=r"^op_[0-9a-f-]{36}$")
    status: Literal["pending", "completed", "failed"]


class Error(Contract):
    code: str
    message: str
    request_id: str


@dataclass(frozen=True)
class Principal:
    name: str
    workspace: str
    permissions: frozenset[str]


# Fixed test identities only: no caller-controlled workspace or permission headers.
TOKENS = {
    "mock-a": Principal("alice", "workspace-a", frozenset({"read", "write"})),
    "mock-a-read": Principal("reader", "workspace-a", frozenset({"read"})),
    "mock-b": Principal("bob", "workspace-b", frozenset({"read", "write"})),
    "mock-none": Principal("none", "workspace-a", frozenset()),
}


class APIError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


def fail(status: int, code: str, message: str):
    raise APIError(status, code, message)


def principal(authorization: Annotated[str | None, Header()] = None) -> Principal:
    if not authorization or not authorization.startswith("Bearer "):
        fail(401, "unauthorized", "Autenticação necessária.")
    user = TOKENS.get(authorization[7:])
    if user is None:
        fail(401, "unauthorized", "Autenticação necessária.")
    return user


def require(permission: str):
    def check(user: Annotated[Principal, Depends(principal)]) -> Principal:
        if permission not in user.permissions:
            fail(403, "forbidden", "Permissão insuficiente.")
        return user
    return check


def ref(prefix: str, value: str) -> str:
    return f"{prefix}_{uuid5(NAMESPACE_URL, value)}"


class MockGateway:
    """One instance per application/test. Controls are accessible only in process."""
    def __init__(self):
        self.lock = asyncio.Lock()
        self.reset()

    def reset(self):
        self.items: dict[str, tuple[str, Item]] = {}
        self.operations: dict[str, tuple[str, Operation]] = {}
        self.lifecycle: dict[str, str] = {}
        self.grants: dict[str, set[str]] = {}
        self.relations: dict[str, str] = {}
        self.keys: dict[tuple[str, str, str, str], tuple[str, Item]] = {}
        self.counter = 0
        self.delay = 0.0
        self.unavailable = False
        for workspace, count in (("workspace-a", 3), ("workspace-b", 1)):
            for index in range(count):
                self.counter += 1
                item = Item(public_ref=ref("itm", f"fixture:{workspace}:{index}"),
                            name=f"Item {index + 1}", metadata=None,
                            created_at=datetime(2026, 1, 1, 0, 0, index, tzinfo=timezone.utc))
                self.items[item.public_ref] = (workspace, item)

    async def ready(self):
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.unavailable:
            fail(503, "unavailable", "Consulta indisponível.")

    async def create(self, user: Principal, key: str, body: ItemCreate) -> Item:
        await self.ready()
        identity = (user.name, user.workspace, "createItem", key)
        intent = body.model_dump_json()  # omission and null both mean no metadata here
        async with self.lock:
            if identity in self.keys:
                old_intent, item = self.keys[identity]
                if old_intent != intent:
                    fail(409, "conflict", "Chave já usada com outra intenção.")
                return item
            self.counter += 1
            item = Item(public_ref=ref("itm", f"created:{user.workspace}:{self.counter}"),
                        name=body.name, metadata=body.metadata, created_at=datetime.now(timezone.utc))
            self.items[item.public_ref] = (user.workspace, item)
            self.keys[identity] = (intent, item)
            return item

    def visible(self, workspace: str, public_ref: str) -> bool:
        entry = self.items.get(public_ref)
        return bool(entry and self.lifecycle.get(public_ref, "active") != "deleted"
                    and (entry[0] == workspace or workspace in self.grants.get(public_ref, set())))

    def restore(self, public_ref: str) -> None:
        # Test-only transition: production invariants belong in SQL.
        if self.lifecycle.get(public_ref) != "deleted":
            raise ValueError("item is not deleted")
        self.lifecycle[public_ref] = "inactive"

    async def relation(self, user: Principal, public_ref: str) -> Item | None:
        await self.get_item(user, public_ref)
        target = self.relations.get(public_ref)
        if target is None or not self.visible(user.workspace, target):
            return None
        return self.items[target][1]

    async def get_item(self, user: Principal, public_ref: str) -> Item:
        await self.ready()
        entry = self.items.get(public_ref)
        if not self.visible(user.workspace, public_ref):
            fail(404, "not_found", "Recurso não encontrado.")
        return entry[1]

    async def list_items(self, user: Principal, name: str | None, limit: int, cursor: str | None) -> Page:
        await self.ready()
        after = None
        if cursor:
            try:
                data = json.loads(base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)))
                if (set(data) != {"v", "scope", "name", "after"} or data["v"] != 1
                        or data["scope"] != user.workspace or data["name"] != name
                        or not isinstance(data["after"], list) or len(data["after"]) != 2
                        or not all(isinstance(x, str) for x in data["after"])):
                    raise ValueError
                after = (datetime.fromisoformat(data["after"][0]), data["after"][1])
                if after[0].tzinfo is None:
                    raise ValueError
            except (ValueError, TypeError, KeyError, UnicodeError, json.JSONDecodeError):
                fail(422, "invalid_cursor", "Cursor inválido para esta consulta.")
        items = sorted((item for scope, item in self.items.values()
                        if self.visible(user.workspace, item.public_ref) and (name is None or item.name == name)),
                       key=lambda item: (item.created_at, item.public_ref))
        if after:
            items = [item for item in items if (item.created_at, item.public_ref) > after]
        selected = items[:limit]
        next_cursor = None
        if len(items) > limit:
            last = selected[-1]
            raw = json.dumps({"v": 1, "scope": user.workspace, "name": name,
                              "after": [last.created_at.isoformat(), last.public_ref]},
                             sort_keys=True, separators=(",", ":")).encode()
            next_cursor = base64.urlsafe_b64encode(raw).decode().rstrip("=")
        return Page(items=selected, next_cursor=next_cursor)

    async def enrich(self, user: Principal, public_ref: str) -> Operation:
        await self.get_item(user, public_ref)
        async with self.lock:
            self.counter += 1
            operation = Operation(public_ref=ref("op", f"operation:{user.workspace}:{self.counter}"), status="pending")
            self.operations[operation.public_ref] = (user.workspace, operation)
            return operation

    async def get_operation(self, user: Principal, public_ref: str) -> Operation:
        await self.ready()
        entry = self.operations.get(public_ref)
        if not entry or entry[0] != user.workspace:
            fail(404, "not_found", "Recurso não encontrado.")
        return entry[1]


def gateway(request: Request) -> MockGateway:
    return request.app.state.gateway


ERRORS = {status: {"model": Error} for status in (401, 403, 404, 409, 422, 429, 503, 500)}


def create_app(*, environment: str | None = None, store: MockGateway | None = None) -> FastAPI:
    if (environment or os.getenv("APP_ENV", "development")).lower() in {"production", "prod"}:
        raise RuntimeError("Mock indisponível em produção")
    load_catalogue()  # Reject inconsistent fixtures before serving requests.
    app = FastAPI(title="FastAPI contract mock", version="1.0.0")
    app.state.gateway = store if store is not None else MockGateway()

    @app.middleware("http")
    async def request_id(request: Request, call_next):
        request.state.request_id = str(uuid4())
        try:
            response = await call_next(request)
        except Exception:
            response = error_response(request, 500, "internal_error", "Erro interno.")
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    def error_response(request: Request, status: int, code: str, message: str):
        return JSONResponse(status_code=status, content=Error(code=code, message=message,
                            request_id=request.state.request_id).model_dump())

    @app.exception_handler(APIError)
    async def api_error(request: Request, exc: APIError):
        return error_response(request, exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        return error_response(request, 422, "validation_error", "Requisição inválida.")

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        return error_response(request, exc.status_code, "http_error", "Requisição não atendida.")

    @app.post("/v1/items", operation_id="createItem", status_code=201, response_model=Item, responses=ERRORS)
    async def create_item(body: ItemCreate, user: Annotated[Principal, Depends(require("write"))],
                          db: Annotated[MockGateway, Depends(gateway)],
                          key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=128)]):
        return await db.create(user, key, body)

    @app.get("/v1/items", operation_id="listItems", response_model=Page, responses=ERRORS)
    async def list_items(user: Annotated[Principal, Depends(require("read"))],
                         db: Annotated[MockGateway, Depends(gateway)],
                         limit: Annotated[int, Query(ge=1, le=100)] = 20,
                         name: Annotated[str | None, Query(max_length=100)] = None,
                         cursor: Annotated[str | None, Query(max_length=2048)] = None):
        return await db.list_items(user, name, limit, cursor)

    @app.get("/v1/items/{public_ref}", operation_id="getItem", response_model=Item, responses=ERRORS)
    async def get_item(public_ref: str, user: Annotated[Principal, Depends(require("read"))],
                       db: Annotated[MockGateway, Depends(gateway)]):
        return await db.get_item(user, public_ref)

    @app.post("/v1/items/{public_ref}/enrich", operation_id="enrichItem", status_code=202,
              response_model=Operation, responses={**ERRORS, 202: {"description": "Simulada", "headers": {"Location": {"schema": {"type": "string"}}}}})
    async def enrich_item(public_ref: str, response: Response,
                          user: Annotated[Principal, Depends(require("write"))],
                          db: Annotated[MockGateway, Depends(gateway)]):
        operation = await db.enrich(user, public_ref)
        response.headers["Location"] = f"/v1/operations/{operation.public_ref}"
        return operation

    @app.get("/v1/operations/{public_ref}", operation_id="getOperation", response_model=Operation, responses=ERRORS)
    async def get_operation(public_ref: str, user: Annotated[Principal, Depends(require("read"))],
                            db: Annotated[MockGateway, Depends(gateway)]):
        return await db.get_operation(user, public_ref)

    return app


app = create_app()
