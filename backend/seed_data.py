import os
import sys
from datetime import datetime, date, time, timedelta
import random

# Add root folder to sys.path so we can import from app
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, engine, Base
from app import models, auth_utils

def seed():
    print("Re-creating all database tables...")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        print("Seeding database...")
        
        # 1. Seed Admin
        admin_pwd = auth_utils.get_password_hash("admin123")
        admin_user = models.User(
            username="admin",
            password_hash=admin_pwd,
            role="ADMIN",
            full_name="Global Operations Control"
        )
        db.add(admin_user)
        db.commit()
        print("Admin user seeded.")
        
        # 2. Seed Trucks
        truck_types = [
            ("Mini Truck", 1500.0),
            ("Medium Truck", 4000.0),
            ("Heavy Compactor", 8000.0)
        ]
        
        trucks = []
        for i in range(1, 11):
            t_type, cap = random.choice(truck_types)
            
            # Map specific maintenance properties requested by user
            if i == 1:
                status_maint = "Good"
                last_s = date(2026, 6, 15)
                next_s = date(2026, 12, 15)
                miles = 12450
            elif i == 2:
                status_maint = "Service Due"
                last_s = date(2026, 2, 10)
                next_s = date(2026, 8, 10)
                miles = 24800
            elif i == 3:
                status_maint = "Maintenance Required"
                last_s = date(2025, 11, 20)
                next_s = date(2026, 5, 20)
                miles = 35100
            elif i == 4:
                status_maint = "Good"
                last_s = date(2026, 7, 1)
                next_s = date(2027, 1, 1)
                miles = 8200
            else:
                status_maint = "Good"
                last_s = date(2026, 5, 1) + timedelta(days=i)
                next_s = last_s + timedelta(days=180)
                miles = 10000 + i * 1500

            truck = models.Truck(
                truck_number=f"T{100 + i}",
                model=f"Volvo Refuse Max v{i}",
                capacity=cap,
                vehicle_type=t_type,
                status="Available" if i <= 8 else ("Delayed" if i == 9 else "Offline"),
                maintenance_status=status_maint,
                last_service=last_s,
                next_service=next_s,
                mileage=miles
            )
            db.add(truck)
            trucks.append(truck)
        db.commit()
        print(f"Seeded {len(trucks)} trucks with maintenance tracking details.")
        
        # Seed initial locations for trucks around Chennai
        center_lat = 13.0827
        center_lng = 80.2707
        for truck in trucks:
            loc = models.TruckLocation(
                truck_id=truck.id,
                latitude=center_lat + random.uniform(-0.04, 0.04),
                longitude=center_lng + random.uniform(-0.04, 0.04),
                speed=0.0 if truck.status in ["Offline", "Available"] else 25.0,
                heading=random.uniform(0.0, 360.0)
            )
            db.add(loc)
        db.commit()
        
        # 3. Seed Drivers
        driver_names = [
            "John D.", "Sarah K.", "Robert M.", "David L.", "Michael S.",
            "James W.", "William H.", "Thomas A.", "Richard B.", "Joseph G."
        ]
        drivers = []
        driver_pwd = auth_utils.get_password_hash("driver123")
        for i, name in enumerate(driver_names):
            # Create user account
            username = f"driver{i+1}"
            u = models.User(
                username=username,
                password_hash=driver_pwd,
                role="DRIVER",
                full_name=name
            )
            db.add(u)
            db.commit()
            
            # Set specific mock warning metrics
            # Sarah K (index 1) has 2 warnings - ready for penalty trigger
            # John D (index 0) has 1 warning
            # others have 0
            w_count = 2 if i == 1 else (1 if i == 0 else 0)
            
            drv = models.Driver(
                user_id=u.id,
                license_number=f"DL-CHN-{100000 + i}",
                status="Available" if i < 8 else "Offline",
                warning_count=w_count,
                penalty_hours=0
            )
            db.add(drv)
            db.commit()
            drivers.append(drv)
            
        print(f"Seeded {len(drivers)} drivers.")
        
        # Seed warning histories for Sarah and John
        # Sarah's warnings
        w1 = models.DriverWarning(
            driver_id=drivers[1].id,
            complaint_id=1,  # Mocked ID
            reason="Unexplained delay of 120 minutes on route B2",
            warning_number=1
        )
        w2 = models.DriverWarning(
            driver_id=drivers[1].id,
            complaint_id=2,  # Mocked ID
            reason="Missed collection point scheduled at 08:30 AM",
            warning_number=2
        )
        db.add(w1)
        db.add(w2)
        
        # John's warning
        wj = models.DriverWarning(
            driver_id=drivers[0].id,
            complaint_id=3,
            reason="Garbage overflow not completely cleared at customer site",
            warning_number=1
        )
        db.add(wj)
        db.commit()
        
        # 4. Seed Customers
        cust_first = ["Alex", "Emma", "Daniel", "Olivia", "James", "Sophia", "Matthew", "Isabella", "Ethan", "Mia", 
                      "Andrew", "Charlotte", "Joshua", "Harper", "Christopher", "Evelyn", "David", "Abigail", "Joseph", "Elizabeth"]
        cust_last = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis", "Garcia", "Rodriguez", "Wilson",
                     "Martinez", "Anderson", "Taylor", "Thomas", "Hernandez", "Moore", "Martin", "Jackson", "Thompson", "White"]
                     
        customers = []
        cust_pwd = auth_utils.get_password_hash("customer123")
        for i in range(20):
            fullname = f"{cust_first[i]} {cust_last[i]}"
            username = f"customer{i+1}"
            u = models.User(
                username=username,
                password_hash=cust_pwd,
                role="CUSTOMER",
                full_name=fullname
            )
            db.add(u)
            db.commit()
            
            lat = center_lat + random.uniform(-0.05, 0.05)
            lng = center_lng + random.uniform(-0.05, 0.05)
            
            cust = models.Customer(
                user_id=u.id,
                phone=f"+91 98400 {random.randint(10000, 99999)}",
                address=f"Street #{random.randint(1, 40)}, Block {random.choice(['A','B','C','D'])}, Chennai",
                latitude=lat,
                longitude=lng
            )
            db.add(cust)
            db.commit()
            customers.append(cust)
            
        print(f"Seeded {len(customers)} customers.")
        
        # 5. Seed Schedules
        schedules = []
        for cust in customers:
            # Seed 2 pickup days per customer
            days_to_assign = random.sample(range(7), 2)
            for d in days_to_assign:
                sched_time = time(hour=random.choice([7, 8, 9, 10]), minute=0)
                sched = models.CollectionSchedule(
                    customer_id=cust.id,
                    day_of_week=d,
                    scheduled_time=sched_time,
                    collection_point_name=f"Bin CP-{cust.id}"
                )
                db.add(sched)
                schedules.append(sched)
        db.commit()
        print(f"Seeded {len(schedules)} weekly collection schedules.")
        
        # 6. Seed Collection Jobs
        jobs = []
        today = date.today()
        yesterday = today - timedelta(days=1)
        
        # Historical completed jobs for analytics
        for idx, sched in enumerate(schedules[:15]):
            driver_idx = idx % len(drivers)
            truck_idx = idx % len(trucks)
            
            sched_datetime = datetime.combine(yesterday, sched.scheduled_time)
            job = models.CollectionJob(
                schedule_id=sched.id,
                truck_id=trucks[truck_idx].id,
                driver_id=drivers[driver_idx].id,
                job_date=yesterday,
                scheduled_arrival=sched_datetime,
                actual_arrival=sched_datetime + timedelta(minutes=random.randint(-10, 15)),
                status="Collected"
            )
            db.add(job)
            jobs.append(job)
            
        # Today's active / pending/ delayed jobs
        for idx, sched in enumerate(schedules[15:30]):
            driver_idx = (idx + 2) % len(drivers)
            truck_idx = (idx + 3) % len(trucks)
            
            sched_datetime = datetime.combine(today, sched.scheduled_time)
            job_status = "Pending"
            if idx == 0:
                job_status = "Delayed"
            elif idx == 1:
                job_status = "En Route"
                
            job = models.CollectionJob(
                schedule_id=sched.id,
                truck_id=trucks[truck_idx].id,
                driver_id=drivers[driver_idx].id,
                job_date=today,
                scheduled_arrival=sched_datetime,
                status=job_status,
                delay_reason="Traffic jam on Grand Southern Trunk Road" if job_status == "Delayed" else None
            )
            db.add(job)
            jobs.append(job)
            
        db.commit()
        print(f"Seeded {len(jobs)} collection jobs.")
        
        # 7. Seed Complaints
        # Link a complaint to Sarah's job
        comp1 = models.Complaint(
            customer_id=customers[0].id,
            job_id=1,  # John's job
            category="Wrong collection location",
            description="Driver collected garbage from other building and missed ours.",
            status="Under Review",
            priority="High"
        )
        db.add(comp1)
        
        comp2 = models.Complaint(
            customer_id=customers[1].id,
            job_id=2,  # Sarah's job
            category="Late truck",
            description="Truck arrived 3 hours late without any app notification.",
            status="Submitted",
            priority="Medium"
        )
        db.add(comp2)
        
        db.commit()
        print("Seeded customer complaints.")
        
        # 8. Seed Bookings
        booking1 = models.Booking(
            customer_id=customers[2].id,
            service_type="Wedding",
            waste_category="Organic",
            estimated_waste_weight_kg=1200.0,
            latitude=center_lat + 0.015,
            longitude=center_lng - 0.015,
            address="Kala Mandapam Hall, T. Nagar, Chennai",
            booking_date=today + timedelta(days=2),
            booking_time=time(10, 0),
            base_price=500.0,
            distance_price=350.0,
            total_price=850.0,
            status="Requested"
        )
        
        booking2 = models.Booking(
            customer_id=customers[3].id,
            service_type="Community event",
            waste_category="Mixed",
            estimated_waste_weight_kg=800.0,
            latitude=center_lat - 0.02,
            longitude=center_lng + 0.02,
            address="Besant Nagar Beach ground, Chennai",
            booking_date=today - timedelta(days=2),
            booking_time=time(17, 30),
            base_price=500.0,
            distance_price=450.0,
            total_price=950.0,
            status="Completed",
            rating=5,
            rating_feedback="Cleanup completed quickly, staff was polite."
        )
        
        db.add(booking1)
        db.add(booking2)
        db.commit()
        print("Seeded on-demand cleanup bookings.")
        
        # 9. Seed Notifications
        n1 = models.Notification(
            user_id=admin_user.id,
            title="⚠️ Route Warning",
            message="Truck T109 is currently running 45 minutes behind schedule."
        )
        db.add(n1)
        db.commit()
        print("Seeded system notifications.")
        
        # 10. Seed System Logs
        c1_user = db.query(models.User).filter(models.User.username == "customer1").first()
        d2_user = db.query(models.User).filter(models.User.username == "driver2").first() # Sarah K.
        d1_user = db.query(models.User).filter(models.User.username == "driver1").first() # John D.
        
        logs = [
            models.SystemLog(
                event_type="ASSIGNMENT", 
                message="Truck T101 assigned to Mylapore event cleanup by Operations Control.", 
                timestamp=datetime.utcnow() - timedelta(hours=8)
            ),
            models.SystemLog(
                event_type="SHIFT", 
                message="Driver Sarah K. checked in for Morning Shift coverage.", 
                timestamp=datetime.utcnow() - timedelta(hours=6)
            ),
            models.SystemLog(
                user_id=c1_user.id if c1_user else None, 
                event_type="ORDER", 
                message="Wedding Cleanup booking request created for Mylapore. Base Price: ₹2500.", 
                timestamp=datetime.utcnow() - timedelta(hours=5)
            ),
            models.SystemLog(
                user_id=c1_user.id if c1_user else None, 
                event_type="ORDER", 
                message="Booking #1 confirmed. Assigned Driver: Sarah K. | Truck: T101.", 
                timestamp=datetime.utcnow() - timedelta(hours=4)
            ),
            models.SystemLog(
                user_id=d1_user.id if d1_user else None, 
                event_type="WARNING", 
                message="Warning #1 issued to Driver John D. for late departure of 35 minutes.", 
                timestamp=datetime.utcnow() - timedelta(hours=3)
            ),
            models.SystemLog(
                user_id=d2_user.id if d2_user else None, 
                event_type="WARNING", 
                message="Warning #1 issued to Driver Sarah K. for missed collection point in Adyar.", 
                timestamp=datetime.utcnow() - timedelta(hours=2)
            ),
            models.SystemLog(
                user_id=d2_user.id if d2_user else None, 
                event_type="WARNING", 
                message="Warning #2 issued to Driver Sarah K. due to customer complaint validation.", 
                timestamp=datetime.utcnow() - timedelta(hours=1)
            ),
        ]
        for l in logs:
            db.add(l)
        db.commit()
        print("Seeded historical system logs.")
        
        print("\nAll seed data inserted successfully!")
        
    except Exception as e:
        print(f"Error seeding data: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed()
