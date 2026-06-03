import enum
import functools
from contextvars import ContextVar

from app.db.session import session


class Propagation(enum.Enum):
    REQUIRED = "REQUIRED"


# Tracks call depth so only the outermost @Transactional commits and cleans up
_transaction_depth: ContextVar[int] = ContextVar("_transaction_depth", default=0)


class Transactional:
    def __init__(self, propagation: Propagation = Propagation.REQUIRED):
        self.propagation = propagation

    def __call__(self, func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            depth = _transaction_depth.get()
            token = _transaction_depth.set(depth + 1)
            try:
                result = await func(*args, **kwargs)
                if depth == 0:
                    await session.commit()
                return result
            except Exception:
                if depth == 0:
                    await session.rollback()
                raise
            finally:
                _transaction_depth.reset(token)
                if depth == 0:
                    await session.remove()
        return wrapper
