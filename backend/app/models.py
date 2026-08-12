from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Date, Time, Boolean, Numeric, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)  # 'CUSTOMER', 'DRIVER', 'ADMIN'
    full_name = Column(String(150))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    customer_profile = relationship("Customer", back_populates="user", uselist=False, cascade="all, delete-orphan")
    driver_profile = relationship("Driver", back_populates="user", uselist=False, cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")

class Customer(Base):
    __tablename__ = "customers"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    phone = Column(String(20))
    address = Column(String(255))
    latitude = Column(Float)
    longitude = Column(Float)
    
    # Relationships
    user = relationship("User", back_populates="customer_profile")
    schedules = relationship("CollectionSchedule", back_populates="customer", cascade="all, delete-orphan")
    complaints = relationship("Complaint", back_populates="customer")
    bookings = relationship("Booking", back_populates="customer")

class Driver(Base):
    __tablename__ = "drivers"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    license_number = Column(String(50))
    status = Column(String(20), default="Offline")  # 'Offline', 'Available', 'On Shift'
    warning_count = Column(Integer, default=0)
    penalty_hours = Column(Integer, default=0)
    
    # Relationships
    user = relationship("User", back_populates="driver_profile")
    collection_jobs = relationship("CollectionJob", back_populates="driver")
    warnings = relationship("DriverWarning", back_populates="driver", cascade="all, delete-orphan")
    penalties = relationship("DriverPenalty", back_populates="driver", cascade="all, delete-orphan")
    bookings = relationship("Booking", back_populates="driver")

class Truck(Base):
    __tablename__ = "trucks"
    
    id = Column(Integer, primary_key=True, index=True)
    truck_number = Column(String(50), unique=True, index=True, nullable=False)
    model = Column(String(100))
    capacity = Column(Float, nullable=False)  # in kg
    vehicle_type = Column(String(50), nullable=False)  # 'Mini Truck', 'Medium Truck', 'Heavy Compactor'
    status = Column(String(20), default="Available")  # 'Available', 'Assigned', 'En Route', 'Arrived', 'Collecting', 'Completed', 'Delayed', 'Offline'
    
    # Maintenance tracking fields
    last_service = Column(Date, nullable=True)
    next_service = Column(Date, nullable=True)
    mileage = Column(Integer, default=0)
    maintenance_status = Column(String(50), default="Good")  # 'Good', 'Service Due', 'Maintenance Required'
    
    # Relationships
    locations = relationship("TruckLocation", back_populates="truck", cascade="all, delete-orphan")
    collection_jobs = relationship("CollectionJob", back_populates="truck")
    bookings = relationship("Booking", back_populates="truck")

class TruckLocation(Base):
    __tablename__ = "truck_locations"
    
    id = Column(Integer, primary_key=True, index=True)
    truck_id = Column(Integer, ForeignKey("trucks.id", ondelete="CASCADE"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    speed = Column(Float, default=0.0)
    heading = Column(Float, default=0.0)
    updated_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    truck = relationship("Truck", back_populates="locations")

class CollectionSchedule(Base):
    __tablename__ = "collection_schedules"
    
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    day_of_week = Column(Integer, nullable=False)  # 0 to 6
    scheduled_time = Column(Time, nullable=False)
    collection_point_name = Column(String(100))
    
    # Relationships
    customer = relationship("Customer", back_populates="schedules")
    collection_jobs = relationship("CollectionJob", back_populates="schedule", cascade="all, delete-orphan")

class CollectionJob(Base):
    __tablename__ = "collection_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    schedule_id = Column(Integer, ForeignKey("collection_schedules.id", ondelete="SET NULL"), nullable=True)
    truck_id = Column(Integer, ForeignKey("trucks.id", ondelete="SET NULL"), nullable=True)
    driver_id = Column(Integer, ForeignKey("drivers.id", ondelete="SET NULL"), nullable=True)
    job_date = Column(Date, nullable=False)
    scheduled_arrival = Column(DateTime, nullable=False)
    actual_arrival = Column(DateTime, nullable=True)
    status = Column(String(20), default="Pending")  # 'Pending', 'En Route', 'Arrived', 'Collected', 'Missed', 'Delayed'
    delay_reason = Column(String(255), nullable=True)
    delay_notes = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    schedule = relationship("CollectionSchedule", back_populates="collection_jobs")
    truck = relationship("Truck", back_populates="collection_jobs")
    driver = relationship("Driver", back_populates="collection_jobs")
    complaints = relationship("Complaint", back_populates="job")

class Complaint(Base):
    __tablename__ = "complaints"
    
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    job_id = Column(Integer, ForeignKey("collection_jobs.id", ondelete="SET NULL"), nullable=True)
    category = Column(String(50), nullable=False)  # 'Missed collection', 'Late truck', 'Driver issue', etc.
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String(30), default="Submitted")  # 'Submitted', 'Under Review', 'Driver Response Required', 'Verified', 'Rejected', 'Resolved'
    priority = Column(String(15), default="Medium")  # 'Low', 'Medium', 'High', 'Critical'
    evidence_url = Column(String(255), nullable=True)
    admin_notes = Column(Text, nullable=True)
    resolution = Column(Text, nullable=True)
    
    # Relationships
    customer = relationship("Customer", back_populates="complaints")
    job = relationship("CollectionJob", back_populates="complaints")
    warnings = relationship("DriverWarning", back_populates="complaint", cascade="all, delete-orphan")

class DriverWarning(Base):
    __tablename__ = "driver_warnings"
    
    id = Column(Integer, primary_key=True, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id", ondelete="CASCADE"), nullable=False)
    complaint_id = Column(Integer, ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False)
    reason = Column(Text, nullable=False)
    warning_number = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    driver = relationship("Driver", back_populates="warnings")
    complaint = relationship("Complaint", back_populates="warnings")

class DriverPenalty(Base):
    __tablename__ = "driver_penalties"
    
    id = Column(Integer, primary_key=True, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id", ondelete="CASCADE"), nullable=False)
    penalty_duration_hours = Column(Integer, nullable=False)
    reason = Column(Text, nullable=True)
    shift_affected = Column(Date, nullable=True)
    status = Column(String(20), default="Pending")  # 'Pending', 'Served'
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    driver = relationship("Driver", back_populates="penalties")

class Booking(Base):
    __tablename__ = "bookings"
    
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    truck_id = Column(Integer, ForeignKey("trucks.id", ondelete="SET NULL"), nullable=True)
    driver_id = Column(Integer, ForeignKey("drivers.id", ondelete="SET NULL"), nullable=True)
    service_type = Column(String(50), nullable=False)  # 'Wedding', 'Community event', etc.
    waste_category = Column(String(50), nullable=False)  # 'Mixed', 'Organic', 'Recyclable'
    estimated_waste_weight_kg = Column(Float, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    address = Column(String(255), nullable=False)
    booking_date = Column(Date, nullable=False)
    booking_time = Column(Time, nullable=False)
    base_price = Column(Float, nullable=False)
    distance_price = Column(Float, nullable=False)
    total_price = Column(Float, nullable=False)
    status = Column(String(50), default="Requested")  # 'Requested', 'Confirmed', 'Truck Assigned', 'Driver Assigned', 'En Route', 'Arrived', 'Completed', 'Cancelled'
    notes = Column(Text, nullable=True)
    rating = Column(Integer, nullable=True)
    rating_feedback = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    customer = relationship("Customer", back_populates="bookings")
    truck = relationship("Truck", back_populates="bookings")
    driver = relationship("Driver", back_populates="bookings")

class Notification(Base):
    __tablename__ = "notifications"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(150), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="notifications")

class SystemLog(Base):
    __tablename__ = "system_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    event_type = Column(String(50), nullable=False)  # 'ORDER', 'PENALTY', 'ASSIGNMENT', 'COMPLAINT', 'SHIFT', 'WARNING'
    message = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User")
