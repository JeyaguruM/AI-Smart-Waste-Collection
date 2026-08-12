from sqlalchemy.orm import Session
from . import models

def log_system_event(db: Session, user_id: int | None, event_type: str, message: str):
    try:
        log_entry = models.SystemLog(
            user_id=user_id,
            event_type=event_type,
            message=message
        )
        db.add(log_entry)
        db.commit()
    except Exception as e:
        print(f"Error logging system event: {e}")
        db.rollback()
