"""The account routes, and the check that a request is logged in."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app import auth, db
from app.db import Session, User, get_session

from .pictures import EVERY_SECRET, frame_view, picture_view
from .schemas import LoginRequest, LoginView, RegisteredView, RegisterRequest

router = APIRouter(prefix="/api", tags=["accounts"])

NOT_LOGGED_IN = {401: {"description": "Not logged in"}}
WRONG_LOGIN = {401: {"description": "Wrong username or password"}}
NAME_TAKEN = {409: {"description": "The username is taken, in any letter case"}}

DbSession = Annotated[Session, Depends(get_session)]
# auto_error=False: a missing token gets this app's own 401 below.
Credentials = Annotated[
    HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
]


def current_user(credentials: Credentials, session: DbSession) -> User:
    """The logged-in user, or 401. FastAPI runs this before it checks IDs and fields."""
    user = credentials and auth.user_for_token(session, credentials.credentials)
    if user is None:
        raise HTTPException(
            401, "not logged in", headers={"WWW-Authenticate": "Bearer"}
        )
    return user


CurrentUser = Annotated[User, Depends(current_user)]


@router.post("/register", status_code=201, responses=NAME_TAKEN)
def register(body: RegisterRequest, session: DbSession) -> RegisteredView:
    try:
        user = auth.register(session, body.username, body.password)
    except auth.UsernameTaken:
        raise HTTPException(409, "username is taken") from None
    return RegisteredView(username=user.username)


@router.post("/login", responses=WRONG_LOGIN)
def login(body: LoginRequest, session: DbSession) -> LoginView:
    try:
        result = auth.login(session, body.username, body.password)
    except auth.LoginRejected:
        raise HTTPException(401, "wrong username or password") from None
    user = result.user
    return LoginView(
        token=result.token,
        username=user.username,
        # What is in use was unlocked when it was chosen.
        picture=picture_view(
            user.picture, db.upload_key(session, user.id), EVERY_SECRET
        ),
        frame=frame_view(user.frame, EVERY_SECRET),
        expires_at=result.expires_at,
    )


@router.post("/logout", status_code=204, responses=NOT_LOGGED_IN)
def logout(_user: CurrentUser, credentials: Credentials, session: DbSession) -> None:
    auth.logout(session, credentials.credentials)
