import math
from typing import Dict, List, Tuple
from datetime import datetime

# Simple in-memory storage for simulator state
# In production this could be backed by Redis or DB
class GPSSimulator:
    def __init__(self):
        # Depot: Chennai Central
        self.depot_lat = 13.0827
        self.depot_lng = 80.2707
        
        # In-memory registry of active truck simulation states
        # truck_id -> state dict
        self.truck_states: Dict[int, dict] = {}
        
        # Pre-generate some routes to simulate
        self.routes: Dict[str, List[Tuple[float, float]]] = self._generate_mock_routes()

    def _generate_mock_routes(self) -> Dict[str, List[Tuple[float, float]]]:
        # Generate 4 distinct mock routes from depot to outer boundaries
        routes = {}
        
        # Route 1: South-West (e.g., toward T. Nagar / Guindy)
        routes["south_west"] = [
            (self.depot_lat, self.depot_lng),
            (13.0720, 80.2520),
            (13.0550, 80.2350),
            (13.0410, 80.2180),
            (13.0060, 80.2200) # Destination
        ]
        
        # Route 2: South (e.g., toward Mylapore / Besant Nagar)
        routes["south"] = [
            (self.depot_lat, self.depot_lng),
            (13.0600, 80.2720),
            (13.0420, 80.2680),
            (13.0280, 80.2750),
            (12.9980, 80.2710) # Destination
        ]
        
        # Route 3: West (e.g., toward Anna Nagar)
        routes["west"] = [
            (self.depot_lat, self.depot_lng),
            (13.0850, 80.2400),
            (13.0880, 80.2180),
            (13.0840, 80.1910) # Destination
        ]
        
        # Route 4: North (e.g., toward Royapuram / Ennore)
        routes["north"] = [
            (self.depot_lat, self.depot_lng),
            (13.1150, 80.2900),
            (13.1380, 80.2950),
            (13.1650, 80.3010) # Destination
        ]
        
        return routes

    def initialize_simulation(self, truck_id: int, route_name: str = "south_west", speed_multiplier: float = 1.0):
        if route_name not in self.routes:
            route_name = "south_west"
            
        route_points = self.routes[route_name]
        
        self.truck_states[truck_id] = {
            "truck_id": truck_id,
            "route_name": route_name,
            "route_points": route_points,
            "current_point_index": 0,
            "lat": route_points[0][0],
            "lng": route_points[0][1],
            "speed_multiplier": speed_multiplier,  # 1x, 2x, 5x, 10x
            "status": "En Route",
            "run_state": "playing", # 'playing', 'paused', 'stopped'
            "last_updated": datetime.utcnow()
        }
        return self.truck_states[truck_id]

    def get_status(self, truck_id: int) -> dict:
        if truck_id not in self.truck_states:
            # Auto-initialize with default route if requested and not found
            self.initialize_simulation(truck_id)
        return self.truck_states[truck_id]

    def update_control(self, truck_id: int, action: str, speed_multiplier: float = None) -> dict:
        state = self.get_status(truck_id)
        
        if action == "play":
            state["run_state"] = "playing"
        elif action == "pause":
            state["run_state"] = "paused"
        elif action == "reset":
            state["run_state"] = "stopped"
            state["current_point_index"] = 0
            state["lat"] = state["route_points"][0][0]
            state["lng"] = state["route_points"][0][1]
            state["status"] = "En Route"
            
        if speed_multiplier is not None:
            state["speed_multiplier"] = speed_multiplier
            
        state["last_updated"] = datetime.utcnow()
        return state

    def tick(self, truck_id: int) -> dict:
        """Advance the truck along its path by 1 step/node based on its run state"""
        state = self.get_status(truck_id)
        
        if state["run_state"] != "playing":
            return state
            
        points = state["route_points"]
        idx = state["current_point_index"]
        
        # If we reached the end
        if idx >= len(points) - 1:
            state["lat"] = points[-1][0]
            state["lng"] = points[-1][1]
            state["status"] = "Arrived"
            state["run_state"] = "stopped"
            return state
            
        # Calculate step movement (simulation step)
        # Advance index or interpolate linearly
        # For simplicity in hackathon, we advance the node index
        # We can scale the index jump based on the speed multiplier
        multiplier = state["speed_multiplier"]
        
        # Advance slightly along the line connecting point[idx] and point[idx+1]
        p1 = points[idx]
        p2 = points[idx + 1]
        
        # Linear interpolation parameter (e.g. 0.2 increment per tick scaled by speed multiplier)
        step_increment = 0.1 * multiplier
        
        # Calculate distance-based increment or simple linear slide
        # Let's slide between points
        if "t_val" not in state:
            state["t_val"] = 0.0
            
        state["t_val"] += step_increment
        
        if state["t_val"] >= 1.0:
            state["t_val"] = 0.0
            state["current_point_index"] += 1
            idx = state["current_point_index"]
            
            if idx >= len(points) - 1:
                state["lat"] = points[-1][0]
                state["lng"] = points[-1][1]
                state["status"] = "Arrived"
                state["run_state"] = "stopped"
                return state
            p1 = points[idx]
            p2 = points[idx + 1]
            
        t = state["t_val"]
        state["lat"] = p1[0] + (p2[0] - p1[0]) * t
        state["lng"] = p1[1] + (p2[1] - p1[1]) * t
        state["status"] = "En Route"
        state["last_updated"] = datetime.utcnow()
        
        return state

    @staticmethod
    def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        # Haversine formula
        R = 6371.0 # Earth radius in km
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (math.sin(dlat / 2) ** 2 +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c

# Global simulator instance
simulator = GPSSimulator()
