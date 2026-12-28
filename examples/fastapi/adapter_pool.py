"""Isolated transaction adapter prototype. No driver or SQL facade is installed here."""
from __future__ import annotations

import asyncio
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


class PoolState:
    """Shared fail-closed state for all requests during one lifespan."""
    def __init__(self, pool: Any):
        self.pool = pool
        self.usable = True

    async def poison(self):
        # Set before awaiting: no subsequent request may check out this pool.
        # Only the first caller closes it, including when that close is cancelled.
        if not self.usable:
            return None
        self.usable = False
        try:
            await self.pool.close()
        except asyncio.CancelledError as exc:
            return exc
        except BaseException:
            pass
        return None


class TransactionGateway:
    """Facade operations receive the checked-out connection; commit precedes return.

    pool.connection(), conn.execute/commit/rollback/close and facade.invoke are
    async interfaces. The caller supplies the pool and a facade implementation.
    """
    def __init__(self, pool: Any, facade: Any, request_id: str, state: PoolState | None = None):
        self.pool, self.facade, self.request_id = pool, facade, request_id
        self.state = state or PoolState(pool)

    async def _call(self, operation: str, user: Any, *args: Any):
        context = RequestContext(user.name, user.workspace, self.request_id, "authenticated")
        if not self.state.usable:
            raise APIError(503, "unavailable", "Consulta indisponível.")
        entered = False
        committed = False
        original = None
        try:
            async with self.pool.connection() as conn:
                entered = True
                committing = False
                try:
                    # The pool may have been poisoned while checkout waited.
                    if not self.state.usable:
                        raise APIError(503, "unavailable", "Consulta indisponível.")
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
                        raise APIError(503, "unavailable", "Consulta indisponível.") from exc
                    committed = True
                    return result
                except BaseException as exc:
                    original = exc
                    if not committing:
                        try:
                            await conn.rollback()
                        except BaseException as cleanup_error:
                            discard_cancel = await self._discard(conn)
                            # Cancellation arriving during cleanup is still a request
                            # to cancel, even when the operation failed normally first.
                            if isinstance(exc, Exception):
                                cancel = (cleanup_error if isinstance(cleanup_error, asyncio.CancelledError)
                                          else discard_cancel)
                                if cancel is not None:
                                    original = cancel
                                    raise cancel
                    else:
                        # Commit outcome is unknown; rollback cannot establish it.
                        discard_cancel = await self._discard(conn)
                        if isinstance(exc, Exception) and discard_cancel is not None:
                            original = discard_cancel
                            raise discard_cancel
                    raise
            if original is not None:
                # A pool must not turn an operation failure into success.
                cancel = await self.state.poison()
                if cancel is not None and isinstance(original, Exception):
                    raise cancel
                raise original
        except BaseException as exc:
            # A release failure can replace the original exception. Never continue
            # using a pool whose checkout/return guarantees have failed.
            if entered and exc is not original and not committed:
                cancel = await self.state.poison()
                if cancel is not None and isinstance(exc, Exception):
                    exc = cancel
            if (original is not None and exc is not original
                    and not (isinstance(exc, asyncio.CancelledError)
                             and isinstance(original, Exception))):
                exc = original
            if committed:
                # Commit succeeded, but a response cannot be delivered safely.
                cancel = await self.state.poison()
                if cancel is not None and isinstance(exc, Exception):
                    exc = cancel
                if not isinstance(exc, Exception):
                    raise exc
                raise APIError(503, "unavailable", "Consulta indisponível.") from exc
            if isinstance(exc, APIError):
                raise exc
            if not isinstance(exc, Exception):
                raise exc
            raise map_error(exc) from exc

    async def _discard(self, conn: Any):
        try:
            await conn.close()
        except BaseException as exc:
            # A failed discard must not allow a later request to reuse the pool.
            cancel = await self.state.poison()
            if isinstance(exc, asyncio.CancelledError):
                return exc
            if cancel is not None:
                return cancel
        return None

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
        except BaseException as startup_error:
            try:
                await pool.close()
            except asyncio.CancelledError:
                if isinstance(startup_error, Exception):
                    raise
                raise startup_error
            except BaseException:
                pass  # Preserve the startup failure.
            raise
        app.state.adapter_pool = pool
        app.state.adapter_pool_state = PoolState(pool)
        try:
            yield
        finally:
            await pool.close()

    application.router.lifespan_context = lifespan

    def request_gateway(request: Request):
        return TransactionGateway(request.app.state.adapter_pool, facade, request.state.request_id,
                                  request.app.state.adapter_pool_state)

    application.dependency_overrides[gateway] = request_gateway
    return application
