from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from ..database import get_db
from .. import models, schemas, auth_utils

router = APIRouter(prefix="/driver", tags=["driver"])

# Guard all routes to DRIVER role
driver_guard = auth_utils.check_role(["DRIVER"])

def get_driver_profile(user: models.User, db: Session) -> models.Driver:
    driver = db.query(models.Driver).filter(models.Driver.user_id == user.id).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver profile not found")
    return driver

# --- SHIFT MANAGEMENT ---
@router.patch("/status", response_model=schemas.DriverResponse)
def update_shift_status(status_str: str, current_user: models.User = Depends(driver_guard), db: Session = Depends(get_db)):
    if status_str not in ["Offline", "Available", "On Shift"]:
        raise HTTPException(status_code=400, detail="Invalid status option")
        
    driver = get_driver_profile(current_user, db)
    driver.status = status_str
    db.commit()
    db.refresh(driver)
    return driver

# --- JOBS QUEUE ---
@router.get("/jobs", response_model=List[schemas.CollectionJobResponse])
def get_driver_jobs(current_user: models.User = Depends(driver_guard), db: Session = Depends(get_db)):
    driver = get_driver_profile(current_user, db)
    # Return both scheduled collection runs and active on-demand bookings (treated as jobs)
    return db.query(models.CollectionJob).filter(
        models.CollectionJob.driver_id == driver.id
    ).order_by(models.CollectionJob.job_date.desc()).all()

# --- JOB STATUS UPDATE ---
@router.patch("/jobs/{job_id}/status", response_model=schemas.CollectionJobResponse)
def update_job_status(job_id: int, job_status: str, current_user: models.User = Depends(driver_guard), db: Session = Depends(get_db)):
    driver = get_driver_profile(current_user, db)
    job = db.query(models.CollectionJob).filter(
        models.CollectionJob.id == job_id,
        models.CollectionJob.driver_id == driver.id
    ).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Assigned job not found")
        
    valid_statuses = ["Pending", "En Route", "Arrived", "Collected", "Missed", "Delayed"]
    if job_status not in valid_statuses:
        raise HTTPException(status_code=400, detail="Invalid job status")
        
    job.status = job_status
    if job_status == "Arrived":
        job.actual_arrival = datetime.utcnow()
    db.commit()
    db.refresh(job)
    
    # Notify customer if en route or arrived
    if job.schedule and job.schedule.customer:
        customer_user_id = job.schedule.customer.user_id
        if job_status == "En Route":
            msg = f"Your collection truck is on the way!"
        elif job_status == "Arrived":
            msg = f"Your waste collection truck has arrived at the collection point."
        else:
            msg = f"Your waste collection task is marked as '{job_status}'."
            
        db_notif = models.Notification(
            user_id=customer_user_id,
            title="Truck Status Update",
            message=msg
        )
        db.add(db_notif)
        db.commit()
        
    return job

# --- SUBMIT DELAY ---
@router.post("/jobs/{job_id}/delay", response_model=schemas.CollectionJobResponse)
def report_job_delay(job_id: int, delay_in: schemas.DelayReport, current_user: models.User = Depends(driver_guard), db: Session = Depends(get_db)):
    driver = get_driver_profile(current_user, db)
    job = db.query(models.CollectionJob).filter(
        models.CollectionJob.id == job_id,
        models.CollectionJob.driver_id == driver.id
    ).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Assigned job not found")
        
    job.status = "Delayed"
    job.delay_reason = delay_in.delay_reason
    job.delay_notes = delay_in.delay_notes
    db.commit()
    db.refresh(job)
    
    # Send alert to customer
    if job.schedule and job.schedule.customer:
        db_notif = models.Notification(
            user_id=job.schedule.customer.user_id,
            title="⚠️ Collection Delayed",
            message=f"Your scheduled collection is delayed. Reason reported by driver: {delay_in.delay_reason}"
        )
        db.add(db_notif)
        
    # Send alert to Admin
    admin_users = db.query(models.User).filter(models.User.role == "ADMIN").all()
    for admin in admin_users:
        db_notif = models.Notification(
            user_id=admin.id,
            title="🔴 Fleet Delay Alert",
            message=f"Driver {current_user.full_name} reported delay for Job #{job_id}: {delay_in.delay_reason}"
        )
        db.add(db_notif)
    db.commit()
    
    return job

# --- TELEMETRY / GPS UPDATES ---
@router.post("/location", response_model=schemas.TruckLocationResponse)
def post_location(loc_in: schemas.TruckLocationBase, current_user: models.User = Depends(driver_guard), db: Session = Depends(get_db)):
    driver = get_driver_profile(current_user, db)
    
    # Identify which truck the driver is currently driving by looking for active jobs
    active_job = db.query(models.CollectionJob).filter(
        models.CollectionJob.driver_id == driver.id,
        models.CollectionJob.status.in_(["En Route", "Arrived"])
    ).first()
    
    if not active_job:
        # Fallback to check active booking
        active_booking = db.query(models.Booking).filter(
            models.Booking.driver_id == driver.id,
            models.Booking.status.in_(["En Route", "Arrived"])
        ).first()
        truck_id = active_booking.truck_id if active_booking else None
    else:
        truck_id = active_job.truck_id
        
    if not truck_id:
        # Check if they have *any* assigned truck
        truck_id = 1  # Default fallback for simulation testing if no active job is run
        
    db_loc = models.TruckLocation(
        truck_id=truck_id,
        latitude=loc_in.latitude,
        longitude=loc_in.longitude,
        speed=loc_in.speed,
        heading=loc_in.heading
    )
    db.add(db_loc)
    db.commit()
    db.refresh(db_loc)
    return db_loc

# --- DRIVER ACCOUNTABILITY DETAILS ---
@router.get("/accountability")
def get_accountability_status(current_user: models.User = Depends(driver_guard), db: Session = Depends(get_db)):
    driver = get_driver_profile(current_user, db)
    warnings = db.query(models.DriverWarning).filter(models.DriverWarning.driver_id == driver.id).all()
    penalties = db.query(models.DriverPenalty).filter(models.DriverPenalty.driver_id == driver.id).all()
    
    return {
        "warning_count": driver.warning_count,
        "penalty_hours": driver.penalty_hours,
        "warnings": [schemas.DriverWarningResponse.from_orm(w) for w in warnings],
        "penalties": [schemas.DriverPenaltyResponse.from_orm(p) for p in penalties]
    }
