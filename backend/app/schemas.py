from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from .models import DataStatus, Role, Status, TransportMode


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: Role
    email: EmailStr


class ShipmentProfileCreate(BaseModel):
    shipment_reference: str | None = None
    container_number: str | None = None
    air_waybill: str | None = None
    bill_of_lading: str | None = None
    shipment_type: str = "General cargo"
    transport_mode: TransportMode = TransportMode.ground
    carrier: str | None = None
    service_level: str | None = None
    origin_country: str | None = None
    destination_country: str | None = None
    region: str | None = None
    package_count: int = Field(default=1, ge=1)
    total_weight_kg: float | None = Field(default=None, ge=0)
    dimensions: str | None = None
    delivery_window: str | None = None
    estimate_confidence: str | None = None
    origin_lat: float | None = Field(default=None, ge=-90, le=90)
    origin_lng: float | None = Field(default=None, ge=-180, le=180)
    destination_lat: float | None = Field(default=None, ge=-90, le=90)
    destination_lng: float | None = Field(default=None, ge=-180, le=180)
    transport_data: dict[str, str | int | float | None] = Field(
        default_factory=dict
    )
    special_instructions: str | None = None


class ShipmentCreate(BaseModel):
    sender_name: str
    sender_contact: str = ""
    recipient_name: str
    recipient_contact: str = ""
    origin: str
    destination: str
    eta: datetime | None = None
    profile: ShipmentProfileCreate | None = None


class ShipmentProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    shipment_reference: str | None
    container_number: str | None
    air_waybill: str | None
    bill_of_lading: str | None
    shipment_type: str
    transport_mode: TransportMode
    carrier: str | None
    service_level: str | None
    origin_country: str | None
    destination_country: str | None
    region: str | None
    package_count: int
    total_weight_kg: float | None
    dimensions: str | None
    delivery_window: str | None
    estimate_confidence: str | None
    origin_lat: float | None
    origin_lng: float | None
    destination_lat: float | None
    destination_lng: float | None
    transport_data: dict
    special_instructions: str | None


class PublicShipmentProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    shipment_reference: str | None
    container_number: str | None
    air_waybill: str | None
    bill_of_lading: str | None
    shipment_type: str
    transport_mode: TransportMode
    carrier: str | None
    service_level: str | None
    origin_country: str | None
    destination_country: str | None
    region: str | None
    package_count: int
    total_weight_kg: float | None
    dimensions: str | None
    delivery_window: str | None
    estimate_confidence: str | None
    origin_lat: float | None
    origin_lng: float | None
    destination_lat: float | None
    destination_lng: float | None
    transport_data: dict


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
    profile: ShipmentProfileOut | None = None


class PublicShipmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tracking_code: str
    origin: str
    destination: str
    status: Status
    eta: datetime | None
    created_at: datetime
    updated_at: datetime
    profile: PublicShipmentProfileOut | None = None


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


class ShipmentUpdateCreate(BaseModel):
    location_label: str
    event_at: datetime | None = None
    status: Status | None = None
    transport_mode: TransportMode | None = None
    eta: datetime | None = None
    estimate_reason: str | None = None
    data_status: Literal["last_verified", "estimated", "scheduled"] = "last_verified"
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    note: str | None = None


class ShipmentUpdateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    location_label: str
    lat: float | None
    lng: float | None
    status: Status | None
    previous_status: Status | None
    new_status: Status | None
    previous_eta: datetime | None
    new_eta: datetime | None
    estimate_reason: str | None
    transport_mode: TransportMode | None
    data_status: DataStatus
    source: str
    note: str | None
    event_at: datetime
    recorded_at: datetime
    updated_by_email: str | None = None


class PublicShipmentUpdateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    location_label: str
    lat: float | None
    lng: float | None
    status: Status | None
    previous_status: Status | None
    new_status: Status | None
    previous_eta: datetime | None
    new_eta: datetime | None
    estimate_reason: str | None
    transport_mode: TransportMode | None
    data_status: DataStatus
    source: str
    note: str | None
    event_at: datetime
    recorded_at: datetime


class PublicScanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lat: float | None
    lng: float | None
    location_label: str
    note: str | None
    created_at: datetime


class TrackingOut(BaseModel):
    shipment: PublicShipmentOut
    events: list[PublicScanOut]
    updates: list[PublicShipmentUpdateOut] = Field(default_factory=list)


class AdminTrackingOut(BaseModel):
    shipment: ShipmentOut
    events: list[ScanOut]
    updates: list[ShipmentUpdateOut] = Field(default_factory=list)


class StatusUpdate(BaseModel):
    status: Status
    location_label: str | None = None
    event_at: datetime | None = None
    data_status: Literal["last_verified", "estimated", "scheduled"] = "last_verified"
    note: str | None = None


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
