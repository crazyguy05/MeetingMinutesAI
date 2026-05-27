from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from bson import ObjectId

from backend.database import users_collection
from backend.security import decode_token
from backend.schemas import UserPublic

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_current_user(token: str = Depends(oauth2_scheme)) -> UserPublic:
    creds_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        if not user_id:
            raise creds_error
    except ValueError:
        raise creds_error

    try:
        oid = ObjectId(user_id)
    except Exception:
        raise creds_error

    doc = users_collection().find_one({"_id": oid})
    if not doc:
        raise creds_error
    return UserPublic(id=str(doc["_id"]), email=doc["email"], name=doc["name"])
