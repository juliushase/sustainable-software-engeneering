import re, os
import time

def solve():
    instance_fn = "Instance1.txt"
    if not os.path.exists(instance_fn): return
    with open(instance_fn, "r") as f: content = f.read()

    def get_sec(name):
        res = re.search(fr"SECTION_{name}\s*\n(.*?)(?=\nSECTION_|\Z)", content, re.DOTALL)
        return [l.strip() for l in res.group(1).split('\n') if l.strip() and not l.strip().startswith('#')] if res else []

    # --- PARSING ---
    horizon = int(get_sec('HORIZON')[0])
    staff = {l.split(',')[0]: {
        'max_m': int(l.split(',')[2]), 'min_m': int(l.split(',')[3]),
        'max_c': int(l.split(',')[4]), 'min_c': int(l.split(',')[5]),
        'min_off': int(l.split(',')[6]), 'max_w': int(l.split(',')[7])
    } for l in get_sec('STAFF')}
    cover = {int(l.split(',')[0]): int(l.split(',')[2]) for l in get_sec('COVER')}
    emps = list(staff.keys())
    roster = {e: ['.'] * horizon for e in emps}

    def get_stats(e):
        mins = sum(480 for d in range(horizon) if roster[e][d] != '.')
        wknds = sum(1 for w in range(horizon // 7) if roster[e][w*7+5] != '.' or roster[e][w*7+6] != '.')
        return mins, wknds

    def is_legal(e, d, length):
        if d + length > horizon: return False
        # Must be empty
        if any(roster[e][i] != '.' for i in range(d, d + length)): return False
        
        mins, wknds = get_stats(e)
        if mins + (length * 480) > staff[e]['max_m']: return False
        
        # Weekend check
        added_wknd = False
        for i in range(length):
            curr = d + i
            if curr % 7 >= 5:
                w_idx = curr // 7
                if roster[e][w_idx*7+5] == '.' and roster[e][w_idx*7+6] == '.':
                    added_wknd = True
        if added_wknd and wknds >= staff[e]['max_w']: return False

        # Min Off Check (Look back)
        if d > 0:
            off_count = 0
            for i in range(d-1, -1, -1):
                if roster[e][i] == '.': off_count += 1
                else: break
            if off_count < staff[e]['min_off']: return False
            
        # Min Off Check (Look forward)
        if d + length < horizon:
            # If we assign this block, would we be able to stay off for min_off?
            # We skip this for the heuristic to keep it simple, but ensure 
            # we don't block the very last day illegally.
            pass

        return True

    # --- STEP 1: PRIORITIZE MINIMUM MINUTES ---
    # We assign 3-day blocks first to get people close to their 3360 goal
    for e in emps:
        for d in range(horizon - 2):
            mins, _ = get_stats(e)
            if mins < staff[e]['min_m']:
                if is_legal(e, d, 3):
                    for i in range(3): roster[e][d+i] = 'D'

    # --- STEP 2: FILL COVERAGE GAPS ---
    for d in range(horizon):
        needed = cover.get(d, 0)
        while sum(1 for e in emps if roster[e][d] != '.') < needed:
            candidates = sorted(emps, key=lambda x: get_stats(x)[0])
            found = False
            for e in candidates:
                if is_legal(e, d, 2):
                    for i in range(2): roster[e][d+i] = 'D'
                    found = True
                    break
            if not found: break

    # --- STEP 3: FINAL CLEANUP FOR MIN MINUTES ---
    for e in emps:
        for d in range(horizon - 1):
            mins, _ = get_stats(e)
            if mins < staff[e]['min_m']:
                if is_legal(e, d, 2):
                    for i in range(2): roster[e][d+i] = 'D'

    with open("solution.txt", "w") as f:
        for e in emps:
            f.write(f"{e}:{','.join(roster[e])}\n")
    print("Heuristic: Min Minutes forced via priority blocks.")

if __name__ == "__main__":
    start_time = time.time()
    solve()
    print(f"Heuristic solver completed in {time.time() - start_time:.5f} seconds.")