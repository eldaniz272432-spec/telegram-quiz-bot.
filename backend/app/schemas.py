"""Pydantic schemas for API (Sprint 1 stubs)."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models import (
    AgeGroup,
    MissionDomain,
    ScheduleEventStatus,
    SkillProgressStatus,
    TrainingEnvironment,
    UserRole,
)


class HealthResponse(BaseModel):
    status: str = "ok"
    app: str


class UserBase(BaseModel):
    telegram_id: int
    role: UserRole
    timezone: str = "Asia/Almaty"


class UserRead(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime


class ChildProfileCreate(BaseModel):
    nickname: str = Field(min_length=1, max_length=64)
    age_group: AgeGroup
    default_env: TrainingEnvironment = TrainingEnvironment.HOME


class ChildProfileRead(ChildProfileCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    parent_id: UUID
    child_user_id: UUID | None
    invite_code: str


class ScheduleEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    child_id: UUID
    scheduled_at: datetime
    status: ScheduleEventStatus
    environment: TrainingEnvironment | None


class MissionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    domain: MissionDomain
    title: str


class MissionAttemptCreate(BaseModel):
    mission_id: UUID
    score_0_4: int = Field(ge=0, le=4)
    used_fallback: bool = False
    self_initiated: bool = False
    liked: bool | None = None


class SkillProgressRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    skill_code: str
    status: SkillProgressStatus
    updated_at: datetime


class ParentReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    child_id: UUID
    week_start: date

class OnboardingRequest(BaseModel):
    telegram_id: int
    role: UserRole = UserRole.PARENT
    timezone: str = "Asia/Almaty"
    child: ChildProfileCreate


class OnboardingResponse(BaseModel):
    onboarding_completed: bool = True
    user: UserRead
    child_profile: ChildProfileRead

class InviteAcceptRequest(BaseModel):
    invite_code: str = Field(min_length=4, max_length=16)
    telegram_id: int
    timezone: str = "Asia/Almaty"

class InviteAcceptResponse(BaseModel):
    linked: bool = True
    child_user: UserRead
    child_profile: ChildProfileRead

class MissionAttemptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    child_id: UUID
    mission_id: UUID
    score_0_4: int
    used_fallback: bool
    self_initiated: bool
    liked: bool | None = None
