from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import hash_password, make_token, verify_password
from app.models import AuditLog, User
from app.schemas import BootstrapRequest, LoginRequest, TokenOut, UserOut

router = APIRouter(prefix="/auth", tags=["authentication"])
settings = get_settings()


@router.get("/bootstrap-status")
def bootstrap_status(db: Session = Depends(get_db)):
    return {"setup_required": (db.scalar(select(func.count(User.id))) or 0) == 0}


@router.post("/bootstrap", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def bootstrap(payload: BootstrapRequest, db: Session = Depends(get_db)):
    if (db.scalar(select(func.count(User.id))) or 0) > 0:
        raise HTTPException(status_code=409, detail="Initial administrator already exists")
    user = User(email=str(payload.email).lower(), full_name=payload.full_name, password_hash=hash_password(payload.password), role="ADMINISTRATOR")
    db.add(user)
    db.flush()
    db.add(AuditLog(actor_id=user.id, action="INITIAL_ADMIN_CREATED", entity_type="user", entity_id=str(user.id), detail={}))
    db.commit()
    db.refresh(user)
    return TokenOut(access_token=make_token(user.id, user.role), user=user)


@router.post("/login", response_model=TokenOut)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    return TokenOut(access_token=make_token(user.id, user.role), user=user)


@router.post("/demo", response_model=TokenOut)
def local_demo_login(db: Session = Depends(get_db)):
    """Creates a password-free local demo session only when explicitly enabled."""
    if not settings.demo_mode:
        raise HTTPException(status_code=404, detail="Local demonstration access is disabled")
    user = db.scalar(select(User).where(User.email == "demo.admin@railguard.local"))
    if not user:
        user = User(
            email="demo.admin@railguard.local",
            full_name="Local Demonstration Admin",
            password_hash=hash_password("local-demo-account-not-for-interactive-login"),
            role="ADMINISTRATOR",
        )
        db.add(user)
        db.flush()
        db.add(AuditLog(actor_id=user.id, action="LOCAL_DEMO_SESSION_CREATED", entity_type="user", entity_id=str(user.id), detail={"local_only": True}))
        db.commit()
        db.refresh(user)
    return TokenOut(access_token=make_token(user.id, user.role), user=user)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user

