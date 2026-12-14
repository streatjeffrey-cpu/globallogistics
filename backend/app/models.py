from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    func,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Role(str, enum.Enum):
    superadmin = "superadmin"
    operator = "operator"


class Status(str, enum.Enum):
    created = "created"
    picked_up = "picked_up"
    in_transit = "in_transit"
    hold = "hold"
    out_for_delivery = "out_for_delivery"
    delivered = "delivered"
    exception = "exception"


class TransportMode(str, enum.Enum):
    air = "air"
    ocean = "ocean"
    ground = "ground"


class DataStatus(str, enum.Enum):
    live = "live"
    last_verified = "last_verified"
    estimated = "estimated"
    scheduled = "scheduled"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(SAEnum(Role, name="user_role"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    scans: Mapped[list["ScanEvent"]] = relationship(back_populates="scanner")
    shipment_updates: Mapped[list["ShipmentUpdate"]] = relationship(
        back_populates="updated_by"
    )


class Shipment(Base):
    __tablename__ = "shipments"

    id: Mapped[int] = mapped_column(primary_key=True)
    tracking_code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    sender_name: Mapped[str] = mapped_column(String(255))
    sender_contact: Mapped[str] = mapped_column(String(255), default="")
    recipient_name: Mapped[str] = mapped_column(String(255))
    recipient_contact: Mapped[str] = mapped_column(String(255), default="")
    origin: Mapped[str] = mapped_column(String(255))
    destination: Mapped[str] = mapped_column(String(255))
    status: Mapped[Status] = mapped_column(
        SAEnum(Status, name="shipment_status"), default=Status.created
    )
    eta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    events: Mapped[list["ScanEvent"]] = relationship(
        back_populates="shipment", order_by="ScanEvent.created_at"
    )
    profile: Mapped["ShipmentProfile | None"] = relationship(
        back_populates="shipment", uselist=False, cascade="all, delete-orphan"
    )
    updates: Mapped[list["ShipmentUpdate"]] = relationship(
        back_populates="shipment",
        order_by="ShipmentUpdate.event_at",
        cascade="all, delete-orphan",
    )


class ShipmentProfile(Base):
    __tablename__ = "shipment_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    shipment_id: Mapped[int] = mapped_column(
        ForeignKey("shipments.id"), unique=True, index=True
    )
    shipment_reference: Mapped[str | None] = mapped_column(
        String(80), unique=True, nullable=True
    )
    container_number: Mapped[str | None] = mapped_column(
        String(30), unique=True, nullable=True
    )
    air_waybill: Mapped[str | None] = mapped_column(
        String(40), unique=True, nullable=True
    )
    bill_of_lading: Mapped[str | None] = mapped_column(
        String(40), unique=True, nullable=True
    )
    shipment_type: Mapped[str] = mapped_column(String(100), default="General cargo")
    transport_mode: Mapped[str] = mapped_column(String(20), default="ground")
    carrier: Mapped[str | None] = mapped_column(String(255), nullable=True)
    service_level: Mapped[str | None] = mapped_column(String(100), nullable=True)
    origin_country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    destination_country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    region: Mapped[str | None] = mapped_column(String(100), nullable=True)
    package_count: Mapped[int] = mapped_column(Integer, default=1)
    total_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    dimensions: Mapped[str | None] = mapped_column(String(120), nullable=True)
    delivery_window: Mapped[str | None] = mapped_column(String(120), nullable=True)
    estimate_confidence: Mapped[str | None] = mapped_column(String(80), nullable=True)
    origin_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    origin_lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    destination_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    destination_lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    transport_data: Mapped[dict] = mapped_column(JSON, default=dict)
    special_instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    shipment: Mapped[Shipment] = relationship(back_populates="profile")


class ShipmentUpdate(Base):
    __tablename__ = "shipment_updates"

    id: Mapped[int] = mapped_column(primary_key=True)
    shipment_id: Mapped[int] = mapped_column(ForeignKey("shipments.id"), index=True)
    location_label: Mapped[str] = mapped_column(String(255))
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[Status | None] = mapped_column(
        SAEnum(Status, name="shipment_status"), nullable=True
    )
    previous_status: Mapped[Status | None] = mapped_column(
        SAEnum(Status, name="shipment_status"), nullable=True
    )
    new_status: Mapped[Status | None] = mapped_column(
        SAEnum(Status, name="shipment_status"), nullable=True
    )
    previous_eta: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    new_eta: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    estimate_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    transport_mode: Mapped[str | None] = mapped_column(String(20), nullable=True)
    data_status: Mapped[str] = mapped_column(String(30), default="last_verified")
    source: Mapped[str] = mapped_column(String(80), default="operator")
    note: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    event_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )

    shipment: Mapped[Shipment] = relationship(back_populates="updates")
    updated_by: Mapped[User | None] = relationship(back_populates="shipment_updates")

    @property
    def updated_by_email(self) -> str | None:
        return self.updated_by.email if self.updated_by else None


class ScanEvent(Base):
    __tablename__ = "scan_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    shipment_id: Mapped[int] = mapped_column(ForeignKey("shipments.id"), index=True)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    location_label: Mapped[str] = mapped_column(String(255))
    note: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    scanned_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    shipment: Mapped[Shipment] = relationship(back_populates="events")
    scanner: Mapped[User | None] = relationship(back_populates="scans")

    @property
    def scanned_by_email(self) -> str | None:
        return self.scanner.email if self.scanner else None


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(100))
    entity: Mapped[str] = mapped_column(String(50))
    entity_id: Mapped[str] = mapped_column(String(50))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    ts: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    actor: Mapped[User | None] = relationship()

    @property
    def actor_email(self) -> str | None:
        return self.actor.email if self.actor else None
