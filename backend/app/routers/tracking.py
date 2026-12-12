
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import Shipment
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
    db: Session = Depends(get_db),
):
    tracking_code = code.strip().upper()

    if not tracking_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter a tracking code.",
        )

    shipment = (
        db.query(Shipment)
        .options(selectinload(Shipment.events))
        .filter(Shipment.tracking_code == tracking_code)
        .first()
    )

    if not shipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tracking code not found.",
        )

    return TrackingOut(
        shipment=shipment,
        events=shipment.events,
    )
