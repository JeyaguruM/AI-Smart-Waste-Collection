from pydantic import BaseModel, Field
from datetime import datetime, date, time
from typing import List, Optional

# --- TOKEN & AUTHENTICATION ---
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None

class UserLogin(BaseModel):
    username: str
    password: str

class UserCreate(BaseModel):
    username: str
    password: str
    role: str  # 'CUSTOMER' or 'DRIVER'; registration rejects any other role
    full_name: Optional[str] = None

    # Fields for specific profile creation
    phone: Optional[str] = None
    address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    license_number: Optional[str] = None

class UserResponse(BaseModel):
    id: int
    username: str
    role: str
    full_name: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

# --- PROFILES ---
class CustomerResponse(BaseModel):
    id: int
    user_id: int
    phone: Optional[str] = None
    address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    user: UserResponse

    class Config:
        from_attributes = True

class DriverResponse(BaseModel):
    id: int
    user_id: int
    license_number: Optional[str] = None
    status: str
    warning_count: int
    penalty_hours: int
    user: UserResponse

    class Config:
        from_attributes = True

# --- TRUCKS & GPS TELEMETRY ---
class TruckBase(BaseModel):
    truck_number: str
    model: Optional[str] = None
    capacity: float
    vehicle_type: str  # 'Mini Truck', 'Medium Truck', 'Heavy Compactor'

class TruckCreate(TruckBase):
    pass

class TruckResponse(TruckBase):
    id: int
    status: str
    last_service: Optional[date] = None
    next_service: Optional[date] = None
    mileage: Optional[int] = 0
    maintenance_status: Optional[str] = "Good"

    class Config:
        from_attributes = True

class TruckLocationBase(BaseModel):
    latitude: float
    longitude: float
    speed: float = 0.0
    heading: float = 0.0

class TruckLocationResponse(TruckLocationBase):
    id: int
    truck_id: int
    updated_at: datetime

    class Config:
        from_attributes = True

# --- SCHEDULES & COLLECTION JOBS ---
class CollectionScheduleBase(BaseModel):
    day_of_week: int
    scheduled_time: time
    collection_point_name: Optional[str] = None

class CollectionScheduleResponse(CollectionScheduleBase):
    id: int
    customer_id: int

    class Config:
        from_attributes = True

class CollectionJobResponse(BaseModel):
    id: int
    schedule_id: Optional[int] = None
    truck_id: Optional[int] = None
    driver_id: Optional[int] = None
    job_date: date
    scheduled_arrival: datetime
    actual_arrival: Optional[datetime] = None
    status: str
    delay_reason: Optional[str] = None
    delay_notes: Optional[str] = None
    updated_at: datetime
    
    # Nested info
    truck: Optional[TruckResponse] = None
    schedule: Optional[CollectionScheduleResponse] = None

    class Config:
        from_attributes = True

class DelayReport(BaseModel):
    delay_reason: str
    delay_notes: Optional[str] = None

# --- COMPLAINTS & ACCOUNTABILITY ---
class ComplaintCreate(BaseModel):
    job_id: Optional[int] = None
    category: str  # 'Missed collection', 'Late truck', etc.
    description: Optional[str] = None
    evidence_url: Optional[str] = None

class ComplaintResponse(BaseModel):
    id: int
    customer_id: int
    job_id: Optional[int] = None
    category: str
    description: Optional[str] = None
    created_at: datetime
    status: str
    priority: str
    evidence_url: Optional[str] = None
    admin_notes: Optional[str] = None
    resolution: Optional[str] = None
    job: Optional[CollectionJobResponse] = None

    class Config:
        from_attributes = True

class ComplaintVerifyRequest(BaseModel):
    is_violation: bool
    admin_notes: str
    warning_reason: Optional[str] = None

class DriverWarningResponse(BaseModel):
    id: int
    driver_id: int
    complaint_id: int
    reason: str
    warning_number: int
    created_at: datetime

    class Config:
        from_attributes = True

class DriverPenaltyResponse(BaseModel):
    id: int
    driver_id: int
    penalty_duration_hours: int
    reason: Optional[str] = None
    shift_affected: Optional[date] = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

# --- ON-DEMAND BOOKINGS ---
class BookingCreate(BaseModel):
    service_type: str
    waste_category: str
    estimated_waste_weight_kg: float
    latitude: float
    longitude: float
    address: str
    booking_date: date
    booking_time: time
    notes: Optional[str] = None

class BookingResponse(BaseModel):
    id: int
    customer_id: int
    truck_id: Optional[int] = None
    driver_id: Optional[int] = None
    service_type: str
    waste_category: str
    estimated_waste_weight_kg: float
    latitude: float
    longitude: float
    address: str
    booking_date: date
    booking_time: time
    base_price: float
    distance_price: float
    total_price: float
    status: str
    notes: Optional[str] = None
    rating: Optional[int] = None
    rating_feedback: Optional[str] = None
    created_at: datetime
    
    truck: Optional[TruckResponse] = None
    driver: Optional[DriverResponse] = None

    class Config:
        from_attributes = True

class BookingRateRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    feedback: Optional[str] = None

class BookingAssignRequest(BaseModel):
    truck_id: int
    driver_id: int

# --- NOTIFICATIONS & ANALYTICS ---
class NotificationResponse(BaseModel):
    id: int
    user_id: int
    title: str
    message: str
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True

class AdminKPIDashboard(BaseModel):
    active_trucks: int
    active_drivers: int
    today_collections: int
    pending_complaints: int
    active_bookings: int
    delayed_jobs: int
    warnings_issued: int
    penalties_active: int

class DriverAnalyticsRow(BaseModel):
    driver_id: int
    name: str
    jobs_completed: int
    on_time_rate: float
    average_delay_minutes: float
    complaints_count: int
    warnings_count: int
    penalties_count: int
    rating: float

class SustainabilityMetrics(BaseModel):
    distance_reduced_km: float
    fuel_saved_liters: float
    co2_reduction_kg: float
    collection_efficiency_pct: float
    on_time_collection_pct: float
    truck_utilization_pct: float

class SystemLogResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    event_type: str
    message: str
    timestamp: datetime

    class Config:
        from_attributes = True
