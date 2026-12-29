#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>

#define TAPE_OFF 32
#define TAPE_LEN 64
#define N_WIT 6

typedef struct { int8_t w, d, ns; } Trans;

typedef struct {
    int p, q, target_p, target_q;
    int start_st, start_pos;
    uint64_t start_tape;
    uint64_t target_mask;
    int target_width;
    int target_ones;
    int max_steps;
} Witness;

static Trans base_T[18][2];
static int is_blank_state[18];
static int blank_states[8];
static int n_blank = 0;
static Witness wits[N_WIT];
static int entry_state = 14;
static uint64_t nodes = 0;
static uint64_t node_cap = 25000000ULL;
static int found = 0;
static int b0_lo = 0, b0_hi = 999, b1_lo = 0, b1_hi = 999, b2_lo = 0, b2_hi = 999;

static void init_a2(int r, int w10, int w15) {
    for (int s = 0; s < 18; s++)
        for (int b = 0; b < 2; b++)
            base_T[s][b] = (Trans){0, 0, -2};

    base_T[0][r]    = (Trans){1,  1, 0};  base_T[0][1-r]  = (Trans){0,  1, 10};
    base_T[1][0]    = (Trans){0, -1, 5};  base_T[1][1]    = (Trans){1,  1, 1};
    base_T[4][0]    = (Trans){0,  0, -1}; base_T[4][1]    = (Trans){1,  1, 1};
    base_T[5][0]    = (Trans){1,  1, 5};  base_T[5][1]    = (Trans){1, -1, 12};
    base_T[6][0]    = (Trans){1-r,-1,7};  base_T[6][1]    = (Trans){0, -1, 6};
    base_T[7][0]    = (Trans){r, -1, 8};  base_T[7][1]    = (Trans){r, -1, 7};
    base_T[8][0]    = (Trans){0,  1, 0};  base_T[8][1]    = (Trans){0,  1, 11};
    base_T[10][0]   = (Trans){0,  1, 13};
    base_T[11][r]   = (Trans){1,  1, 11}; base_T[11][1-r] = (Trans){0,  1, 5};
    base_T[12][0]   = (Trans){0,  1, 1};  base_T[12][1]   = (Trans){1, -1, 6};
    base_T[13][0]   = (Trans){1,  1, 13}; base_T[13][1]   = (Trans){1,  1, 4};
    base_T[14][1]   = (Trans){0,  1, 13};
    if (w10 >= 0) {
        base_T[10][1] = (Trans){(int8_t)w10, 1, 15};
        base_T[15][1] = (Trans){(int8_t)w15, 1, 16};
    }

    int referenced[18] = {0};
    referenced[entry_state] = 1;
    for (int s = 0; s < 18; s++)
        for (int b = 0; b < 2; b++)
            if (base_T[s][b].ns >= 0) referenced[base_T[s][b].ns] = 1;

    n_blank = 0;
    for (int s = 0; s < 18; s++) {
        if (!referenced[s] && base_T[s][0].ns == -2 && base_T[s][1].ns == -2) {
            is_blank_state[s] = 1;
            blank_states[n_blank++] = s;
        } else {
            is_blank_state[s] = 0;
        }
    }
}

static int is_prime(int n) {
    if (n < 2) return 0;
    for (int d = 2; d * d <= n; d++) if (n % d == 0) return 0;
    return 1;
}

static void init_wits(int extra) {
    int specs[N_WIT][3] = {
        {2, 2, 85},
        {4, 2, 115},
        {2, 4, 125},
        {4, 4, 145},
        {3, 2, 120},
        {6, 2, 165},
    };
    for (int wi = 0; wi < N_WIT; wi++) {
        int p = specs[wi][0], q = specs[wi][1];
        wits[wi].p = p; wits[wi].q = q;
        wits[wi].max_steps = specs[wi][2] + extra;
        if (is_prime(p) && is_prime(q)) {
            wits[wi].target_p = p + q; wits[wi].target_q = 2;
        } else {
            wits[wi].target_p = p - 1; wits[wi].target_q = q + 1;
        }
        uint64_t tape = 0;
        for (int i = 0; i <= p; i++) tape |= (1ULL << (TAPE_OFF + i));
        int b = p + 2;
        for (int i = b; i <= b + q; i++) tape |= (1ULL << (TAPE_OFF + i));

        // Pre-simulate fixed inner TR core until hitting FREE
        int st = entry_state, pos = 0, s0 = 0;
        while (s0 < 5000) {
            int bit = (tape >> (TAPE_OFF + pos)) & 1;
            Trans tr = base_T[st][bit];
            if (tr.ns == -2) break;
            if (tr.w) tape |= (1ULL << (TAPE_OFF + pos));
            else tape &= ~(1ULL << (TAPE_OFF + pos));
            pos += tr.d; st = tr.ns; s0++;
        }
        wits[wi].start_st = st; wits[wi].start_pos = pos; wits[wi].start_tape = tape;
        // Adjust remaining max_steps after pre-simulation!
        wits[wi].max_steps -= s0;
        if (wits[wi].max_steps < 30) wits[wi].max_steps = 30;

        uint64_t tm = 0;
        for (int i = 0; i <= wits[wi].target_p; i++) tm |= (1ULL << i);
        int tb = wits[wi].target_p + 2;
        for (int i = tb; i <= tb + wits[wi].target_q; i++) tm |= (1ULL << i);
        wits[wi].target_mask = tm;
        wits[wi].target_width = wits[wi].target_p + wits[wi].target_q + 3;
        wits[wi].target_ones = wits[wi].target_p + wits[wi].target_q + 2;
    }
}

typedef struct { int st, pos; uint64_t tape; } SimState;

static int run_wit(Trans T[18][2], int wi, SimState *ss, int *step_idx, int *out_st, int *out_bit) {
    int st = ss->st, pos = ss->pos;
    uint64_t tape = ss->tape;
    int msteps = wits[wi].max_steps;
    for (int s = *step_idx; s < msteps; s++) {
        if (s > 0 && st == entry_state) {
            int shift = TAPE_OFF + pos;
            if (shift >= 0 && shift + wits[wi].target_width <= TAPE_LEN) {
                if ((tape >> shift) == wits[wi].target_mask && (tape & ((1ULL << shift) - 1)) == 0)
                    return 1;
            }
        }
        int rem = msteps - s;
        int ones = __builtin_popcountll(tape);
        int diff = ones - wits[wi].target_ones;
        if (diff < 0) diff = -diff;
        if (diff > rem) return 0;

        int bit = (tape >> (TAPE_OFF + pos)) & 1;
        Trans tr = T[st][bit];
        if (tr.ns == -2) {
            ss->st = st; ss->pos = pos; ss->tape = tape;
            *step_idx = s; *out_st = st; *out_bit = bit;
            return -1;
        }
        if (tr.ns == -1) return 0;
        if (tr.w) tape |= (1ULL << (TAPE_OFF + pos));
        else tape &= ~(1ULL << (TAPE_OFF + pos));
        pos += tr.d;
        if (pos < -14 || pos > 22) return 0;
        st = tr.ns;
    }
    return 0;
}

static void dfs(Trans T[18][2], int wi, SimState ss, int step_idx, int blank_used_mask, int depth) {
    if (found || nodes >= node_cap) return;
    nodes++;

    int fst, fbit;
    SimState cur = ss;
    int cur_step = step_idx;
    int res = run_wit(T, wi, &cur, &cur_step, &fst, &fbit);
    if (res == 0) return;
    if (res == 1) {
        if (wi + 1 >= N_WIT) {
            found = 1;
            printf("HIT!\n");
            for (int q = 0; q < 18; q++)
                for (int b = 0; b < 2; b++)
                    if (base_T[q][b].ns == -2 && T[q][b].ns != -2)
                        printf("  T[%d,%d] = (%d, %d, %d)\n", q, b, T[q][b].w, T[q][b].d, T[q][b].ns);
            fflush(stdout);
            return;
        }
        SimState next_ss = {wits[wi+1].start_st, wits[wi+1].start_pos, wits[wi+1].start_tape};
        dfs(T, wi + 1, next_ss, 0, blank_used_mask, depth);
        return;
    }

    int first_unused_blank = -1;
    int new_mask = blank_used_mask;
    if (is_blank_state[fst])
        for (int i = 0; i < n_blank; i++) if (blank_states[i] == fst) new_mask |= (1 << i);
    for (int i = 0; i < n_blank; i++)
        if (!(new_mask & (1 << i))) { first_unused_blank = blank_states[i]; break; }

    int top_cnt = 0;
    for (int ns = 0; ns < 18; ns++) {
        if (is_blank_state[ns]) {
            int bi = -1;
            for (int i = 0; i < n_blank; i++) if (blank_states[i] == ns) { bi = i; break; }
            if (!(new_mask & (1 << bi)) && ns != first_unused_blank) continue;
        }
        int next_mask = new_mask;
        if (is_blank_state[ns])
            for (int i = 0; i < n_blank; i++) if (blank_states[i] == ns) next_mask |= (1 << i);
        for (int w = 0; w <= 1; w++) {
            for (int d = -1; d <= 1; d += 2) {
                if (depth == 0 && (top_cnt < b0_lo || top_cnt > b0_hi)) { top_cnt++; continue; }
                if (depth == 1 && (top_cnt < b1_lo || top_cnt > b1_hi)) { top_cnt++; continue; }
                if (depth == 2 && (top_cnt < b2_lo || top_cnt > b2_hi)) { top_cnt++; continue; }
                T[fst][fbit] = (Trans){(int8_t)w, (int8_t)d, (int8_t)ns};
                dfs(T, wi, cur, cur_step, next_mask, depth + 1);
                if (found || nodes >= node_cap) {
                    if ((depth == 0 || (depth == 1 && b1_lo == b1_hi) || (depth == 2 && b2_lo == b2_hi)) && !found)
                        printf("  [depth%d stopped at branch %d, nodes=%llu]\n", depth, top_cnt, (unsigned long long)nodes);
                    return;
                }
                top_cnt++;
            }
        }
    }
    if (depth == 0) printf("  [depth0 EXHAUSTED all %d branches!]\n", top_cnt);
    T[fst][fbit] = (Trans){0, 0, -2};
}

int main(int argc, char **argv) {
    int r = atoi(argv[1]), w10 = atoi(argv[2]), w15 = atoi(argv[3]), ex = atoi(argv[4]);
    node_cap = strtoull(argv[5], NULL, 10);
    if (argc >= 8) { b0_lo = atoi(argv[6]); b0_hi = atoi(argv[7]); }
    if (argc >= 10) { b1_lo = atoi(argv[8]); b1_hi = atoi(argv[9]); }
    if (argc >= 12) { b2_lo = atoi(argv[10]); b2_hi = atoi(argv[11]); }
    init_a2(r, w10, w15);
    init_wits(ex);
    Trans T[18][2];
    memcpy(T, base_T, sizeof(T));
    SimState s0 = {wits[0].start_st, wits[0].start_pos, wits[0].start_tape};
    dfs(T, 0, s0, 0, 0, 0);
    printf("DONE r=%d w10=%d w15=%d ex=%d found=%d nodes=%llu\n", r, w10, w15, ex, found, (unsigned long long)nodes);
    return 0;
}
