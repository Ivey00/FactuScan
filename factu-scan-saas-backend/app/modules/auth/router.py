from fastapi import APIRouter, Request, Response

from app.api.dependencies import CurrentUser, Database
from app.core.config import get_settings
from app.modules.auth.schemas import AuthView, LoginRequest, RegisterRequest
from app.modules.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


def set_session(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(settings.session_cookie, token, httponly=True,
                        secure=settings.cookie_secure, samesite="lax", path="/",
                        max_age=settings.session_hours * 3600)
    response.headers["Cache-Control"] = "no-store"


@router.post("/register", response_model=AuthView, status_code=201)
def register(data: RegisterRequest, response: Response, db: Database):
    view, token = AuthService(db).register(data)
    set_session(response, token)
    return view


@router.post("/login", response_model=AuthView)
def login(data: LoginRequest, response: Response, db: Database):
    view, token = AuthService(db).login(data)
    set_session(response, token)
    return view


@router.get("/me", response_model=AuthView)
def me(user: CurrentUser, db: Database):
    return AuthService(db).view(user)


@router.post("/logout", status_code=204)
def logout(request: Request, db: Database):
    settings = get_settings()
    AuthService(db).logout(request.cookies.get(settings.session_cookie))
    response = Response(status_code=204)
    response.delete_cookie(settings.session_cookie, path="/", httponly=True,
                           secure=settings.cookie_secure, samesite="lax")
    return response
