from pydantic import BaseModel
from models.profiles import ProfilesModel


class SignInCredentials(BaseModel):
    email: str
    password: str


class SignUpCredentials(BaseModel):
    profile: ProfilesModel
    password: str
