import re
from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl, field_validator
from datetime import date, datetime
from typing import Optional, List, Literal

PIN_REGEX = r"^\d{4,8}$"


class RankTierResponse(BaseModel):
    id: int
    rank: str
    degree: int
    display_name: str
    target_points: Optional[float] = None
    sort_order: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RankTierUpdate(BaseModel):
    target_points: Optional[float] = Field(default=None, ge=0)


class PointsAdjustmentResponse(BaseModel):
    id: int
    user_uuid: str
    amount: float
    reason: str
    reference_rank_tier_id: Optional[int] = None
    previous_rank_tier_id: Optional[int] = None
    new_rank_tier_id: Optional[int] = None
    notes: Optional[str] = None
    adjusted_by_uuid: str
    adjustment_date: date
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AdjustPointsRequest(BaseModel):
    amount: float
    reason: str = Field(max_length=100)
    new_rank_tier_id: Optional[int] = None
    notes: Optional[str] = Field(default=None, max_length=2000)


class UserProgressResponse(BaseModel):
    total_earned: float
    total_adjustments: float
    current_progress: float
    current_rank_tier: Optional[RankTierResponse] = None
    current_target: Optional[float] = None
    next_rank_tier: Optional[RankTierResponse] = None
    percentage: Optional[float] = None


class UserBase(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr = Field(max_length=255)
    rank: Optional[str] = Field(default="White", max_length=50)
    rank_tier_id: Optional[int] = None
    nicknames: Optional[str] = Field(default=None, max_length=200)
    comments: Optional[str] = Field(default=None, max_length=2000)
    last_graded_date: Optional[date] = None


class TeacherStudentCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr = Field(max_length=255)


class UserCreate(UserBase):
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)
    pin: Optional[str] = Field(default=None, min_length=4, max_length=8, pattern=PIN_REGEX)
    profile_image_url: Optional[str] = Field(default=None, max_length=500)

    @field_validator("password")
    @classmethod
    def validate_password_complexity(cls, v):
        if v is None:
            return v
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", v):
            raise ValueError("Password must contain at least one special character")
        return v

    @field_validator("profile_image_url")
    @classmethod
    def validate_profile_image_url(cls, v):
        if v is None:
            return v
        from urllib.parse import urlparse

        parsed = urlparse(v)
        if parsed.scheme and parsed.scheme not in ("http", "https"):
            raise ValueError("profile_image_url must use http or https scheme")
        return v


class UserUpdate(BaseModel):
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    email: Optional[EmailStr] = Field(default=None, max_length=255)
    rank: Optional[str] = Field(default=None, max_length=50)
    rank_tier_id: Optional[int] = None
    nicknames: Optional[str] = Field(default=None, max_length=200)
    comments: Optional[str] = Field(default=None, max_length=2000)
    last_graded_date: Optional[date] = None
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)
    pin: Optional[str] = Field(default=None, min_length=4, max_length=8, pattern=PIN_REGEX)

    @field_validator("last_graded_date", mode="before")
    @classmethod
    def blank_date_to_none(cls, v):
        if v == "":
            return None
        return v

    @field_validator("password")
    @classmethod
    def validate_password_complexity(cls, v):
        if v is None:
            return v
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", v):
            raise ValueError("Password must contain at least one special character")
        return v


class UserResponse(UserBase):
    user_uuid: str
    rank_tier_id: Optional[int] = None
    rank_tier: Optional[RankTierResponse] = None
    profile_image_url: Optional[str] = None
    image_offset_x: Optional[float] = None
    image_offset_y: Optional[float] = None
    end_date: Optional[datetime] = None
    is_current: bool
    has_password: bool = False
    effective_date: datetime
    created_date: datetime
    updated_date: datetime

    model_config = ConfigDict(from_attributes=True)


class RoleResponse(BaseModel):
    id: int
    name: str = Field(max_length=50)
    description: Optional[str] = Field(default=None, max_length=500)

    model_config = ConfigDict(from_attributes=True)


class UserRoleResponse(BaseModel):
    id: int
    user_uuid: str = Field(min_length=1, max_length=64)
    role_id: int
    is_current: bool
    effective_date: datetime
    role: Optional[RoleResponse] = None

    model_config = ConfigDict(from_attributes=True)


class GymLocationBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    address: Optional[str] = Field(default=None, max_length=500)


class GymLocationCreate(GymLocationBase):
    pass


class GymLocationResponse(GymLocationBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class GymMembershipResponse(BaseModel):
    id: int
    user_uuid: str
    gym_id: int
    status: str
    is_primary: bool
    effective_date: date
    end_date: Optional[date] = None
    status_reason: Optional[str] = None
    gym: Optional[GymLocationResponse] = None

    model_config = ConfigDict(from_attributes=True)


class GymMembershipCreate(BaseModel):
    user_uuid: str = Field(min_length=1, max_length=64)
    gym_id: int
    status: str = Field(default="active", pattern="^(pending|invited|active)$")


class GymMembershipStatusUpdate(BaseModel):
    status: str = Field(pattern="^(active|suspended|deactivated|archived)$")
    reason: Optional[str] = Field(default=None, max_length=500)


class PublicSignupRequest(BaseModel):
    gym_id: int
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)
    pin: str = Field(min_length=4, max_length=8, pattern=PIN_REGEX)
    website: Optional[str] = Field(default=None, max_length=200)

    @field_validator("password")
    @classmethod
    def validate_password_complexity(cls, v):
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", v):
            raise ValueError("Password must contain at least one special character")
        return v


class PublicSignupResponse(BaseModel):
    message: str


class MembershipRequestResponse(BaseModel):
    id: int
    user_uuid: str
    gym_id: int
    status: str
    first_name: str
    last_name: str
    email: EmailStr
    created_at: datetime
    gym: Optional[GymLocationResponse] = None

    model_config = ConfigDict(from_attributes=True)


class MembershipRequestDecision(BaseModel):
    decision: str = Field(pattern="^(approve|reject)$")
    reason: Optional[str] = Field(default=None, max_length=500)
    role_id: Optional[int] = Field(default=None, gt=0)
    rank_tier_id: Optional[int] = Field(default=None, gt=0)


class GymRoleAssignmentResponse(BaseModel):
    id: int
    membership_id: int
    role_id: int
    status: str
    effective_date: date
    end_date: Optional[date] = None
    reason: Optional[str] = None
    role: Optional[RoleResponse] = None

    model_config = ConfigDict(from_attributes=True)


class GymRoleAssignmentCreate(BaseModel):
    role_id: int


class ActiveGymContextResponse(BaseModel):
    membership: GymMembershipResponse
    roles: List[GymRoleAssignmentResponse]


class ClassTypeBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class ClassTypeCreate(ClassTypeBase):
    pass


class ClassTypeResponse(ClassTypeBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class ClassScheduleBase(BaseModel):
    class_name: str = Field(min_length=1, max_length=200)
    day: Optional[str] = Field(default=None, max_length=20)
    time: Optional[str] = Field(default=None, max_length=20)
    description: Optional[str] = Field(default=None, max_length=2000)
    points: float = Field(default=1.0, ge=0, le=1000)
    gym_id: Optional[int] = None
    class_type_id: Optional[int] = None


class ClassScheduleCreate(ClassScheduleBase):
    pass


class ClassScheduleUpdate(ClassScheduleBase):
    pass


class ClassScheduleResponse(ClassScheduleBase):
    id: int
    class_uuid: str
    is_current: bool
    effective_date: datetime
    created_date: datetime
    gym: Optional[GymLocationResponse] = None
    class_type: Optional[ClassTypeResponse] = None
    effective_teacher_uuid: Optional[str] = None
    effective_teacher: Optional[UserResponse] = None
    secondary_teachers: List[UserResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class WeeklyScheduleClassResponse(ClassScheduleResponse):
    scheduled_date: date
    effective_teacher_uuid: Optional[str] = None
    effective_teacher: Optional[UserResponse] = None
    secondary_teachers: List[UserResponse] = Field(default_factory=list)


class WeeklyScheduleDayResponse(BaseModel):
    day: str
    date: date
    classes: List[WeeklyScheduleClassResponse] = Field(default_factory=list)


class WeeklyScheduleResponse(BaseModel):
    week_start: date
    week_end: date
    days: List[WeeklyScheduleDayResponse]


class TeacherScheduleClassResponse(WeeklyScheduleClassResponse):
    gym_name: str


class TeacherScheduleResponse(BaseModel):
    classes: List[TeacherScheduleClassResponse] = Field(default_factory=list)


class GymSettingResponse(BaseModel):
    gym_id: int
    teacher_dashboard_visibility: Literal["all_gym_teachers", "rostered_teachers_only"]


class GymSettingUpdate(BaseModel):
    teacher_dashboard_visibility: Literal["all_gym_teachers", "rostered_teachers_only"]


class GymBrandingResponse(BaseModel):
    gym_id: int
    primary_color: str
    secondary_color: str
    accent_color: str
    background_color: str
    foreground_color: str
    logo_asset_url: Optional[str] = None
    enabled: bool


class GymBrandingUpdate(BaseModel):
    primary_color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    secondary_color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    accent_color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    background_color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    foreground_color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    logo_asset_url: Optional[str] = Field(default=None, max_length=500)
    enabled: bool = True


class TermBase(BaseModel):
    term_name: str = Field(min_length=1, max_length=200)
    start_date: date
    end_date: date


class TermCreate(TermBase):
    pass


class TermResponse(TermBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TermTargetBase(BaseModel):
    term_id: int
    rank: str = Field(min_length=1, max_length=50)
    target: float


class TermTargetCreate(TermTargetBase):
    pass


class TermTargetResponse(TermTargetBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class CurriculumBase(BaseModel):
    class_id: int
    name: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)


class CurriculumCreate(CurriculumBase):
    pass


class CurriculumResponse(CurriculumBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LessonBase(BaseModel):
    curriculum_id: int
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    lesson_plan_url: Optional[HttpUrl] = Field(default=None, max_length=500)
    video_folder_url: Optional[HttpUrl] = Field(default=None, max_length=500)


class LessonCreate(LessonBase):
    pass


class LessonUpdate(LessonBase):
    pass


class LessonResponse(LessonBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ClassInstanceBase(BaseModel):
    class_id: int
    class_date: date
    teacher_uuid: Optional[str] = Field(default=None, min_length=1, max_length=64)
    lesson_id: Optional[int] = None


class ClassInstanceTeacherAssignment(BaseModel):
    teacher_uuid: str = Field(min_length=1, max_length=64)
    assignment_role: Literal["primary", "secondary"] = "primary"
    priority: int = Field(default=0, ge=0, le=100)

    model_config = ConfigDict(from_attributes=True)


class ClassInstanceCreate(ClassInstanceBase):
    teacher_assignments: List[ClassInstanceTeacherAssignment] = Field(default_factory=list)


class ClassInstanceUpdate(ClassInstanceBase):
    teacher_assignments: Optional[List[ClassInstanceTeacherAssignment]] = None


class ClassInstanceResponse(ClassInstanceBase):
    id: int
    class_schedule: Optional["ClassScheduleResponse"] = None
    lesson: Optional[LessonResponse] = None
    created_at: datetime
    updated_at: datetime
    teacher_assignments: List[ClassInstanceTeacherAssignment] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class ClassTeacherRosterBase(BaseModel):
    class_id: int
    teacher_uuid: str = Field(min_length=1, max_length=64)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    assignment_role: Literal["primary", "secondary"] = "primary"
    priority: int = Field(default=0, ge=0, le=100)


class ClassTeacherRosterCreate(ClassTeacherRosterBase):
    pass


class ClassTeacherRosterUpdate(BaseModel):
    teacher_uuid: Optional[str] = Field(default=None, min_length=1, max_length=64)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    assignment_role: Optional[Literal["primary", "secondary"]] = None
    priority: Optional[int] = Field(default=None, ge=0, le=100)
    is_current: Optional[bool] = None


class ClassTeacherRosterResponse(ClassTeacherRosterBase):
    id: int
    gym_id: int
    is_current: bool
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    teacher: Optional[UserResponse] = None

    model_config = ConfigDict(from_attributes=True)


class AttendanceBase(BaseModel):
    user_uuid: str = Field(min_length=1, max_length=64)
    class_id: int
    gym_id: Optional[int] = None
    class_instance_id: Optional[int] = None
    teacher_uuid: Optional[str] = Field(default=None, min_length=1, max_length=64)


class CheckInRequest(BaseModel):
    user_uuid: str = Field(min_length=1, max_length=64)
    class_id: int
    class_instance_id: Optional[int] = None
    check_in_date: Optional[date] = None


class ClassCheckInItem(BaseModel):
    class_id: int
    check_in_date: Optional[date] = None


class BulkCheckInRequest(BaseModel):
    user_uuid: str = Field(min_length=1, max_length=64)
    classes: List[ClassCheckInItem] = Field(min_length=1)


class BulkCheckInError(BaseModel):
    class_id: int
    attendance_date: date
    detail: str
    code: str = "already_checked_in"
    retryable: bool = False


class BulkCheckInResponse(BaseModel):
    created: List["AttendanceResponse"]
    already_present: List["AttendanceResponse"] = Field(default_factory=list)
    errors: List[BulkCheckInError] = Field(default_factory=list)


class KioskAttendanceStatusRequest(BaseModel):
    user_uuid: str = Field(min_length=1, max_length=64)
    class_ids: List[int] = Field(min_length=1)
    attendance_date: Optional[date] = None


class KioskAttendanceStatus(BaseModel):
    class_id: int
    attendance_date: date
    status: str
    attendance_id: int


class AttendanceCreate(AttendanceBase):
    pass


class AttendanceUpdate(BaseModel):
    status: Optional[str] = Field(default=None, min_length=1, max_length=50)
    confirmed_by: Optional[str] = Field(default=None, min_length=1, max_length=64)


class AttendanceResponse(AttendanceBase):
    id: int
    gym_id: int
    class_instance_id: int
    user_role_id: Optional[int] = None
    attendance_date: date
    created_at: datetime
    status: str
    confirmed_by: Optional[str] = None
    confirmed_at: Optional[datetime] = None
    user: Optional[UserResponse] = None
    class_schedule: Optional[ClassScheduleResponse] = None

    model_config = ConfigDict(from_attributes=True)


class FeedbackBase(BaseModel):
    attendance_id: int
    rating: str = Field(min_length=1, max_length=50)
    comment: Optional[str] = Field(default=None, max_length=2000)


class FeedbackCreate(FeedbackBase):
    pass


class FeedbackResponse(FeedbackBase):
    id: int
    user_uuid: str
    class_instance_id: int
    primary_teacher_uuid: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    user: Optional["UserResponse"] = None
    class_instance: Optional["ClassInstanceResponse"] = None

    model_config = ConfigDict(from_attributes=True)


class TeacherFeedbackResponse(FeedbackBase):
    id: int
    class_instance_id: int
    primary_teacher_uuid: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    class_instance: Optional["ClassInstanceResponse"] = None

    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    user: UserResponse
    roles: List[RoleResponse] = []
    csrf_token: Optional[str] = None


class UserInfoResponse(BaseModel):
    user: UserResponse
    roles: List[RoleResponse] = []
    csrf_token: Optional[str] = None


class NativeRefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=4096)


class DashboardStats(BaseModel):
    totalClasses: int
    totalPoints: float
    classesThisMonth: int
    lastClassDaysAgo: Optional[int] = None
    current_rank_tier: Optional[RankTierResponse] = None
    current_target: Optional[float] = None
    next_rank_tier: Optional[RankTierResponse] = None
    progress_percentage: Optional[float] = None
    total_adjustments: Optional[float] = 0


class AttendanceTrendItem(BaseModel):
    date: str
    count: int
    points: float


class FeedbackStats(BaseModel):
    totalFeedback: int
    positiveCount: int
    negativeCount: int
    positivePercent: float


class CommentBase(BaseModel):
    content: str = Field(min_length=1, max_length=5000)
    rating: Optional[str] = Field(default=None, max_length=50)


class CommentCreate(CommentBase):
    parent_comment_id: Optional[int] = None
    target_user_uuid: Optional[str] = None


class CommentUpdate(BaseModel):
    content: str = Field(min_length=1, max_length=5000)


class CommentResponse(CommentBase):
    id: int
    comment_uuid: str
    author: Optional[UserResponse] = None
    target_user: Optional[UserResponse] = None
    parent_comment_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    replies: List["CommentResponse"] = []
    reply_count: int = 0

    model_config = ConfigDict(from_attributes=True)


CommentResponse.model_rebuild()


class ThemeBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    config: str = Field(max_length=10000)
    is_active: bool = False


class ThemeCreate(ThemeBase):
    pass


class ThemeUpdate(BaseModel):
    name: Optional[str] = None
    config: Optional[str] = None
    is_active: Optional[bool] = None


class ThemeResponse(ThemeBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NewsBase(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    content: str = Field(min_length=1, max_length=10000)
    is_published: bool = False


class NewsCreate(NewsBase):
    pass


class NewsUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    is_published: Optional[bool] = None


class NewsResponse(NewsBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DbStatsResponse(BaseModel):
    total_users: int
    total_classes: int
    total_attendance: int
    size: str
    kiosk_pin_set: bool


class AuditLogResponse(BaseModel):
    id: int
    timestamp: datetime
    actor_uuid: Optional[str] = None
    action: str
    resource_type: str
    resource_uuid: Optional[str] = None
    detail: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    success: bool

    model_config = ConfigDict(from_attributes=True)


class AuditLogListResponse(BaseModel):
    items: List[AuditLogResponse]
    total: int
    page: int
    per_page: int


class KioskUserPinVerifyRequest(BaseModel):
    pin: str = Field(min_length=4, max_length=8, pattern=PIN_REGEX)


class KioskUserPinVerifyForUserRequest(BaseModel):
    user_uuid: str = Field(min_length=1, max_length=64)
    pin: str = Field(min_length=4, max_length=8, pattern=PIN_REGEX)


class KioskUserResponse(UserBase):
    user_uuid: str
    rank_tier_id: Optional[int] = None
    rank_tier: Optional[RankTierResponse] = None
    profile_image_url: Optional[str] = None
    image_offset_x: Optional[float] = None
    image_offset_y: Optional[float] = None
    end_date: Optional[datetime] = None
    is_current: bool
    effective_date: datetime
    created_date: datetime
    updated_date: datetime

    model_config = ConfigDict(from_attributes=True)


class KioskUserPinVerifyResponse(BaseModel):
    valid: bool
    user: Optional[KioskUserResponse] = None
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    csrf_token: Optional[str] = None


class KioskUnlockResponse(BaseModel):
    access_token: str
    refresh_token: str
    user: KioskUserResponse
    roles: List[RoleResponse]
    idle_timeout_minutes: int = 240


class InviteSendRequest(BaseModel):
    email: EmailStr = Field(min_length=1, max_length=255)
    first_name: Optional[str] = Field(default=None, max_length=100)
    last_name: Optional[str] = Field(default=None, max_length=100)


class InviteValidateResponse(BaseModel):
    valid: bool
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None


class AcceptInviteRequest(BaseModel):
    token: str = Field(min_length=1)
    password: str = Field(min_length=8, max_length=128)
    pin: str = Field(min_length=4, max_length=8, pattern=PIN_REGEX)

    @field_validator("password")
    @classmethod
    def validate_password_complexity(cls, v):
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", v):
            raise ValueError("Password must contain at least one special character")
        return v


class AcceptInviteResponse(BaseModel):
    message: str


class ResendInviteRequest(BaseModel):
    user_uuid: str = Field(min_length=1)


class InviteSendResponse(BaseModel):
    message: str
    expires_at: datetime


class ForgotPasswordRequest(BaseModel):
    email: str = Field(max_length=255)


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=1)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def validate_password_complexity(cls, v):
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", v):
            raise ValueError("Password must contain at least one special character")
        return v


class ForgotPinRequest(BaseModel):
    email: str = Field(max_length=255)


class ResetPinRequest(BaseModel):
    token: str = Field(min_length=1)
    pin: str = Field(min_length=4, max_length=8, pattern=PIN_REGEX)


class TestEmailRequest(BaseModel):
    email: str = Field(min_length=1)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password_complexity(cls, v):
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", v):
            raise ValueError("Password must contain at least one special character")
        return v


class InviteListResponse(BaseModel):
    id: int
    user_uuid: str
    user_name: str
    user_email: str
    expires_at: datetime
    consumed_at: Optional[datetime] = None
    sent_count: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
