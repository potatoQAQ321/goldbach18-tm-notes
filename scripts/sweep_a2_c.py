import subprocess, time
from concurrent.futures import ThreadPoolExecutor

def run_a2(args):
    r, w10, w15, extra, cap, b0, b1_lo, b1_hi, b2_lo, b2_hi = args
    p = subprocess.run(
        ["/tmp/search_a2_c", str(r), str(w10), str(w15), str(extra), str(cap),
         str(b0), str(b0), str(b1_lo), str(b1_hi), str(b2_lo), str(b2_hi)],
        capture_output=True, text=True
    )
    return b0, b1_lo, b2_lo, p.stdout.strip()

def sweep_cfg(r, w10, w15, extra=0):
    tag = f"r{r}_w10_{w10}_w15_{w15}_ex{extra}"
    t0 = time.time()
    max_b0 = 52 if w10 < 0 else 60
    max_b1 = 56 if w10 < 0 else 64
    max_b2 = 60 if w10 < 0 else 68

    jobs0 = [(r, w10, w15, extra, 25_000_000, b0, 0, 999, 0, 999) for b0 in range(max_b0)]
    rem0 = []; exh0 = hits = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        for b0, _, _, out in ex.map(run_a2, jobs0):
            if "HIT!" in out:
                hits += 1
                open(f"/tmp/A2_HIT_{tag}_b{b0}.txt", "w").write(out)
                print(f"!!! HIT {tag} b0={b0}\n{out}", flush=True)
            elif "stopped" in out:
                rem0.append(b0)
            else:
                exh0 += 1
    print(f"[{tag} d0 cap=25M in {time.time()-t0:.1f}s] hits={hits} exh={exh0}/{max_b0} rem0={len(rem0)}", flush=True)
    if hits or not rem0:
        return hits

    t1 = time.time()
    jobs1 = [(r, w10, w15, extra, 30_000_000, b0, b1, b1, 0, 999) for b0 in rem0 for b1 in range(max_b1)]
    rem1 = []; exh1 = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        for b0, b1, _, out in ex.map(run_a2, jobs1):
            if "HIT!" in out:
                hits += 1
                open(f"/tmp/A2_HIT_{tag}_b{b0}_{b1}.txt", "w").write(out)
                print(f"!!! HIT {tag} b0={b0} b1={b1}\n{out}", flush=True)
            elif "stopped" in out:
                rem1.append((b0, b1))
            else:
                exh1 += 1
    print(f"[{tag} d1 cap=30M in {time.time()-t1:.1f}s] hits={hits} exh1={exh1}/{len(jobs1)} rem1={len(rem1)}", flush=True)
    if hits or not rem1:
        return hits

    t2 = time.time()
    jobs2 = [(r, w10, w15, extra, 35_000_000, b0, b1, b1, b2, b2) for (b0, b1) in rem1 for b2 in range(max_b2)]
    rem2 = []; exh2 = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        for b0, b1, b2, out in ex.map(run_a2, jobs2):
            if "HIT!" in out:
                hits += 1
                open(f"/tmp/A2_HIT_{tag}_b{b0}_{b1}_{b2}.txt", "w").write(out)
                print(f"!!! HIT {tag} b0={b0} b1={b1} b2={b2}\n{out}", flush=True)
            elif "stopped" in out:
                rem2.append((b0, b1, b2))
            else:
                exh2 += 1
    print(f"[{tag} d2 cap=35M in {time.time()-t2:.1f}s] hits={hits} exh2={exh2}/{len(jobs2)} rem2={len(rem2)}", flush=True)
    return hits

if __name__ == "__main__":
    configs = [
        (0, 1, 1, 0),
        (0, 0, 1, 0),
        (1, 1, 1, 0),
        (0, -1, -1, 0),
        (1, -1, -1, 0),
    ]
    for r, w10, w15, ex in configs:
        h = sweep_cfg(r, w10, w15, ex)
        if h:
            print(f"STOPPING ON HIT IN r={r} w10={w10} w15={w15}", flush=True)
            break
