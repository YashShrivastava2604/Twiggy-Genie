import secrets
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.auth.security import current_user, issue_token, password_hasher, unauthorized
from app.core.limits import auth_limit, eval_limit
from app.db.session import get_db
from app.models import Address, Cart, User
from app.schemas.auth import AddressInput, Login, Preferences, Signup
from app.services.interaction import manual_guard

router = APIRouter(prefix="/api", tags=["Identity"])
CENTERS = {
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.076, 72.8777),
    "Delhi": (28.6139, 77.209),
    "Hyderabad": (17.385, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567),
}
DUMMY_HASH = password_hasher.hash(secrets.token_urlsafe(32))


def profile(user):
    return {
        "id": str(user.id),
        "email": user.email,
        "name": user.name,
        "diet": user.diet,
        "allergens": user.allergens,
        "city": user.city,
        "budget": user.budget_paise / 100,
    }


def token_response(user):
    return {
        "token": issue_token(user.id),
        "token_type": "bearer",
        "user": profile(user),
    }


async def create_user(db, preferences, email, name, password_hash, is_eval=False):
    user = User(
        email=email,
        name=name,
        password_hash=password_hash,
        diet=preferences.diet,
        allergens=preferences.allergens,
        city=preferences.city,
        budget_paise=preferences.budget * 100,
        is_eval=is_eval,
    )
    db.add(user)
    try:
        await db.flush()
        db.add(Cart(user_id=user.id))
        if is_eval:
            lat, lng = CENTERS[user.city]
            db.add(
                Address(
                    user_id=user.id,
                    label="Evaluation",
                    address=f"Simulated delivery address, {user.city}",
                    city=user.city,
                    lat=lat,
                    lng=lng,
                    is_default=True,
                )
            )
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            409, "Account already exists or invalid account data"
        ) from None
    return user


@router.post("/auth/signup", status_code=201, dependencies=[Depends(auth_limit)])
async def signup(body: Signup, db: AsyncSession = Depends(get_db)):
    hashed = await run_in_threadpool(password_hasher.hash, body.password)
    user = await create_user(db, body, str(body.email).lower(), body.name, hashed)
    return token_response(user)


@router.post("/auth/login", dependencies=[Depends(auth_limit)])
async def login(body: Login, db: AsyncSession = Depends(get_db)):
    user = await db.scalar(select(User).where(User.email == str(body.email).lower()))
    valid = await run_in_threadpool(
        password_hasher.verify,
        body.password,
        user.password_hash if user else DUMMY_HASH,
    )
    if not valid or user is None or user.is_eval:
        raise unauthorized()
    return token_response(user)


@router.post("/eval/token", dependencies=[Depends(eval_limit)])
async def eval_token(body: Preferences, db: AsyncSession = Depends(get_db)):
    user = await create_user(
        db, body, f"{uuid4()}@eval.invalid", "Evaluation user", DUMMY_HASH, is_eval=True
    )
    return {"token": issue_token(user.id)}


@router.get("/auth/me")
async def me(user: User = Depends(current_user)):
    return profile(user)


async def profile_write_guard(user: User = Depends(current_user)):
    async with manual_guard(user.id):
        yield


@router.put("/auth/preferences", dependencies=[Depends(profile_write_guard)])
async def preferences(
    body: Preferences,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(select(User.id).where(User.id == user.id).with_for_update())
    user.diet, user.allergens = body.diet, body.allergens
    user.city, user.budget_paise = body.city, body.budget * 100
    await db.execute(
        update(Cart).where(Cart.user_id == user.id).values(version=Cart.version + 1)
    )
    await db.commit()
    return profile(user)


def address_data(address):
    return {
        key: getattr(address, key)
        for key in ("id", "label", "address", "city", "lat", "lng", "is_default")
    }


@router.get("/addresses")
async def addresses(
    user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
):
    rows = await db.scalars(
        select(Address)
        .where(Address.user_id == user.id)
        .order_by(Address.is_default.desc(), Address.id)
    )
    return [address_data(row) for row in rows]


@router.post("/addresses", status_code=201, dependencies=[Depends(profile_write_guard)])
async def add_address(
    body: AddressInput,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(select(User.id).where(User.id == user.id).with_for_update())
    if body.city != user.city:
        raise HTTPException(422, "Address city must match profile city")
    existing = await db.scalar(
        select(Address.id)
        .where(
            Address.user_id == user.id,
            Address.city == user.city,
            Address.is_default.is_(True),
        )
        .limit(1)
    )
    make_default = body.is_default or existing is None
    if make_default:
        await db.execute(
            update(Address).where(Address.user_id == user.id).values(is_default=False)
        )
        await db.execute(
            update(Cart).where(Cart.user_id == user.id).values(version=Cart.version + 1)
        )
    address = Address(
        user_id=user.id,
        **body.model_dump(exclude={"is_default"}),
        is_default=make_default,
    )
    db.add(address)
    await db.commit()
    return address_data(address)
