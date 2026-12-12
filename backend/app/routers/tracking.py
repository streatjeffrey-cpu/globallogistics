from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Shipment
from ..ratelimit import limiter
from ..schemas import TrackingOut

router = APIRouter(prefix="/api/track")


@router.get("/{code}", response_model=TrackingOut)
@limiter.limit("10/minute")
def track(code: str, request: Request, db: Session = Depends(get_db)):
    shipment = db.query(Shipment).filter(
        Shipment.tracking_code == code.strip().upper()
    ).first()
    if not shipment:
        raise HTTPException(404, "Tracking code not found")
    return TrackingOut(shipment=shipment, events=shipment.events)
