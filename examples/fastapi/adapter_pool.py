"""Isolated transaction adapter prototype. No driver or SQL facade is installed here."""
from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Callable

from fastapi import Request

from app import APIError, create_app, gateway


@dataclass(frozen=True)
class RequestContext:
    actor_id: str
    tenant_id: str
    request_id: str
    actor_role: str


def map_error(exc: Exception) -> APIError:
    # Only an explicitly public constraint may be exposed as a conflict.
    if (getattr(exc, "sqlstate", None) == "23505"
            and getattr(getattr(exc, "diag", None), "constraint_name", None) == "item_idempotency_intent_key"):
        return APIError(409, "conflict", "Chave já usada com outra intenção.")
    if isinstance(exc, (ConnectionError, TimeoutError)):
        return APIError(503, "unavailable", "Consulta indisponível.")
    return APIError(500, "internal_error", "Erro interno.")


class TransactionGateway:
    """Facade operations receive the checked-out connection; commit precedes return.

    pool.connection(), conn.execute/commit/rollback/close and facade.invoke are
    async interfaces. The caller supplies the pool and a facade implementation.
    """
    def __init__(self, pool: Any, facade: Any, request_id: str):
        self.pool, self.facade, self.request_id = pool, facade, request_id

    async def _call(self, operation: str, user: Any, *args: Any):
        context = RequestContext(user.name, user.workspace, self.request_id, "authenticated")
        try:
            async with self.pool.connection() as conn:
                committing = False
                try:
                    await conn.execute("BEGIN")
                    await conn.execute(
                        "SELECT base.set_local_context(%s, %s, %s, %s)",
                        (context.actor_id, context.tenant_id, context.request_id, context.actor_role),
                    )
                    result = await self.facade.invoke(conn, operation, user, *args)
                    committing = True
                    try:
                        await conn.commit()
                    except Exception as exc:
                        # Any failure here may hide a committed transaction.
                        raise APIError(503, "unavailable", "Consulta indisponível.") from exc
                    return result
                except BaseException:
                    if not committing:
                        try:
                            await conn.rollback()
                        except BaseException:
                            # Preserve the original error even if cleanup also fails.
                            try:
                                await conn.close()
                            except BaseException:
                                pass
                    else:
                        # Outcome may be unknown; discard without claiming rollback.
                        try:
                            await conn.close()
                        except BaseException:
                            pass
                    raise
        except APIError:
            raise
        except Exception as exc:
            raise map_error(exc) from exc

    async def create(self, user, key, body):
        return await self._call("create", user, key, body)

    async def list_items(self, user, name, limit, cursor):
        return await self._call("list_items", user, name, limit, cursor)

    async def get_item(self, user, public_ref):
        return await self._call("get_item", user, public_ref)

    async def get_operation(self, user, public_ref):
        return await self._call("get_operation", user, public_ref)

    async def enrich(self, user, public_ref):
        # Durable intent and dispatch are not implemented by this prototype.
        raise APIError(503, "unavailable", "Consulta indisponível.")


def create_adapter_app(*, pool_factory: Callable[[], Any], facade: Any):
    """Build a test-only app with the existing routers and mock identities."""
    application = create_app()

    @asynccontextmanager
    async def lifespan(app):
        pool = pool_factory()
        try:
            await pool.open()
        except BaseException:
            try:
                await pool.close()
            except BaseException:
                pass  # Preserve the startup failure.
            raise
        app.state.adapter_pool = pool
        try:
            yield
        finally:
            await pool.close()

    application.router.lifespan_context = lifespan

    def request_gateway(request: Request):
        return TransactionGateway(request.app.state.adapter_pool, facade, request.state.request_id)

    application.dependency_overrides[gateway] = request_gateway
    return application
