from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..gps.simulator import simulator
from .. import models, schemas

router = APIRouter(prefix="/simulator", tags=["simulator"])

@router.get("/status/{truck_id}")
def get_simulation_status(truck_id: int, db: Session = Depends(get_db)):
    state = simulator.get_status(truck_id)
    
    # Calculate ETA based on remaining distance to final route point
    points = state["route_points"]
    dest = points[-1]
    dist_rem = simulator.calculate_distance(state["lat"], state["lng"], dest[0], dest[1])
    
    # Speed is mock 40 km/h * speed_multiplier
    speed_kmh = 40.0 * state["speed_multiplier"]
    eta_hours = dist_rem / speed_kmh if speed_kmh > 0 else 0.0
    eta_mins = int(eta_hours * 60.0)
    
    # Update truck location in the database so that it is persisted
    db_loc = db.query(models.TruckLocation).filter(models.TruckLocation.truck_id == truck_id).order_by(models.TruckLocation.updated_at.desc()).first()
    if db_loc:
        db_loc.latitude = state["lat"]
        db_loc.longitude = state["lng"]
        db_loc.speed = speed_kmh
    else:
        db_loc = models.TruckLocation(
            truck_id=truck_id,
            latitude=state["lat"],
            longitude=state["lng"],
            speed=speed_kmh
        )
        db.add(db_loc)
    db.commit()
    
    # Update truck status in the database
    db_truck = db.query(models.Truck).filter(models.Truck.id == truck_id).first()
    if db_truck:
        db_truck.status = state["status"]
        db.commit()
        
    return {
        "truck_id": state["truck_id"],
        "route_name": state["route_name"],
        "latitude": state["lat"],
        "longitude": state["lng"],
        "status": state["status"],
        "run_state": state["run_state"],
        "speed_multiplier": state["speed_multiplier"],
        "distance_remaining_km": round(dist_rem, 2),
        "eta_minutes": max(1, eta_mins) if state["status"] != "Arrived" else 0
    }

@router.post("/control/{truck_id}")
def control_simulation(truck_id: int, action: str, speed_multiplier: float = None):
    if action not in ["play", "pause", "reset"]:
        raise HTTPException(status_code=400, detail="Action must be play, pause, or reset")
    state = simulator.update_control(truck_id, action, speed_multiplier)
    return {"status": "success", "state": state}

@router.post("/tick/{truck_id}")
def tick_simulation(truck_id: int, db: Session = Depends(get_db)):
    # Advances simulation by one step
    state = simulator.tick(truck_id)
    
    # Update DB location and truck status
    dest = state["route_points"][-1]
    dist_rem = simulator.calculate_distance(state["lat"], state["lng"], dest[0], dest[1])
    speed_kmh = 40.0 * state["speed_multiplier"]
    eta_mins = int((dist_rem / speed_kmh) * 60.0) if speed_kmh > 0 else 0
    
    db_loc = db.query(models.TruckLocation).filter(models.TruckLocation.truck_id == truck_id).order_by(models.TruckLocation.updated_at.desc()).first()
    if db_loc:
        db_loc.latitude = state["lat"]
        db_loc.longitude = state["lng"]
        db_loc.speed = speed_kmh
    else:
        db_loc = models.TruckLocation(
            truck_id=truck_id,
            latitude=state["lat"],
            longitude=state["lng"],
            speed=speed_kmh
        )
        db.add(db_loc)
        
    db_truck = db.query(models.Truck).filter(models.Truck.id == truck_id).first()
    if db_truck:
        db_truck.status = state["status"]
        
    db.commit()
    
    return {
        "latitude": state["lat"],
        "longitude": state["lng"],
        "status": state["status"],
        "run_state": state["run_state"],
        "distance_remaining_km": round(dist_rem, 2),
        "eta_minutes": max(1, eta_mins) if state["status"] != "Arrived" else 0
    }
