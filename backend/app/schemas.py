from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr

from .models import Role, Status


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: Role
    email: EmailStr


class ShipmentCreate(BaseModel):
    sender_name: str
    sender_contact: str = ""
    recipient_name: str
    recipient_contact: str = ""
    origin: str
    destination: str
    eta: datetime | None = None


class ShipmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tracking_code: str
    sender_name: str
    sender_contact: str
    recipient_name: str
    recipient_contact: str
    origin: str
    destination: str
    status: Status
    eta: datetime | None
    created_at: datetime
    updated_at: datetime


class ScanCreate(BaseModel):
    lat: float | None = None
    lng: float | None = None
    location_label: str
    note: str | None = None


class ScanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lat: float | None
    lng: float | None
    location_label: str
    note: str | None
    created_at: datetime
    scanned_by_email: str | None = None


class TrackingOut(BaseModel):
    shipment: ShipmentOut
    events: list[ScanOut]


class StatusUpdate(BaseModel):
    status: Status


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    role: Role = Role.operator


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    role: Role
    is_active: bool
    created_at: datetime


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_email: str | None
    action: str
    entity: str
    entity_id: str
    ts: datetime
