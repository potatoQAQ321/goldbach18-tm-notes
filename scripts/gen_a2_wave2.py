import sys
sys.path.insert(0, "/tmp")
from gen_wave_n8 import build_cnf
from gen_wave_k import pair_t, pair_ones

def make_a2(w10=1, w15=0, fix_16_0=False):
    T = {
        (0, 0): (1, 1, 0), (0, 1): (0, 1, 10),
        (1, 0): (0, -1, 5), (1, 1): (1, 1, 1),
        (4, 0): None, (4, 1): (1, 1, 1),
        (5, 0): (1, 1, 5), (5, 1): (1, -1, 12),
        (6, 0): (1, -1, 7), (6, 1): (0, -1, 6),
        (7, 0): (0, -1, 8), (7, 1): (0, -1, 7),
        (8, 0): (0, 1, 0), (8, 1): (0, 1, 11),
        (10, 0): (0, 1, 13), (10, 1): (w10, 1, 15),
        (11, 0): (1, 1, 11), (11, 1): (0, 1, 5),
        (12, 0): (0, 1, 1), (12, 1): (1, -1, 6),
        (13, 0): (1, 1, 13), (13, 1): (1, 1, 4),
        (14, 1): (0, 1, 13),
        (15, 1): (w15, 1, 16),
    }
    if fix_16_0:
        T[(16, 0)] = (0, 1, 14)
    return T

traces = [
    (14, pair_ones(2, 2), 0, -6, 14, 130, pair_t(14, 4, 2), 18, True),
    (14, pair_ones(3, 2), 0, -6, 15, 165, pair_t(14, 5, 2), 45, True),
    (14, pair_ones(4, 2), 0, -6, 15, 160, pair_t(14, 3, 3), 45, True),
    (14, pair_ones(2, 4), 0, -6, 16, 170, pair_t(14, 1, 5), 45, True),
    (14, pair_ones(4, 4), 0, -8, 18, 190, pair_t(14, 3, 5), 45, True),
]

def sym_11(cnf, cw, cr, cns):
    # Blank states {2, 3, 9, 17} are isomorphic before any transition uses them.
    for s in [3, 9, 17]:
        cnf.append([-cns[(16, 0)][s]])

def sym_10(cnf, cw, cr, cns):
    # (16,0) is fixed to 14; {2, 3, 9, 17} are isomorphic before first use at (16,1).
    for s in [3, 9, 17]:
        cnf.append([-cns[(16, 1)][s]])

build_cnf("a2_w10_ex45", 18, make_a2(1, 0, False), traces, extra_fn=sym_11)
build_cnf("a2_w00_ex45", 18, make_a2(0, 0, False), traces, extra_fn=sym_11)
build_cnf("a2_w10_160_f10", 18, make_a2(1, 0, True), traces, extra_fn=sym_10)
build_cnf("a2_w00_160_f10", 18, make_a2(0, 0, True), traces, extra_fn=sym_10)
