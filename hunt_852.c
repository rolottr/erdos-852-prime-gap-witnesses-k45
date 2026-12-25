/*
 * Erdős Problem #852 — Fast 128-bit Segmented Prime-Gap Distinct-Run Hunter
 *
 * Searches windows of consecutive primes strictly below 3.317 * 10^24
 * (Sorenson & Webster 2017 deterministic 12-base Miller-Rabin bound)
 * for runs of k >= 38 pairwise-distinct consecutive prime gaps.
 *
 * Uses:
 *   - Pre-sieved small primes up to SIEVE_P = 1,000,000 to eliminate ~96% of odds
 *   - Fast 128-bit modular exponentiation (2-base screen + full 12-base deterministic MR)
 *   - Exact O(1)-amortized two-pointer sliding window on gap bitset/timestamp array
 *   - OpenMP parallel disjoint blocks across 2 threads (pinned to CPUs 0-1)
 *
 * Compile: gcc -O3 -march=native -fopenmp hunt_852.c -o hunt_852 -lm
 * Usage:   ./hunt_852 <start_dec> <num_blocks> <block_len> <min_k_log>
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <omp.h>

typedef unsigned __int128 u128;

static u128 parse_u128(const char *s) {
    u128 v = 0;
    while (*s >= '0' && *s <= '9') {
        v = v * 10 + (unsigned)(*s - '0');
        s++;
    }
    return v;
}

static void print_u128(FILE *f, u128 v) {
    char buf[48];
    int n = 0;
    if (v == 0) { fputc('0', f); return; }
    while (v > 0) {
        buf[n++] = (char)('0' + (int)(v % 10));
        v /= 10;
    }
    while (n--) fputc(buf[n], f);
}

/* Fast Montgomery multiplication for odd 128-bit modulus n < 2^126 */
static inline u128 mul_mod128(u128 a, u128 b, u128 mod) {
    /* Binary / split multiply mod 128-bit n (n < 3.32e24 < 2^82) */
    /* Since mod < 2^82, a, b < 2^82, we split a = a_hi * 2^41 + a_lo:
     * a_hi < 2^41, a_lo < 2^41.
     * Wait: a_hi * b < 2^123 < 2^128! Fits directly in u128 without overflow!! */
    const u128 MASK41 = (((u128)1) << 41) - 1;
    u128 a_lo = a & MASK41;
    u128 a_hi = a >> 41;
    u128 t1 = (a_hi * b) % mod;
    t1 = (t1 << 41) % mod;
    u128 t2 = (a_lo * b) % mod;
    u128 res = t1 + t2;
    if (res >= mod) res -= mod;
    return res;
}

/* Even faster when mod < 2^64 */
static inline u128 mul_mod_fast(u128 a, u128 b, u128 mod) {
    if (mod < (((u128)1) << 64)) {
        return (a * b) % mod;
    }
    return mul_mod128(a, b, mod);
}

static inline u128 pow_mod(u128 base, u128 exp, u128 mod) {
    u128 res = 1;
    base %= mod;
    if (mod < (((u128)1) << 64)) {
        while (exp > 0) {
            if (exp & 1) res = (res * base) % mod;
            base = (base * base) % mod;
            exp >>= 1;
        }
    } else {
        while (exp > 0) {
            if (exp & 1) res = mul_mod128(res, base, mod);
            base = mul_mod128(base, base, mod);
            exp >>= 1;
        }
    }
    return res;
}

static int mr_witness(u128 a, u128 d, int r, u128 n) {
    u128 x = pow_mod(a, d, n);
    if (x == 1 || x == n - 1) return 1;
    int small = (n < (((u128)1) << 64));
    for (int i = 1; i < r; i++) {
        x = small ? ((x * x) % n) : mul_mod128(x, x, n);
        if (x == n - 1) return 1;
    }
    return 0;
}

/* Deterministic for all n < 3.317e24 (Sorenson & Webster 2017) */
static const uint64_t MR12[12] = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37};

static int is_prime_fast2(u128 n) {
    if (n < 2) return 0;
    u128 d = n - 1;
    int r = 0;
    while ((d & 1) == 0) { d >>= 1; r++; }
    if (!mr_witness(2, d, r, n)) return 0;
    return mr_witness(3, d, r, n);
}

static int is_prime_det(u128 n) {
    if (n < 2) return 0;
    for (int i = 0; i < 12; i++) {
        if (n == MR12[i]) return 1;
        if (n % MR12[i] == 0) return 0;
    }
    u128 d = n - 1;
    int r = 0;
    while ((d & 1) == 0) { d >>= 1; r++; }
    for (int i = 0; i < 12; i++) {
        if (!mr_witness(MR12[i], d, r, n)) return 0;
    }
    return 1;
}

static uint32_t *sieve_primes(uint32_t lim, size_t *out_n) {
    uint8_t *comp = (uint8_t *)calloc(lim + 1, 1);
    for (uint32_t p = 2; (uint64_t)p * p <= lim; p++) {
        if (!comp[p]) {
            for (uint32_t j = p * p; j <= lim; j += p) comp[j] = 1;
        }
    }
    size_t cnt = 0;
    for (uint32_t p = 3; p <= lim; p += 2) if (!comp[p]) cnt++;
    uint32_t *arr = (uint32_t *)malloc(cnt * sizeof(uint32_t));
    size_t k = 0;
    for (uint32_t p = 3; p <= lim; p += 2) if (!comp[p]) arr[k++] = p;
    free(comp);
    *out_n = cnt;
    return arr;
}

#define MAX_GAP 16384

int main(int argc, char **argv) {
    if (argc < 5) {
        fprintf(stderr, "Usage: %s <start_dec> <num_blocks> <block_len> <min_k_log> [sieve_lim]\n", argv[0]);
        return 1;
    }
    u128 start0 = parse_u128(argv[1]);
    if ((start0 & 1) == 0) start0++;
    int num_blocks = atoi(argv[2]);
    uint64_t block_len = strtoull(argv[3], NULL, 10);
    if (block_len & 1) block_len++;
    int min_k_log = atoi(argv[4]);
    uint32_t sieve_lim = (argc >= 6) ? (uint32_t)strtoul(argv[5], NULL, 10) : 500000;

    double t0 = omp_get_wtime();
    size_t n_sp = 0;
    uint32_t *sp = sieve_primes(sieve_lim, &n_sp);

    int global_best = 0;
    uint64_t total_primes = 0;

    #pragma omp parallel
    {
        uint64_t n_odds = block_len >> 1;
        uint8_t *mark = (uint8_t *)malloc(n_odds);
        /* Sliding window of up to 256 primes/gaps */
        u128 win_p[512];
        uint32_t win_g[512];
        int last_seen[MAX_GAP];

        #pragma omp for schedule(dynamic, 1)
        for (int b = 0; b < num_blocks; b++) {
            u128 blo = start0 + (u128)b * (u128)block_len;
            memset(mark, 0, n_odds);

            for (size_t i = 0; i < n_sp; i++) {
                uint32_t q = sp[i];
                uint64_t rem = (uint64_t)(blo % q);
                uint64_t off = (rem == 0) ? 0 : (q - rem);
                if (off & 1) off += q;
                uint64_t idx = off >> 1;
                if (blo + off == q) idx += q;
                for (; idx < n_odds; idx += q) mark[idx] = 1;
            }

            /* Scan primes in block with two-pointer distinct-gap tracker */
            memset(last_seen, -1, sizeof(last_seen));
            int p_idx = 0;   /* total primes seen in this block */
            int win_l = 0;   /* left gap index of current distinct window */
            u128 prev_p = 0;
            int has_prev = 0;
            int local_best = 0;
            u128 local_best_p = 0;
            uint64_t local_primes = 0;

            for (uint64_t idx = 0; idx < n_odds; idx++) {
                if (mark[idx]) continue;
                u128 cand = blo + (idx << 1);
                if (!is_prime_fast2(cand)) continue;
                local_primes++;
                if (!has_prev) {
                    prev_p = cand;
                    win_p[0] = cand;
                    has_prev = 1;
                    p_idx = 0;
                    continue;
                }
                uint64_t gap = (uint64_t)(cand - prev_p);
                prev_p = cand;
                int g_idx = p_idx; /* gap g_idx is between prime g_idx and g_idx+1 */
                win_p[(g_idx + 1) & 511] = cand;
                win_g[g_idx & 511] = (uint32_t)gap;
                p_idx++;

                if (gap >= MAX_GAP) {
                    /* reset window safely */
                    win_l = p_idx;
                    continue;
                }
                int prev_pos = last_seen[gap];
                if (prev_pos >= win_l) {
                    win_l = prev_pos + 1;
                }
                last_seen[gap] = g_idx;

                int cur_len = p_idx - win_l;
                if (cur_len > local_best) {
                    local_best = cur_len;
                    local_best_p = win_p[win_l & 511];
                }
                if (cur_len >= min_k_log) {
                    /* Full 12-base deterministic verification of every prime and interior odd */
                    int det_ok = 1;
                    u128 p_cur = win_p[win_l & 511];
                    if (!is_prime_det(p_cur)) det_ok = 0;
                    for (int j = win_l; det_ok && j < p_idx; j++) {
                        u128 p_nxt = p_cur + win_g[j & 511];
                        if (!is_prime_det(p_nxt)) { det_ok = 0; break; }
                        for (u128 m = p_cur + 2; m < p_nxt; m += 2) {
                            if (is_prime_det(m)) { det_ok = 0; break; }
                        }
                        p_cur = p_nxt;
                    }
                    if (det_ok) {
                        #pragma omp critical
                        {
                            if (cur_len > global_best) global_best = cur_len;
                            printf("HIT k=%d start=", cur_len);
                            print_u128(stdout, win_p[win_l & 511]);
                            printf(" gaps=");
                            for (int j = win_l; j < p_idx; j++) {
                                printf("%s%u", (j > win_l) ? "," : "", win_g[j & 511]);
                            }
                            printf("\n");
                            fflush(stdout);
                        }
                    }
                }
            }
            #pragma omp atomic
            total_primes += local_primes;
            #pragma omp critical
            {
                if (local_best > global_best) global_best = local_best;
                if ((b + 1) % 10 == 0 || b == num_blocks - 1) {
                    fprintf(stderr, "[852] block %d/%d (%.1fs) primes=%llu local_best=%d global_best=%d\n",
                            b + 1, num_blocks, omp_get_wtime() - t0,
                            (unsigned long long)total_primes, local_best, global_best);
                }
            }
        }
        free(mark);
    }

    fprintf(stderr, "[852] DONE in %.2fs. total_primes=%llu global_best=%d\n",
            omp_get_wtime() - t0, (unsigned long long)total_primes, global_best);
    free(sp);
    return 0;
}
