import re, os, stat
from pulp import *
import time 

def solve_nurse_rostering():
    fn = "Instance1.txt"
    if not os.path.exists(fn):
        print(f"Error: {fn} not found.")
        return
    
    with open(fn, "r") as f:
        content = f.read()

    def get_sec(name):
        res = re.search(fr"SECTION_{name}\s*\n(.*?)(?=\nSECTION_|\Z)", content, re.DOTALL)
        return [l.strip() for l in res.group(1).split('\n') if l.strip() and not l.strip().startswith('#')] if res else []

    # --- PARSING ---
    horizon = int(get_sec('HORIZON')[0])
    shifts = {l.split(',')[0]: int(l.split(',')[1]) for l in get_sec('SHIFTS')}
    shift_ids = list(shifts.keys())
    
    staff = {}
    for l in get_sec('STAFF'):
        p = l.split(',')
        s_id = p[0]
        max_s_val = int(re.search(r'\d+', p[1]).group())
        staff[s_id] = {
            'max_s': max_s_val, 'max_m': int(p[2]), 'min_m': int(p[3]),
            'max_c': int(p[4]), 'min_c': int(p[5]), 'min_off': int(p[6]), 'max_w': int(p[7])
        }
    
    emps = list(staff.keys())
    days_off = {l.split(',')[0]: [int(x) for x in l.split(',')[1:]] for l in get_sec('DAYS_OFF')}
    on_req = [l.split(',') for l in get_sec('SHIFT_ON_REQUESTS')]
    off_req = [l.split(',') for l in get_sec('SHIFT_OFF_REQUESTS')]
    cover = [l.split(',') for l in get_sec('COVER')]

    # --- MODEL ---
    prob = LpProblem("Nurse_Scheduling", LpMinimize)
    x = LpVariable.dicts("work_shift", (emps, range(horizon), shift_ids), cat=LpBinary)
    y = LpVariable.dicts("working_day", (emps, range(horizon)), cat=LpBinary)
    
    under = LpVariable.dicts("under", range(len(cover)), 0, None, LpInteger)
    over = LpVariable.dicts("over", range(len(cover)), 0, None, LpInteger)

    # OBJECTIVE: (Coverage Penalty) + (Request Penalty)
    prob += (
        lpSum([under[i] * int(c[3]) + over[i] * int(c[4]) for i, c in enumerate(cover)]) +
        lpSum([int(r[3]) * (1 - x[r[0]][int(r[1])][r[2]]) for r in on_req]) +
        lpSum([int(r[3]) * x[r[0]][int(r[1])][r[2]] for r in off_req])
    )

    for e in emps:
        # 1. Link x and y
        for d in range(horizon):
            prob += lpSum([x[e][d][s] for s in shift_ids]) == y[e][d]
        
        # 2. Workload Hard Constraints
        prob += lpSum([y[e][d] for d in range(horizon)]) <= staff[e]['max_s']
        prob += lpSum([x[e][d][s] * shifts[s] for d in range(horizon) for s in shift_ids]) <= staff[e]['max_m']
        prob += lpSum([x[e][d][s] * shifts[s] for d in range(horizon) for s in shift_ids]) >= staff[e]['min_m']

        # 3. Max Consecutive Shifts
        max_c = staff[e]['max_c']
        for d in range(horizon - max_c):
            prob += lpSum([y[e][di] for di in range(d, d + max_c + 1)]) <= max_c

        # 4. Min Consecutive Shifts
        min_c = staff[e]['min_c']
        for d in range(horizon):
            for k in range(1, min_c):
                if d + k < horizon:
                    # If working d but not d-1, must work d+k
                    prev_y = y[e][d-1] if d > 0 else 0
                    prob += y[e][d] - prev_y <= y[e][d+k]

        # 5. Min Consecutive Days Off
        min_off = staff[e]['min_off']
        for d in range(horizon):
            for k in range(1, min_off):
                if d + k < horizon:
                    # If off d but worked d-1, must stay off d+k
                    prev_y = y[e][d-1] if d > 0 else 0
                    prob += prev_y - y[e][d] <= 1 - y[e][d+k]

        # 6. Max Weekends (Working Sat OR Sun counts as 1)
        wknd_indicators = []
        for w in range(horizon // 7):
            w_ind = LpVariable(f"wknd_ind_{e}_{w}", cat=LpBinary)
            prob += w_ind >= y[e][w*7+5]
            prob += w_ind >= y[e][w*7+6]
            wknd_indicators.append(w_ind)
        prob += lpSum(wknd_indicators) <= staff[e]['max_w']

        # 7. Fixed Days Off
        if e in days_off:
            for d in days_off[e]:
                prob += y[e][d] == 0

    # 8. Coverage Soft Constraints
    for i, c in enumerate(cover):
        prob += lpSum([x[e][int(c[0])][c[1]] for e in emps]) + under[i] - over[i] == int(c[2])

    # --- SOLVER EXECUTION ---
    solver = PULP_CBC_CMD(msg=0, timeLimit=60)
    
    # Auto-fix for macOS permission issues
    if os.name == 'posix':
        try:
            cbc_path = solver.path
            if os.path.exists(cbc_path):
                st = os.stat(cbc_path)
                os.chmod(cbc_path, st.st_mode | stat.S_IEXEC)
        except:
            pass

    prob.solve(solver)

    if LpStatus[prob.status] in ['Optimal', 'Not Solved']:
        # Format the Output
        print(f"\n{'Nurse':<8}" + "".join([f"{d:>3}" for d in range(horizon)]))
        for e in emps:
            row = f"{e:<8}"
            for d in range(horizon):
                active = [s for s in shift_ids if value(x[e][d][s]) == 1]
                row += f"{active[0]:>3}" if active else "  ."
            print(row)
        
        print("\n" + "="*40)
        print(f"Final Penalty (Objective): {int(value(prob.objective))}")
        print("="*40)
    else:
        print("Solver could not find a solution.")
# Save results for the validator
    with open("solution.txt", "w") as f:
        for e in emps:
            shifts_row = ",".join([([s for s in shift_ids if value(x[e][d][s]) == 1] + ["."])[0] for d in range(horizon)])
            f.write(f"{e}:{shifts_row}\n")
    print("\nSolution saved to solution.txt")

if __name__ == "__main__":
    start_time = time.time()
    solve_nurse_rostering()
    print(f"\nExecution Time: {time.time() - start_time:.2f} seconds")