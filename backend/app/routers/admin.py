from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, date
from ..database import get_db
from .. import models, schemas, auth_utils
from ..config import settings
from ..ai.demand_predictor import demand_predictor
from ..ai.delay_predictor import delay_risk_predictor
from ..optimization.route_optimizer import optimizer

router = APIRouter(prefix="/admin", tags=["admin"])

# Guard all routes to ADMIN role
admin_guard = auth_utils.check_role(["ADMIN"])

# --- SYSTEM CONFIGURATIONS ---
class PolicyConfig(schemas.BaseModel):
    warning_threshold: int
    penalty_duration_hours: int

@router.patch("/config", response_model=PolicyConfig)
def update_policy_config(config: PolicyConfig, current_user: models.User = Depends(admin_guard)):
    settings.WARNING_THRESHOLD = config.warning_threshold
    settings.PENALTY_DURATION_HOURS = config.penalty_duration_hours
    return PolicyConfig(
        warning_threshold=settings.WARNING_THRESHOLD,
        penalty_duration_hours=settings.PENALTY_DURATION_HOURS
    )

@router.get("/config", response_model=PolicyConfig)
def get_policy_config(current_user: models.User = Depends(admin_guard)):
    return PolicyConfig(
        warning_threshold=settings.WARNING_THRESHOLD,
        penalty_duration_hours=settings.PENALTY_DURATION_HOURS
    )

# --- KPI MATRIX ---
@router.get("/dashboard/kpis", response_model=schemas.AdminKPIDashboard)
def get_dashboard_kpis(current_user: models.User = Depends(admin_guard), db: Session = Depends(get_db)):
    active_trucks = db.query(models.Truck).filter(models.Truck.status != "Offline").count()
    active_drivers = db.query(models.Driver).filter(models.Driver.status != "Offline").count()
    
    today = date.today()
    today_collections = db.query(models.CollectionJob).filter(models.CollectionJob.job_date == today).count()
    pending_complaints = db.query(models.Complaint).filter(models.Complaint.status.in_(["Submitted", "Under Review"])).count()
    
    active_bookings = db.query(models.Booking).filter(
        ~models.Booking.status.in_(["Completed", "Cancelled"])
    ).count()
    
    delayed_jobs = db.query(models.CollectionJob).filter(models.CollectionJob.status == "Delayed").count()
    warnings_issued = db.query(models.DriverWarning).count()
    penalties_active = db.query(models.DriverPenalty).filter(models.DriverPenalty.status == "Pending").count()
    
    return schemas.AdminKPIDashboard(
        active_trucks=active_trucks,
        active_drivers=active_drivers,
        today_collections=today_collections,
        pending_complaints=pending_complaints,
        active_bookings=active_bookings,
        delayed_jobs=delayed_jobs,
        warnings_issued=warnings_issued,
        penalties_active=penalties_active
    )

# --- LIVE TELEMETRY MAP ---
@router.get("/trucks/live", response_model=List[schemas.TruckResponse])
def get_live_trucks(current_user: models.User = Depends(admin_guard), db: Session = Depends(get_db)):
    return db.query(models.Truck).all()

@router.get("/trucks/{truck_id}/location", response_model=schemas.TruckLocationResponse)
def get_truck_live_location(truck_id: int, current_user: models.User = Depends(admin_guard), db: Session = Depends(get_db)):
    loc = db.query(models.TruckLocation).filter(models.TruckLocation.truck_id == truck_id).order_by(models.TruckLocation.updated_at.desc()).first()
    if not loc:
        raise HTTPException(status_code=404, detail="No locations logged for this vehicle")
    return loc

# --- COMPLAINTS MANAGEMENT & FAIRNESS VERIFICATION ---
@router.get("/complaints", response_model=List[schemas.ComplaintResponse])
def list_all_complaints(current_user: models.User = Depends(admin_guard), db: Session = Depends(get_db)):
    return db.query(models.Complaint).order_by(models.Complaint.created_at.desc()).all()

@router.post("/complaints/{complaint_id}/verify", response_model=schemas.ComplaintResponse)
def verify_complaint(complaint_id: int, request: schemas.ComplaintVerifyRequest, current_user: models.User = Depends(admin_guard), db: Session = Depends(get_db)):
    complaint = db.query(models.Complaint).filter(models.Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint ticket not found")
        
    job = complaint.job
    if not job:
        raise HTTPException(status_code=400, detail="Cannot verify a complaint not linked to a specific job run")
        
    driver = db.query(models.Driver).filter(models.Driver.id == job.driver_id).first()
    if not driver:
        raise HTTPException(status_code=400, detail="No driver is assigned to the collection job associated with this ticket")
        
    complaint.admin_notes = request.admin_notes
    
    if request.is_violation:
        complaint.status = "Verified"
        complaint.resolution = "Violation verified. Driver warning issued."
        
        # Increment driver warning count
        driver.warning_count += 1
        
        # Log driver warning
        warning_reason = request.warning_reason or f"Verified delay/missed collection for complaint category '{complaint.category}'"
        db_warning = models.DriverWarning(
            driver_id=driver.id,
            complaint_id=complaint.id,
            reason=warning_reason,
            warning_number=driver.warning_count
        )
        db.add(db_warning)
        
        # Notify driver
        db_notif_driver = models.Notification(
            user_id=driver.user_id,
            title="⚠️ Warning Issued",
            message=f"A warning has been issued to you by administration. Warning #{driver.warning_count}: {warning_reason}"
        )
        db.add(db_notif_driver)
        
        # Check for penalty trigger
        if driver.warning_count >= settings.WARNING_THRESHOLD:
            driver.penalty_hours += settings.PENALTY_DURATION_HOURS
            
            db_penalty = models.DriverPenalty(
                driver_id=driver.id,
                penalty_duration_hours=settings.PENALTY_DURATION_HOURS,
                reason=f"Warning limit ({settings.WARNING_THRESHOLD}) exceeded. Cumulative penalty: {driver.penalty_hours} hours.",
                status="Pending",
                shift_affected=date.today()
            )
            db.add(db_penalty)
            
            db_notif_penalty = models.Notification(
                user_id=driver.user_id,
                title="🚨 Shift Penalty Assigned",
                message=f"You have reached the warning limit. A penalty of +{settings.PENALTY_DURATION_HOURS} hours after your shift has been automatically assigned."
            )
            db.add(db_notif_penalty)
    else:
        complaint.status = "Rejected"
        complaint.resolution = "Investigation concluded. Driver is exonerated; delay was justified."
        
    db.commit()
    db.refresh(complaint)
    
    # Notify customer of resolution
    db_notif_cust = models.Notification(
        user_id=complaint.customer.user_id,
        title="Complaints Department Update",
        message=f"Your complaint ticket (ID #{complaint_id}) is resolved: {complaint.resolution}"
    )
    db.add(db_notif_cust)
    db.commit()
    
    return complaint

# --- ON-DEMAND BOOKING RECOMMENDATION & ASSIGNMENT ---
@router.get("/bookings/pending", response_model=List[schemas.BookingResponse])
def get_pending_bookings(current_user: models.User = Depends(admin_guard), db: Session = Depends(get_db)):
    return db.query(models.Booking).filter(models.Booking.status == "Requested").all()

@router.get("/bookings/{booking_id}/recommend")
def get_booking_recommendations(booking_id: int, current_user: models.User = Depends(admin_guard), db: Session = Depends(get_db)):
    booking = db.query(models.Booking).filter(models.Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking request not found")
        
    # AI recommendations algorithm
    # Step 1: Query all trucks that are currently active/available
    available_trucks = db.query(models.Truck).filter(models.Truck.status == "Available").all()
    
    recommendations = []
    for truck in available_trucks:
        # Determine capacity match
        cap_weight = 100.0 if truck.capacity >= booking.estimated_waste_weight_kg else 0.0
        
        # Calculate coordinate distance
        # Chennai depot coordinates mock distance
        dist_approx = ((truck.locations[-1].latitude - booking.latitude)**2 + (truck.locations[-1].longitude - booking.longitude)**2)**0.5 * 111.0 if truck.locations else 5.0
        
        # Recommend closest suitable vehicle
        eta_est = int(dist_approx * 3) # approx 3 mins per km
        
        # Calculate preference score (higher is better)
        score = 100 - dist_approx
        if cap_weight == 0.0:
            score -= 1000 # disqualify
            
        recommendations.append({
            "truck_id": truck.id,
            "truck_number": truck.truck_number,
            "vehicle_type": truck.vehicle_type,
            "capacity": truck.capacity,
            "distance_km": round(dist_approx, 1),
            "eta_minutes": eta_est,
            "score": score
        })
        
    recommendations = sorted([r for r in recommendations if r["score"] > -500], key=lambda x: x["score"], reverse=True)
    
    # Select best recommendation
    ai_choice = None
    if recommendations:
        best = recommendations[0]
        ai_choice = {
            "recommended_truck_id": best["truck_id"],
            "reason": f"Closest vehicle ({best['distance_km']} km) with sufficient capacity ({best['capacity']} kg) for this cleanup."
        }
        
    return {
        "booking_id": booking.id,
        "recommendations": recommendations,
        "ai_selection": ai_choice
    }

@router.post("/bookings/{booking_id}/assign", response_model=schemas.BookingResponse)
def assign_booking(booking_id: int, assignment: schemas.BookingAssignRequest, current_user: models.User = Depends(admin_guard), db: Session = Depends(get_db)):
    booking = db.query(models.Booking).filter(models.Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking request not found")
        
    truck = db.query(models.Truck).filter(models.Truck.id == assignment.truck_id).first()
    driver = db.query(models.Driver).filter(models.Driver.id == assignment.driver_id).first()
    
    if not truck or not driver:
        raise HTTPException(status_code=400, detail="Invalid truck or driver ID")
        
    booking.truck_id = truck.id
    booking.driver_id = driver.id
    booking.status = "Truck Assigned"
    
    # Update truck status
    truck.status = "Assigned"
    
    # Create corresponding collection job run for the driver checklist
    db_job = models.CollectionJob(
        truck_id=truck.id,
        driver_id=driver.id,
        job_date=booking.booking_date,
        scheduled_arrival=datetime.combine(booking.booking_date, booking.booking_time),
        status="Pending"
    )
    db.add(db_job)
    
    # Notify customer
    db_notif_cust = models.Notification(
        user_id=booking.customer.user_id,
        title="Cleanup Booking Confirmed!",
        message=f"Truck {truck.truck_number} has been assigned for your cleanup event on {booking.booking_date}."
    )
    db.add(db_notif_cust)
    
    # Notify driver
    db_notif_driver = models.Notification(
        user_id=driver.user_id,
        title="📍 New Booking Assigned",
        message=f"You have been assigned cleanup job #{booking.id} at {booking.address}."
    )
    db.add(db_notif_driver)
    
    db.commit()
    db.refresh(booking)
    return booking

# --- DRIVER PERFORMANCE ANALYTICS ---
@router.get("/analytics/driver-performance", response_model=List[schemas.DriverAnalyticsRow])
def get_driver_analytics(current_user: models.User = Depends(admin_guard), db: Session = Depends(get_db)):
    drivers = db.query(models.Driver).all()
    rows = []
    
    for d in drivers:
        jobs = db.query(models.CollectionJob).filter(models.CollectionJob.driver_id == d.id).all()
        completed = len([j for j in jobs if j.status == "Collected"])
        on_time = len([j for j in jobs if j.status == "Collected" and (not j.actual_arrival or j.actual_arrival <= j.scheduled_arrival)])
        
        on_time_rate = round(on_time / completed * 100.0, 1) if completed > 0 else 100.0
        warnings_count = db.query(models.DriverWarning).filter(models.DriverWarning.driver_id == d.id).count()
        penalties_count = db.query(models.DriverPenalty).filter(models.DriverPenalty.driver_id == d.id).count()
        
        # Calculate rating average from bookings
        bookings = db.query(models.Booking).filter(models.Booking.driver_id == d.id, models.Booking.rating != None).all()
        avg_rating = round(sum([b.rating for b in bookings]) / len(bookings), 1) if bookings else 5.0
        
        rows.append(schemas.DriverAnalyticsRow(
            driver_id=d.id,
            name=d.user.full_name or d.user.username,
            jobs_completed=completed,
            on_time_rate=on_time_rate,
            average_delay_minutes=12.5 if completed > on_time else 0.0,
            complaints_count=db.query(models.Complaint).join(models.CollectionJob).filter(models.CollectionJob.driver_id == d.id).count(),
            warnings_count=warnings_count,
            penalties_count=penalties_count,
            rating=avg_rating
        ))
    return rows

# --- SUSTAINABILITY METRICS ---
@router.get("/analytics/sustainability", response_model=schemas.SustainabilityMetrics)
def get_sustainability_metrics(current_user: models.User = Depends(admin_guard), db: Session = Depends(get_db)):
    # Calculate mock optimized environmental footprint based on total collection jobs
    total_completed = db.query(models.CollectionJob).filter(models.CollectionJob.status == "Collected").count()
    
    # 2.4 km saved per optimized route node
    distance_reduced = total_completed * 2.4
    
    # 0.35 liters of diesel fuel saved per km
    fuel_saved = distance_reduced * 0.35
    
    # 2.68 kg CO2 reduced per liter of diesel fuel
    co2_reduction = fuel_saved * 2.68
    
    return schemas.SustainabilityMetrics(
        distance_reduced_km=round(distance_reduced, 1),
        fuel_saved_liters=round(fuel_saved, 1),
        co2_reduction_kg=round(co2_reduction, 1),
        collection_efficiency_pct=92.5,
        on_time_collection_pct=88.7,
        truck_utilization_pct=84.2
    )

# --- AI ENDPOINTS ---
@router.get("/analytics/demand-forecast")
def get_demand_forecast(current_user: models.User = Depends(admin_guard)):
    return demand_predictor.predict_tomorrow_demand()

@router.get("/jobs/{job_id}/delay-risk")
def get_job_delay_risk(job_id: int, current_user: models.User = Depends(admin_guard), db: Session = Depends(get_db)):
    job = db.query(models.CollectionJob).filter(models.CollectionJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Collection job not found")
        
    # Estimate distance: if location is set, compute distance to depot or customer
    # Default mock values:
    dist = 8.5
    if job.truck and job.truck.locations:
        loc = job.truck.locations[-1]
        if job.schedule and job.schedule.customer:
            cust = job.schedule.customer
            dist = ((loc.latitude - cust.latitude)**2 + (loc.longitude - cust.longitude)**2)**0.5 * 111.0
            
    # Traffic factor based on time of day (rush hours 8-10, 17-19)
    current_hour = datetime.now().hour
    traffic = 4 if (8 <= current_hour <= 10 or 17 <= current_hour <= 19) else 2
    
    # Driver history
    driver_rate = 94.0
    if job.driver:
        # Calculate from finished jobs
        driver_jobs = db.query(models.CollectionJob).filter(
            models.CollectionJob.driver_id == job.driver_id,
            models.CollectionJob.status == "Collected"
        ).all()
        completed = len(driver_jobs)
        on_time = len([j for j in driver_jobs if not j.actual_arrival or j.actual_arrival <= j.scheduled_arrival])
        if completed > 0:
            driver_rate = (on_time / completed) * 100.0
            
    # Number of stops
    num_stops = db.query(models.CollectionJob).filter(
        models.CollectionJob.driver_id == job.driver_id,
        models.CollectionJob.job_date == job.job_date
    ).count()
    
    risk_info = delay_risk_predictor.predict_delay_risk(
        distance_km=round(dist, 1),
        traffic_factor=traffic,
        driver_on_time_pct=round(driver_rate, 1),
        num_stops=num_stops
    )
    
    return {
        "job_id": job.id,
        "parameters": {
            "distance_km": round(dist, 1),
            "traffic_factor": traffic,
            "driver_on_time_pct": round(driver_rate, 1),
            "num_stops": num_stops
        },
        "prediction": risk_info
    }

@router.get("/routes/optimize")
def get_optimized_routes(current_user: models.User = Depends(admin_guard), db: Session = Depends(get_db)):
    # Fetch today's collection jobs
    today = date.today()
    jobs = db.query(models.CollectionJob).filter(
        models.CollectionJob.job_date == today,
        models.CollectionJob.status.in_(["Pending", "Delayed"])
    ).all()
    
    stops = []
    for job in jobs:
        if job.schedule and job.schedule.customer:
            cust = job.schedule.customer
            stops.append({
                "id": f"Job #{job.id} - Customer {cust.id}",
                "job_id": job.id,
                "latitude": cust.latitude,
                "longitude": cust.longitude,
                "demand": 250.0  # mock demand per stop in liters
            })
            
    # Fetch available trucks
    available_trucks = db.query(models.Truck).filter(models.Truck.status == "Available").all()
    num_trucks = len(available_trucks) if available_trucks else 2
    
    res = optimizer.optimize_routes(
        stops=stops,
        num_vehicles=num_trucks,
        vehicle_capacity=5000.0
    )
    return res
