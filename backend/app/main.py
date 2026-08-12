from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List

from .config import settings
from .database import engine, Base, get_db
from .routers import auth, customer, driver, admin, simulator
from . import models, schemas, auth_utils

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth.router, prefix="/api/v1")
app.include_router(customer.router, prefix="/api/v1")
app.include_router(driver.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")
app.include_router(simulator.router, prefix="/api/v1")

@app.get("/")
def read_root():
    return {"status": "healthy", "project": settings.PROJECT_NAME}

# --- GLOBAL NOTIFICATIONS PULL ---
@app.get("/api/v1/notifications", response_model=List[schemas.NotificationResponse])
def get_user_notifications(current_user: models.User = Depends(auth_utils.get_current_user), db: Session = Depends(get_db)):
    notifs = db.query(models.Notification).filter(
        models.Notification.user_id == current_user.id
    ).order_by(models.Notification.created_at.desc()).all()
    
    # Mark as read
    for n in notifs:
        n.is_read = True
    db.commit()
    return notifs

# --- GLOBAL AUDIT LOGS ---
@app.get("/api/v1/logs", response_model=List[schemas.SystemLogResponse])
def get_system_logs(current_user: models.User = Depends(auth_utils.get_current_user), db: Session = Depends(get_db)):
    if current_user.role == "ADMIN":
        logs = db.query(models.SystemLog).order_by(models.SystemLog.timestamp.desc()).all()
    elif current_user.role == "DRIVER":
        logs = db.query(models.SystemLog).filter(
            (models.SystemLog.user_id == current_user.id) | 
            (models.SystemLog.event_type.in_(["PENALTY", "WARNING", "ASSIGNMENT"]))
        ).order_by(models.SystemLog.timestamp.desc()).limit(100).all()
    else:  # CUSTOMER
        logs = db.query(models.SystemLog).filter(
            models.SystemLog.user_id == current_user.id
        ).order_by(models.SystemLog.timestamp.desc()).limit(100).all()
    return logs
