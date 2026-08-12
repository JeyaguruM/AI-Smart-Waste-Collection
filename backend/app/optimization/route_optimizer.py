import math
from typing import List, Dict, Tuple
from ortools.constraint_solver import routing_enums_pb2
from ortools.constraint_solver import pywrapcp

class RouteOptimizer:
    def __init__(self, depot_lat: float = 13.0827, depot_lng: float = 80.2707):
        self.depot_lat = depot_lat
        self.depot_lng = depot_lng

    @staticmethod
    def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        R = 6371.0  # Earth radius in km
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (math.sin(dlat / 2) ** 2 +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c

    def optimize_routes(self, stops: List[Dict], num_vehicles: int = 2, vehicle_capacity: float = 5000.0) -> Dict:
        """
        Solves VRP with OR-Tools.
        stops: List of dicts containing: 'id', 'latitude', 'longitude', 'demand' (waste weight)
        """
        if not stops:
            return {"routes": [], "total_distance_km": 0.0}
            
        # Node 0 is the depot
        coords = [(self.depot_lat, self.depot_lng)]
        demands = [0]
        node_ids = ["Depot"]
        
        for stop in stops:
            coords.append((stop["latitude"], stop["longitude"]))
            demands.append(int(stop.get("demand", 100)))
            node_ids.append(stop["id"])
            
        num_nodes = len(coords)
        
        # Calculate distance matrix (in meters)
        distance_matrix = []
        for i in range(num_nodes):
            row = []
            for j in range(num_nodes):
                dist = self.haversine_distance(coords[i][0], coords[i][1], coords[j][0], coords[j][1])
                row.append(int(dist * 1000))  # Convert to meters
            distance_matrix.append(row)
            
        manager = pywrapcp.RoutingIndexManager(num_nodes, num_vehicles, 0)
        routing = pywrapcp.RoutingModel(manager)
        
        def distance_callback(from_index, to_index):
            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)
            return distance_matrix[from_node][to_node]
            
        transit_callback_index = routing.RegisterTransitCallback(distance_callback)
        routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)
        
        def demand_callback(from_index):
            from_node = manager.IndexToNode(from_index)
            return demands[from_node]
            
        demand_callback_index = routing.RegisterUnaryTransitCallback(demand_callback)
        
        # Add capacity constraints
        routing.AddDimensionWithVehicleCapacity(
            demand_callback_index,
            0,  # null capacity slack
            [int(vehicle_capacity)] * num_vehicles,  # vehicle maximum capacities
            True,  # start cumul to zero
            "Capacity"
        )
        
        # Setting first solution heuristic
        search_parameters = pywrapcp.DefaultRoutingSearchParameters()
        search_parameters.first_solution_strategy = (
            routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        )
        
        solution = routing.SolveWithParameters(search_parameters)
        
        if not solution:
            # Fallback to simple sequential routing if OR-Tools fails to solve
            routes = []
            for i in range(num_vehicles):
                routes.append([])
            for idx, stop in enumerate(stops):
                routes[idx % num_vehicles].append(stop)
            return {
                "routes": routes,
                "total_distance_km": sum([self.haversine_distance(self.depot_lat, self.depot_lng, s["latitude"], s["longitude"]) for s in stops]) * 2,
                "solver": "fallback"
            }
            
        routes = []
        total_distance = 0.0
        
        for vehicle_id in range(num_vehicles):
            index = routing.Start(vehicle_id)
            route = []
            route_dist = 0.0
            
            while not routing.IsEnd(index):
                node_index = manager.IndexToNode(index)
                if node_index != 0:  # skip depot
                    stop_idx = node_index - 1
                    route.append(stops[stop_idx])
                    
                previous_index = index
                index = solution.Value(routing.NextVar(index))
                route_dist += routing.GetArcCostForVehicle(previous_index, index, vehicle_id) / 1000.0
                
            routes.append({
                "vehicle_id": vehicle_id,
                "stops": route,
                "distance_km": round(route_dist, 2)
            })
            total_distance += route_dist
            
        return {
            "routes": routes,
            "total_distance_km": round(total_distance, 2),
            "solver": "ortools"
        }

optimizer = RouteOptimizer()
