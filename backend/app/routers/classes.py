from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session, joinedload
from app.database import SessionLocal
from app import models, schemas
from datetime import date, timedelta
from typing import List, Optional
from app.auth.limiter import limiter, READ_LIMIT, WRITE_LIMIT
from app.routers.auth import get_current_user
from app.services.authorization import (
    get_teacher_memberships,
    has_gym_role,
    has_platform_role,
    resolve_active_membership,
)
from app.routers.rosters import resolve_effective_teacher, resolve_effective_teachers

router = APIRouter()

WEEK_DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
DAY_ALIASES = {
    "mon": "Monday",
    "monday": "Monday",
    "tue": "Tuesday",
    "tues": "Tuesday",
    "tuesday": "Tuesday",
    "wed": "Wednesday",
    "wednesday": "Wednesday",
    "thu": "Thursday",
    "thur": "Thursday",
    "thurs": "Thursday",
    "thursday": "Thursday",
    "fri": "Friday",
    "friday": "Friday",
    "sat": "Saturday",
    "saturday": "Saturday",
    "sun": "Sunday",
    "sunday": "Sunday",
}


def normalize_day(day: Optional[str]) -> Optional[str]:
    return DAY_ALIASES.get(day.strip().lower()) if day else None


def serialize_class_with_teachers(db: Session, cls: models.ClassSchedule, scheduled_date: date) -> dict:
    class_data = schemas.ClassScheduleResponse.model_validate(cls).model_dump()
    teacher_uuids = resolve_effective_teachers(db, int(cls.id), int(cls.gym_id), scheduled_date)
    class_data["effective_teacher_uuid"] = teacher_uuids[0] if teacher_uuids else None
    teachers = (
        db.query(models.User)
        .options(joinedload(models.User.rank_tier))
        .filter(models.User.user_uuid.in_(teacher_uuids), models.User.is_current.is_(True))
        .all()
        if teacher_uuids
        else []
    )
    teachers_by_uuid = {str(teacher.user_uuid): teacher for teacher in teachers}
    if teacher_uuids and teacher_uuids[0] in teachers_by_uuid:
        class_data["effective_teacher"] = schemas.UserResponse.model_validate(
            teachers_by_uuid[teacher_uuids[0]]
        ).model_dump()
    class_data["secondary_teachers"] = [
        schemas.UserResponse.model_validate(teachers_by_uuid[teacher_uuid]).model_dump()
        for teacher_uuid in teacher_uuids[1:]
        if teacher_uuid in teachers_by_uuid
    ]
    return class_data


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


def require_gym_admin(
    membership: models.GymMembership,
    db: Session,
    user: models.User,
) -> None:
    if has_platform_role(db, str(user.user_uuid)):
        return
    if not has_gym_role(db, int(membership.id), ("Gym Admin", "Admin")):
        raise HTTPException(status_code=403, detail="Gym Admin role required")


@router.post("/", response_model=schemas.ClassScheduleResponse)
@limiter.limit(WRITE_LIMIT)
def create_class(
    request: Request,
    cls: schemas.ClassScheduleCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
    membership: models.GymMembership = Depends(get_active_membership),
):
    require_gym_admin(membership, db, user)
    db_class = models.ClassSchedule(
        **cls.model_dump(exclude={"gym_id"}),
        gym_id=membership.gym_id,
    )
    db.add(db_class)
    db.commit()
    db.refresh(db_class)
    return db_class


@router.get("/", response_model=List[schemas.ClassScheduleResponse])
@limiter.limit(READ_LIMIT)
def list_classes(
    request: Request,
    db: Session = Depends(get_db),
    membership: models.GymMembership = Depends(get_active_membership),
):
    classes = (
        db.query(models.ClassSchedule)
        .filter(
            models.ClassSchedule.is_current,
            models.ClassSchedule.gym_id == membership.gym_id,
        )
        .all()
    )
    return [serialize_class_with_teachers(db, cls, date.today()) for cls in classes]


@router.get("/weekly", response_model=schemas.WeeklyScheduleResponse)
@limiter.limit(READ_LIMIT)
def get_weekly_schedule(
    request: Request,
    week_start: Optional[date] = None,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
    membership: models.GymMembership = Depends(get_active_membership),
):
    requested_start = week_start or date.today()
    monday = requested_start - timedelta(days=requested_start.weekday())
    week_dates = [monday + timedelta(days=index) for index in range(7)]
    days = [{"day": day, "date": scheduled_date, "classes": []} for day, scheduled_date in zip(WEEK_DAYS, week_dates)]
    day_indexes = {day: index for index, day in enumerate(WEEK_DAYS)}

    classes = (
        db.query(models.ClassSchedule)
        .filter(
            models.ClassSchedule.is_current,
            models.ClassSchedule.gym_id == membership.gym_id,
        )
        .all()
    )
    setting = db.query(models.GymSetting).filter(models.GymSetting.gym_id == membership.gym_id).first()
    restricted_visibility = setting and setting.teacher_dashboard_visibility == "rostered_teachers_only"
    is_admin = has_platform_role(db, str(user.user_uuid)) or has_gym_role(
        db, int(membership.id), ("Gym Admin", "Admin")
    )
    for cls in classes:
        normalized_day = normalize_day(cls.day)
        if normalized_day is None:
            continue
        day_index = day_indexes[normalized_day]
        scheduled_date = week_dates[day_index]
        effective_teacher_uuids = resolve_effective_teachers(db, int(cls.id), int(membership.gym_id), scheduled_date)
        if restricted_visibility and not is_admin:
            if not has_gym_role(db, int(membership.id), ("Teacher",)):
                continue
            if str(user.user_uuid) not in effective_teacher_uuids:
                continue
        class_data = schemas.ClassScheduleResponse.model_validate(cls).model_dump()
        class_data["scheduled_date"] = scheduled_date
        effective_teacher_uuid = resolve_effective_teacher(db, int(cls.id), int(membership.gym_id), scheduled_date)
        class_data["effective_teacher_uuid"] = effective_teacher_uuid
        if effective_teacher_uuid:
            effective_teacher = (
                db.query(models.User)
                .options(joinedload(models.User.rank_tier))
                .filter(models.User.user_uuid == effective_teacher_uuid, models.User.is_current.is_(True))
                .first()
            )
            if effective_teacher:
                class_data["effective_teacher"] = schemas.UserResponse.model_validate(effective_teacher).model_dump()
        secondary_uuids = effective_teacher_uuids[1:]
        if secondary_uuids:
            secondary_teachers = (
                db.query(models.User)
                .options(joinedload(models.User.rank_tier))
                .filter(models.User.user_uuid.in_(secondary_uuids), models.User.is_current.is_(True))
                .all()
            )
            class_data["secondary_teachers"] = [
                schemas.UserResponse.model_validate(teacher).model_dump() for teacher in secondary_teachers
            ]
        days[day_index]["classes"].append(class_data)

    for day in days:
        day["classes"].sort(key=lambda item: (item.get("time") or "", item["class_name"]))

    return {
        "week_start": monday,
        "week_end": week_dates[-1],
        "days": days,
    }


@router.get("/my-schedule", response_model=schemas.TeacherScheduleResponse)
@limiter.limit(READ_LIMIT)
def get_my_schedule(
    request: Request,
    week_start: Optional[date] = None,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    memberships = get_teacher_memberships(db, str(user.user_uuid))
    requested_start = week_start or date.today()
    monday = requested_start - timedelta(days=requested_start.weekday())
    week_dates = [monday + timedelta(days=index) for index in range(7)]
    results = []

    for membership in memberships:
        gym = db.query(models.GymLocation).filter(models.GymLocation.id == membership.gym_id).first()
        classes = (
            db.query(models.ClassSchedule)
            .filter(
                models.ClassSchedule.is_current,
                models.ClassSchedule.gym_id == membership.gym_id,
            )
            .all()
        )
        for cls in classes:
            normalized_day = normalize_day(cls.day)
            if normalized_day is None:
                continue
            scheduled_date = week_dates[WEEK_DAYS.index(normalized_day)]
            teacher_uuids = resolve_effective_teachers(db, int(cls.id), int(membership.gym_id), scheduled_date)
            if str(user.user_uuid) not in teacher_uuids:
                continue
            class_data = schemas.ClassScheduleResponse.model_validate(cls).model_dump()
            class_data["scheduled_date"] = scheduled_date
            class_data["effective_teacher_uuid"] = resolve_effective_teacher(
                db, int(cls.id), int(membership.gym_id), scheduled_date
            )
            class_data["gym_name"] = gym.name if gym else f"Gym {membership.gym_id}"
            results.append(class_data)

    results.sort(
        key=lambda item: (item["scheduled_date"], item.get("time") or "", item["class_name"], item["gym_name"])
    )
    return {"classes": results}


@router.get("/{class_id}", response_model=schemas.ClassScheduleResponse)
@limiter.limit(READ_LIMIT)
def get_class(
    request: Request,
    class_id: int,
    db: Session = Depends(get_db),
    membership: models.GymMembership = Depends(get_active_membership),
):
    cls = (
        db.query(models.ClassSchedule)
        .filter(
            models.ClassSchedule.id == class_id,
            models.ClassSchedule.is_current,
            models.ClassSchedule.gym_id == membership.gym_id,
        )
        .first()
    )
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    return cls


@router.put("/{class_uuid}", response_model=schemas.ClassScheduleResponse)
@limiter.limit(WRITE_LIMIT)
def update_class(
    request: Request,
    class_uuid: str,
    cls: schemas.ClassScheduleUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
    membership: models.GymMembership = Depends(get_active_membership),
):
    require_gym_admin(membership, db, user)
    db_class = (
        db.query(models.ClassSchedule)
        .filter(
            models.ClassSchedule.class_uuid == class_uuid,
            models.ClassSchedule.is_current,
            models.ClassSchedule.gym_id == membership.gym_id,
        )
        .first()
    )
    if not db_class:
        raise HTTPException(status_code=404, detail="Class not found")

    for key, value in cls.model_dump().items():
        setattr(db_class, key, value)

    db.commit()
    db.refresh(db_class)
    return db_class
