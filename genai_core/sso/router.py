import logging
from urllib.parse import urlencode, urlsplit, urlunsplit

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from sso.config import get_sso_settings
from sso.crypto import generate_random_token, hash_token
from sso.repository import SSORepository
from sso.schemas import (
    SSOExchangeRequest,
    SSOExchangeResponse,
)
from sso.service import SSOAuthenticationError, SSOService


logger = logging.getLogger(__name__)

BROWSER_COOKIE_NAME = "genai_sso_browser"
BROWSER_COOKIE_PATH = "/auth/sso"
BROWSER_COOKIE_MAX_AGE = 600


def create_sso_router(
    get_db_dependency,
    get_current_user_dependency,
    access_token_factory,
    mfa_challenge_token_factory,
):
    router = APIRouter(
        prefix="/auth/sso",
        tags=["SSO"],
    )

    def get_service(db: AsyncSession) -> SSOService:
        settings = get_sso_settings()

        if not settings.enabled:
            raise HTTPException(
                status_code=404,
                detail="SSO is not enabled.",
            )

        return SSOService(
            db=db,
            settings=settings,
        )

    # ---------------------------------------------------------
    # NEW: Shared SSO login handler
    # ---------------------------------------------------------

    async def _start_sso_login(
        request: Request,
        db: AsyncSession,
        force_reauthentication: bool = False,
    ):
        service = get_service(db)
        browser_binding = generate_random_token()

        try:
            authorization_url = await service.begin_login(
                browser_binding=browser_binding,
                force_reauthentication=force_reauthentication,
            )
        except SSOAuthenticationError as exc:
            logger.warning("Unable to start SSO login.")
            raise HTTPException(
                status_code=503,
                detail="Unable to start SSO authentication.",
            ) from exc

        response = RedirectResponse(
            url=authorization_url,
            status_code=302,
        )

        response.set_cookie(
            key=BROWSER_COOKIE_NAME,
            value=browser_binding,
            max_age=BROWSER_COOKIE_MAX_AGE,
            httponly=True,
            secure=request.url.scheme == "https",
            samesite="lax",
            path=BROWSER_COOKIE_PATH,
        )

        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"

        return response

    # ---------------------------------------------------------
    # UPDATED: Normal SSO login
    # ---------------------------------------------------------

    @router.get("/login")
    async def sso_login(
        request: Request,
        db: AsyncSession = Depends(get_db_dependency),
    ):
        return await _start_sso_login(
            request=request,
            db=db,
            force_reauthentication=True,
        )


    # ---------------------------------------------------------
    # Authenticated external identity linking
    # ---------------------------------------------------------

    @router.post("/link")
    async def link_sso_identity(
        request: Request,
        response: Response,
        current_user=Depends(get_current_user_dependency),
        db: AsyncSession = Depends(get_db_dependency),
    ):
        service = get_service(db)

        browser_binding = generate_random_token()

        try:
            authorization_url = await service.begin_link(
                user_id=current_user.user_id,
                browser_binding=browser_binding,
            )

        except SSOAuthenticationError as exc:
            logger.warning(
                "Unable to start SSO identity linking."
            )

            raise HTTPException(
                status_code=503,
                detail="Unable to start identity linking.",
            ) from exc

        response.set_cookie(
            key=BROWSER_COOKIE_NAME,
            value=browser_binding,
            max_age=BROWSER_COOKIE_MAX_AGE,
            httponly=True,
            secure=request.url.scheme == "https",
            samesite="lax",
            path=BROWSER_COOKIE_PATH,
        )

        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"

        return {
            "authorization_url": authorization_url,
        }


    # ---------------------------------------------------------
    # Existing SSO callback
    # ---------------------------------------------------------

    @router.get("/callback")
    async def sso_callback(
        request: Request,
        code: str | None = None,
        state: str | None = None,
        error: str | None = None,
        db: AsyncSession = Depends(get_db_dependency),
    ):
        settings = get_sso_settings()

        if not settings.enabled:
            raise HTTPException(
                status_code=404,
                detail="SSO is not enabled.",
            )

        browser_binding = request.cookies.get(
            BROWSER_COOKIE_NAME
        )

        service = SSOService(
            db=db,
            settings=settings,
        )

        # Do not forward provider error descriptions to the frontend.
        if error:
            if state and browser_binding:
                try:
                    await service.cancel_login(
                        state=state,
                        browser_binding=browser_binding,
                    )
                except Exception:
                    await db.rollback()

            redirect_url = _append_query(
                settings.frontend_callback_url,
                {"error": "sso_failed"},
            )

            response = RedirectResponse(
                url=redirect_url,
                status_code=302,
            )
            _clear_browser_cookie(response, request)
            return response

        if not code or not state or not browser_binding:
            raise HTTPException(
                status_code=400,
                detail="Invalid SSO callback.",
            )

        try:
            exchange_code = await service.complete_login(
                code=code,
                state=state,
                browser_binding=browser_binding,
            )

        except SSOAuthenticationError:
            logger.warning("SSO callback authentication failed.")
            redirect_url = _append_query(
                settings.frontend_callback_url,
                {"error": "sso_failed"},
            )

            response = RedirectResponse(
                url=redirect_url,
                status_code=302,
            )
            _clear_browser_cookie(response, request)
            return response

        except Exception:
            await db.rollback()
            logger.exception("Unexpected SSO callback failure.")

            redirect_url = _append_query(
                settings.frontend_callback_url,
                {"error": "sso_failed"},
            )

            response = RedirectResponse(
                url=redirect_url,
                status_code=302,
            )
            _clear_browser_cookie(response, request)
            return response

        # Account linking succeeds without an exchange code.
        if exchange_code is None:
            redirect_url = _append_query(
                settings.frontend_callback_url,
                {"linked": "true"},
            )

            response = RedirectResponse(
                url=redirect_url,
                status_code=302,
            )

            _clear_browser_cookie(response, request)

            response.headers["Cache-Control"] = "no-store"
            response.headers["Pragma"] = "no-cache"
            response.headers["Referrer-Policy"] = "no-referrer"

            return response

        # Normal SSO login continues using the existing
        # single-use exchange-code mechanism.
        redirect_url = _append_query(
            settings.frontend_callback_url,
            {"code": exchange_code},
        )

        response = RedirectResponse(
            url=redirect_url,
            status_code=302,
        )

        _clear_browser_cookie(response, request)

        # The exchange code is short-lived and single-use. Prevent
        # intermediary caching and discourage referrer leakage.
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
        response.headers["Referrer-Policy"] = "no-referrer"

        return response

    # ---------------------------------------------------------
    # Existing SSO exchange endpoint
    # ---------------------------------------------------------

    @router.post(
        "/exchange",
        response_model=SSOExchangeResponse,
    )
    async def exchange_sso_code(
        request: SSOExchangeRequest,
        db: AsyncSession = Depends(get_db_dependency),
    ):
        settings = get_sso_settings()

        if not settings.enabled:
            raise HTTPException(
                status_code=404,
                detail="SSO is not enabled.",
            )

        repository = SSORepository(db)

        user = await repository.consume_exchange_code(
            code_hash=hash_token(request.code),
        )

        if user is None:
            await db.rollback()
            raise HTTPException(
                status_code=401,
                detail="The SSO exchange code is invalid or expired.",
            )

        # Commit the one-time consumption before issuing any token.
        # Concurrent requests cannot both obtain an application session.
        await db.commit()

        if user.mfa and user.mfa.mfa_enabled:
            challenge_token = mfa_challenge_token_factory(user, auth_method="sso")

            return SSOExchangeResponse(
                status="mfa_required",
                mfa_required=True,
                challenge_token=challenge_token,
            )

        access_token = access_token_factory(user)

        return SSOExchangeResponse(
            status="authenticated",
            mfa_required=False,
            access_token=access_token,
        )

    return router


def _append_query(
    url: str,
    parameters: dict[str, str],
) -> str:
    parsed = urlsplit(url)

    existing_query = parsed.query
    added_query = urlencode(parameters)

    query = (
        f"{existing_query}&{added_query}"
        if existing_query
        else added_query
    )

    return urlunsplit(
        (
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            query,
            parsed.fragment,
        )
    )


def _clear_browser_cookie(
    response: RedirectResponse,
    request: Request,
) -> None:
    response.delete_cookie(
        key=BROWSER_COOKIE_NAME,
        path=BROWSER_COOKIE_PATH,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="lax",
    )