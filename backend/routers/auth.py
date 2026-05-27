import logging
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.errors import DuplicateKeyError

from backend.database import users_collection
from backend.schemas import SignupRequest, LoginRequest, TokenResponse, UserPublic
from backend.security import hash_password, verify_password, create_access_token
from backend.deps import get_current_user

log = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=TokenResponse, status_code=201)
def signup(req: SignupRequest) -> TokenResponse:
    email = req.email.lower().strip()
    doc = {
        "email": email,
        "name": req.name.strip(),
        "password_hash": hash_password(req.password),
        "created_at": datetime.now(timezone.utc),
    }
    try:
        result = users_collection().insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Email already registered")

    user_id = str(result.inserted_id)
    token = create_access_token(user_id)
    return TokenResponse(
        access_token=token,
        user=UserPublic(id=user_id, email=email, name=doc["name"]),
    )


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest) -> TokenResponse:
    email = req.email.lower().strip()
    doc = users_collection().find_one({"email": email})
    if not doc or not verify_password(req.password, doc["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    user_id = str(doc["_id"])
    token = create_access_token(user_id)
    return TokenResponse(
        access_token=token,
        user=UserPublic(id=user_id, email=doc["email"], name=doc["name"]),
    )


@router.get("/me", response_model=UserPublic)
def me(user: UserPublic = Depends(get_current_user)) -> UserPublic:
    return user
