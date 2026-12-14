from typing import Optional

import io
import os
import uuid

from fastapi import APIRouter, Depends, File, Header, HTTPException, Request, UploadFile
from PIL import Image
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth.limiter import READ_LIMIT, WRITE_LIMIT, limiter
from app.database import SessionLocal
from app.routers.auth import get_current_user
from app.services.audit import create_audit_log
from app.services.authorization import has_gym_role, has_platform_role, resolve_active_membership

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_membership(
    gym_id: Optional[int] = Header(default=None, alias="X-Gym-Id"),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    return resolve_active_membership(db, str(user.user_uuid), gym_id)


def require_admin(db: Session, user: models.User, membership: models.GymMembership) -> None:
    if has_platform_role(db, str(user.user_uuid)):
        return
    if not has_gym_role(db, int(membership.id), ("Gym Admin", "Admin")):
        raise HTTPException(status_code=403, detail="Gym Admin role required")


@router.get("/teacher-dashboard-visibility", response_model=schemas.GymSettingResponse)
@limiter.limit(READ_LIMIT)
def get_teacher_dashboard_visibility(
    request: Request,
    db: Session = Depends(get_db),
    membership: models.GymMembership = Depends(get_membership),
):
    setting = db.query(models.GymSetting).filter(models.GymSetting.gym_id == membership.gym_id).first()
    return schemas.GymSettingResponse(
        gym_id=int(membership.gym_id),
        teacher_dashboard_visibility=setting.teacher_dashboard_visibility if setting else "all_gym_teachers",
    )


@router.put("/teacher-dashboard-visibility", response_model=schemas.GymSettingResponse)
@limiter.limit(WRITE_LIMIT)
def update_teacher_dashboard_visibility(
    request: Request,
    payload: schemas.GymSettingUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
    membership: models.GymMembership = Depends(get_membership),
):
    require_admin(db, user, membership)
    setting = db.query(models.GymSetting).filter(models.GymSetting.gym_id == membership.gym_id).first()
    previous = setting.teacher_dashboard_visibility if setting else "all_gym_teachers"
    if setting is None:
        setting = models.GymSetting(gym_id=membership.gym_id)
        db.add(setting)
    setting.teacher_dashboard_visibility = payload.teacher_dashboard_visibility
    db.commit()
    create_audit_log(
        db,
        action="update_teacher_dashboard_visibility",
        resource_type="gym_settings",
        actor_uuid=str(user.user_uuid),
        resource_uuid=str(membership.gym_id),
        detail=f"{previous}->{payload.teacher_dashboard_visibility}",
    )
    return schemas.GymSettingResponse(
        gym_id=int(membership.gym_id),
        teacher_dashboard_visibility=setting.teacher_dashboard_visibility,
    )


@router.get("/branding/active", response_model=schemas.GymBrandingResponse)
@limiter.limit(READ_LIMIT)
def get_active_branding(
    request: Request,
    db: Session = Depends(get_db),
    membership: models.GymMembership = Depends(get_membership),
):
    branding = db.query(models.GymBranding).filter(models.GymBranding.gym_id == membership.gym_id).first()
    if branding is None:
        return schemas.GymBrandingResponse(
            gym_id=int(membership.gym_id),
            primary_color="#111827",
            secondary_color="#374151",
            accent_color="#f59e0b",
            background_color="#f8fafc",
            foreground_color="#111827",
            enabled=False,
        )
    return branding


@router.put("/branding/active", response_model=schemas.GymBrandingResponse)
@limiter.limit(WRITE_LIMIT)
def update_active_branding(
    request: Request,
    payload: schemas.GymBrandingUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
    membership: models.GymMembership = Depends(get_membership),
):
    require_admin(db, user, membership)
    if payload.logo_asset_url and not payload.logo_asset_url.startswith("/uploads/"):
        raise HTTPException(status_code=422, detail="Logo URL must use an approved asset path")
    branding = db.query(models.GymBranding).filter(models.GymBranding.gym_id == membership.gym_id).first()
    if branding is None:
        branding = models.GymBranding(gym_id=membership.gym_id)
        db.add(branding)
    for key, value in payload.model_dump().items():
        setattr(branding, key, value)
    db.commit()
    db.refresh(branding)
    create_audit_log(
        db,
        action="update_gym_branding",
        resource_type="gym_brandings",
        actor_uuid=str(user.user_uuid),
        resource_uuid=str(membership.gym_id),
    )
    return branding


@router.post("/branding/active/logo", response_model=schemas.GymBrandingResponse)
@limiter.limit(WRITE_LIMIT)
async def upload_active_branding_logo(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
    membership: models.GymMembership = Depends(get_membership),
):
    require_admin(db, user, membership)
    contents = await file.read()
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Logo too large")
    try:
        image = Image.open(io.BytesIO(contents))
        image.load()
        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGBA")
        if image.mode == "RGBA":
            background = Image.new("RGB", image.size, "white")
            background.paste(image, mask=image.getchannel("A"))
            image = background
        else:
            image = image.convert("RGB")
        normalized = io.BytesIO()
        image.save(normalized, format="JPEG", quality=90, optimize=True)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="File is not a supported logo image") from exc

    from app.auth.config import UPLOADS_DIR

    logo_dir = os.path.join(UPLOADS_DIR, "branding")
    os.makedirs(logo_dir, exist_ok=True)
    filename = f"{membership.gym_id}-{uuid.uuid4().hex}.jpg"
    path = os.path.join(logo_dir, filename)
    with open(path, "wb") as output:
        output.write(normalized.getvalue())

    branding = db.query(models.GymBranding).filter(models.GymBranding.gym_id == membership.gym_id).first()
    if branding is None:
        branding = models.GymBranding(gym_id=membership.gym_id)
        db.add(branding)
    old_url = branding.logo_asset_url
    branding.logo_asset_url = f"/uploads/branding/{filename}"
    db.commit()
    db.refresh(branding)
    if old_url and old_url.startswith("/uploads/branding/"):
        old_path = os.path.join(UPLOADS_DIR, old_url.removeprefix("/uploads/"))
        if os.path.exists(old_path):
            os.remove(old_path)
    create_audit_log(
        db,
        action="gym_branding_logo_replaced",
        resource_type="gym_brandings",
        actor_uuid=str(user.user_uuid),
        resource_uuid=str(membership.gym_id),
    )
    return branding
