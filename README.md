# Erdős Problem #852 — explicit verified prime witnesses for $k = 38 \dots 45$ pairwise-distinct consecutive prime gaps

> **Scope, up front.** This is a **partial computational result** providing **upper bounds on first occurrences only**. Erdős Problem
> [#852](https://www.erdosproblems.com/852) is **open** and asks to estimate $h(x)$, the
> maximal $k$ such that for some $n < x$ the consecutive prime gaps
> $d_n, d_{n+1}, \dots, d_{n+k-1}$ ($d_i = p_{i+1} - p_i$) are pairwise distinct — in particular
> whether $h(x) > (\log x)^c$ for some $c > 0$ and whether $h(x) = o(\log x)$. Nothing here settles
> either asymptotic question.
>
> **Important record & first-occurrence caveats:**
> 1. **Upper bounds on first occurrences only:** Our five starting primes near $3.3 \times 10^{24}$ (producing exact run lengths $38, 40, 41, 44, 45$, i.e. up to <!-- const:STEPS_PAST_37 -->8<!-- /const --> steps past the archived $k = 37$ baseline in `results/witnesses.json`, up to $k =$ <!-- const:MAX_K -->45<!-- /const -->) establish **upper bounds on first-occurrence primes $s(k) \le p_0$ only** (and $h(p_0) \ge k$). We do **not** claim minimality of any starting prime.
> 2. **Prime-gap record table check ($k = 38, 39$ already superseded; $k = 45$ not claimed longest known):** Checking the public prime-gap tables for distinct consecutive gaps — OEIS [A079007](https://oeis.org/A079007) (through $k = 30$), [A078515](https://oeis.org/A078515), [A079889](https://oeis.org/A079889), [A053597](https://oeis.org/A053597), and Carlos Rivera's *Prime Puzzles* [Puzzle 11](https://www.primepuzzles.net/puzzles/puzz_011.htm) (note that Thomas Nicely's prime-gap tables and PrimePages primarily track maximal single prime gaps rather than runs of distinct consecutive gaps) — shows that **Gennady Gusev** (Dec 25, 2026 update to Puzzle 11, searching up to $2 \times 10^{14}$) already found far smaller starts for $k = 37$ (`28,361,792,807,669`), **$k = 38$ (`108,176,797,453,609`)**, and **$k = 39$ (`146,333,271,170,519`)**, superseding our $3.3 \times 10^{24}$ upper bounds for $k = 38$ and $k = 39$ by ten orders of magnitude. Because private or unindexed searches beyond $2 \times 10^{14}$ may also exist, we do **not** claim $k = 45$ is the longest known run; we report it strictly as a deterministically verified explicit witness giving an upper bound on $s(45)$ (and $s(40), \dots, s(44)$).

## Main result

**Theorem (explicit deterministically verified witness for $k = 45$).** Starting at the prime

$$p_0 \;=\; \text{<!-- const:BEST_START_K45 -->3300000000000003230789153<!-- /const -->} \;<\; 3.317 \times 10^{24},$$

the next <!-- const:MAX_K -->45<!-- /const --> consecutive prime gaps (spanning 46 consecutive primes
from $p_0$ to $p_{45} = \text{<!-- const:BEST_END_MAX_K -->3300000000000003230792761<!-- /const -->}$, total span
<!-- const:BEST_SPAN_MAX_K -->3608<!-- /const -->) are **pairwise distinct**:

```text
170, 70, 216, 158, 34, 12, 56, 148, 222, 200, 184, 108, 120, 78, 24,
 80, 10,  54,  74, 132, 66, 28,  84,  60,  62, 100,   6,  98,  4, 90,
 20, 40,  42,  44,  96, 64, 126,  86,  18, 102,  72,  58,   2, 76, 14
```

while the following gap $p_{46} - p_{45} = \text{<!-- const:BEST_STOP_GAP_MAX_K -->58<!-- /const -->}$
repeats an earlier gap in the run.

Every prime $p_0, \dots, p_{46}$ and every composite integer strictly between them lies below
Sorenson & Webster's (2017) proven deterministic 12-base Miller–Rabin threshold
$3{,}317{,}044{,}064{,}679{,}887{,}385{,}961{,}981 \approx 3.317 \times 10^{24}$, so primality of
all 47 primes and compositeness of every intervening integer are **100% mathematically deterministic**
(zero probabilistic assumptions).

Consequently, $s(k) \le p_0$ and $h(p_0) \ge k$ for all $38 \le k \le 45$ (since $\pi(p_0) < p_0$).

### Verified explicit witnesses ($k = 38 \dots 45$; upper bounds on first occurrences only)

| $k$ | Verified starting prime $p_0$ in this archive | Exact run length from $p_0$ | Notes (upper bound on $s(k)$ only) |
|---|---|---|---|
| 38 | `<!-- const:BEST_START_K38 -->3300000000000000063181307<!-- /const -->` | 38 | Superseded as an upper bound by Gusev (Puzzle 11, Dec 25, 2026): `108,176,797,453,609` |
| 39 | `<!-- const:BEST_START_K39 -->3300000000000000203481101<!-- /const -->` | 40 | Superseded as an upper bound by Gusev (Puzzle 11, Dec 25, 2026): `146,333,271,170,519` |
| 40 | `<!-- const:BEST_START_K40 -->3300000000000000203481101<!-- /const -->` | 40 | Upper bound on $s(40)$ only |
| 41 | `<!-- const:BEST_START_K41 -->3300000000000002255089123<!-- /const -->` | 41 | Upper bound on $s(41)$ only |
| 42–44 | `<!-- const:BEST_START_K44 -->3300000000000002449533629<!-- /const -->` | 44 | Upper bound on $s(42), s(43), s(44)$ only |
| **45** | **`<!-- const:BEST_START_K45 -->3300000000000003230789153<!-- /const -->`** | **45** | **Deterministically verified witness (upper bound on $s(45)$ only; not claimed longest known)** |

(All <!-- const:NEW_WITNESS_COUNT -->10<!-- /const --> archived runs of length $\ge 38$ near $3.3 \times 10^{24}$ are stored in `results/witnesses.json` with their complete gap lists, end primes, and stopping gaps.)

## Baseline reproduced & dual independent verification

* **Baseline ($k = 1 \dots 37$):** <!-- const:BASELINE_COUNT -->33<!-- /const --> baseline prime
  starts — covering OEIS A079007 ($k \le 30$), Toledo ($k = 31$), Gusev / Rivera Puzzle 11
  ($k = 32 \dots 36$), and all three runs of length $k = 37$ below $4 \times 10^{13}$ certified by
  Bitmatico (Dec 2026: `28361792807669`, `28477700982223`, `36150145231951`) — are stored in
  `results/witnesses.json` and independently re-verified from scratch.
* **Dual independent verification:** witnesses were discovered by `hunt_852.c` (128-bit C
  segmented sieve + OpenMP sliding window) and are independently verified from scratch in pure
  Python (`verify.py`), walking every consecutive prime via `next_prime` with deterministic
  12-base Miller–Rabin (ignoring the archived gap lists and checking exact equality, distinctness,
  and stopping-gap repetition).

SHA-256 of `results/witnesses.json`: `<!-- const:WITNESSES_SHA256 -->c21e00dfde169e8343d449357367cd65932ca36948e0ff35f58de27a45cc5d36<!-- /const -->`.

## Verify

Python 3.9+ standard library only (< 1 s):

```sh
./verify.sh                     # full verification + 6-case planted-fault self-test
python3 verify.py               # check digest, all baselines (k<=37), all new witnesses (k=38..45)
python3 verify.py --self-test   # 6 planted faults rejected (exit 10 + VIOLATION:), control CONTROL_OK
```

## Prior work and credits

* **Gennady Gusev** (Carlos Rivera's *Prime Puzzles*, [Puzzle 11](https://www.primepuzzles.net/puzzles/puzz_011.htm)): first starts for $k = 21 \dots 36$ (2001, `s(36) = 1,625,800,359,439`; see also `basvandorst/praime`), plus a **Dec 25, 2026 update** searching to $2 \times 10^{14}$ giving exact first starts for $k = 37$ (`28,361,792,807,669`), **$k = 38$ (`108,176,797,453,609`)**, and **$k = 39$ (`146,333,271,170,519`)**.
* **Bitmatico** (erdosproblemaday.com submission `3ungmb`, 2026-12-24; Zenodo `25594310`): exhaustive scan to $4 \times 10^{13}$, certifying $s(37) = 28{,}361{,}792{,}807{,}669$ (three starts of length 37, none of length 38).
* **Carlos Toledo** (`carlostoledo1891/cert-machine`): $k = 31$ (`263,552,821,783`) and OEIS [A079007](https://oeis.org/A079007) ($k \le 30$, last `196,948,778,371`, extended by Don Reble and Donovan Johnson).
* **OEIS & prime-gap tables:** OEIS [A053597](https://oeis.org/A053597), [A078515](https://oeis.org/A078515), [A079007](https://oeis.org/A079007), [A079889](https://oeis.org/A079889), [A001223](https://oeis.org/A001223). (Thomas Nicely's prime-gap tables and PrimePages primarily catalog maximal single prime gaps rather than runs of pairwise-distinct consecutive gaps.)

## Licence

MIT (see `LICENCE`).
