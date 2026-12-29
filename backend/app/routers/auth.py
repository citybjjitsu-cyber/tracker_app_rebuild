import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


from fastapi import (
    APIRouter,
    Cookie,
    Body,
    Depends,
    Header,
    HTTPException,
    Request,
    Response,
)
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth.config import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    COOKIE_SAMESITE,
    COOKIE_SECURE,
    CSRF_TOKEN_COOKIE_NAME,
    MAX_SESSION_HOURS,
    REFRESH_TOKEN_EXPIRE_DAYS,
)
from app.auth.csrf import generate_csrf_token
from app.auth.jwt_utils import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_token,
    is_token_valid,
    revoke_all_user_tokens,
    revoke_token,
    store_token_record,
)
from app.auth.limiter import (
    AUTH_LIMIT,
    INVITE_LIMIT,
    READ_LIMIT,
    REFRESH_LIMIT,
    REGISTRATION_LIMIT,
    RESET_LIMIT,
    WRITE_LIMIT,
    limiter,
)
from app.database import SessionLocal
from app.services.audit import create_audit_log
from app.services.email import (
    resolve_base_url,
    send_invite_email,
    send_password_reset_email,
    send_pin_reset_email,
)

router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not hashed_password:
        return False
    return pwd_context.verify(plain_password, hashed_password)


def get_user_roles(db, user_uuid: str) -> List[dict]:
    user_roles = (
        db.query(models.UserRole).filter(models.UserRole.user_uuid == user_uuid, models.UserRole.is_current).all()
    )
    roles = []
    for ur in user_roles:
        role = db.query(models.Role).filter(models.Role.id == ur.role_id).first()
        if role:
            roles.append(
                {
                    "id": int(role.id),
                    "name": str(role.name),
                    "description": str(role.description) if role.description else None,
                }
            )
    return roles


def get_current_user(
    access_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db),
):
    if authorization:
        parts = authorization.split()
        if len(parts) == 2 and parts[0].lower() == "bearer":
            access_token = parts[1]

    if not access_token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    payload = decode_token(access_token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token type")

    jti = payload.get("jti")
    if not is_token_valid(db, jti):
        raise HTTPException(status_code=401, detail="Token revoked")

    user_uuid = payload.get("sub")
    user = db.query(models.User).filter(models.User.user_uuid == user_uuid, models.User.is_current).first()

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user


def get_admin_user(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    user_role = (
        db.query(models.UserRole)
        .filter(
            models.UserRole.user_uuid == user.user_uuid,
            models.UserRole.is_current,
        )
        .join(models.Role)
        .filter(models.Role.name == "Admin")
        .first()
    )
    if not user_role:
        raise HTTPException(status_code=403, detail="Admin role required")
    return user


def get_teacher_user(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    user_role = (
        db.query(models.UserRole)
        .filter(
            models.UserRole.user_uuid == user.user_uuid,
            models.UserRole.is_current,
        )
        .join(models.Role)
        .filter(models.Role.name.in_(["Teacher", "Admin"]))
        .first()
    )
    scoped_role = (
        db.query(models.GymRoleAssignment)
        .join(models.GymMembership, models.GymMembership.id == models.GymRoleAssignment.membership_id)
        .join(models.Role, models.Role.id == models.GymRoleAssignment.role_id)
        .filter(
            models.GymMembership.user_uuid == user.user_uuid,
            models.GymMembership.status == "active",
            models.GymRoleAssignment.status == "active",
            models.Role.name.in_(("Teacher", "Gym Admin", "Admin")),
        )
        .first()
    )
    if not user_role and not scoped_role:
        raise HTTPException(status_code=403, detail="Teacher role required")
    return user


def get_lite_admin_user(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    user_role = (
        db.query(models.UserRole)
        .filter(
            models.UserRole.user_uuid == user.user_uuid,
            models.UserRole.is_current,
        )
        .join(models.Role)
        .filter(models.Role.name.in_(["Admin", "Lite-Admin"]))
        .first()
    )
    if not user_role:
        raise HTTPException(status_code=403, detail="Admin or Lite-Admin role required")
    return user


def set_auth_cookies(response: Response, access_token: str, refresh_token: str, csrf_token: str):
    access_expire = ACCESS_TOKEN_EXPIRE_MINUTES * 60
    refresh_expire = REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60

    response.set_cookie(
        key="access_token",
        value=access_token,
        max_age=access_expire,
        httponly=True,
        samesite=COOKIE_SAMESITE,
        secure=COOKIE_SECURE,
        path="/",
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        max_age=refresh_expire,
        httponly=True,
        samesite=COOKIE_SAMESITE,
        secure=COOKIE_SECURE,
        path="/auth/refresh",
    )
    response.set_cookie(
        key=CSRF_TOKEN_COOKIE_NAME,
        value=csrf_token,
        max_age=access_expire,
        httponly=False,
        samesite=COOKIE_SAMESITE,
        secure=COOKIE_SECURE,
        path="/",
    )


def clear_auth_cookies(response: Response):
    response.delete_cookie("access_token", path="/", secure=COOKIE_SECURE, httponly=True, samesite=COOKIE_SAMESITE)
    response.delete_cookie(
        "refresh_token", path="/auth/refresh", secure=COOKIE_SECURE, httponly=True, samesite=COOKIE_SAMESITE
    )
    response.delete_cookie(
        CSRF_TOKEN_COOKIE_NAME, path="/", secure=COOKIE_SECURE, httponly=False, samesite=COOKIE_SAMESITE
    )


def _is_native_request(request: Request) -> bool:
    return request.headers.get("X-Client-Platform", "").lower() == "capacitor"


def _bearer_token(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.split()
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1]
    return None


@router.post("/login")
@limiter.limit(AUTH_LIMIT)
def login(
    request: Request,
    data: schemas.LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    user = db.query(models.User).filter(models.User.email == data.email, models.User.is_current).first()

    if not user or not user.password_hash:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    roles = get_user_roles(db, user.user_uuid)

    access_token, access_jti = create_access_token(user.user_uuid)
    refresh_token, refresh_jti = create_refresh_token(user.user_uuid)

    store_token_record(
        db,
        access_jti,
        user.user_uuid,
        "access",
        _utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    store_token_record(
        db,
        refresh_jti,
        user.user_uuid,
        "refresh",
        _utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
    )

    csrf_token = generate_csrf_token()
    if not _is_native_request(request):
        set_auth_cookies(response, access_token, refresh_token, csrf_token)

    client_host = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent")
    create_audit_log(
        db,
        action="login",
        resource_type="auth",
        actor_uuid=str(user.user_uuid),
        detail="User login",
        ip_address=client_host,
        user_agent=user_agent,
    )

    result = {
        "user": schemas.UserResponse.model_validate(user),
        "roles": roles,
        "csrf_token": csrf_token,
    }
    if _is_native_request(request):
        result.update({"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"})
    return result


@router.post("/teacher-login")
@limiter.limit(AUTH_LIMIT)
def teacher_login(
    request: Request,
    data: schemas.LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    user = db.query(models.User).filter(models.User.email == data.email, models.User.is_current).first()

    if not user or not user.password_hash:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    roles = get_user_roles(db, user.user_uuid)
    is_teacher = any(r["name"] == "Teacher" for r in roles)
    is_admin = any(r["name"] == "Admin" for r in roles)

    if not is_teacher and not is_admin:
        raise HTTPException(status_code=403, detail="Teacher role required")

    access_token, access_jti = create_access_token(user.user_uuid)
    refresh_token, refresh_jti = create_refresh_token(user.user_uuid)

    store_token_record(
        db,
        access_jti,
        user.user_uuid,
        "access",
        _utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    store_token_record(
        db,
        refresh_jti,
        user.user_uuid,
        "refresh",
        _utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
    )

    csrf_token = generate_csrf_token()
    if not _is_native_request(request):
        set_auth_cookies(response, access_token, refresh_token, csrf_token)

    client_host = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent")
    create_audit_log(
        db,
        action="teacher_login",
        resource_type="auth",
        actor_uuid=str(user.user_uuid),
        detail="Teacher login",
        ip_address=client_host,
        user_agent=user_agent,
    )

    result = {
        "user": schemas.UserResponse.model_validate(user),
        "roles": roles,
        "csrf_token": csrf_token,
    }
    if _is_native_request(request):
        result.update({"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"})
    return result


@router.post("/refresh")
@limiter.limit(REFRESH_LIMIT)
def refresh_token(
    request: Request,
    response: Response,
    refresh_token: Optional[str] = Cookie(None),
    body: Optional[schemas.NativeRefreshRequest] = Body(None),
    db: Session = Depends(get_db),
):
    is_native = _is_native_request(request)
    if is_native and body:
        refresh_token = body.refresh_token
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token required")

    payload = decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    jti = payload.get("jti")
    if not is_token_valid(db, jti):
        raise HTTPException(status_code=401, detail="Refresh token revoked")

    user_uuid = payload.get("sub")
    user = db.query(models.User).filter(models.User.user_uuid == user_uuid, models.User.is_current).first()

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    # Enforce absolute session expiry
    iat = payload.get("iat")
    if iat:
        issued_at = datetime.fromtimestamp(iat, tz=timezone.utc).replace(tzinfo=None)
        if _utcnow() - issued_at > timedelta(hours=MAX_SESSION_HOURS):
            revoke_token(db, jti)
            raise HTTPException(status_code=401, detail="Session expired, please log in again")

    # Revoke old refresh token (rotation)
    revoke_token(db, jti)

    roles = get_user_roles(db, user_uuid)

    access_token, access_jti = create_access_token(user_uuid)
    new_refresh_token, refresh_jti = create_refresh_token(user_uuid)

    store_token_record(
        db,
        access_jti,
        user_uuid,
        "access",
        _utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    store_token_record(
        db,
        refresh_jti,
        user_uuid,
        "refresh",
        _utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
    )

    csrf_token = generate_csrf_token()
    if not is_native:
        set_auth_cookies(response, access_token, new_refresh_token, csrf_token)

    client_host = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent")
    create_audit_log(
        db,
        action="token_refresh",
        resource_type="auth",
        actor_uuid=str(user_uuid),
        detail="Token refreshed",
        ip_address=client_host,
        user_agent=user_agent,
    )

    result = {
        "access_token": access_token,
        "user": schemas.UserResponse.model_validate(user),
        "roles": roles,
        "csrf_token": csrf_token,
    }
    if is_native:
        result.update({"refresh_token": new_refresh_token, "token_type": "bearer"})
    return result


@router.post("/logout")
@limiter.limit(WRITE_LIMIT)
def logout(
    response: Response,
    request: Request,
    access_token: Optional[str] = Cookie(None),
    refresh_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None),
    body: Optional[schemas.NativeRefreshRequest] = Body(None),
    db: Session = Depends(get_db),
):
    bearer_access_token = _bearer_token(authorization)
    if bearer_access_token:
        access_token = bearer_access_token
    if body and body.refresh_token:
        refresh_token = body.refresh_token
    if access_token:
        payload = decode_token(access_token)
        if payload and payload.get("jti"):
            revoke_token(db, payload.get("jti"))

    if refresh_token:
        payload = decode_token(refresh_token)
        if payload and payload.get("jti"):
            revoke_token(db, payload.get("jti"))

    clear_auth_cookies(response)

    payload = decode_token(access_token) if access_token else None
    actor_uuid = str(payload.get("sub")) if payload else None
    client_host = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent")
    create_audit_log(
        db,
        action="logout",
        resource_type="auth",
        actor_uuid=actor_uuid,
        detail="User logout",
        ip_address=client_host,
        user_agent=user_agent,
    )

    return {"message": "Logged out successfully"}


@router.post("/logout-all")
@limiter.limit(WRITE_LIMIT)
def logout_all(
    request: Request,
    response: Response,
    access_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db),
):
    bearer_access_token = _bearer_token(authorization)
    if bearer_access_token:
        access_token = bearer_access_token
    if access_token:
        payload = decode_token(access_token)
        if payload and payload.get("sub"):
            revoke_all_user_tokens(db, payload.get("sub"))

    clear_auth_cookies(response)

    payload = decode_token(access_token) if access_token else None
    actor_uuid = str(payload.get("sub")) if payload else None
    client_host = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent")
    create_audit_log(
        db,
        action="logout_all",
        resource_type="auth",
        actor_uuid=actor_uuid,
        detail="Logged out from all devices",
        ip_address=client_host,
        user_agent=user_agent,
    )

    return {"message": "Logged out from all devices"}


@router.get("/me")
@limiter.limit(READ_LIMIT)
def get_current_user_info(
    request: Request,
    response: Response,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    roles = get_user_roles(db, user.user_uuid)
    csrf_token = generate_csrf_token()

    from app.auth.config import ACCESS_TOKEN_EXPIRE_MINUTES, COOKIE_SAMESITE, COOKIE_SECURE, CSRF_TOKEN_COOKIE_NAME

    access_expire = ACCESS_TOKEN_EXPIRE_MINUTES * 60
    response.set_cookie(
        key=CSRF_TOKEN_COOKIE_NAME,
        value=csrf_token,
        max_age=access_expire,
        httponly=False,
        samesite=COOKIE_SAMESITE,
        secure=COOKIE_SECURE,
        path="/",
    )

    return {
        "user": schemas.UserResponse.model_validate(user),
        "roles": roles,
        "csrf_token": csrf_token,
    }


@router.get("/check-password/{user_uuid}")
@limiter.limit(READ_LIMIT)
def check_password(
    request: Request,
    user_uuid: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    user = db.query(models.User).filter(models.User.user_uuid == user_uuid).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"has_password": user.password_hash is not None}


@router.get("/csrf-token")
@limiter.limit(READ_LIMIT)
def get_csrf_token(request: Request, csrf_token: Optional[str] = Cookie(None)):
    if not csrf_token:
        return {"csrf_token": generate_csrf_token()}
    return {"csrf_token": csrf_token}


@router.post("/change-password")
@limiter.limit(WRITE_LIMIT)
def change_password(
    request: Request,
    data: schemas.ChangePasswordRequest,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not user.password_hash:
        raise HTTPException(status_code=400, detail="No password set. Use invite or reset flow.")

    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    if data.current_password == data.new_password:
        raise HTTPException(status_code=400, detail="New password must differ from current password")

    user.password_hash = pwd_context.hash(data.new_password)
    db.commit()

    client_host = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent")
    create_audit_log(
        db,
        action="password_changed",
        resource_type="auth",
        actor_uuid=str(user.user_uuid),
        detail="User changed own password",
        ip_address=client_host,
        user_agent=user_agent,
    )

    return {"message": "Password changed successfully"}


@router.post("/public-signup", response_model=schemas.PublicSignupResponse)
@limiter.limit(REGISTRATION_LIMIT)
def public_signup(
    request: Request,
    data: schemas.PublicSignupRequest,
    db: Session = Depends(get_db),
):
    if data.website:
        return schemas.PublicSignupResponse(message="Your request was received and is waiting for admin review.")

    gym = db.query(models.GymLocation).filter(models.GymLocation.id == data.gym_id).first()
    if not gym:
        raise HTTPException(status_code=404, detail="Gym not found")

    email = str(data.email).lower()
    existing_user = db.query(models.User).filter(models.User.email == email).first()
    if existing_user:
        raise HTTPException(status_code=409, detail="An account or signup request already exists for this email")

    user = models.User(
        user_uuid=str(uuid.uuid4()),
        email=email,
        first_name=data.first_name,
        last_name=data.last_name,
        rank="White",
        is_current=False,
        password_hash=pwd_context.hash(data.password),
        pin_hash=pwd_context.hash(data.pin),
    )
    db.add(user)
    db.flush()
    membership = models.GymMembership(
        user_uuid=user.user_uuid,
        gym_id=data.gym_id,
        status="pending",
        is_primary=True,
        status_reason="Public signup awaiting admin approval",
    )
    db.add(membership)
    db.commit()

    create_audit_log(
        db,
        action="public_signup_submitted",
        resource_type="gym_membership",
        actor_uuid=user.user_uuid,
        resource_uuid=str(membership.id),
        detail=f"Public signup submitted for gym {data.gym_id}",
        ip_address=request.client.host if request.client else "unknown",
        user_agent=request.headers.get("user-agent"),
    )
    return schemas.PublicSignupResponse(message="Your request was received and is waiting for admin review.")


@router.get("/invite")
@limiter.limit(READ_LIMIT)
def validate_invite(
    request: Request,
    token: str,
    db: Session = Depends(get_db),
):
    token_hash_val = hash_token(token)
    invite = db.query(models.InviteToken).filter(models.InviteToken.token_hash == token_hash_val).first()
    if not invite:
        raise HTTPException(status_code=404, detail="Invalid invite token")
    if invite.consumed_at is not None:
        raise HTTPException(status_code=400, detail="Invite already used")
    if _utcnow() > invite.expires_at:
        raise HTTPException(status_code=400, detail="Invite has expired")

    user = db.query(models.User).filter(models.User.user_uuid == invite.user_uuid).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return schemas.InviteValidateResponse(
        valid=True,
        first_name=user.first_name,
        last_name=user.last_name,
        email=user.email,
    )


@router.post("/accept-invite")
@limiter.limit(AUTH_LIMIT)
def accept_invite(
    request: Request,
    data: schemas.AcceptInviteRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    token_hash_val = hash_token(data.token)
    invite = db.query(models.InviteToken).filter(models.InviteToken.token_hash == token_hash_val).first()
    if not invite:
        raise HTTPException(status_code=404, detail="Invalid invite token")
    if invite.consumed_at is not None:
        raise HTTPException(status_code=400, detail="Invite already used")
    if _utcnow() > invite.expires_at:
        raise HTTPException(status_code=400, detail="Invite has expired")

    user = db.query(models.User).filter(models.User.user_uuid == invite.user_uuid).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.password_hash = pwd_context.hash(data.password)
    user.pin_hash = pwd_context.hash(data.pin)
    invite.consumed_at = _utcnow()
    db.commit()

    return schemas.AcceptInviteResponse(
        message="Account set up successfully",
    )


@router.post("/send-invite")
@limiter.limit(INVITE_LIMIT)
def send_invite(
    request: Request,
    data: schemas.InviteSendRequest,
    db: Session = Depends(get_db),
    admin: models.User = Depends(get_lite_admin_user),
):
    user = db.query(models.User).filter(models.User.email == data.email, models.User.is_current).first()

    if not user:
        if not data.first_name or not data.last_name:
            raise HTTPException(status_code=400, detail="first_name and last_name are required for new users")
        user = models.User(
            user_uuid=str(uuid.uuid4()),
            email=data.email,
            first_name=data.first_name,
            last_name=data.last_name,
            rank="White",
            is_current=True,
        )
        db.add(user)
        db.flush()

        student_role = db.query(models.Role).filter(models.Role.name == "Student").first()
        if student_role:
            db.add(models.UserRole(user_uuid=user.user_uuid, role_id=student_role.id, is_current=True))
            db.flush()
    else:
        if user.password_hash is not None:
            raise HTTPException(status_code=400, detail="User already has a password set")

        existing_invite = (
            db.query(models.InviteToken)
            .filter(
                models.InviteToken.user_uuid == user.user_uuid,
                models.InviteToken.consumed_at.is_(None),
                models.InviteToken.expires_at > _utcnow(),
            )
            .first()
        )
        if existing_invite:
            raise HTTPException(status_code=400, detail="An active invite already exists for this user")

    token = secrets.token_urlsafe(48)
    token_hash_val = hash_token(token)
    expires_at = _utcnow() + timedelta(days=7)

    invite = models.InviteToken(
        token_hash=token_hash_val,
        user_uuid=user.user_uuid,
        expires_at=expires_at,
        sent_count=1,
    )
    db.add(invite)
    db.commit()

    email_sent = send_invite_email(user.email, user.first_name, token, resolve_base_url(request))

    client_host = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent")
    create_audit_log(
        db,
        action="invite_sent",
        resource_type="user",
        actor_uuid=str(admin.user_uuid),
        resource_uuid=user.user_uuid,
        detail=f"Invite sent to {user.email} (email_delivered={email_sent})",
        ip_address=client_host,
        user_agent=user_agent,
    )

    return schemas.InviteSendResponse(
        message="Invite sent" if email_sent else "Invite created but email delivery failed", expires_at=expires_at
    )


@router.post("/resend-invite")
@limiter.limit(INVITE_LIMIT)
def resend_invite(
    request: Request,
    data: schemas.ResendInviteRequest,
    db: Session = Depends(get_db),
    admin: models.User = Depends(get_lite_admin_user),
):
    user = db.query(models.User).filter(models.User.user_uuid == data.user_uuid, models.User.is_current).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    invite = (
        db.query(models.InviteToken)
        .filter(
            models.InviteToken.user_uuid == data.user_uuid,
            models.InviteToken.consumed_at.is_(None),
        )
        .order_by(models.InviteToken.created_at.desc())
        .first()
    )

    if not invite:
        raise HTTPException(status_code=404, detail="No invite found for this user. Send a new invite instead.")

    if _utcnow() > invite.expires_at:
        # Regenerate expired token
        token = secrets.token_urlsafe(48)
        invite.token_hash = hash_token(token)
        invite.expires_at = _utcnow() + timedelta(days=7)
    else:
        token = None  # We don't have the original token; regenerate anyway
        token = secrets.token_urlsafe(48)
        invite.token_hash = hash_token(token)
        invite.expires_at = _utcnow() + timedelta(days=7)

    invite.sent_count = (invite.sent_count or 0) + 1
    db.commit()

    email_sent = send_invite_email(user.email, user.first_name, token, resolve_base_url(request))

    client_host = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent")
    create_audit_log(
        db,
        action="invite_resend",
        resource_type="user",
        actor_uuid=str(admin.user_uuid),
        resource_uuid=user.user_uuid,
        detail=f"Invite resent to {user.email} (email_delivered={email_sent})",
        ip_address=client_host,
        user_agent=user_agent,
    )

    return schemas.InviteSendResponse(
        message="Invite resent" if email_sent else "Invite recreated but email delivery failed",
        expires_at=invite.expires_at,
    )


@router.post("/forgot-password")
@limiter.limit(RESET_LIMIT)
def forgot_password(
    request: Request,
    data: schemas.ForgotPasswordRequest,
    db: Session = Depends(get_db),
):
    user = db.query(models.User).filter(models.User.email == data.email, models.User.is_current).first()
    if not user:
        return {"message": "If that email exists, a reset link has been sent."}

    token = secrets.token_urlsafe(48)
    token_hash_val = hash_token(token)
    expires_at = _utcnow() + timedelta(hours=1)

    reset = models.ResetToken(
        token_hash=token_hash_val,
        user_uuid=user.user_uuid,
        purpose="password",
        expires_at=expires_at,
    )
    db.add(reset)
    db.commit()

    send_password_reset_email(user.email, user.first_name, token, resolve_base_url(request))

    return {"message": "If that email exists, a reset link has been sent."}


@router.post("/reset-password")
@limiter.limit(REGISTRATION_LIMIT)
def reset_password(
    request: Request,
    data: schemas.ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    token_hash_val = hash_token(data.token)
    reset = (
        db.query(models.ResetToken)
        .filter(
            models.ResetToken.token_hash == token_hash_val,
            models.ResetToken.purpose == "password",
            models.ResetToken.consumed_at.is_(None),
            models.ResetToken.expires_at > _utcnow(),
        )
        .first()
    )
    if not reset:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    user = db.query(models.User).filter(models.User.user_uuid == reset.user_uuid).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.password_hash = pwd_context.hash(data.password)
    reset.consumed_at = _utcnow()
    db.commit()

    return {"message": "Password reset successfully"}


@router.post("/forgot-pin")
@limiter.limit(RESET_LIMIT)
def forgot_pin(
    request: Request,
    data: schemas.ForgotPinRequest,
    db: Session = Depends(get_db),
):
    user = db.query(models.User).filter(models.User.email == data.email, models.User.is_current).first()
    if not user:
        return {"message": "If that email exists, a reset link has been sent."}

    token = secrets.token_urlsafe(48)
    token_hash_val = hash_token(token)
    expires_at = _utcnow() + timedelta(hours=1)

    reset = models.ResetToken(
        token_hash=token_hash_val,
        user_uuid=user.user_uuid,
        purpose="pin",
        expires_at=expires_at,
    )
    db.add(reset)
    db.commit()

    send_pin_reset_email(user.email, user.first_name, token, resolve_base_url(request))

    return {"message": "If that email exists, a reset link has been sent."}


@router.post("/reset-pin")
@limiter.limit(REGISTRATION_LIMIT)
def reset_pin(
    request: Request,
    data: schemas.ResetPinRequest,
    db: Session = Depends(get_db),
):
    token_hash_val = hash_token(data.token)
    reset = (
        db.query(models.ResetToken)
        .filter(
            models.ResetToken.token_hash == token_hash_val,
            models.ResetToken.purpose == "pin",
            models.ResetToken.consumed_at.is_(None),
            models.ResetToken.expires_at > _utcnow(),
        )
        .first()
    )
    if not reset:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    user = db.query(models.User).filter(models.User.user_uuid == reset.user_uuid).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.pin_hash = pwd_context.hash(data.pin)
    reset.consumed_at = _utcnow()
    db.commit()

    return {"message": "PIN reset successfully"}
