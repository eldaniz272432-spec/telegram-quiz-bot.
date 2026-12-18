import secrets

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import ChildProfile, Mission, MissionAttempt, MissionDomain, User, UserRole
from app.schemas import (
    HealthResponse,
    InviteAcceptRequest,
    InviteAcceptResponse,
    OnboardingRequest,
    OnboardingResponse,
    MissionAttemptRead,
)

router = APIRouter()
settings = get_settings()


def _generate_invite_code() -> str:
    return f"MP{secrets.token_hex(2).upper()}"


@router.get("/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)) -> HealthResponse:
    db.execute(text("SELECT 1"))
    return HealthResponse(app=settings.app_name)


@router.post(
    "/onboarding",
    response_model=OnboardingResponse,
    status_code=status.HTTP_201_CREATED,
)
def complete_onboarding(
    payload: OnboardingRequest,
    db: Session = Depends(get_db),
) -> OnboardingResponse:
    user = db.scalar(select(User).where(User.telegram_id == payload.telegram_id))

    if user is None:
        user = User(
            telegram_id=payload.telegram_id,
            role=payload.role,
            timezone=payload.timezone,
        )
        db.add(user)
        db.flush()
    else:
        if payload.timezone:
            user.timezone = payload.timezone

    child_data = payload.child.model_dump()
    child_profile = ChildProfile(
        parent_id=user.id,
        invite_code=_generate_invite_code(),
        **child_data,
    )
    db.add(child_profile)
    db.commit()
    db.refresh(user)
    db.refresh(child_profile)

    return OnboardingResponse(
        onboarding_completed=True,
        user=user,
        child_profile=child_profile,
    )


@router.post("/invites/accept", response_model=InviteAcceptResponse)
def accept_invite(
    payload: InviteAcceptRequest,
    db: Session = Depends(get_db),
) -> InviteAcceptResponse:
    normalized_code = payload.invite_code.strip().upper()
    child_profile = db.scalar(
        select(ChildProfile).where(ChildProfile.invite_code == normalized_code)
    )
    if child_profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invite code not found",
        )

    child_user = db.scalar(
        select(User).where(User.telegram_id == payload.telegram_id)
    )
    if child_user is None:
        child_user = User(
            telegram_id=payload.telegram_id,
            role=UserRole.CHILD,
            timezone=payload.timezone,
        )
        db.add(child_user)
        db.flush()
    else:
        child_user.role = UserRole.CHILD
        if payload.timezone:
            child_user.timezone = payload.timezone

    child_profile.child_user_id = child_user.id
    db.commit()
    db.refresh(child_user)
    db.refresh(child_profile)

    return InviteAcceptResponse(
        linked=True,
        child_user=child_user,
        child_profile=child_profile,
    )

class MissionItemView(BaseModel):
    id: UUID
    code: str
    domain: MissionDomain
    title: str
    task_text: str


class MissionAttemptCreateRequest(BaseModel):
    child_id: UUID
    mission_id: UUID
    score_0_4: int = Field(default=3, ge=0, le=4)
    used_fallback: bool = False
    self_initiated: bool = True
    liked: bool | None = True


_DEFAULT_MISSIONS = [
    {
        "id": UUID("11111111-1111-4111-8111-111111111101"),
        "code": "SP-01",
        "domain": MissionDomain.SPORT,
        "title": "Разминка чемпиона",
        "by_age": {
            "6-8": "Сделай 15 прыжков на месте и 10 приседаний в спокойном темпе.",
            "9-11": "Сделай 30 прыжков, 15 приседаний и планку 20 секунд.",
            "12-14": "Сделай 2 круга: 40 прыжков, 20 приседаний и планка 40 секунд.",
        },
    },
    {
        "id": UUID("11111111-1111-4111-8111-111111111102"),
        "code": "TH-01",
        "domain": MissionDomain.THINK,
        "title": "Тактический план",
        "by_age": {
            "6-8": "Придумай 3 движения для тренировки и покажи их родителю.",
            "9-11": "Составь мини-комплекс из 4 упражнений с разным темпом.",
            "12-14": "Разбей тренировку на разминку, основную часть и заминку с целями.",
        },
    },
    {
        "id": UUID("11111111-1111-4111-8111-111111111103"),
        "code": "CR-01",
        "domain": MissionDomain.CREATE,
        "title": "Своя комбинация",
        "by_age": {
            "6-8": "Придумай новое название для своего движения и повтори 5 раз.",
            "9-11": "Собери связку из 3 разных движений и повтори её 3 раза.",
            "12-14": "Придумай авторскую связку из 5 элементов и запиши результат.",
        },
    },
]


@router.get("/missions", response_model=list[MissionItemView])
def list_missions(
    age_group: str = "6-8",
    db: Session = Depends(get_db),
) -> list[MissionItemView]:
    db_missions = list(db.scalars(select(Mission)).all())
    if not db_missions:
        return [
            MissionItemView(
                id=item["id"],
                code=item["code"],
                domain=item["domain"],
                title=item["title"],
                task_text=item["by_age"].get(age_group) or item["by_age"]["6-8"],
            )
            for item in _DEFAULT_MISSIONS
        ]

    result: list[MissionItemView] = []
    for m in db_missions:
        content = m.content_by_age or {}
        age_block = content.get(age_group) or content.get("6-8") or ""
        if isinstance(age_block, dict):
            task_text = str(age_block.get("task") or age_block.get("description") or "")
        else:
            task_text = str(age_block)
        result.append(
            MissionItemView(
                id=m.id,
                code=m.code,
                domain=m.domain,
                title=m.title,
                task_text=task_text or m.title,
            )
        )
    return result


@router.post(
    "/missions/attempts",
    response_model=MissionAttemptRead,
    status_code=status.HTTP_201_CREATED,
)
def create_mission_attempt(
    payload: MissionAttemptCreateRequest,
    db: Session = Depends(get_db),
) -> MissionAttemptRead:
    child = db.scalar(select(ChildProfile).where(ChildProfile.id == payload.child_id))
    if child is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Child profile not found",
        )

    db_mission = db.scalar(select(Mission).where(Mission.id == payload.mission_id))
    if db_mission is None:
        fallback_ids = {item["id"] for item in _DEFAULT_MISSIONS}
        if payload.mission_id not in fallback_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Mission not found",
            )

    attempt = MissionAttempt(
        child_id=payload.child_id,
        mission_id=payload.mission_id,
        score_0_4=payload.score_0_4,
        used_fallback=payload.used_fallback,
        self_initiated=payload.self_initiated,
        liked=payload.liked,
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt



