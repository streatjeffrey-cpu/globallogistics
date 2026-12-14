
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, selectinload

from ..audit import log_action
from ..database import get_db
from ..emails import send_email
from ..models import (
    AuditLog,
    Role,
    ScanEvent,
    Shipment,
    ShipmentProfile,
    ShipmentUpdate,
    Status,
    User,
)
from ..schemas import (
    AdminTrackingOut,
    AuditOut,
    ScanCreate,
    ScanOut,
    ShipmentCreate,
    ShipmentOut,
    ShipmentUpdateCreate,
    ShipmentUpdateOut,
    StatusUpdate,
    UserCreate,
    UserOut,
)
from ..security import (
    get_current_user,
    hash_password,
    require_role,
)
from ..tracking_codes import generate_tracking_code
from ..ws import manager


# OWNER-ONLY ADMIN ACCESS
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
    query = (
        db.query(Shipment)
        .options(selectinload(Shipment.profile))
        .order_by(Shipment.created_at.desc())
    )

    if q:
        like = f"%{q}%"
        query = query.filter(
            Shipment.tracking_code.ilike(like)
            | Shipment.recipient_name.ilike(like)
        )

    if status:
        query = query.filter(Shipment.status == status)

    return query.limit(200).all()


@router.post(
    "/shipments",
    response_model=ShipmentOut,
    status_code=201,
)
def create_shipment(
    payload: ShipmentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    shipment = Shipment(
        tracking_code=generate_tracking_code(),
        status=Status.created,
        created_by=user.id,
        **payload.model_dump(exclude={"profile"}),
    )
    if payload.profile:
        profile_data = payload.profile.model_dump()
        profile_data["transport_mode"] = payload.profile.transport_mode.value
        shipment.profile = ShipmentProfile(
            **profile_data,
            updated_by_id=user.id,
        )

    db.add(shipment)
    db.commit()
    db.refresh(shipment)

    log_action(
        db,
        user,
        "shipment.create",
        "shipment",
        shipment.id,
        {"tracking_code": shipment.tracking_code},
    )

    send_email(
        shipment.recipient_contact,
        f"Your tracking code is {shipment.tracking_code}",
        (
            f"Hi {shipment.recipient_name},\n\n"
            f"Your package from {shipment.origin} to "
            f"{shipment.destination} is registered.\n"
            f"Track it with code: {shipment.tracking_code}\n\n"
            "— GlobalLogistics LTD"
        ),
    )

    return shipment


@router.get(
    "/shipments/{sid}",
    response_model=AdminTrackingOut,
)
def get_shipment(
    sid: int,
    db: Session = Depends(get_db),
):
    shipment = (
        db.query(Shipment)
        .options(
            selectinload(Shipment.profile),
            selectinload(Shipment.events),
            selectinload(Shipment.updates).selectinload(ShipmentUpdate.updated_by),
        )
        .filter(Shipment.id == sid)
        .first()
    )

    if not shipment:
        raise HTTPException(
            status_code=404,
            detail="Shipment not found",
        )

    return AdminTrackingOut(
        shipment=shipment,
        events=shipment.events,
        updates=shipment.updates,
    )


@router.patch(
    "/shipments/{sid}/status",
    response_model=ShipmentOut,
)
async def update_status(
    sid: int,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    shipment = db.get(Shipment, sid)

    if not shipment:
        raise HTTPException(
            status_code=404,
            detail="Shipment not found",
        )

    old_status = shipment.status

    shipment.status = payload.status
    update = ShipmentUpdate(
        shipment_id=sid,
        location_label=payload.location_label or "Status updated by operations",
        status=payload.status,
        previous_status=old_status,
        new_status=payload.status,
        transport_mode=shipment.profile.transport_mode if shipment.profile else None,
        data_status=payload.data_status,
        source="operator",
        note=payload.note,
        event_at=payload.event_at or datetime.now(timezone.utc),
        updated_by_id=user.id,
    )
    db.add(update)

    db.commit()
    db.refresh(shipment)

    log_action(
        db,
        user,
        "shipment.status",
        "shipment",
        sid,
        {
            "from": old_status.value,
            "to": payload.status.value,
            "location": payload.location_label,
            "data_status": payload.data_status,
        },
    )

    await manager.broadcast(
        shipment.tracking_code,
        {
            "type": "status",
            "status": shipment.status.value,
            "location_label": update.location_label,
            "data_status": update.data_status,
            "event_at": str(update.event_at),
        },
    )

    send_email(
        shipment.recipient_contact,
        (
            "Status update: "
            f"{shipment.status.value.replace('_', ' ').title()}"
        ),
        (
            f"Hi {shipment.recipient_name},\n\n"
            f"Your package {shipment.tracking_code} is now: "
            f"{shipment.status.value.replace('_', ' ').title()}.\n\n"
            "— GlobalLogistics LTD"
        ),
    )

    return shipment


@router.post(
    "/shipments/{sid}/scan",
    response_model=ScanOut,
    status_code=201,
)
async def add_scan(
    sid: int,
    payload: ScanCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    shipment = db.get(Shipment, sid)

    if not shipment:
        raise HTTPException(
            status_code=404,
            detail="Shipment not found",
        )

    event = ScanEvent(
        shipment_id=sid,
        scanned_by=user.id,
        **payload.model_dump(),
    )
    update = ShipmentUpdate(
        shipment_id=sid,
        location_label=payload.location_label,
        lat=payload.lat,
        lng=payload.lng,
        status=shipment.status,
        transport_mode=shipment.profile.transport_mode if shipment.profile else None,
        data_status="last_verified",
        source="operator",
        note=payload.note,
        updated_by_id=user.id,
    )

    db.add_all((event, update))
    db.commit()
    db.refresh(event)

    log_action(
        db,
        user,
        "scan.add",
        "shipment",
        sid,
        {"location": payload.location_label},
    )

    await manager.broadcast(
        shipment.tracking_code,
        {
            "type": "scan",
            "event": {
                "location_label": event.location_label,
                "lat": event.lat,
                "lng": event.lng,
                "note": event.note,
                "created_at": str(event.created_at),
            },
        },
    )

    send_email(
        shipment.recipient_contact,
        f"Package update: {event.location_label}",
        (
            f"Your package {shipment.tracking_code} "
            f"was scanned at {event.location_label}.\n\n"
            "— GlobalLogistics LTD"
        ),
    )

    return event


@router.post(
    "/shipments/{sid}/updates",
    response_model=ShipmentUpdateOut,
    status_code=201,
)
async def add_shipment_update(
    sid: int,
    payload: ShipmentUpdateCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    shipment = (
        db.query(Shipment)
        .options(selectinload(Shipment.profile))
        .filter(Shipment.id == sid)
        .first()
    )
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    if payload.eta and not (payload.estimate_reason or "").strip():
        raise HTTPException(
            status_code=422,
            detail="Provide a reason when changing the estimated delivery.",
        )

    previous_status = shipment.status
    previous_eta = shipment.eta if payload.eta else None
    if payload.status:
        shipment.status = payload.status
    if payload.eta:
        shipment.eta = payload.eta

    if payload.transport_mode:
        transport_mode = payload.transport_mode.value
    elif shipment.profile:
        transport_mode = shipment.profile.transport_mode
    else:
        transport_mode = None

    update = ShipmentUpdate(
        shipment_id=sid,
        location_label=payload.location_label,
        lat=payload.lat,
        lng=payload.lng,
        status=payload.status or shipment.status,
        previous_status=previous_status if payload.status else None,
        new_status=payload.status,
        previous_eta=previous_eta,
        new_eta=payload.eta,
        estimate_reason=payload.estimate_reason,
        transport_mode=transport_mode,
        data_status=payload.data_status,
        source="operator",
        note=payload.note,
        event_at=payload.event_at or datetime.now(timezone.utc),
        updated_by_id=user.id,
    )
    db.add(update)
    db.commit()
    db.refresh(update)

    log_action(
        db,
        user,
        "shipment.update",
        "shipment",
        sid,
        {
            "location": payload.location_label,
            "data_status": payload.data_status,
            "from": previous_status.value,
            "to": shipment.status.value,
            "previous_eta": str(previous_eta) if previous_eta else None,
            "new_eta": str(payload.eta) if payload.eta else None,
            "estimate_reason": payload.estimate_reason,
        },
    )
    await manager.broadcast(
        shipment.tracking_code,
        {
            "type": "shipment_update",
            "location_label": update.location_label,
            "status": shipment.status.value,
            "transport_mode": update.transport_mode,
            "data_status": update.data_status,
            "event_at": str(update.event_at),
            "eta": str(update.new_eta) if update.new_eta else None,
        },
    )
    notification_lines = []
    if payload.status and payload.status != previous_status:
        notification_lines.append(
            f"Status: {payload.status.value.replace('_', ' ').title()}."
        )
    if payload.eta:
        notification_lines.append(
            "Delivery estimate updated: "
            f"{previous_eta.isoformat() if previous_eta else 'Not previously scheduled'}"
            f" → {payload.eta.isoformat()}.\n"
            f"Reason: {payload.estimate_reason}"
        )
    if not notification_lines:
        notification_lines.append(
            f"New movement checkpoint: {payload.location_label}.\n"
            f"{payload.note or ''}".rstrip()
        )
    send_email(
        shipment.recipient_contact,
        f"Shipment update: {shipment.tracking_code}",
        (
            f"Your shipment {shipment.tracking_code} has been updated.\n\n"
            + "\n\n".join(notification_lines)
            + f"\n\nLatest recorded location: {payload.location_label}."
            + "\n\n— Global Logistics"
        ),
    )

    return update
