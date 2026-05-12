import pulp
import time

# Notice we now pass city and teg objects directly
def solve_milp_pulp(city, teg, budget_P=5, K_s=50000, demand_override=None, fixed_open_shelters=None, return_flow=False):
    start_total = time.time()
    
    # ==========================================
    # 2. INITIALIZE PULP MODEL
    # ==========================================
    prob = pulp.LpProblem("Evacuation_Optimization", pulp.LpMaximize)
    
    # ==========================================
    # 3. DEFINE VARIABLES
    # ==========================================
    y = {s: pulp.LpVariable(f"Open_Shelter_{s}", cat='Binary') for s in city.S}
    
    flow = {}
    for i, edge in enumerate(teg.teg_edges):
        cap = edge['capacity']
        ub = cap if cap < float('inf') else None
        flow[i] = pulp.LpVariable(f"x_{i}", lowBound=0, upBound=ub)

    # ==========================================
    # 4. DEFINE CONSTRAINTS
    # ==========================================
    fixed_set = None
    if fixed_open_shelters is not None:
        fixed_set = set()
        for item in fixed_open_shelters:
            if isinstance(item, str):
                if item not in city.id_to_idx:
                    raise ValueError(f"Unknown shelter name: {item}")
                idx = city.id_to_idx[item]
            else:
                idx = int(item)
            fixed_set.add(idx)
        invalid = [s for s in fixed_set if s not in city.S]
        if invalid:
            invalid_names = [city.idx_to_id.get(s, str(s)) for s in invalid]
            raise ValueError(f"Fixed shelters must be candidates: {invalid_names}")

    if fixed_set is None:
        prob += pulp.lpSum(y[s] for s in city.S) <= budget_P, "Budget_Constraint"
    else:
        for s in city.S:
            prob += y[s] == (1 if s in fixed_set else 0), f"FixedShelter_{s}"

    survivor_flow_indices = []
    shelter_rescue_indices = {s: [] for s in city.S}

    for i, edge in enumerate(teg.teg_edges):
        if edge['dst'] == teg.super_sink_id:
            if edge['type'] in ['rescue_safe', 'rescue_shelter']:
                survivor_flow_indices.append(i)
            if edge['type'] == 'rescue_shelter':
                original_s = edge['original_u']
                shelter_rescue_indices[original_s].append(i)

    for s in city.S:
        prob += pulp.lpSum(flow[i] for i in shelter_rescue_indices[s]) <= K_s * y[s], f"ShelterCap_{s}"

    # Flow Conservation
    incoming = {node_id: [] for node_id in range(teg.num_teg_nodes)}
    outgoing = {node_id: [] for node_id in range(teg.num_teg_nodes)}
    for i, edge in enumerate(teg.teg_edges):
        outgoing[edge['src']].append(i)
        if edge['dst'] != teg.super_sink_id:
            incoming[edge['dst']].append(i)
            
    for u in city.V:
        for t in range(teg.T + 1):
            teg_node_id = teg._get_teg_id(u, t)
            inflow_terms = [flow[k] for k in incoming[teg_node_id]]
            outflow_terms = [flow[k] for k in outgoing[teg_node_id]]
            if t == 0:
                if demand_override is None:
                    rhs_offset = city.demands.get(u, 0)
                else:
                    rhs_offset = demand_override.get(u, 0)
            else:
                rhs_offset = 0
            prob += pulp.lpSum(inflow_terms) + rhs_offset == pulp.lpSum(outflow_terms), f"Bal_{teg_node_id}"

    prob += pulp.lpSum(flow[i] for i in survivor_flow_indices), "Max_Survivors"
    
    # ==========================================
    # 6. SOLVE
    # ==========================================
    prob.solve(pulp.PULP_CBC_CMD(msg=False, timeLimit=300)) # msg=False to keep master clean
    
    # --- FIXED LOGIC HERE ---
    status_str = pulp.LpStatus[prob.status] # <--- Added this line
    activated_shelters = []
    flow_values = None
    if return_flow:
        flow_values = []
        for i in range(len(teg.teg_edges)):
            val = pulp.value(flow[i])
            flow_values.append(val if val is not None else 0.0)
    
    if status_str in ['Optimal', 'Not Solved']:
        total_obj = pulp.value(prob.objective)
        for s in city.S:
            # Check if shelter was opened
            if pulp.value(y[s]) is not None and pulp.value(y[s]) > 0.5:
                s_name = city.idx_to_id[s]
                usage = sum(pulp.value(flow[i]) for i in shelter_rescue_indices[s])
                activated_shelters.append((s_name, usage))
        if return_flow:
            return total_obj, activated_shelters, flow_values
        return total_obj, activated_shelters
    
    if return_flow:
        if flow_values is None:
            flow_values = [0.0] * len(teg.teg_edges)
        return 0, [], flow_values
    return 0, []

# For standalone testing
if __name__ == "__main__":
    from network_model import CityGraph, TimeExpandedGraph
    city = CityGraph('../Nodes.csv', '../Edges.csv')
    teg = TimeExpandedGraph(city, time_horizon=60)
    survivors, shelters = solve_milp_pulp(city, teg)
    print(f"Survivors: {survivors}, Shelters: {shelters}")
