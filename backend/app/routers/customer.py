from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from ..database import get_db
from .. import models, schemas, auth_utils
from ..ai.priority_classifier import priority_classifier

router = APIRouter(prefix="/customer", tags=["customer"])

# Guard all routes to CUSTOMER role
customer_guard = auth_utils.check_role(["CUSTOMER"])

def get_customer_profile(user: models.User, db: Session) -> models.Customer:
    customer = db.query(models.Customer).filter(models.Customer.user_id == user.id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer profile not found")
    return customer

# --- SCHEDULES ---
@router.get("/schedule", response_model=List[schemas.CollectionScheduleResponse])
def get_schedules(current_user: models.User = Depends(customer_guard), db: Session = Depends(get_db)):
    customer = get_customer_profile(current_user, db)
    return db.query(models.CollectionSchedule).filter(models.CollectionSchedule.customer_id == customer.id).all()

# --- TRUCK TRACKING ---
@router.get("/truck-tracking/{job_id}", response_model=schemas.TruckLocationResponse)
def get_truck_location(job_id: int, current_user: models.User = Depends(customer_guard), db: Session = Depends(get_db)):
    # Verify the job belongs to this customer (either standard collection or booking)
    customer = get_customer_profile(current_user, db)
    
    job = db.query(models.CollectionJob).filter(models.CollectionJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    schedule = db.query(models.CollectionSchedule).filter(
        models.CollectionSchedule.id == job.schedule_id,
        models.CollectionSchedule.customer_id == customer.id
    ).first()
    
    if not schedule:
        # Check if it corresponds to an on-demand booking
        booking = db.query(models.Booking).filter(
            models.Booking.customer_id == customer.id,
            models.Booking.status == "En Route"
        ).first()
        if not booking or booking.truck_id != job.truck_id:
            raise HTTPException(status_code=403, detail="Not authorized to track this vehicle")
            
    # Get last known location
    loc = db.query(models.TruckLocation).filter(
        models.TruckLocation.truck_id == (job.truck_id if job.truck_id else booking.truck_id)
    ).order_by(models.TruckLocation.updated_at.desc()).first()
    
    if not loc:
        raise HTTPException(status_code=404, detail="No GPS coordinates available for this vehicle")
    return loc

# --- COMPLAINTS ---
@router.post("/complaints", response_model=schemas.ComplaintResponse, status_code=status.HTTP_201_CREATED)
def create_complaint(complaint_in: schemas.ComplaintCreate, current_user: models.User = Depends(customer_guard), db: Session = Depends(get_db)):
    customer = get_customer_profile(current_user, db)
    
    # Optional job validation
    if complaint_in.job_id:
        job = db.query(models.CollectionJob).filter(models.CollectionJob.id == complaint_in.job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Referenced collection job not found")
            
    # AI Priority classification
    dup_count = 0
    if complaint_in.job_id:
        dup_count = db.query(models.Complaint).filter(
            models.Complaint.job_id == complaint_in.job_id,
            models.Complaint.status == "Submitted"
        ).count()
        
    ai_prio = priority_classifier.classify_priority(
        complaint_in.category,
        complaint_in.description or "",
        duplicate_count_in_zone=dup_count
    )
    
    db_complaint = models.Complaint(
        customer_id=customer.id,
        job_id=complaint_in.job_id,
        category=complaint_in.category,
        description=complaint_in.description,
        status="Submitted",
        priority=ai_prio["priority"],
        admin_notes=f"AI System: Prioritized as {ai_prio['priority']}. {ai_prio['explanation']}"
    )
    db.add(db_complaint)
    db.commit()
    db.refresh(db_complaint)
    
    # Notify admins about new complaint
    admin_users = db.query(models.User).filter(models.User.role == "ADMIN").all()
    for admin in admin_users:
        db_notif = models.Notification(
            user_id=admin.id,
            title="New Complaint Filed",
            message=f"Customer {current_user.full_name} filed a complaint: '{complaint_in.category}'"
        )
        db.add(db_notif)
    db.commit()
    
    return db_complaint

@router.get("/complaints", response_model=List[schemas.ComplaintResponse])
def list_complaints(current_user: models.User = Depends(customer_guard), db: Session = Depends(get_db)):
    customer = get_customer_profile(current_user, db)
    return db.query(models.Complaint).filter(models.Complaint.customer_id == customer.id).order_by(models.Complaint.created_at.desc()).all()

# --- ON-DEMAND BOOKINGS ---
@router.post("/bookings", response_model=schemas.BookingResponse, status_code=status.HTTP_201_CREATED)
def request_booking(booking_in: schemas.BookingCreate, current_user: models.User = Depends(customer_guard), db: Session = Depends(get_db)):
    customer = get_customer_profile(current_user, db)
    
    # Demo pricing logic:
    base_charge = 500.00
    
    # Distance charge mock calculation (distance from city center)
    center_lat = 13.0827
    center_lng = 80.2707
    dist_approx = ((booking_in.latitude - center_lat)**2 + (booking_in.longitude - center_lng)**2)**0.5 * 111.0 # approx km
    dist_charge = round(dist_approx * 15.0, 2)
    
    # Weight surcharge (e.g. 1 INR per kg)
    weight_charge = round(booking_in.estimated_waste_weight_kg * 0.5, 2)
    
    total_price = base_charge + dist_charge + weight_charge
    
    db_booking = models.Booking(
        customer_id=customer.id,
        service_type=booking_in.service_type,
        waste_category=booking_in.waste_category,
        estimated_waste_weight_kg=booking_in.estimated_waste_weight_kg,
        latitude=booking_in.latitude,
        longitude=booking_in.longitude,
        address=booking_in.address,
        booking_date=booking_in.booking_date,
        booking_time=booking_in.booking_time,
        base_price=base_charge,
        distance_price=dist_charge + weight_charge,
        total_price=total_price,
        status="Requested",
        notes=booking_in.notes
    )
    db.add(db_booking)
    db.commit()
    db.refresh(db_booking)
    
    # Notify admin
    admin_users = db.query(models.User).filter(models.User.role == "ADMIN").all()
    for admin in admin_users:
        db_notif = models.Notification(
            user_id=admin.id,
            title="On-Demand Booking Request",
            message=f"New booking requested by {current_user.full_name} for {booking_in.service_type} on {booking_in.booking_date}"
        )
        db.add(db_notif)
    db.commit()
    
    return db_booking

@router.get("/bookings", response_model=List[schemas.BookingResponse])
def list_bookings(current_user: models.User = Depends(customer_guard), db: Session = Depends(get_db)):
    customer = get_customer_profile(current_user, db)
    return db.query(models.Booking).filter(models.Booking.customer_id == customer.id).order_by(models.Booking.created_at.desc()).all()

@router.post("/bookings/{booking_id}/rate", response_model=schemas.BookingResponse)
def rate_booking(booking_id: int, rating_in: schemas.BookingRateRequest, current_user: models.User = Depends(customer_guard), db: Session = Depends(get_db)):
    customer = get_customer_profile(current_user, db)
    
    booking = db.query(models.Booking).filter(
        models.Booking.id == booking_id,
        models.Booking.customer_id == customer.id
    ).first()
    
    if not booking:
        raise HTTPException(status_code=404, detail="Booking request not found")
        
    if booking.status != "Completed":
        raise HTTPException(status_code=400, detail="Only completed bookings can be rated")
        
    booking.rating = rating_in.rating
    booking.rating_feedback = rating_in.feedback
    db.commit()
    db.refresh(booking)
    return booking
