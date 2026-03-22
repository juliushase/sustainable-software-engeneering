import re, os

def get_section(name, content):
    res = re.search(fr"SECTION_{name}\s*\n(.*?)(?=\nSECTION_|\Z)", content, re.DOTALL)
    return [l.strip() for l in res.group(1).split('\n') if l.strip() and not l.strip().startswith('#')] if res else []

def run_validation():
    instance_fn = "Instance1.txt"
    solution_fn = "solution.txt"

    if not os.path.exists(solution_fn):
        print("Error: solution.txt not found. Run main.py first.")
        return

    if not os.path.exists(instance_fn):
        print(f"Error: {instance_fn} not found.")
        return

    with open(instance_fn, "r") as f: 
        content = f.read()
    
    # --- PARSING INSTANCE ---
    horizon = int(get_section('HORIZON', content)[0])
    shifts = {l.split(',')[0]: int(l.split(',')[1]) for l in get_section('SHIFTS', content)}
    staff = {l.split(',')[0]: {
        'max_s': int(re.search(r'\d+', l.split(',')[1]).group()), 
        'max_m': int(l.split(',')[2]), 'min_m': int(l.split(',')[3]),
        'max_c': int(l.split(',')[4]), 'min_c': int(l.split(',')[5]),
        'min_off': int(l.split(',')[6]), 'max_w': int(l.split(',')[7])
    } for l in get_section('STAFF', content)}
    
    cover = [l.split(',') for l in get_section('COVER', content)]
    on_req = [l.split(',') for l in get_section('SHIFT_ON_REQUESTS', content)]
    off_req = [l.split(',') for l in get_section('SHIFT_OFF_REQUESTS', content)]

    # --- PARSING SOLUTION ---
    roster = {}
    with open(solution_fn, "r") as f:
        for line in f:
            if ":" not in line: continue
            name, days = line.strip().split(':')
            roster[name] = days.split(',')

    # --- VALIDATION LOGIC ---
    print(f"\n{'='*10} VALIDATION REPORT {'='*10}")
    is_feasible = True
    total_penalty = 0

    for e, sched in roster.items():
        # 1. Total Shifts/Minutes
        work_days = [d for d, s in enumerate(sched) if s != '.']
        total_m = sum(shifts[s] for s in sched if s != '.')
        
        if len(work_days) > staff[e]['max_s']:
            print(f"[!] {e}: Too many shifts ({len(work_days)} > {staff[e]['max_s']})")
            is_feasible = False
        if not (staff[e]['min_m'] <= total_m <= staff[e]['max_m']):
            print(f"[!] {e}: Minutes {total_m} out of bounds.")
            is_feasible = False

        # 2. Boundary-Aware Consecutive Checks
        # We only flag a violation if the block starts AND ends within the 14 days.
        consec_work = 0
        consec_off = 0
        
        for d in range(horizon):
            if sched[d] != '.':
                # Work day: Check if the OFF block that just ended was valid
                if consec_off > 0:
                    start_of_off = d - consec_off
                    # If it started at Day 0, we don't know if it was 1 day or 10 days
                    if start_of_off > 0 and consec_off < staff[e]['min_off']:
                        print(f"[!] {e}: Broken MinConsecOff ({consec_off}) ending at Day {d-1}")
                        is_feasible = False
                consec_work += 1
                consec_off = 0
            else:
                # Off day: Check if the WORK block that just ended was valid
                if consec_work > 0:
                    start_of_work = d - consec_work
                    if start_of_work > 0 and consec_work < staff[e]['min_c']:
                        print(f"[!] {e}: Broken MinConsecWork ({consec_work}) ending at Day {d-1}")
                        is_feasible = False
                consec_off += 1
                consec_work = 0

        # 3. Max Weekends
        weekends_worked = 0
        for w in range(horizon // 7):
            if sched[w*7+5] != '.' or sched[w*7+6] != '.':
                weekends_worked += 1
        if weekends_worked > staff[e]['max_w']:
            print(f"[!] {e}: Too many weekends ({weekends_worked} > {staff[e]['max_w']})")
            is_feasible = False

    # 4. Penalty Calculation (Soft Constraints)
    for c in cover:
        day, s_type, req, u_p, o_p = int(c[0]), c[1], int(c[2]), int(c[3]), int(c[4])
        actual = sum(1 for nurse in roster if roster[nurse][day] == s_type)
        if actual < req: total_penalty += (req - actual) * u_p
        if actual > req: total_penalty += (actual - req) * o_p

    for r in on_req:
        if roster[r[0]][int(r[1])] != r[2]: total_penalty += int(r[3])
    for r in off_req:
        if roster[r[0]][int(r[1])] == r[2]: total_penalty += int(r[3])

    print("-" * 40)
    print(f"HARD CONSTRAINTS: {'PASSED' if is_feasible else 'FAILED'}")
    print(f"TOTAL PENALTY (OBJ): {total_penalty}")
    print("=" * 40)

if __name__ == "__main__":
    run_validation()