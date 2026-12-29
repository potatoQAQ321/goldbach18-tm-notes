import sys
sys.path.insert(0, "/tmp")
from gen_wave_n8 import build_cnf
from gen_wave_k import pair_t, out_t, pair_ones

def make_tr_core(r=0, with_10_15=False, w10=1, w15=1):
    # Only the 23 cells of TR.round + TR.miss + TR.entry + (4,0)=None
    # UNLOCKS (2,0), (2,1), (3,0), (3,1), (10,1) -> 13-14 free cells!
    T = {
        (0, r): (1, 1, 0), (0, 1-r): (0, 1, 10),
        (1, 0): (0, -1, 5), (1, 1): (1, 1, 1),
        (4, 0): None, (4, 1): (1, 1, 1),
        (5, 0): (1, 1, 5), (5, 1): (1, -1, 12),
        (6, 0): (1-r, -1, 7), (6, 1): (0, -1, 6),
        (7, 0): (r, -1, 8), (7, 1): (r, -1, 7),
        (8, 0): (0, 1, 0), (8, 1): (0, 1, 11),
        (10, 0): (0, 1, 13),
        (11, r): (1, 1, 11), (11, 1-r): (0, 1, 5),
        (12, 0): (0, 1, 1), (12, 1): (1, -1, 6),
        (13, 0): (1, 1, 13), (13, 1): (1, 1, 4),
        (14, 1): (0, 1, 13),
    }
    if with_10_15:
        T[(10, 1)] = (w10, 1, 15)
        T[(15, 1)] = (w15, 1, 16)
    return T

# Simulate TR.round + TR.entry on (p, q) until hitting (10, 1) (where (10,1) is free!)
def sim_to_10_1(fixed, p, q):
    tape = set(range(0, p+1)) | set(range(p+2, p+2+q+1))
    st, pos = 14, 0
    for step in range(5000):
        b = 1 if pos in tape else 0
        if (st, b) not in fixed:
            return st, pos, tape, step
        w, d, ns = fixed[(st, b)]
        if w: tape.add(pos)
        else: tape.discard(pos)
        pos += d; st = ns
    raise RuntimeError("Loop")

# Note: for (2,2), (3,2), (4,2), (6,2), starting straight from (10, y+1, after) saves 10..90 steps!
# For (2,4) and (4,4), full trace from (14,0) or from (10, y+1) — wait: for (2,4) p=2 tests p then controller tests q=4!
# So we start (2,2) from (10, y+1) ONLY IF we don't also need p=2->q=2 dispatch!
# Actually, (2,2) MUST run p=2->q=2 dispatch AND (10,1) on q=2, so start ALL pairRules traces from (14, 0) OR start p=2 from (10,1) (first hit)!
# Wait: for p=2, (14,0) reaches (10,1) in ONLY 10 steps! So starting from (14,0) only adds 10 steps for (2,2) and 38 steps for (4,2)!
traces_a2 = [
    (14, pair_ones(2, 2), 0, -5, 12, 85,  pair_t(14, 4, 2), 18, True),
    (14, pair_ones(3, 2), 0, -6, 13, 120, pair_t(14, 5, 2), 45, True),
    (14, pair_ones(4, 2), 0, -6, 13, 115, pair_t(14, 3, 3), 45, True),
    (14, pair_ones(2, 4), 0, -6, 14, 125, pair_t(14, 1, 5), 45, True),
    (14, pair_ones(4, 4), 0, -8, 16, 145, pair_t(14, 3, 5), 45, True),
]
# B(1,2) & B(1,3) ALREADY halt in 2 steps via (14,1)->(13,1)->(4,0)=None!

# 1. a2_c_r0_nb: w10=1, w15=1 (non-destructive 10(1)->15->16!)
build_cnf("a2_c_r0_nb", 18, make_tr_core(0, True, 1, 1), traces_a2,
          extra_fn=lambda cnf, cw, cr, cns: [cnf.append([-cns[(16, 0)][s]]) for s in [3, 9, 17]])

# 2. a2_c_r0_boot: same + Boot from free state in {2,3,9,14,15,16,17}
build_cnf("a2_c_r0_boot", 18, make_tr_core(0, True, 1, 1), traces_a2,
          boot_cands=[2, 3, 9, 14, 15, 16, 17],
          boot_spec=(0, set(), 0, -10, 12, 70, pair_t(14, 2, 2), None, False),
          extra_fn=lambda cnf, cw, cr, cns: [cnf.append([-cns[(16, 0)][s]]) for s in [3, 9, 17]])

# 3. a2_f13_r0: 13 free cells (10(1) FREE, 2,3,9,15,16,17 FREE), NO Boot
build_cnf("a2_f13_r0", 18, make_tr_core(0, False), traces_a2,
          extra_fn=lambda cnf, cw, cr, cns: [cnf.append([-cns[(10, 1)][s]]) for s in [3, 9, 15, 16, 17]])

# 4. a2_f13_r1: r=1, 13 free cells, NO Boot
build_cnf("a2_f13_r1", 18, make_tr_core(1, False), traces_a2,
          extra_fn=lambda cnf, cw, cr, cns: [cnf.append([-cns[(10, 1)][s]]) for s in [3, 9, 15, 16, 17]])
