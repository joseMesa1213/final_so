"""Login, refresh and logout over HTTP: the refresh token travels in an HttpOnly cookie that the browser
sends to these endpoints only, and failed logins are rate-limited per client address. The rules of the
sessions themselves are in smarthive.services.auth."""

from typing import Annotated

from fastapi import APIRouter, Cookie, Request, Response
from fastapi.responses import JSONResponse

from smarthive.api.deps import Config, Conn
from smarthive.api.errors import Problem, problem_response
from smarthive.config import Settings
from smarthive.schemas.auth import LoginRequest, TokenResponse
from smarthive.services import auth as service
from smarthive.services.errors import Unauthorized

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
COOKIE = "refresh_token"


def _set_cookie(response: Response, settings: Settings, token: str) -> None:
    response.set_cookie(
        COOKIE,
        token,
        max_age=settings.refresh_token_days * 86400,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path=router.prefix,  # the browser sends it to the auth endpoints only
    )


def _clear_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        COOKIE, path=router.prefix, httponly=True, secure=settings.cookie_secure, samesite="strict"
    )


def _tokens(session: service.Session, settings: Settings) -> JSONResponse:
    body = TokenResponse(access_token=session.access_token, expires_in=session.expires_in)
    response = JSONResponse(body.model_dump())
    _set_cookie(response, settings, session.refresh_token)
    return response


def _client(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/login", response_model=TokenResponse, summary="Exchange email and password for tokens")
async def login(body: LoginRequest, request: Request, conn: Conn, settings: Config) -> Response:
    limiter = request.app.state.login_limiter
    client = _client(request)
    if limiter.blocked(client):
        raise Problem(
            429,
            "Too many failed logins",
            "Try again later.",
            headers={"Retry-After": str(limiter.retry_after(client))},
        )
    try:
        session = await service.login(conn, settings, body.email, body.password)
    except Unauthorized:
        limiter.fail(client)
        raise
    limiter.reset(client)
    return _tokens(session, settings)


@router.post("/refresh", response_model=TokenResponse, summary="Trade the refresh cookie for new tokens")
async def refresh(
    conn: Conn, settings: Config, refresh_token: Annotated[str | None, Cookie(alias=COOKIE)] = None
) -> Response:
    session = await service.refresh(conn, settings, refresh_token)
    if session is None:
        # returned, not raised, so that a revocation done by the service is committed
        response = problem_response(401, "Invalid or expired refresh token")
        _clear_cookie(response, settings)
        return response
    return _tokens(session, settings)


@router.post("/logout", status_code=204, summary="Close this session")
async def logout(
    conn: Conn, settings: Config, refresh_token: Annotated[str | None, Cookie(alias=COOKIE)] = None
) -> Response:
    await service.logout(conn, refresh_token)
    response = Response(status_code=204)
    _clear_cookie(response, settings)
    return response
