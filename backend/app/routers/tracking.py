
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import Shipment, ShipmentProfile, ShipmentUpdate
from ..ratelimit import limiter
from ..schemas import TrackingOut

router = APIRouter(
    prefix="/api/track",
    tags=["Shipment Tracking"],
)


@router.get(
    "/{code}",
    response_model=TrackingOut,
)
@limiter.limit("10/minute")
def track(
    code: str,
    request: Request,
    identifier_type: Literal[
        "tracking_number", "reference", "container", "air_waybill", "bill_of_lading"
    ] = "tracking_number",
    db: Session = Depends(get_db),
):
    identifier = code.strip().upper()

    if not identifier:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter a tracking code.",
        )

    query = (
        db.query(Shipment)
        .options(
            selectinload(Shipment.events),
            selectinload(Shipment.profile),
            selectinload(Shipment.updates).selectinload(ShipmentUpdate.updated_by),
        )
    )
    if identifier_type == "tracking_number":
        query = query.filter(func.upper(Shipment.tracking_code) == identifier)
    else:
        profile_fields = {
            "reference": ShipmentProfile.shipment_reference,
            "container": ShipmentProfile.container_number,
            "air_waybill": ShipmentProfile.air_waybill,
            "bill_of_lading": ShipmentProfile.bill_of_lading,
        }
        query = query.join(ShipmentProfile).filter(
            func.upper(profile_fields[identifier_type]) == identifier
        )

    shipment = query.first()

    if not shipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tracking code not found.",
        )

    return TrackingOut(
        shipment=shipment,
        events=shipment.events,
        updates=shipment.updates,
    )
