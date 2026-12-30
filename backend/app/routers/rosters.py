from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session, joinedload

from app import models, schemas
from app.auth.limiter import READ_LIMIT, WRITE_LIMIT, limiter
from app.database import SessionLocal
from app.routers.auth import get_current_user
from app.services.authorization import (
    has_gym_role,
    has_platform_role,
    resolve_active_membership,
)

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_active_membership(
    gym_id: Optional[int] = Header(default=None, alias="X-Gym-Id"),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    return resolve_active_membership(db, str(user.user_uuid), gym_id)


def require_roster_admin(db: Session, user: models.User, membership: models.GymMembership) -> None:
    if has_platform_role(db, str(user.user_uuid)):
        return
    if not has_gym_role(db, int(membership.id), ("Gym Admin", "Admin")):
        raise HTTPException(status_code=403, detail="Gym Admin role required")


def get_gym_class(db: Session, class_id: int, gym_id: int) -> models.ClassSchedule:
    db_class = (
        db.query(models.ClassSchedule)
        .filter(
            models.ClassSchedule.id == class_id,
            models.ClassSchedule.gym_id == gym_id,
            models.ClassSchedule.is_current.is_(True),
        )
        .first()
    )
    if not db_class:
        raise HTTPException(status_code=404, detail="Class not found in active gym")
    return db_class


def find_overlapping_primary_roster(
    db: Session,
    gym_id: int,
    class_id: int,
    start_date: Optional[date],
    end_date: Optional[date],
    exclude_id: Optional[int] = None,
):
    conditions = [
        models.ClassTeacherRoster.gym_id == gym_id,
        models.ClassTeacherRoster.class_id == class_id,
        models.ClassTeacherRoster.assignment_role == "primary",
        models.ClassTeacherRoster.is_current.is_(True),
    ]
    if exclude_id is not None:
        conditions.append(models.ClassTeacherRoster.id != exclude_id)
    if start_date is not None:
        conditions.append(
            models.ClassTeacherRoster.end_date.is_(None) | (models.ClassTeacherRoster.end_date >= start_date)
        )
    if end_date is not None:
        conditions.append(
            models.ClassTeacherRoster.start_date.is_(None) | (models.ClassTeacherRoster.start_date <= end_date)
        )
    return db.query(models.ClassTeacherRoster).filter(*conditions).first()


def has_primary_roster_cover(
    db: Session,
    gym_id: int,
    class_id: int,
    start_date: Optional[date],
    end_date: Optional[date],
    exclude_id: Optional[int] = None,
) -> bool:
    conditions = [
        models.ClassTeacherRoster.gym_id == gym_id,
        models.ClassTeacherRoster.class_id == class_id,
        models.ClassTeacherRoster.assignment_role == "primary",
        models.ClassTeacherRoster.is_current.is_(True),
    ]
    if exclude_id is not None:
        conditions.append(models.ClassTeacherRoster.id != exclude_id)
    if start_date is not None:
        conditions.append(
            models.ClassTeacherRoster.start_date.is_(None) | (models.ClassTeacherRoster.start_date <= start_date)
        )
    if end_date is not None:
        conditions.append(
            models.ClassTeacherRoster.end_date.is_(None) | (models.ClassTeacherRoster.end_date >= end_date)
        )
    return db.query(models.ClassTeacherRoster).filter(*conditions).first() is not None


def find_overlapping_secondary_roster(
    db: Session,
    gym_id: int,
    class_id: int,
    start_date: Optional[date],
    end_date: Optional[date],
):
    conditions = [
        models.ClassTeacherRoster.gym_id == gym_id,
        models.ClassTeacherRoster.class_id == class_id,
        models.ClassTeacherRoster.assignment_role == "secondary",
        models.ClassTeacherRoster.is_current.is_(True),
    ]
    if start_date is not None:
        conditions.append(
            models.ClassTeacherRoster.end_date.is_(None) | (models.ClassTeacherRoster.end_date >= start_date)
        )
    if end_date is not None:
        conditions.append(
            models.ClassTeacherRoster.start_date.is_(None) | (models.ClassTeacherRoster.start_date <= end_date)
        )
    return db.query(models.ClassTeacherRoster).filter(*conditions).first()


def validate_teacher(db: Session, teacher_uuid: str, gym_id: int) -> models.User:
    teacher = (
        db.query(models.User).filter(models.User.user_uuid == teacher_uuid, models.User.is_current.is_(True)).first()
    )
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher not found")

    membership = (
        db.query(models.GymMembership)
        .filter(
            models.GymMembership.user_uuid == teacher_uuid,
            models.GymMembership.gym_id == gym_id,
            models.GymMembership.status == "active",
        )
        .first()
    )
    if not membership:
        raise HTTPException(status_code=400, detail="Teacher must have an active gym membership")
    if not has_gym_role(db, int(membership.id), ("Teacher", "Gym Admin", "Admin")):
        raise HTTPException(status_code=400, detail="User must have a Teacher role in this gym")
    return teacher


def serialize_roster(roster: models.ClassTeacherRoster) -> dict:
    data = schemas.ClassTeacherRosterResponse.model_validate(roster).model_dump()
    if roster.teacher:
        data["teacher"] = schemas.UserResponse.model_validate(roster.teacher).model_dump()
    return data


@router.get("/", response_model=List[schemas.ClassTeacherRosterResponse])
@limiter.limit(READ_LIMIT)
def list_rosters(
    request: Request,
    class_id: Optional[int] = None,
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    membership: models.GymMembership = Depends(get_active_membership),
):
    query = (
        db.query(models.ClassTeacherRoster)
        .options(joinedload(models.ClassTeacherRoster.teacher))
        .filter(models.ClassTeacherRoster.gym_id == membership.gym_id)
    )
    if class_id is not None:
        query = query.filter(models.ClassTeacherRoster.class_id == class_id)
    if not include_inactive:
        query = query.filter(models.ClassTeacherRoster.is_current.is_(True))
    return [
        serialize_roster(roster)
        for roster in query.order_by(
            models.ClassTeacherRoster.class_id, models.ClassTeacherRoster.priority.desc()
        ).all()
    ]


@router.post("/", response_model=schemas.ClassTeacherRosterResponse)
@limiter.limit(WRITE_LIMIT)
def create_roster(
    request: Request,
    roster: schemas.ClassTeacherRosterCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
    membership: models.GymMembership = Depends(get_active_membership),
):
    require_roster_admin(db, user, membership)
    if roster.start_date and roster.end_date and roster.end_date < roster.start_date:
        raise HTTPException(status_code=400, detail="End date must be on or after start date")
    get_gym_class(db, roster.class_id, int(membership.gym_id))
    validate_teacher(db, roster.teacher_uuid, int(membership.gym_id))
    if roster.assignment_role == "primary":
        overlapping = find_overlapping_primary_roster(
            db,
            int(membership.gym_id),
            roster.class_id,
            roster.start_date,
            roster.end_date,
        )
        if overlapping:
            raise HTTPException(status_code=409, detail="An active primary roster already covers this date range")
    elif not has_primary_roster_cover(
        db,
        int(membership.gym_id),
        roster.class_id,
        roster.start_date,
        roster.end_date,
    ):
        raise HTTPException(status_code=409, detail="Add a primary roster before adding a secondary teacher")
    existing = (
        db.query(models.ClassTeacherRoster)
        .filter(
            models.ClassTeacherRoster.gym_id == membership.gym_id,
            models.ClassTeacherRoster.class_id == roster.class_id,
            models.ClassTeacherRoster.teacher_uuid == roster.teacher_uuid,
            models.ClassTeacherRoster.start_date == roster.start_date,
            models.ClassTeacherRoster.is_current.is_(True),
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="This recurring teacher assignment already exists")

    db_roster = models.ClassTeacherRoster(
        **roster.model_dump(),
        gym_id=membership.gym_id,
        created_by=str(user.user_uuid),
    )
    db.add(db_roster)
    db.commit()
    db.refresh(db_roster)
    db_roster.teacher = validate_teacher(db, roster.teacher_uuid, int(membership.gym_id))
    return serialize_roster(db_roster)


@router.put("/{roster_id}", response_model=schemas.ClassTeacherRosterResponse)
@limiter.limit(WRITE_LIMIT)
def update_roster(
    request: Request,
    roster_id: int,
    roster_update: schemas.ClassTeacherRosterUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
    membership: models.GymMembership = Depends(get_active_membership),
):
    require_roster_admin(db, user, membership)
    db_roster = (
        db.query(models.ClassTeacherRoster)
        .filter(
            models.ClassTeacherRoster.id == roster_id,
            models.ClassTeacherRoster.gym_id == membership.gym_id,
        )
        .first()
    )
    if not db_roster:
        raise HTTPException(status_code=404, detail="Roster assignment not found")

    values = roster_update.model_dump(exclude_unset=True)
    teacher_uuid = values.get("teacher_uuid", db_roster.teacher_uuid)
    start_date = values.get("start_date", db_roster.start_date)
    end_date = values.get("end_date", db_roster.end_date)
    if start_date and end_date and end_date < start_date:
        raise HTTPException(status_code=400, detail="End date must be on or after start date")
    get_gym_class(db, db_roster.class_id, int(membership.gym_id))
    validate_teacher(db, teacher_uuid, int(membership.gym_id))
    assignment_role = values.get("assignment_role", db_roster.assignment_role)
    if assignment_role == "primary":
        overlap_query = find_overlapping_primary_roster(
            db,
            int(membership.gym_id),
            db_roster.class_id,
            start_date,
            end_date,
            exclude_id=db_roster.id,
        )
        if overlap_query.first():
            raise HTTPException(status_code=409, detail="An active primary roster already covers this date range")
    elif not has_primary_roster_cover(
        db,
        int(membership.gym_id),
        db_roster.class_id,
        start_date,
        end_date,
        exclude_id=db_roster.id,
    ):
        raise HTTPException(status_code=409, detail="Add a primary roster before adding a secondary teacher")
    for key, value in values.items():
        setattr(db_roster, key, value)
    db.commit()
    db.refresh(db_roster)
    return serialize_roster(db_roster)


@router.delete("/{roster_id}")
@limiter.limit(WRITE_LIMIT)
def delete_roster(
    request: Request,
    roster_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
    membership: models.GymMembership = Depends(get_active_membership),
):
    require_roster_admin(db, user, membership)
    db_roster = (
        db.query(models.ClassTeacherRoster)
        .filter(
            models.ClassTeacherRoster.id == roster_id,
            models.ClassTeacherRoster.gym_id == membership.gym_id,
        )
        .first()
    )
    if not db_roster:
        raise HTTPException(status_code=404, detail="Roster assignment not found")
    if db_roster.assignment_role == "primary" and db_roster.is_current:
        secondary_exists = find_overlapping_secondary_roster(
            db,
            int(membership.gym_id),
            db_roster.class_id,
            db_roster.start_date,
            db_roster.end_date,
        )
        if secondary_exists:
            raise HTTPException(
                status_code=409,
                detail="Remove secondary teachers before removing the primary roster",
            )
    db_roster.is_current = False
    db.commit()
    return {"message": "Roster assignment removed"}


def resolve_effective_teacher(db: Session, class_id: int, gym_id: int, class_date: date) -> Optional[str]:
    instance = (
        db.query(models.ClassInstance)
        .filter(
            models.ClassInstance.class_id == class_id,
            models.ClassInstance.class_date == class_date,
        )
        .first()
    )
    if instance:
        primary = (
            db.query(models.ClassInstanceTeacher)
            .filter(
                models.ClassInstanceTeacher.class_instance_id == instance.id,
                models.ClassInstanceTeacher.assignment_role == "primary",
                models.ClassInstanceTeacher.is_current.is_(True),
            )
            .first()
        )
        if primary:
            return primary.teacher_uuid
        if instance.teacher_uuid:
            return instance.teacher_uuid

    roster = (
        db.query(models.ClassTeacherRoster)
        .filter(
            models.ClassTeacherRoster.class_id == class_id,
            models.ClassTeacherRoster.gym_id == gym_id,
            models.ClassTeacherRoster.assignment_role == "primary",
            models.ClassTeacherRoster.is_current.is_(True),
            (models.ClassTeacherRoster.start_date.is_(None) | (models.ClassTeacherRoster.start_date <= class_date)),
            (models.ClassTeacherRoster.end_date.is_(None) | (models.ClassTeacherRoster.end_date >= class_date)),
        )
        .order_by(models.ClassTeacherRoster.id.asc())
        .first()
    )
    return roster.teacher_uuid if roster else None


def resolve_effective_teachers(db: Session, class_id: int, gym_id: int, class_date: date) -> list[str]:
    primary = resolve_effective_teacher(db, class_id, gym_id, class_date)
    if not primary:
        return []
    instance = (
        db.query(models.ClassInstance)
        .filter(models.ClassInstance.class_id == class_id, models.ClassInstance.class_date == class_date)
        .first()
    )
    if not instance:
        return [primary]
    secondary = (
        db.query(models.ClassInstanceTeacher.teacher_uuid)
        .filter(
            models.ClassInstanceTeacher.class_instance_id == instance.id,
            models.ClassInstanceTeacher.assignment_role == "secondary",
            models.ClassInstanceTeacher.is_current.is_(True),
        )
        .order_by(models.ClassInstanceTeacher.priority.desc(), models.ClassInstanceTeacher.id.asc())
        .all()
    )
    return [primary, *[teacher_uuid for (teacher_uuid,) in secondary]]
