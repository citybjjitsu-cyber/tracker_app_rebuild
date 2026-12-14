import uuid
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    Date,
    Index,
    UniqueConstraint,
    text as sa_text,
)
from sqlalchemy.orm import relationship
from app.database import Base
from app.timezone import utc_now


def _utcnow():
    return utc_now()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    user_uuid = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String)
    pin_hash = Column(String)
    rank = Column(String, default="White")
    rank_tier_id = Column(Integer, ForeignKey("rank_tiers.id"), nullable=True)
    last_graded_date = Column(Date)
    comments = Column(Text)
    nicknames = Column(String)
    profile_image_url = Column(String)
    image_offset_x = Column(Float, default=0.0)
    image_offset_y = Column(Float, default=0.0)
    is_current = Column(Boolean, default=True)
    effective_date = Column(DateTime, default=_utcnow)
    end_date = Column(DateTime)
    created_date = Column(DateTime, default=_utcnow)
    updated_date = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    @property
    def has_password(self):
        return self.password_hash is not None

    roles = relationship("UserRole", back_populates="user")
    attendance = relationship("Attendance", back_populates="user", foreign_keys="Attendance.user_uuid")
    feedback = relationship("ClassFeedback", back_populates="user", foreign_keys="ClassFeedback.user_uuid")
    comments_authored = relationship("Comment", back_populates="author", foreign_keys="Comment.author_uuid")
    comments_targeted = relationship("Comment", back_populates="target_user", foreign_keys="Comment.target_user_uuid")
    rank_tier = relationship("RankTier", foreign_keys=[rank_tier_id])


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    description = Column(Text)


class UserRole(Base):
    __tablename__ = "user_roles"

    id = Column(Integer, primary_key=True, index=True)
    user_uuid = Column(String, ForeignKey("users.user_uuid"))
    role_id = Column(Integer, ForeignKey("roles.id"))
    is_current = Column(Boolean, default=True)
    effective_date = Column(DateTime, default=_utcnow)
    end_date = Column(DateTime)
    created_date = Column(DateTime, default=_utcnow)
    updated_date = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    user = relationship("User", back_populates="roles")
    role = relationship("Role")


class GymMembership(Base):
    __tablename__ = "gym_memberships"
    __table_args__ = (
        Index(
            "uq_gym_memberships_active_user_gym",
            "user_uuid",
            "gym_id",
            unique=True,
            postgresql_where=sa_text("status IN ('pending', 'invited', 'active', 'suspended')"),
            sqlite_where=sa_text("status IN ('pending', 'invited', 'active', 'suspended')"),
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_uuid = Column(String, ForeignKey("users.user_uuid"), nullable=False, index=True)
    gym_id = Column(Integer, ForeignKey("gym_locations.id"), nullable=False, index=True)
    status = Column(String, nullable=False, default="pending", index=True)
    is_primary = Column(Boolean, nullable=False, default=False)
    effective_date = Column(Date, nullable=False, default=lambda: _utcnow().date())
    end_date = Column(Date, nullable=True)
    created_by = Column(String, ForeignKey("users.user_uuid"), nullable=True)
    status_reason = Column(Text, nullable=True)
    status_changed_at = Column(DateTime, default=_utcnow)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    user = relationship("User", foreign_keys=[user_uuid])
    gym = relationship("GymLocation")
    creator = relationship("User", foreign_keys=[created_by])
    role_assignments = relationship("GymRoleAssignment", back_populates="membership")


class GymRoleAssignment(Base):
    __tablename__ = "gym_role_assignments"
    __table_args__ = (
        Index(
            "uq_gym_role_assignments_active",
            "membership_id",
            "role_id",
            unique=True,
            postgresql_where=sa_text("status = 'active'"),
            sqlite_where=sa_text("status = 'active'"),
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    membership_id = Column(Integer, ForeignKey("gym_memberships.id"), nullable=False, index=True)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False, index=True)
    status = Column(String, nullable=False, default="active", index=True)
    effective_date = Column(Date, nullable=False, default=lambda: _utcnow().date())
    end_date = Column(Date, nullable=True)
    assigned_by = Column(String, ForeignKey("users.user_uuid"), nullable=True)
    revoked_by = Column(String, ForeignKey("users.user_uuid"), nullable=True)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    membership = relationship("GymMembership", back_populates="role_assignments")
    role = relationship("Role")
    assigner = relationship("User", foreign_keys=[assigned_by])
    revoker = relationship("User", foreign_keys=[revoked_by])


class GymLocation(Base):
    __tablename__ = "gym_locations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    address = Column(Text)

    settings = relationship("GymSetting", back_populates="gym", uselist=False)
    branding = relationship("GymBranding", back_populates="gym", uselist=False)


class ClassType(Base):
    __tablename__ = "class_types"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)


class ClassSchedule(Base):
    __tablename__ = "classes"

    id = Column(Integer, primary_key=True, index=True)
    class_uuid = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    class_name = Column(String, nullable=False)
    day = Column(String)
    time = Column(String)
    description = Column(Text)
    points = Column(Float, default=1.0)
    gym_id = Column(Integer, ForeignKey("gym_locations.id"))
    class_type_id = Column(Integer, ForeignKey("class_types.id"))
    is_current = Column(Boolean, default=True)
    effective_date = Column(DateTime, default=_utcnow)
    end_date = Column(DateTime)
    created_date = Column(DateTime, default=_utcnow)

    gym = relationship("GymLocation")
    class_type = relationship("ClassType")
    attendance = relationship("Attendance", back_populates="class_schedule")
    curriculum = relationship("Curriculum", back_populates="class_schedule", uselist=False)
    teacher_rosters = relationship("ClassTeacherRoster", back_populates="class_schedule")


class RankTier(Base):
    __tablename__ = "rank_tiers"

    id = Column(Integer, primary_key=True, index=True)
    rank = Column(String, nullable=False)
    degree = Column(Integer, default=0)
    display_name = Column(String, nullable=False)
    target_points = Column(Float, nullable=True)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=_utcnow)


class PointsAdjustment(Base):
    __tablename__ = "points_adjustments"

    id = Column(Integer, primary_key=True, index=True)
    user_uuid = Column(String, ForeignKey("users.user_uuid"), nullable=False)
    amount = Column(Float, nullable=False, default=0)
    reason = Column(String, nullable=False)
    reference_rank_tier_id = Column(Integer, ForeignKey("rank_tiers.id"), nullable=True)
    previous_rank_tier_id = Column(Integer, ForeignKey("rank_tiers.id"), nullable=True)
    new_rank_tier_id = Column(Integer, ForeignKey("rank_tiers.id"), nullable=True)
    notes = Column(Text)
    adjusted_by_uuid = Column(String, ForeignKey("users.user_uuid"), nullable=False)
    adjustment_date = Column(Date, nullable=False)
    created_at = Column(DateTime, default=_utcnow)

    user = relationship("User", foreign_keys=[user_uuid])
    adjusted_by = relationship("User", foreign_keys=[adjusted_by_uuid])
    reference_rank_tier = relationship("RankTier", foreign_keys=[reference_rank_tier_id])
    previous_rank_tier = relationship("RankTier", foreign_keys=[previous_rank_tier_id])
    new_rank_tier = relationship("RankTier", foreign_keys=[new_rank_tier_id])


class Term(Base):
    __tablename__ = "terms"

    id = Column(Integer, primary_key=True, index=True)
    term_name = Column(String, unique=True, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    created_at = Column(DateTime, default=_utcnow)

    targets = relationship("TermTarget", back_populates="term")


class TermTarget(Base):
    __tablename__ = "term_targets"

    id = Column(Integer, primary_key=True, index=True)
    term_id = Column(Integer, ForeignKey("terms.id"))
    rank = Column(String, nullable=False)
    target = Column(Float, nullable=False)

    term = relationship("Term", back_populates="targets")


class Curriculum(Base):
    __tablename__ = "curricula"

    id = Column(Integer, primary_key=True, index=True)
    class_id = Column(Integer, ForeignKey("classes.id"), unique=True)
    name = Column(String)
    description = Column(Text)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    class_schedule = relationship("ClassSchedule", back_populates="curriculum")
    lessons = relationship("Lesson", back_populates="curriculum")


class Lesson(Base):
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True, index=True)
    curriculum_id = Column(Integer, ForeignKey("curricula.id"))
    title = Column(String, nullable=False)
    description = Column(Text)
    lesson_plan_url = Column(String)
    video_folder_url = Column(String)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    curriculum = relationship("Curriculum", back_populates="lessons")


class ClassInstance(Base):
    __tablename__ = "class_instances"
    __table_args__ = (
        UniqueConstraint(
            "class_id",
            "class_date",
            name="uq_class_instances_class_date",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    class_id = Column(Integer, ForeignKey("classes.id"))
    class_date = Column(Date, nullable=False)
    teacher_uuid = Column(String, ForeignKey("users.user_uuid"))
    lesson_id = Column(Integer, ForeignKey("lessons.id"))
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    attendance = relationship("Attendance", back_populates="class_instance")
    feedback = relationship("ClassFeedback", back_populates="class_instance")
    teacher_assignments = relationship(
        "ClassInstanceTeacher", back_populates="class_instance", cascade="all, delete-orphan"
    )
    class_schedule = relationship("ClassSchedule", foreign_keys=[class_id])
    lesson = relationship("Lesson", foreign_keys=[lesson_id])


class ClassTeacherRoster(Base):
    __tablename__ = "class_teacher_rosters"
    __table_args__ = (
        UniqueConstraint(
            "gym_id",
            "class_id",
            "teacher_uuid",
            "start_date",
            name="uq_class_teacher_roster_assignment",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    gym_id = Column(Integer, ForeignKey("gym_locations.id"), nullable=False, index=True)
    class_id = Column(Integer, ForeignKey("classes.id"), nullable=False, index=True)
    teacher_uuid = Column(String, ForeignKey("users.user_uuid"), nullable=False, index=True)
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    assignment_role = Column(String, nullable=False, default="primary")
    priority = Column(Integer, nullable=False, default=0)
    is_current = Column(Boolean, nullable=False, default=True, index=True)
    created_by = Column(String, ForeignKey("users.user_uuid"), nullable=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    gym = relationship("GymLocation")
    class_schedule = relationship("ClassSchedule", back_populates="teacher_rosters")
    teacher = relationship("User", foreign_keys=[teacher_uuid])


class ClassInstanceTeacher(Base):
    __tablename__ = "class_instance_teachers"
    __table_args__ = (
        Index("ix_class_instance_teachers_instance_role", "class_instance_id", "assignment_role"),
        Index(
            "uq_class_instance_teachers_active_primary",
            "class_instance_id",
            unique=True,
            postgresql_where=sa_text("is_current = true AND assignment_role = 'primary'"),
            sqlite_where=sa_text("is_current = 1 AND assignment_role = 'primary'"),
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    class_instance_id = Column(Integer, ForeignKey("class_instances.id"), nullable=False, index=True)
    teacher_uuid = Column(String, ForeignKey("users.user_uuid"), nullable=False, index=True)
    assignment_role = Column(String, nullable=False, default="primary")
    priority = Column(Integer, nullable=False, default=0)
    is_current = Column(Boolean, nullable=False, default=True, index=True)
    created_by = Column(String, ForeignKey("users.user_uuid"), nullable=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    class_instance = relationship("ClassInstance", back_populates="teacher_assignments")
    teacher = relationship("User", foreign_keys=[teacher_uuid])


class GymSetting(Base):
    __tablename__ = "gym_settings"

    id = Column(Integer, primary_key=True, index=True)
    gym_id = Column(Integer, ForeignKey("gym_locations.id"), nullable=False, unique=True, index=True)
    teacher_dashboard_visibility = Column(String, nullable=False, default="all_gym_teachers")
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    gym = relationship("GymLocation", back_populates="settings")


class GymBranding(Base):
    __tablename__ = "gym_brandings"

    id = Column(Integer, primary_key=True, index=True)
    gym_id = Column(Integer, ForeignKey("gym_locations.id"), nullable=False, unique=True, index=True)
    primary_color = Column(String, nullable=False, default="#111827")
    secondary_color = Column(String, nullable=False, default="#374151")
    accent_color = Column(String, nullable=False, default="#f59e0b")
    background_color = Column(String, nullable=False, default="#f8fafc")
    foreground_color = Column(String, nullable=False, default="#111827")
    logo_asset_url = Column(String, nullable=True)
    enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    gym = relationship("GymLocation", back_populates="branding")


class Attendance(Base):
    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint(
            "gym_id",
            "class_instance_id",
            "user_uuid",
            "attendance_date",
            name="uq_attendance_gym_instance_user_date",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    # Nullable during the additive migration; all new service-created rows set it.
    gym_id = Column(Integer, ForeignKey("gym_locations.id"), nullable=True)
    user_uuid = Column(String, ForeignKey("users.user_uuid"))
    class_id = Column(Integer, ForeignKey("classes.id"))
    class_instance_id = Column(Integer, ForeignKey("class_instances.id"))
    teacher_uuid = Column(String, ForeignKey("users.user_uuid"))
    user_role_id = Column(Integer, ForeignKey("user_roles.id"))
    attendance_date = Column(Date, default=lambda: _utcnow().date())
    created_at = Column(DateTime, default=_utcnow)
    status = Column(String, default="confirmed")
    confirmed_by = Column(String, ForeignKey("users.user_uuid"))
    confirmed_at = Column(DateTime)

    user = relationship("User", back_populates="attendance", foreign_keys=[user_uuid])
    gym = relationship("GymLocation")
    class_schedule = relationship("ClassSchedule", back_populates="attendance")
    class_instance = relationship("ClassInstance", back_populates="attendance")
    feedback = relationship(
        "ClassFeedback",
        back_populates="attendance",
        uselist=False,
        foreign_keys="ClassFeedback.attendance_id",
    )


class ClassFeedback(Base):
    __tablename__ = "class_feedback"
    __table_args__ = (UniqueConstraint("attendance_id", name="uq_class_feedback_attendance"),)

    id = Column(Integer, primary_key=True, index=True)
    user_uuid = Column(String, ForeignKey("users.user_uuid"))
    attendance_id = Column(Integer, ForeignKey("attendance.id"))
    class_instance_id = Column(Integer, ForeignKey("class_instances.id"))
    primary_teacher_uuid = Column(String, ForeignKey("users.user_uuid"), nullable=True, index=True)
    rating = Column(String)
    comment = Column(Text)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    user = relationship("User", back_populates="feedback", foreign_keys=[user_uuid])
    attendance = relationship("Attendance", back_populates="feedback", foreign_keys=[attendance_id])
    class_instance = relationship("ClassInstance", back_populates="feedback")
    primary_teacher = relationship("User", foreign_keys=[primary_teacher_uuid])


class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    comment_uuid = Column(String, unique=True, index=True)
    parent_comment_id = Column(Integer, ForeignKey("comments.id"), nullable=True)
    author_uuid = Column(String, ForeignKey("users.user_uuid"))
    target_user_uuid = Column(String, ForeignKey("users.user_uuid"), nullable=True)
    content = Column(Text, nullable=False)
    rating = Column(String, nullable=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    author = relationship("User", back_populates="comments_authored", foreign_keys=[author_uuid])
    target_user = relationship("User", back_populates="comments_targeted", foreign_keys=[target_user_uuid])
    parent = relationship("Comment", remote_side=[id], backref="replies")


class KioskAuth(Base):
    __tablename__ = "kiosk_auth"

    id = Column(Integer, primary_key=True, index=True)
    pin_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)


class SessionToken(Base):
    __tablename__ = "session_tokens"

    id = Column(Integer, primary_key=True, index=True)
    token_jti = Column(String, unique=True, index=True)
    user_uuid = Column(String, ForeignKey("users.user_uuid"))
    token_type = Column(String)
    expires_at = Column(DateTime)
    created_at = Column(DateTime, default=_utcnow)


class WebsiteTheme(Base):
    __tablename__ = "website_themes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    is_active = Column(Boolean, default=False)
    config = Column(Text, nullable=False)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=_utcnow, index=True)
    actor_uuid = Column(String, index=True, nullable=True)
    action = Column(String, nullable=False, index=True)
    resource_type = Column(String, nullable=False, index=True)
    resource_uuid = Column(String, nullable=True)
    detail = Column(Text, nullable=True)
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    success = Column(Boolean, default=True)


class InviteToken(Base):
    __tablename__ = "invite_tokens"

    id = Column(Integer, primary_key=True, index=True)
    token_hash = Column(String, unique=True, nullable=False, index=True)
    user_uuid = Column(String, ForeignKey("users.user_uuid"), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    consumed_at = Column(DateTime, nullable=True)
    sent_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=_utcnow)

    user = relationship("User", foreign_keys=[user_uuid])


class ResetToken(Base):
    __tablename__ = "reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    token_hash = Column(String, unique=True, nullable=False, index=True)
    user_uuid = Column(String, ForeignKey("users.user_uuid"), nullable=False)
    purpose = Column(String, nullable=False)  # "password" or "pin"
    expires_at = Column(DateTime, nullable=False)
    consumed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_utcnow)

    user = relationship("User", foreign_keys=[user_uuid])


class News(Base):
    __tablename__ = "news"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    is_published = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)
