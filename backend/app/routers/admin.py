from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..audit import log_action
from ..database import get_db
from ..emails import send_email
from ..models import AuditLog, Role, ScanEvent, Shipment, Status, User
from ..schemas import (
    AuditOut, ScanCreate, ScanOut, ShipmentCreate, ShipmentOut,
    StatusUpdate, TrackingOut, UserCreate, UserOut,
)
from ..security import get_current_user, hash_password, require_role
from ..tracking_codes import generate_tracking_code
from ..ws import manager

router = APIRouter(
    prefix="/api/admin",
    dependencies=[Depends(require_role(Role.superadmin))]
)


@router.get("/shipments", response_model=list[ShipmentOut])
def list_shipments(
    q: str = "",
    status: Status | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(Shipment).order_by(Shipment.created_at.desc())
    if q:
        like = f"%{q}%"
        query = query.filter(
            Shipment.tracking_code.ilike(like) | Shipment.recipient_name.ilike(like)
        )
    if status:
        query = query.filter(Shipment.status == status)
    return query.limit(200).all()


@router.post("/shipments", response_model=ShipmentOut, status_code=201)
def create_shipment(
    payload: ShipmentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    shipment = Shipment(
        tracking_code=generate_tracking_code(),
        status=Status.created,
        created_by=user.id,
        **payload.model_dump(),
    )
    db.add(shipment)
    db.commit()
    db.refresh(shipment)

    log_action(db, user, "shipment.create", "shipment", shipment.id,
               {"tracking_code": shipment.tracking_code})

    send_email(
        shipment.recipient_contact,
        f"Your tracking code is {shipment.tracking_code}",
        f"Hi {shipment.recipient_name},\n\nYour package from {shipment.origin} to "
        f"{shipment.destination} is registered.\nTrack it live with code: "
        f"{shipment.tracking_code}\n\n— GlobalLogistics LTD",
    )
    return shipment


@router.get("/shipments/{sid}", response_model=TrackingOut)
def get_shipment(sid: int, db: Session = Depends(get_db)):
    shipment = db.get(Shipment, sid)
    if not shipment:
        raise HTTPException(404, "Shipment not found")
    return TrackingOut(shipment=shipment, events=shipment.events)


@router.patch("/shipments/{sid}/status", response_model=ShipmentOut)
async def update_status(
    sid: int,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    shipment = db.get(Shipment, sid)
    if not shipment:
        raise HTTPException(404, "Shipment not found")
    old = shipment.status
    shipment.status = payload.status
    db.commit()
    db.refresh(shipment)

    log_action(db, user, "shipment.status", "shipment", sid,
               {"from": old.value, "to": payload.status.value})

    await manager.broadcast(shipment.tracking_code,
                            {"type": "status", "status": shipment.status.value})

    send_email(
        shipment.recipient_contact,
        f"Status update: {shipment.status.value.replace('_', ' ').title()}",
        f"Hi {shipment.recipient_name},\n\nYour package {shipment.tracking_code} is now: "
        f"{shipment.status.value.replace('_', ' ').title()}.\n\n— GlobalLogistics LTD",
    )
    return shipment


@router.post("/shipments/{sid}/scan", response_model=ScanOut, status_code=201)
async def add_scan(
    sid: int,
    payload: ScanCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    shipment = db.get(Shipment, sid)
    if not shipment:
        raise HTTPException(404, "Shipment not found")

    event = ScanEvent(shipment_id=sid, scanned_by=user.id, **payload.model_dump())
    db.add(event)
    db.commit()
    db.refresh(event)

    log_action(db, user, "scan.add", "shipment", sid,
               {"location": payload.location_label})

    await manager.broadcast(shipment.tracking_code, {
        "type": "scan",
        "event": {"location_label": event.location_label,
                  "lat": event.lat, "lng": event.lng,
                  "note": event.note, "created_at": str(event.created_at)},
    })

    send_email(
        shipment.recipient_contact,
        f"Package update: {event.location_label}",
        f"Your package {shipment.tracking_code} was scanned at {event.location_label}.\n\n— GlobalLogistics LTD",
    )
    return event


@router.get("/audit", response_model=list[AuditOut])
def list_audit(
    db: Session = Depends(get_db),
    user: User = Depends(require_role(Role.superadmin)),
):
    return db.query(AuditLog).order_by(AuditLog.ts.desc()).limit(300).all()


@router.get("/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    user: User = Depends(require_role(Role.superadmin)),
):
    return db.query(User).order_by(User.created_at.desc()).all()


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(Role.superadmin)),
):
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(409, "Email already registered")
    new_user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        role=payload.role,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    log_action(db, user, "user.create", "user", new_user.id,
               {"email": new_user.email, "role": new_user.role.value})
    return new_user


@router.patch("/users/{uid}/toggle", response_model=UserOut)
def toggle_user(
    uid: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_role(Role.superadmin)),
):
    target = db.get(User, uid)
    if not target:
        raise HTTPException(404, "User not found")
    if target.id == actor.id:
        raise HTTPException(400, "Cannot deactivate yourself")
    target.is_active = not target.is_active
    db.commit()
    db.refresh(target)
    log_action(db, actor, "user.toggle", "user", uid, {"active": target.is_active})
    return target


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
