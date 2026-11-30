from fastapi import APIRouter, HTTPException
from exceptions.handler import get_error_type

from models.logins import SignInCredentials, SignUpCredentials
from dependency.all_dependencies import db, verified

me_router = APIRouter(prefix="/me")


# login
@me_router.post("/login")
def sign_in(credentials: SignInCredentials, db: db):
    try:
        res = db.loginUser(email=credentials.email, passwd=credentials.password)
        return res
    except Exception as e:
        err = get_error_type(e=e)
        raise HTTPException(detail=err["message"], status_code=int(err["status"]))


# sign up
@me_router.post("/signUp")
def create_user(details: SignUpCredentials, db: db):
    try:
        res = db.signUpUSer(
            email=details.profile.email,
            name=details.profile.name,
            timezone=details.profile.timezone,
            currency=details.profile.currency,
            passwd=details.password,
        )
        return res

    except Exception as e:
        err = get_error_type(e=e)
        raise HTTPException(detail=err["message"], status_code=int(err["status"]))


# fetch my profile
@me_router.get("/profile")
def get_profile(v: verified):
    try:
        return v
    except Exception as e:
        err = get_error_type(e=e)
        raise HTTPException(detail=err["message"], status_code=int(err["status"]))
