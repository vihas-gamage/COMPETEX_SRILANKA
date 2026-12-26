from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_user, serialize_competition_card, verify_csrf_if_cookie_auth
from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.rate_limit import enforce_rate_limit
from app.core.security import (
    create_session_token,
    create_signed_token,
    generate_csrf_token,
    hash_password,
    verify_password,
    verify_signed_token,
)
from app.models import (
    Competition,
    Notification,
    SavedCompetition,
    User,
    UserCollection,
    UserCompetitionTracking,
    UserNotificationPreference,
    UserProfile,
    UserRole,
)
from app.schemas.competitions import CompetitionCardOut
from app.schemas.portals import (
    CollectionIn,
    CollectionOut,
    LoginIn,
    NotificationOut,
    NotificationPrefIn,
    NotificationPrefOut,
    PasswordResetConfirmIn,
    PasswordResetRequestIn,
    RegisterIn,
    SaveCompetitionIn,
    TrackingIn,
    UserMeOut,
    UserProfileIn,
    UserProfileOut,
)
from app.services.email_service import send_email
from app.services.recommendation_service import score_recommendation

router = APIRouter(tags=["Auth & Personalisation"])


def _set_auth_cookies(response: Response, user_id: str) -> str:
    settings = get_settings()
    token = create_session_token(user_id)
    csrf = generate_csrf_token()
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.is_production,
        max_age=settings.session_max_age_seconds,
        path="/",
    )
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf,
        httponly=False,
        samesite="lax",
        secure=settings.is_production,
        max_age=settings.session_max_age_seconds,
        path="/",
    )
    return csrf


def _serialize_user_me(user: User, csrf_token: str | None = None) -> UserMeOut:
    return UserMeOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_email_verified=user.is_email_verified,
        preferred_locale=user.preferred_locale,
        roles=user.role_names,
        profile=UserProfileOut.model_validate(user.profile) if user.profile else None,
        notification_preferences=(
            NotificationPrefOut.model_validate(user.notification_preferences)
            if user.notification_preferences
            else None
        ),
        csrf_token=csrf_token,
    )


@router.post("/auth/register", response_model=UserMeOut, status_code=201)
async def register(payload: RegisterIn, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    enforce_rate_limit(request, "auth_register", limit=20)
    email = payload.email.lower().strip()
    existing = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if existing:
        raise AppError(code="EMAIL_EXISTS", message="An account with this email already exists.", status_code=409)

    # Only 'user' or 'organiser' may self-register (never admin/reviewer!)
    requested_role = payload.role if payload.role in ("user", "organiser") else "user"
    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        is_email_verified=False,
        is_active=True,
    )
    db.add(user)
    await db.flush()

    db.add(UserRole(user_id=user.id, role="user"))
    if requested_role == "organiser":
        db.add(UserRole(user_id=user.id, role="organiser"))
    db.add(UserProfile(user_id=user.id))
    db.add(UserNotificationPreference(user_id=user.id))
    await db.commit()
    await db.refresh(user)

    csrf = _set_auth_cookies(response, user.id)
    return _serialize_user_me(user, csrf_token=csrf)


@router.post("/auth/login", response_model=UserMeOut)
async def login(payload: LoginIn, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    enforce_rate_limit(request, "auth_login", limit=30)
    email = payload.email.lower().strip()
    user = (
        await db.execute(select(User).where(User.email == email, User.deleted_at.is_(None), User.is_active.is_(True)))
    ).scalar_one_or_none()
    if not user or not verify_password(user.password_hash, payload.password):
        raise AppError(code="INVALID_CREDENTIALS", message="Invalid email or password.", status_code=401)

    user.last_login_at = datetime.now(timezone.utc)
    await db.commit()
    csrf = _set_auth_cookies(response, user.id)
    return _serialize_user_me(user, csrf_token=csrf)


@router.post("/auth/logout")
async def logout(response: Response):
    settings = get_settings()
    response.delete_cookie(settings.session_cookie_name, path="/")
    response.delete_cookie(settings.csrf_cookie_name, path="/")
    return {"logged_out": True}


@router.post("/auth/password-reset/request")
async def request_password_reset(payload: PasswordResetRequestIn, request: Request, db: AsyncSession = Depends(get_db)):
    enforce_rate_limit(request, "pw_reset", limit=10)
    user = (
        await db.execute(select(User).where(User.email == payload.email.lower().strip(), User.deleted_at.is_(None)))
    ).scalar_one_or_none()
    if user:
        token = create_signed_token({"uid": user.id}, salt="password-reset")
        settings = get_settings()
        reset_link = f"{settings.app_url}/auth/reset?token={token}"
        send_email(
            to_email=user.email,
            subject="Reset your COMPETEX Sri Lanka password",
            text_body=f"Use this link within 60 minutes to reset your password:\n{reset_link}",
        )
    # Never disclose whether email exists
    return {"sent": True, "message": "If an account exists for that email, reset instructions have been sent."}


@router.post("/auth/password-reset/confirm")
async def confirm_password_reset(payload: PasswordResetConfirmIn, db: AsyncSession = Depends(get_db)):
    data = verify_signed_token(payload.token, salt="password-reset", max_age=3600)
    if not data or "uid" not in data:
        raise AppError(code="INVALID_TOKEN", message="Reset token is invalid or expired.", status_code=400)
    user = await db.get(User, data["uid"])
    if not user or user.deleted_at is not None:
        raise AppError(code="NOT_FOUND", message="Account not found.", status_code=404)
    user.password_hash = hash_password(payload.new_password)
    await db.commit()
    return {"reset": True}


@router.get("/auth/google")
async def google_oauth_status():
    settings = get_settings()
    if not (settings.google_client_id and settings.google_client_secret):
        return {
            "enabled": False,
            "provider": "google",
            "message": "Google OAuth adapter is configured but disabled until GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET are set.",
        }
    return {
        "enabled": True,
        "provider": "google",
        "authorize_url": (
            f"https://accounts.google.com/o/oauth2/v2/auth?client_id={settings.google_client_id}"
            f"&redirect_uri={settings.google_redirect_uri}&response_type=code&scope=openid%20email%20profile"
        ),
    }


@router.get("/users/me", response_model=UserMeOut)
async def get_me(request: Request, user: User = Depends(require_user)):
    settings = get_settings()
    csrf = request.cookies.get(settings.csrf_cookie_name)
    return _serialize_user_me(user, csrf_token=csrf)


@router.put("/users/me/profile", response_model=UserProfileOut)
async def update_profile(
    payload: UserProfileIn,
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    prof = user.profile
    if not prof:
        prof = UserProfile(user_id=user.id)
        db.add(prof)
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(prof, field, val)
    await db.commit()
    await db.refresh(prof)
    return UserProfileOut.model_validate(prof)


@router.delete("/users/me")
async def delete_my_account(
    request: Request,
    response: Response,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """PDPA No. 9 of 2022 right to erasure — soft-deletes & anonymizes user account."""
    verify_csrf_if_cookie_auth(request)
    user.deleted_at = datetime.now(timezone.utc)
    user.is_active = False
    user.email = f"deleted-{user.id}@erased.invalid"
    user.full_name = "Deleted User"
    await db.commit()
    settings = get_settings()
    response.delete_cookie(settings.session_cookie_name, path="/")
    return {"erased": True}


@router.get("/users/me/saved", response_model=list[CompetitionCardOut])
async def get_saved_competitions(user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(
            select(Competition)
            .join(SavedCompetition, SavedCompetition.competition_id == Competition.id)
            .where(SavedCompetition.user_id == user.id, Competition.deleted_at.is_(None))
            .order_by(SavedCompetition.created_at.desc())
        )
    ).scalars().all()
    saved_ids = {c.id for c in rows}
    return [serialize_competition_card(c, saved_ids=saved_ids) for c in rows]


@router.post("/users/me/saved", status_code=201)
async def save_competition(
    payload: SaveCompetitionIn,
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    comp = await db.get(Competition, payload.competition_id)
    if not comp or comp.deleted_at is not None:
        raise AppError(code="NOT_FOUND", message="Competition not found.", status_code=404)

    existing = (
        await db.execute(
            select(SavedCompetition).where(
                SavedCompetition.user_id == user.id,
                SavedCompetition.competition_id == comp.id,
            )
        )
    ).scalar_one_or_none()
    if existing:
        existing.collection_id = payload.collection_id
        existing.notes = payload.notes
        await db.commit()
        return {"saved": True, "competition_id": comp.id}

    db.add(
        SavedCompetition(
            user_id=user.id,
            competition_id=comp.id,
            collection_id=payload.collection_id,
            notes=payload.notes,
        )
    )
    await db.commit()
    return {"saved": True, "competition_id": comp.id}


@router.delete("/users/me/saved/{competition_id}")
async def remove_saved_competition(
    competition_id: str,
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    existing = (
        await db.execute(
            select(SavedCompetition).where(
                SavedCompetition.user_id == user.id,
                SavedCompetition.competition_id == competition_id,
            )
        )
    ).scalar_one_or_none()
    if existing:
        await db.delete(existing)
        await db.commit()
    return {"removed": True, "competition_id": competition_id}


@router.get("/users/me/collections", response_model=list[CollectionOut])
async def list_collections(user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    cols = (
        await db.execute(select(UserCollection).where(UserCollection.user_id == user.id).order_by(UserCollection.name.asc()))
    ).scalars().all()
    out = []
    for col in cols:
        cnt = (
            await db.execute(select(func.count(SavedCompetition.id)).where(SavedCompetition.collection_id == col.id))
        ).scalar_one()
        out.append(CollectionOut(id=col.id, name=col.name, description=col.description, item_count=int(cnt)))
    return out


@router.post("/users/me/collections", response_model=CollectionOut, status_code=201)
async def create_collection(
    payload: CollectionIn,
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    col = UserCollection(user_id=user.id, name=payload.name.strip(), description=payload.description)
    db.add(col)
    await db.commit()
    await db.refresh(col)
    return CollectionOut(id=col.id, name=col.name, description=col.description, item_count=0)


@router.post("/users/me/tracking/{competition_id}")
async def track_competition(
    competition_id: str,
    payload: TrackingIn,
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    now = datetime.now(timezone.utc)
    rec = (
        await db.execute(
            select(UserCompetitionTracking).where(
                UserCompetitionTracking.user_id == user.id,
                UserCompetitionTracking.competition_id == competition_id,
            )
        )
    ).scalar_one_or_none()
    if not rec:
        rec = UserCompetitionTracking(user_id=user.id, competition_id=competition_id, status=payload.status)
        db.add(rec)
    rec.status = payload.status
    if payload.status == "viewed":
        rec.last_viewed_at = now
    elif payload.status == "applied":
        rec.applied_at = now
    elif payload.status == "completed":
        rec.completed_at = now
    await db.commit()
    return {"competition_id": competition_id, "status": rec.status}


@router.get("/users/me/dashboard")
async def my_opportunities_dashboard(user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    now = datetime.now(timezone.utc)
    saved_rows = (
        await db.execute(
            select(Competition)
            .join(SavedCompetition, SavedCompetition.competition_id == Competition.id)
            .where(SavedCompetition.user_id == user.id, Competition.deleted_at.is_(None))
        )
    ).scalars().all()
    saved_ids = {c.id for c in saved_rows}
    saved_cards = [serialize_competition_card(c, saved_ids=saved_ids, now=now) for c in saved_rows]
    closing_soon = [c for c in saved_cards if c.computed_status == "closing_soon" and c.is_registration_open]

    track_rows = (
        await db.execute(
            select(UserCompetitionTracking, Competition)
            .join(Competition, Competition.id == UserCompetitionTracking.competition_id)
            .where(UserCompetitionTracking.user_id == user.id, Competition.deleted_at.is_(None))
        )
    ).all()
    viewed, applied, completed = [], [], []
    for tr, comp in track_rows:
        card = serialize_competition_card(comp, saved_ids=saved_ids, now=now)
        if tr.status == "applied":
            applied.append(card)
        elif tr.status == "completed":
            completed.append(card)
        else:
            viewed.append(card)

    recs = await get_recommendations(user=user, db=db)
    return {
        "saved": saved_cards,
        "closing_soon": closing_soon,
        "recently_viewed": viewed[:10],
        "applied": applied,
        "completed": completed,
        "recommended": recs[:6],
    }


@router.get("/users/me/recommendations", response_model=list[CompetitionCardOut])
async def get_recommendations(user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    settings = get_settings()
    now = datetime.now(timezone.utc)
    stmt = select(Competition).where(Competition.deleted_at.is_(None), Competition.is_published.is_(True))
    if not settings.fixtures_allowed:
        stmt = stmt.where(Competition.is_fixture.is_(False))
    comps = (await db.execute(stmt)).scalars().all()

    saved_rows = (
        await db.execute(
            select(Competition)
            .join(SavedCompetition, SavedCompetition.competition_id == Competition.id)
            .where(SavedCompetition.user_id == user.id)
        )
    ).scalars().all()
    saved_ids = {c.id for c in saved_rows}
    saved_cats = {c.primary_category.slug for c in saved_rows if c.primary_category}

    scored: list[tuple[float, CompetitionCardOut]] = []
    for c in comps:
        res = score_recommendation(c, user.profile, saved_cats, now=now)
        if res is None:
            continue
        score, reason = res
        scored.append((score, serialize_competition_card(c, saved_ids=saved_ids, recommendation_reason=reason, now=now)))

    scored.sort(key=lambda x: -x[0])
    return [card for _, card in scored[:12]]


@router.get("/notifications", response_model=list[NotificationOut])
async def list_notifications(user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(
            select(Notification)
            .where(Notification.user_id == user.id)
            .order_by(Notification.created_at.desc())
            .limit(50)
        )
    ).scalars().all()
    return [NotificationOut.model_validate(n) for n in rows]


@router.post("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: str,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    notif = await db.get(Notification, notification_id)
    if not notif or notif.user_id != user.id:
        raise AppError(code="NOT_FOUND", message="Notification not found.", status_code=404)
    notif.is_read = True
    await db.commit()
    return {"read": True, "id": notification_id}


@router.put("/notifications/preferences", response_model=NotificationPrefOut)
async def update_notification_preferences(
    payload: NotificationPrefIn,
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf_if_cookie_auth(request)
    prefs = user.notification_preferences
    if not prefs:
        prefs = UserNotificationPreference(user_id=user.id)
        db.add(prefs)
    for k, v in payload.model_dump().items():
        setattr(prefs, k, v)
    await db.commit()
    await db.refresh(prefs)
    return NotificationPrefOut.model_validate(prefs)


@router.get("/notifications/unsubscribe")
async def one_click_email_unsubscribe(token: str, db: AsyncSession = Depends(get_db)):
    data = verify_signed_token(token, salt="email-unsub", max_age=86400 * 90)
    if not data or "uid" not in data:
        raise AppError(code="INVALID_TOKEN", message="Invalid unsubscribe token.", status_code=400)
    prefs = (
        await db.execute(select(UserNotificationPreference).where(UserNotificationPreference.user_id == data["uid"]))
    ).scalar_one_or_none()
    if prefs:
        prefs.email_enabled = False
        await db.commit()
    return {"unsubscribed": True}
