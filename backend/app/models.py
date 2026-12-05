"""SQLAlchemy models per Product Blueprint MVP."""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UserRole(str, enum.Enum):
    PARENT = "parent"
    CHILD = "child"


class AgeGroup(str, enum.Enum):
    AGE_6_8 = "6-8"
    AGE_9_11 = "9-11"
    AGE_12_14 = "12-14"


class TrainingEnvironment(str, enum.Enum):
    HOME = "home"
    YARD = "yard"
    HALL = "hall"


class ScheduleEventStatus(str, enum.Enum):
    PLANNED = "planned"
    COMPLETED = "completed"
    MOVED = "moved"
    REST = "rest"


class MissionDomain(str, enum.Enum):
    SPORT = "SPORT"
    CREATE = "CREATE"
    THINK = "THINK"
    TECH = "TECH"
    LEAD = "LEAD"


class SkillProgressStatus(str, enum.Enum):
    NONE = "none"
    COMPLETED = "completed"
    DEMONSTRATED = "demonstrated"
    MASTERED = "mastered"


def _uuid() -> uuid.UUID:
    return uuid.uuid4()


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=_uuid
    )
    telegram_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role", native_enum=False),
        nullable=False,
    )
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Almaty")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    parent_profiles: Mapped[list["ChildProfile"]] = relationship(
        back_populates="parent",
        foreign_keys="ChildProfile.parent_id",
    )
    child_profile_link: Mapped["ChildProfile | None"] = relationship(
        back_populates="child_user",
        foreign_keys="ChildProfile.child_user_id",
        uselist=False,
    )


class ChildProfile(Base):
    __tablename__ = "child_profiles"
    __table_args__ = (
        UniqueConstraint("invite_code", name="uq_child_profiles_invite_code"),
        Index("ix_child_profiles_parent_id", "parent_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=_uuid
    )
    parent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    child_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    nickname: Mapped[str] = mapped_column(String(64), nullable=False)
    age_group: Mapped[AgeGroup] = mapped_column(
        Enum(AgeGroup, name="age_group", native_enum=False),
        nullable=False,
    )
    default_env: Mapped[TrainingEnvironment] = mapped_column(
        Enum(TrainingEnvironment, name="training_environment", native_enum=False),
        default=TrainingEnvironment.HOME,
        nullable=False,
    )
    invite_code: Mapped[str] = mapped_column(String(6), nullable=False)

    parent: Mapped["User"] = relationship(
        back_populates="parent_profiles", foreign_keys=[parent_id]
    )
    child_user: Mapped["User | None"] = relationship(
        back_populates="child_profile_link", foreign_keys=[child_user_id]
    )
    consents: Mapped[list["Consent"]] = relationship(back_populates="child_profile")
    academy_career: Mapped["AcademyCareer | None"] = relationship(
        back_populates="child_profile", uselist=False
    )
    schedule_templates: Mapped[list["ScheduleTemplate"]] = relationship(
        back_populates="child_profile"
    )
    schedule_events: Mapped[list["ScheduleEvent"]] = relationship(
        back_populates="child_profile"
    )
    mission_attempts: Mapped[list["MissionAttempt"]] = relationship(
        back_populates="child_profile"
    )
    skill_progress_rows: Mapped[list["SkillProgress"]] = relationship(
        back_populates="child_profile"
    )
    analytics_events: Mapped[list["AnalyticsEvent"]] = relationship(
        back_populates="child_profile"
    )
    parent_reports: Mapped[list["ParentReport"]] = relationship(
        back_populates="child_profile"
    )


class Consent(Base):
    __tablename__ = "consents"
    __table_args__ = (Index("ix_consents_child_id", "child_id"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=_uuid
    )
    parent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    child_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("child_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    consent_version: Mapped[str] = mapped_column(String(32), nullable=False)
    accepted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    tg_meta: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    child_profile: Mapped["ChildProfile"] = relationship(back_populates="consents")


class AcademyCareer(Base):
    __tablename__ = "academy_careers"
    __table_args__ = (UniqueConstraint("child_id", name="uq_academy_careers_child_id"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=_uuid
    )
    child_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("child_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    academy_level: Mapped[str] = mapped_column(
        String(64), default="START_ACADEMY", nullable=False
    )
    position: Mapped[str | None] = mapped_column(String(32), nullable=True)
    form_indicators: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    discoveries_notes: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )

    child_profile: Mapped["ChildProfile"] = relationship(
        back_populates="academy_career"
    )


class ScheduleTemplate(Base):
    __tablename__ = "schedule_templates"
    __table_args__ = (Index("ix_schedule_templates_child_id", "child_id"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=_uuid
    )
    child_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("child_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    weekly_slots: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    rest_days: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)

    child_profile: Mapped["ChildProfile"] = relationship(
        back_populates="schedule_templates"
    )
    events: Mapped[list["ScheduleEvent"]] = relationship(back_populates="template")


class ScheduleEvent(Base):
    __tablename__ = "schedule_events"
    __table_args__ = (
        Index("ix_schedule_events_child_id_scheduled_at", "child_id", "scheduled_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=_uuid
    )
    child_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("child_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    template_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("schedule_templates.id", ondelete="SET NULL"),
        nullable=True,
    )
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    status: Mapped[ScheduleEventStatus] = mapped_column(
        Enum(ScheduleEventStatus, name="schedule_event_status", native_enum=False),
        default=ScheduleEventStatus.PLANNED,
        nullable=False,
    )
    environment: Mapped[TrainingEnvironment | None] = mapped_column(
        Enum(TrainingEnvironment, name="schedule_event_environment", native_enum=False),
        nullable=True,
    )

    child_profile: Mapped["ChildProfile"] = relationship(
        back_populates="schedule_events"
    )
    template: Mapped["ScheduleTemplate | None"] = relationship(back_populates="events")


class Mission(Base):
    __tablename__ = "missions"
    __table_args__ = (UniqueConstraint("code", name="uq_missions_code"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=_uuid
    )
    code: Mapped[str] = mapped_column(String(16), nullable=False)
    domain: Mapped[MissionDomain] = mapped_column(
        Enum(MissionDomain, name="mission_domain", native_enum=False),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    skills: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    content_by_age: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)

    attempts: Mapped[list["MissionAttempt"]] = relationship(back_populates="mission")


class MissionAttempt(Base):
    __tablename__ = "mission_attempts"
    __table_args__ = (
        Index("ix_mission_attempts_child_id_created_at", "child_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=_uuid
    )
    child_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("child_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    mission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("missions.id", ondelete="CASCADE"), nullable=False
    )
    score_0_4: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    used_fallback: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    self_initiated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    liked: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    child_profile: Mapped["ChildProfile"] = relationship(
        back_populates="mission_attempts"
    )
    mission: Mapped["Mission"] = relationship(back_populates="attempts")


class SkillProgress(Base):
    __tablename__ = "skill_progress"
    __table_args__ = (
        UniqueConstraint("child_id", "skill_code", name="uq_skill_progress_child_skill"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=_uuid
    )
    child_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("child_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    skill_code: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[SkillProgressStatus] = mapped_column(
        Enum(SkillProgressStatus, name="skill_progress_status", native_enum=False),
        default=SkillProgressStatus.NONE,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    child_profile: Mapped["ChildProfile"] = relationship(
        back_populates="skill_progress_rows"
    )


class AnalyticsEvent(Base):
    __tablename__ = "analytics_events"
    __table_args__ = (
        Index("ix_analytics_events_child_id_created_at", "child_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=_uuid
    )
    child_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("child_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    domain: Mapped[MissionDomain | None] = mapped_column(
        Enum(MissionDomain, name="analytics_event_domain", native_enum=False),
        nullable=True,
    )
    event_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        "metadata", JSONB, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    child_profile: Mapped["ChildProfile"] = relationship(
        back_populates="analytics_events"
    )


class ParentReport(Base):
    __tablename__ = "parent_reports"
    __table_args__ = (
        UniqueConstraint("child_id", "week_start", name="uq_parent_reports_child_week"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=_uuid
    )
    child_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("child_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    week_start: Mapped[date] = mapped_column(Date, nullable=False)
    curiosity_map: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    confirmed_skills: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    discussion_prompts: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)

    child_profile: Mapped["ChildProfile"] = relationship(back_populates="parent_reports")