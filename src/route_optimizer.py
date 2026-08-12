import numpy as np
import pandas as pd
from ortools.constraint_solver import routing_enums_pb2
from ortools.constraint_solver import pywrapcp

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculates the distance in kilometers between two lat/lng coordinates"""
    R = 6371.0  # Radius of earth in kilometers
    
    lat1_rad = np.radians(lat1)
    lon1_rad = np.radians(lon1)
    lat2_rad = np.radians(lat2)
    lon2_rad = np.radians(lon2)
    
    dlon = lon2_rad - lon1_rad
    dlat = lat2_rad - lat1_rad
    
    a = np.sin(dlat / 2)**2 + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(dlon / 2)**2
    c = 2 * np.arcsin(np.sqrt(a))
    
    return R * c

class RouteOptimizer:
    def __init__(self, depot_lat=13.0827, depot_lng=80.2707):
        self.depot_lat = depot_lat
        self.depot_lng = depot_lng

    def solve(self, bins_df, num_vehicles=2, vehicle_capacity=5000, penalty_coef=1000):
        """
        Solves VRP with Google OR-Tools.
        bins_df should contain the bins that need collection.
        Columns needed: bin_id, latitude, longitude, fill_level, capacity, predicted_overflow_hours
        """
        if bins_df.empty:
            return {}

        # 1. Prepare coordinates and data lists
        # Depot is node 0
        coords = [(self.depot_lat, self.depot_lng)]
        demands = [0]
        overflow_limits = [99999]  # Depot doesn't overflow
        node_to_bin_id = {0: 'Depot'}
        
        for idx, row in bins_df.reset_index(drop=True).iterrows():
            node_idx = idx + 1
            coords.append((row['latitude'], row['longitude']))
            # demand = current fill in liters
            fill_volume = int(row['fill_level'] / 100.0 * row['capacity'])
            demands.append(fill_volume)
            # overflow limit in minutes
            overflow_limits.append(int(row['predicted_overflow_hours'] * 60))
            node_to_bin_id[node_idx] = row['bin_id']
            
        num_nodes = len(coords)
        
        # 2. Compute distance matrix (in meters)
        distance_matrix = []
        for i in range(num_nodes):
            row_dist = []
            for j in range(num_nodes):
                dist_km = haversine_distance(coords[i][0], coords[i][1], coords[j][0], coords[j][1])
                # Convert to meters and make integer
                row_dist.append(int(dist_km * 1000))
            distance_matrix.append(row_dist)
            
        # 3. OR-Tools Setup
        depot = 0
        manager = pywrapcp.RoutingIndexManager(num_nodes, num_vehicles, depot)
        routing = pywrapcp.RoutingModel(manager)
        
        # Distance (Arc Cost) Evaluator
        def distance_callback(from_index, to_index):
            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)
            return distance_matrix[from_node][to_node]
            
        transit_callback_index = routing.RegisterTransitCallback(distance_callback)
        routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)
        
        # Capacity Dimension
        def demand_callback(from_index):
            from_node = manager.IndexToNode(from_index)
            return demands[from_node]
            
        demand_callback_index = routing.RegisterUnaryTransitCallback(demand_callback)
        routing.AddDimensionWithVehicleCapacity(
            demand_callback_index,
            0,  # null capacity slack
            [vehicle_capacity] * num_vehicles,  # vehicle maximum capacities
            True,  # start cumul to zero
            "Capacity"
        )
        
        # Time Dimension for Overflow Penalty
        # Assuming speed of 30 km/h (500 meters / minute)
        # Service time at each bin is 10 minutes, at depot is 0.
        def time_callback(from_index, to_index):
            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)
            dist_meters = distance_matrix[from_node][to_node]
            travel_time = dist_meters / 500.0  # minutes
            
            service_time = 0 if from_node == 0 else 10.0
            return int(travel_time + service_time)
            
        time_callback_index = routing.RegisterTransitCallback(time_callback)
        # Max 8 hours shift (480 minutes)
        routing.AddDimension(
            time_callback_index,
            480,  # allow waiting time up to 8 hours
            480,  # maximum time per vehicle (8 hours)
            True,  # force start cumul to zero
            "Time"
        )
        time_dimension = routing.GetDimensionOrDie("Time")
        
        # Add Soft Upper Bounds for Overflow Penalties
        for i in range(1, num_nodes):
            node_index = manager.NodeToIndex(i)
            limit = overflow_limits[i]
            # Soft upper bound with penalty_coef if exceeded
            time_dimension.SetCumulVarSoftUpperBound(node_index, limit, penalty_coef)
            
        # 4. Search Parameters
        search_parameters = pywrapcp.DefaultRoutingSearchParameters()
        search_parameters.first_solution_strategy = (
            routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        )
        search_parameters.local_search_metaheuristic = (
            routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        )
        search_parameters.time_limit.seconds = 3
        
        # 5. Solve
        solution = routing.SolveWithParameters(search_parameters)
        
        # 6. Parse Solution
        routes = {}
        if solution:
            time_dimension = routing.GetDimensionOrDie("Time")
            capacity_dimension = routing.GetDimensionOrDie("Capacity")
            
            for vehicle_id in range(num_vehicles):
                routes[vehicle_id] = []
                index = routing.Start(vehicle_id)
                
                while not routing.IsEnd(index):
                    node_idx = manager.IndexToNode(index)
                    time_var = time_dimension.CumulVar(index)
                    cap_var = capacity_dimension.CumulVar(index)
                    
                    routes[vehicle_id].append({
                        'node_idx': node_idx,
                        'bin_id': node_to_bin_id[node_idx],
                        'lat_lng': coords[node_idx],
                        'arrival_time_min': solution.Min(time_var),
                        'load_liters': solution.Min(cap_var),
                        'is_depot': (node_idx == 0)
                    })
                    index = solution.Value(routing.NextVar(index))
                    
                # Add final end node (Depot)
                node_idx = manager.IndexToNode(index)
                time_var = time_dimension.CumulVar(index)
                cap_var = capacity_dimension.CumulVar(index)
                routes[vehicle_id].append({
                    'node_idx': node_idx,
                    'bin_id': node_to_bin_id[node_idx],
                    'lat_lng': coords[node_idx],
                    'arrival_time_min': solution.Min(time_var),
                    'load_liters': solution.Min(cap_var),
                    'is_depot': True
                })
        else:
            print("No solution found!")
            
        return routes
