"""Authentication of the internal endpoints (/internal/*), called by rag-api.

They do not use the user's JWT: rag-api calls them from background workers too,
when the user's token may have expired. Instead rag-api sends the organization and
the projects the user was already authorized for, and every internal endpoint
must filter by them (never return data outside that organization and projects).

In production /internal/* must also be reachable only from the internal network.
"""

import hmac
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.core.config import settings


async def require_internal_service(
    x_internal_token: Annotated[str | None, Header()] = None,
) -> None:
    expected = settings.internal_api_token
    # Constant-time comparison; without a configured token nothing is accepted
    if (
        expected is None
        or x_internal_token is None
        or not hmac.compare_digest(
            x_internal_token.encode(), expected.get_secret_value().encode()
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid internal token"
        )


InternalService = Depends(require_internal_service)
