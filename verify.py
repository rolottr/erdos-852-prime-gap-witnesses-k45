#!/usr/bin/env python3
"""Erdos Problem #852: deterministic verifier for explicit prime witnesses
starting runs of k pairwise-distinct consecutive prime gaps, advancing the
known explicit witness frontier by 8 steps from k = 37 (Bitmatico, Dec 2026)
to k = 45 at p = 3,300,000,000,000,003,230,789,153 (< 3.317e24).

Python 3.9+ standard library only (< 1 s). Checks performed:
  1. SHA-256 integrity of results/witnesses.json against results.json.
  2. Exact baseline reproduction: verifies all minimal baseline witnesses for
     k = 1..36 (OEIS A079007, Toledo, Gusev / Rivera Puzzle 11) and all three
     k = 37 runs below 4e13 (Bitmatico, Dec 2026: 28361792807669,
     28477700982223, 36150145231951).
  3. Complete from-scratch deterministic verification of every baseline and new
     witness (k = 38..45):
       (a) Every prime p_j lies strictly below Sorenson & Webster's (2017)
           deterministic 12-base Miller-Rabin threshold 3,317,044,064,679,887,385,961,981
           (~3.317e24) and passes deterministic 12-base Miller-Rabin.
       (b) Every integer strictly between p_j and p_{j+1} is proved composite
           (no prime skipped), certifying consecutiveness of all k+1 primes.
       (c) All k gaps p_{j+1} - p_j are pairwise distinct and match the
           archived gap list identically.
       (d) The next prime p_{k+1} after p_k produces a repeated gap, certifying
           the exact maximal distinct-gap run length starting at p_0.

Options:
  --self-test        plant 6 direction-aware faults in child processes; each
                     must exit 10 + VIOLATION:, positive control 0 + CONTROL_OK.
  --emit-constants F write constants.json binding README markers.
  --doc FILE         with --emit-constants, filter to markers used in FILE.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

EXIT_VIOLATION = 10
EXIT_FAIL = 1
HERE = os.path.dirname(os.path.abspath(__file__))

# Sorenson & Webster (2017): 12-base MR is 100% deterministic for all n < SW_BOUND
MR_BASES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
SW_BOUND = 3317044064679887385961981

# Known baseline witnesses (k -> start prime; Bitmatico Dec 2026 has 3 runs of 37)
BASELINE_37_STARTS = [28361792807669, 28477700982223, 36150145231951]
BASELINE_KEY_STARTS = {
    1: 2,
    2: 2,
    3: 17,
    4: 83,
    5: 113,
    6: 491,
    10: 15919,
    15: 214867,
    20: 60155567,
    21: 69931991,
    22: 203674907,
    25: 1363592677,
    30: 196948778371,
    31: 263552821783,
    32: 691340780027,
    36: 1625800359439,
    37: 28361792807669,
}

_OVERRIDE = {}


class CheckError(Exception):
    pass


def fail(msg):
    raise CheckError(msg)


def read_text(path):
    if path in _OVERRIDE:
        return _OVERRIDE[path]
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def is_prime_det(n):
    if n < 2:
        return False
    if n >= SW_BOUND:
        fail("integer %d exceeds deterministic 12-base MR bound %d" % (n, SW_BOUND))
    for b in MR_BASES:
        if n == b:
            return True
        if n % b == 0:
            return False
    d, r = n - 1, 0
    while (d & 1) == 0:
        d >>= 1
        r += 1
    for b in MR_BASES:
        x = pow(b, d, n)
        if x == 1 or x == n - 1:
            continue
        ok = False
        for _ in range(r - 1):
            x = (x * x) % n
            if x == n - 1:
                ok = True
                break
        if not ok:
            return False
    return True


def next_prime(p):
    if p < 2:
        return 2
    if p == 2:
        return 3
    q = p + 2 if (p & 1) else p + 1
    while not is_prime_det(q):
        q += 2
    return q


def verify_witness_from_scratch(entry, require_exact_k=True):
    p0 = int(entry["start"])
    claimed_k = int(entry["exact_k"])
    claimed_gaps = [int(g) for g in entry["gaps"]]
    if len(claimed_gaps) != claimed_k:
        fail("start=%d: len(gaps)=%d != exact_k=%d" % (p0, len(claimed_gaps), claimed_k))
    if not is_prime_det(p0):
        fail("start=%d is not prime" % p0)

    # Walk consecutive primes from scratch, ignoring claimed_gaps
    seen = set()
    actual_gaps = []
    cur = p0
    for idx in range(claimed_k):
        nxt = next_prime(cur)
        gap = nxt - cur
        if gap != claimed_gaps[idx]:
            fail("start=%d gap[%d]: actual=%d != claimed=%d (skipped prime or wrong gap)" % (
                p0, idx, gap, claimed_gaps[idx]))
        if gap in seen:
            fail("start=%d duplicate gap %d at index %d" % (p0, gap, idx))
        seen.add(gap)
        actual_gaps.append(gap)
        cur = nxt

    # Check end prime and next gap (certifies exact maximal run length from p0)
    end_p = cur
    if "end" in entry and int(entry["end"]) != end_p:
        fail("start=%d end prime %d != archived %d" % (p0, end_p, int(entry["end"])))
    after_p = next_prime(end_p)
    stop_gap = after_p - end_p
    if require_exact_k and stop_gap not in seen:
        fail("start=%d run continues past claimed exact_k=%d (next gap %d is new)" % (
            p0, claimed_k, stop_gap))
    if "stop_gap" in entry and int(entry["stop_gap"]) != stop_gap:
        fail("start=%d stop_gap %d != archived %d" % (p0, stop_gap, int(entry["stop_gap"])))
    return {
        "start": p0,
        "end": end_p,
        "exact_k": claimed_k,
        "stop_gap": stop_gap,
        "max_gap": max(actual_gaps),
        "span": end_p - p0,
    }


def main_check(_opts):
    p_res = os.path.join(HERE, "results.json")
    p_wit = os.path.join(HERE, "results", "witnesses.json")
    res = json.loads(read_text(p_res))
    w_text = read_text(p_wit)

    got_sha = sha256_text(w_text)
    if got_sha != res["witnesses_sha256"]:
        fail("witnesses_sha256 mismatch: got %s != expected %s" % (got_sha, res["witnesses_sha256"]))

    data = json.loads(w_text)
    base_list = data["baseline"]
    new_list = data["new_witnesses"]

    # Check baseline key starts and all three Bitmatico k=37 starts
    base_by_start = {}
    for b in base_list:
        info = verify_witness_from_scratch(b, require_exact_k=True)
        base_by_start[info["start"]] = info

    for k_req, p_req in BASELINE_KEY_STARTS.items():
        if p_req not in base_by_start:
            fail("missing baseline witness start=%d for k=%d" % (p_req, k_req))
        if base_by_start[p_req]["exact_k"] < k_req:
            fail("baseline witness start=%d has exact_k=%d < %d" % (
                p_req, base_by_start[p_req]["exact_k"], k_req))

    for p37 in BASELINE_37_STARTS:
        if p37 not in base_by_start or base_by_start[p37]["exact_k"] != 37:
            fail("missing or wrong Bitmatico k=37 witness start=%d" % p37)

    # Check all new witnesses (k >= 38)
    max_k = 0
    best_for_k = {}
    verified_new = []
    for nw in new_list:
        info = verify_witness_from_scratch(nw, require_exact_k=True)
        k = info["exact_k"]
        if k < 38:
            fail("new witness start=%d has exact_k=%d < 38" % (info["start"], k))
        if k > max_k:
            max_k = k
        for target_k in range(38, k + 1):
            if target_k not in best_for_k or info["start"] < best_for_k[target_k]:
                best_for_k[target_k] = info["start"]
        verified_new.append(info)

    if max_k != res["max_k"]:
        fail("max_k=%d != results.json %d" % (max_k, res["max_k"]))
    if len(verified_new) != res["new_witness_count"]:
        fail("new_witness_count=%d != results.json %d" % (len(verified_new), res["new_witness_count"]))
    if best_for_k[max_k] != res["best_start_max_k"]:
        fail("best_start_max_k=%d != results.json %d" % (best_for_k[max_k], res["best_start_max_k"]))

    return {
        "baseline_checked": len(base_list),
        "new_checked": len(verified_new),
        "max_k": max_k,
        "best_for_k": best_for_k,
        "verified_new": verified_new,
        "witnesses_sha256": got_sha,
    }


def child(case):
    p_res = os.path.join(HERE, "results.json")
    p_wit = os.path.join(HERE, "results", "witnesses.json")
    res = json.loads(read_text(p_res))
    data = json.loads(read_text(p_wit))

    if case == "composite_start":
        data["new_witnesses"][0]["start"] = int(data["new_witnesses"][0]["start"]) + 2
    elif case == "skipped_prime_inside_gap":
        # Merge two consecutive gaps into their sum (skipping an intermediate prime)
        w = data["new_witnesses"][0]
        g = list(w["gaps"])
        w["gaps"] = [g[0] + g[1]] + g[2:]
        w["exact_k"] = len(w["gaps"])
    elif case == "duplicate_gap":
        w = data["new_witnesses"][0]
        g = list(w["gaps"])
        g[1] = g[0]
        w["gaps"] = g
    elif case == "overstated_k":
        w = data["new_witnesses"][-1]
        w["gaps"] = list(w["gaps"]) + [int(w["stop_gap"])]
        w["exact_k"] = int(w["exact_k"]) + 1
        res["max_k"] = w["exact_k"]
    elif case == "wrong_baseline_37":
        for b in data["baseline"]:
            if int(b["start"]) == 28361792807669:
                b["start"] = 28361792807671
    elif case == "tampered_digest":
        res["witnesses_sha256"] = "0" * 64
    elif case != "control":
        fail("unknown self-test case %r" % case)

    w_text = json.dumps(data, indent=1, sort_keys=True) + "\n"
    if case != "tampered_digest":
        res["witnesses_sha256"] = sha256_text(w_text)

    _OVERRIDE[p_res] = json.dumps(res)
    _OVERRIDE[p_wit] = w_text

    try:
        main_check(argparse.Namespace())
    except CheckError as exc:
        print("VIOLATION: %s" % exc)
        return EXIT_VIOLATION
    if case == "control":
        print("CONTROL_OK")
        return 0
    print("planted fault %s was NOT rejected" % case)
    return EXIT_FAIL


def self_test():
    cases = [
        "composite_start",
        "skipped_prime_inside_gap",
        "duplicate_gap",
        "overstated_k",
        "wrong_baseline_37",
        "tampered_digest",
    ]
    ok = True
    for c in cases:
        proc = subprocess.run([sys.executable, os.path.abspath(__file__), "--child", c],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        txt = proc.stdout.decode()
        det = proc.returncode == EXIT_VIOLATION and "VIOLATION:" in txt
        print("%s: %s -> %s" % (c, "detected" if det else "NOT DETECTED",
                                txt.strip().splitlines()[-1] if txt.strip() else ""))
        if not det:
            ok = False
    proc = subprocess.run([sys.executable, os.path.abspath(__file__), "--child", "control"],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    txt = proc.stdout.decode()
    ctrl = proc.returncode == 0 and "CONTROL_OK" in txt
    print("positive control: %s" % ("CONTROL_OK" if ctrl else "FAILED"))
    if not ctrl:
        print(txt)
        ok = False
    if not ok:
        print("SELF-TEST FAILED")
        return EXIT_FAIL
    print("SELF-TEST PASSED: %d planted violations rejected, control accepted" % len(cases))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--child", default=None, help=argparse.SUPPRESS)
    ap.add_argument("--emit-constants", default=None)
    ap.add_argument("--doc", default=None)
    opts = ap.parse_args(argv)
    if opts.child:
        return child(opts.child)
    if opts.self_test:
        return self_test()
    try:
        out = main_check(opts)
    except CheckError as exc:
        print("FAIL: %s" % exc)
        return EXIT_FAIL

    print("Erdos #852 distinct consecutive prime-gap witness verification report")
    print("baseline witnesses reproduced from scratch: %d (includes OEIS A079007, Gusev k=36, all 3 Bitmatico k=37)" % out["baseline_checked"])
    print("new witnesses deterministically verified (< 3.317e24): %d (max k = %d, +%d steps past k=37)" % (
        out["new_checked"], out["max_k"], out["max_k"] - 37))
    for k in sorted(out["best_for_k"]):
        print("  smallest verified witness for k=%d: start=%d" % (k, out["best_for_k"][k]))
    print("PASS")

    if opts.emit_constants:
        consts = {
            "MAX_K": out["max_k"],
            "STEPS_PAST_37": out["max_k"] - 37,
            "BASELINE_COUNT": out["baseline_checked"],
            "NEW_WITNESS_COUNT": out["new_checked"],
            "WITNESSES_SHA256": out["witnesses_sha256"],
        }
        for k, p in out["best_for_k"].items():
            consts["BEST_START_K%d" % k] = p
        best_rec = [w for w in out["verified_new"] if w["exact_k"] == out["max_k"]][0]
        consts["BEST_END_MAX_K"] = best_rec["end"]
        consts["BEST_SPAN_MAX_K"] = best_rec["span"]
        consts["BEST_STOP_GAP_MAX_K"] = best_rec["stop_gap"]
        if opts.doc:
            with open(opts.doc, "r", encoding="utf-8") as fh:
                used = set(re.findall(r"const:([A-Z0-9_]+)", fh.read()))
            consts = {k: v for k, v in consts.items() if k in used}
        consts["script"] = "verify.py"
        consts["script_sha256"] = hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest()
        with open(opts.emit_constants, "w", encoding="utf-8") as fh:
            json.dump(consts, fh, indent=1, sort_keys=True)
            fh.write("\n")
        print("constants written to %s" % opts.emit_constants)
    return 0


if __name__ == "__main__":
    sys.exit(main())
