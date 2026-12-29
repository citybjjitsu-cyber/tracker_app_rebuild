from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app import models, schemas
from typing import List, Optional
from app.auth.limiter import limiter, READ_LIMIT, WRITE_LIMIT
from app.routers.auth import get_current_user
from app.services.authorization import resolve_active_membership
from app.routers.rosters import require_roster_admin, get_gym_class, validate_teacher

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


def sync_teacher_assignments(
    db: Session,
    instance: models.ClassInstance,
    assignments: list[schemas.ClassInstanceTeacherAssignment],
    gym_id: int,
    actor_uuid: str,
) -> None:
    if len({assignment.teacher_uuid for assignment in assignments}) != len(assignments):
        raise HTTPException(status_code=400, detail="A teacher cannot be assigned more than once")
    primaries = [assignment for assignment in assignments if assignment.assignment_role == "primary"]
    if assignments and not primaries:
        raise HTTPException(status_code=400, detail="A class occurrence requires one primary teacher")
    if len(primaries) > 1:
        raise HTTPException(status_code=400, detail="A class occurrence can have only one primary teacher")
    for assignment in assignments:
        validate_teacher(db, assignment.teacher_uuid, gym_id)

    for existing in instance.teacher_assignments:
        existing.is_current = False
    for assignment in assignments:
        db.add(
            models.ClassInstanceTeacher(
                class_instance=instance,
                teacher_uuid=assignment.teacher_uuid,
                assignment_role=assignment.assignment_role,
                priority=assignment.priority,
                is_current=True,
                created_by=actor_uuid,
            )
        )
    if primaries:
        instance.teacher_uuid = primaries[0].teacher_uuid


@router.get("/", response_model=List[schemas.ClassInstanceResponse])
@limiter.limit(READ_LIMIT)
def list_class_instances(
    request: Request,
    class_id: Optional[int] = None,
    date: Optional[str] = None,
    db: Session = Depends(get_db),
    membership: models.GymMembership = Depends(get_active_membership),
):
    query = (
        db.query(models.ClassInstance)
        .join(models.ClassSchedule)
        .filter(models.ClassSchedule.gym_id == membership.gym_id)
    )
    if class_id:
        query = query.filter(models.ClassInstance.class_id == class_id)
    if date:
        query = query.filter(models.ClassInstance.class_date == date)
    return query.all()


@router.post("/", response_model=schemas.ClassInstanceResponse)
@limiter.limit(WRITE_LIMIT)
def create_class_instance(
    request: Request,
    instance: schemas.ClassInstanceCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
    membership: models.GymMembership = Depends(get_active_membership),
):
    require_roster_admin(db, user, membership)
    get_gym_class(db, instance.class_id, int(membership.gym_id))
    if instance.teacher_uuid:
        validate_teacher(db, instance.teacher_uuid, int(membership.gym_id))
    # Check if already exists
    existing = (
        db.query(models.ClassInstance)
        .filter(
            models.ClassInstance.class_id == instance.class_id,
            models.ClassInstance.class_date == instance.class_date,
        )
        .first()
    )

    if existing:
        if instance.teacher_uuid and existing.teacher_uuid != instance.teacher_uuid:
            existing.teacher_uuid = instance.teacher_uuid
        assignments = instance.teacher_assignments
        if not assignments and instance.teacher_uuid:
            assignments = [
                schemas.ClassInstanceTeacherAssignment(
                    teacher_uuid=instance.teacher_uuid,
                    assignment_role="primary",
                )
            ]
        if assignments:
            sync_teacher_assignments(
                db,
                existing,
                assignments,
                int(membership.gym_id),
                str(user.user_uuid),
            )
        db.commit()
        db.refresh(existing)
        return existing

    db_instance = models.ClassInstance(**instance.model_dump(exclude={"teacher_assignments"}))
    db.add(db_instance)
    db.flush()
    assignments = instance.teacher_assignments
    if not assignments and instance.teacher_uuid:
        assignments = [
            schemas.ClassInstanceTeacherAssignment(
                teacher_uuid=instance.teacher_uuid,
                assignment_role="primary",
            )
        ]
    if assignments:
        sync_teacher_assignments(
            db,
            db_instance,
            assignments,
            int(membership.gym_id),
            str(user.user_uuid),
        )
    db.commit()
    db.refresh(db_instance)
    return db_instance


@router.get("/by-date/")
@limiter.limit(READ_LIMIT)
def get_by_date(
    request: Request,
    class_id: int,
    date: str,
    db: Session = Depends(get_db),
    membership: models.GymMembership = Depends(get_active_membership),
):
    get_gym_class(db, class_id, int(membership.gym_id))
    instance = (
        db.query(models.ClassInstance)
        .filter(
            models.ClassInstance.class_id == class_id,
            models.ClassInstance.class_date == date,
        )
        .first()
    )

    if not instance:
        raise HTTPException(status_code=404, detail="Class instance not found")

    return instance


@router.put("/{instance_id}", response_model=schemas.ClassInstanceResponse)
@limiter.limit(WRITE_LIMIT)
def update_class_instance(
    request: Request,
    instance_id: int,
    instance: schemas.ClassInstanceUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
    membership: models.GymMembership = Depends(get_active_membership),
):
    require_roster_admin(db, user, membership)
    db_instance = db.query(models.ClassInstance).filter(models.ClassInstance.id == instance_id).first()
    if not db_instance:
        raise HTTPException(status_code=404, detail="Class instance not found")

    get_gym_class(db, db_instance.class_id, int(membership.gym_id))
    if instance.teacher_uuid:
        validate_teacher(db, instance.teacher_uuid, int(membership.gym_id))

    values = instance.model_dump(exclude={"teacher_assignments"}, exclude_unset=True)
    for key, value in values.items():
        setattr(db_instance, key, value)

    if instance.teacher_assignments is not None:
        sync_teacher_assignments(
            db,
            db_instance,
            instance.teacher_assignments,
            int(membership.gym_id),
            str(user.user_uuid),
        )
    elif instance.teacher_uuid:
        sync_teacher_assignments(
            db,
            db_instance,
            [
                schemas.ClassInstanceTeacherAssignment(
                    teacher_uuid=instance.teacher_uuid,
                    assignment_role="primary",
                )
            ],
            int(membership.gym_id),
            str(user.user_uuid),
        )

    db.commit()
    db.refresh(db_instance)
    return db_instance
