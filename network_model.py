import pandas as pd
import numpy as np

# ==========================================
# PART 1: STATIC GRAPH LOADER
# ==========================================
class CityGraph:
    def __init__(self, nodes_path, edges_path):
        """
        Initializes the static city graph from CSV files.
        """
        print(f"Loading data from {nodes_path} and {edges_path}...")
        # Handle semicolon delimiter and European number format if needed, 
        # but defaulting to standard CSV based on your previous logs.
        try:
            self.nodes_df = pd.read_csv(nodes_path, sep=';', decimal=',')
            if len(self.nodes_df.columns) < 2: # Fallback if standard CSV
                self.nodes_df = pd.read_csv(nodes_path)
                
            self.edges_df = pd.read_csv(edges_path, sep=';', decimal=',')
            if len(self.edges_df.columns) < 2: # Fallback
                self.edges_df = pd.read_csv(edges_path)
        except:
             # robust fallback
             self.nodes_df = pd.read_csv(nodes_path)
             self.edges_df = pd.read_csv(edges_path)
        
        # Mapping String IDs to Integer Indices
        self.id_to_idx = {row['node_id']: idx for idx, row in self.nodes_df.iterrows()}
        self.idx_to_id = {idx: row['node_id'] for idx, row in self.nodes_df.iterrows()}
        
        self.num_nodes = len(self.nodes_df)
        
        # Data Structures
        self.S = [] # Indices of Candidate Shelter locations
        self.Z = [] # Indices of Safe Zone locations
        self.V = [] # Indices of All nodes
        self.demands = {} # Key: Node Index, Value: Population
        
        # Adjacency Dictionary: Key = (u, v), Value = {'time': t, 'capacity': c}
        self.edges = {} 
        
        # Run processing functions
        self._process_nodes()
        self._process_edges()

    def _process_nodes(self):
        """
        Classifies nodes into Sets S (Candidates) and Z (Safe Zones).
        Loads Population Demand.
        """
        for idx, row in self.nodes_df.iterrows():
            node_idx = self.id_to_idx[row['node_id']]
            self.V.append(node_idx)
            
            # Handle Population (Fill NaN with 0)
            pop = row['population_demand']
            self.demands[node_idx] = pop if pd.notna(pop) else 0.0
            
            # Classify
            if row['is_safe_node']:
                self.Z.append(node_idx)
            else:
                self.S.append(node_idx)
                
        print(f"[CityGraph] Nodes processed: {len(self.V)} total.")
        print(f"            - Safe Zones (Z): {len(self.Z)}")
        print(f"            - Candidates (S): {len(self.S)}")

    def _process_edges(self):
        """
        Parses edges, calculates travel time/capacity, and handles ONE-WAY logic.
        Aggregates parallel edges by summing capacity and taking the minimum travel time.
        """
        count = 0
        for _, row in self.edges_df.iterrows():
            u_str, v_str = row['source'], row['target']
            
            # Safety check
            if u_str not in self.id_to_idx or v_str not in self.id_to_idx:
                continue
                
            u, v = self.id_to_idx[u_str], self.id_to_idx[v_str]
            
            # 1. Attributes
            raw_time = row['time']
            time_val = int(max(1, raw_time)) if pd.notna(raw_time) else 1
            
            raw_cap = row['capacity']
            cap_val = int(raw_cap) if pd.notna(raw_cap) else 0
            
            # 2. Add Forward Edge (Source -> Target) WITH AGGREGATION
            if (u, v) in self.edges:
                self.edges[(u, v)]['capacity'] += cap_val
                self.edges[(u, v)]['time'] = min(self.edges[(u, v)]['time'], time_val)
            else:
                # We create a new dictionary explicitly to avoid reference issues
                self.edges[(u, v)] = {'time': time_val, 'capacity': cap_val}
            
            count += 1
            
            # 3. Handle One-Way Logic
            oneway_raw = str(row['oneway']).strip().lower()
            is_oneway = oneway_raw in ['yes', '1', 'true']
            
            if not is_oneway:
                # Add Reverse Edge (Target -> Source) WITH AGGREGATION
                if (v, u) in self.edges:
                    self.edges[(v, u)]['capacity'] += cap_val
                    self.edges[(v, u)]['time'] = min(self.edges[(v, u)]['time'], time_val)
                else:
                    self.edges[(v, u)] = {'time': time_val, 'capacity': cap_val}
                
                count += 1
                
        print(f"[CityGraph] Edges processed: {count} directed edges (handling one-way + aggregation).")


# ==========================================
# PART 2: TIME-EXPANDED GRAPH GENERATOR
# ==========================================
class TimeExpandedGraph:
    def __init__(self, city_graph, time_horizon):
        """
        Constructs the Time-Expanded Graph (TEG).
        """
        self.static = city_graph
        self.T = time_horizon
        
        # Calculate unique ID for the Super Sink
        # It sits at the very end of the index list
        self.num_teg_nodes = self.static.num_nodes * (self.T + 1)
        self.super_sink_id = self.num_teg_nodes 
        
        # This list will hold all edges for the optimization solver
        self.teg_edges = []
        
        print(f"\n[TEG] Building Time-Expanded Graph (T={self.T})...")
        self._build_holdover_edges()
        self._build_road_edges()
        self._build_rescue_edges()
        self._build_casualty_edges() # <--- NEW: Logic to prevent infeasibility
        print(f"[TEG] Construction Complete. Total Dynamic Edges: {len(self.teg_edges)}")

    def _get_teg_id(self, static_node_idx, time):
        """
        Maps (Node, Time) -> Unique Integer ID
        """
        return (static_node_idx * (self.T + 1)) + time

    def _build_holdover_edges(self):
        """
        Wait at node i from t -> t+1.
        """
        for u in self.static.V:
            for t in range(self.T):
                u_now = self._get_teg_id(u, t)
                u_next = self._get_teg_id(u, t + 1)
                
                self.teg_edges.append({
                    'src': u_now,
                    'dst': u_next,
                    'capacity': float('inf'), 
                    'type': 'holdover',
                    'original_u': u
                })

    def _build_road_edges(self):
        """
        Travel from u to v. Arrive at t + travel_time.
        """
        for (u, v), attr in self.static.edges.items():
            travel_time = attr['time']
            capacity = attr['capacity']
            
            # Try starting at every possible time t
            for t in range(self.T + 1):
                arrival_time = t + travel_time
                
                # Only add edge if arrival is within T_max
                if arrival_time <= self.T:
                    u_start = self._get_teg_id(u, t)
                    v_end = self._get_teg_id(v, arrival_time)
                    
                    self.teg_edges.append({
                        'src': u_start,
                        'dst': v_end,
                        'capacity': capacity,
                        'type': 'road',
                        'original_u': u,
                        'original_v': v,
                        'depart_time': t
                    })

    def _build_rescue_edges(self):
        """
        Edges connecting Safe Zones and Shelters to the Super Sink.
        """
        # 1. From Safe Zones (Always Open)
        for z in self.static.Z:
            for t in range(self.T + 1):
                z_node_t = self._get_teg_id(z, t)
                
                self.teg_edges.append({
                    'src': z_node_t,
                    'dst': self.super_sink_id,
                    'capacity': float('inf'),
                    'type': 'rescue_safe',
                    'original_u': z,
                    'time': t
                })
        
        # 2. From Candidate Shelters (Open only if y_s = 1)
        for s in self.static.S:
            for t in range(self.T + 1):
                s_node_t = self._get_teg_id(s, t)
                
                self.teg_edges.append({
                    'src': s_node_t,
                    'dst': self.super_sink_id,
                    'capacity': float('inf'), 
                    'type': 'rescue_shelter',
                    'original_u': s,
                    'time': t
                })
                
    def _build_casualty_edges(self):
        """
        Edges from Node(T) -> Super Sink.
        These represent people who FAILED to evacuate by time T.
        They ensure flow conservation (In=Out) without crashing the solver.
        """
        for u in self.static.V:
            u_end = self._get_teg_id(u, self.T)
            
            self.teg_edges.append({
                'src': u_end,
                'dst': self.super_sink_id,
                'capacity': float('inf'),
                'type': 'casualty', # Tagged so we can ignore them in Objective
                'original_u': u
            })

# --- Usage Example ---
if __name__ == "__main__":
    city = CityGraph('../Nodes.csv', '../Edges.csv')
    teg = TimeExpandedGraph(city, time_horizon=60)
    print("Graph built successfully.")