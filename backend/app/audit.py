from .models import AuditLog, User


def log_action(db, actor: User | None, action: str, entity: str, entity_id,
               payload: dict | None = None) -> None:
    db.add(AuditLog(
        actor_id=actor.id if actor else None,
        action=action,
        entity=entity,
        entity_id=str(entity_id),
        payload=payload or {},
    ))
    db.commit()
