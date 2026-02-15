import uuid
from typing import Optional
from fastapi import Depends, Request
from fastapi_users import BaseUserManager, FastAPIUsers, UUIDIDMixin, models, InvalidPasswordException
from fastapi_users.authentication import (
    AuthenticationBackend,
    BearerTransport,
    JWTStrategy,
)
from fastapi_users.db import SQLAlchemyUserDatabase
from app.db import User, get_user_db

SECRET = "SECRET"

class UserManager(UUIDIDMixin, BaseUserManager[User,uuid.UUID]):
    reset_password_token_secret = SECRET
    verification_token_secret = SECRET

    async def on_after_register(self, user, request = None):

        print(f"User {user.id} has registered.")
        # return await super().on_after_register(user, request)

    async def on_after_forgot_password(self, user, token, request = None):
        print(f"User {user.id} has forgot their password. Reset token: {token}")
        # return await super().on_after_forgot_password(user, token, request)

    async def on_after_request_verify(self, user, token, request = None):
        print(f"Verification requested for user {user.id}. Verification token: {token}")
        # return await super().on_after_request_verify(user, token, request)

async def get_user_manager(user_db: SQLAlchemyUserDatabase = Depends(get_user_db)):
    yield UserManager(user_db)

# create an instance of BearerTransport which will be used to authenticate the user using JWT tokens and the tokenUrl parameter is the url where the user can get the JWT token by providing their username and password
bearer_transport = BearerTransport(tokenUrl="auth/jwt/login") 

def get_jwt_strategy() -> JWTStrategy:
    # create an instance of JWTStrategy which will be used to authenticate the user using JWT tokens 
    # and the secret parameter is the secret key that will be used to sign the JWT token and the lifetime_seconds parameter 
    # is the time in seconds for which the JWT token will be valid
    return JWTStrategy(secret=SECRET, lifetime_seconds=3600) 

auth_backend = AuthenticationBackend(
    name="jwt",
    transport=bearer_transport,
    get_strategy=get_jwt_strategy,
)

# create an instance of FastAPIUsers which will be used to perform operations related to user management 
# such as registration, authentication, etc. and the get_user_manager parameter is the function 
# that will be used to get the user manager and the [auth_backend] parameter is a list of authentication 
# backends that will be used to authenticate the user
fastapi_users = FastAPIUsers[User, uuid.UUID](get_user_manager, [auth_backend])
current_user = fastapi_users.current_user()
current_active_user = fastapi_users.current_user(active=True)