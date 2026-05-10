"""
test_circuit_breaker.py
Run: python test_circuit_breaker.py
"""

import sys
import time
sys.path.insert(0, ".")

from app.circuit_breaker import CircuitBreaker, CircuitBreakerOpenError, State

GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

def ok(msg):   print(f"  {GREEN}✓ {msg}{RESET}")
def fail(msg): print(f"  {RED}✗ {msg}{RESET}")
def info(msg): print(f"  {CYAN}→ {msg}{RESET}")

passed = 0
failed = 0

def check(condition, label):
    global passed, failed
    if condition:
        ok(label)
        passed += 1
    else:
        fail(label)
        failed += 1

def llm_ok(prompt):
    return f"Study plan for: {prompt}"

def llm_broken(prompt):
    raise TimeoutError("LLM timed out (simulated)")


print(f"\n{BOLD}{'='*60}{RESET}")
print(f"{BOLD}  StudySync – Circuit Breaker Test Suite{RESET}")
print(f"{BOLD}{'='*60}{RESET}\n")

# TEST 1: Normal operation
print(f"{BOLD}[TEST 1] Normal operation — circuit stays CLOSED{RESET}")
cb = CircuitBreaker(failure_threshold=3, recovery_timeout=15)
result = cb.call(llm_ok, "biology chapter 5")
check(result == "Study plan for: biology chapter 5", "LLM returns correct response")
check(cb.state == State.CLOSED, "Circuit stays CLOSED after success")
print()

# TEST 2: Failures trip the circuit open
print(f"{BOLD}[TEST 2] BEFORE fix — server hangs on every call{RESET}")
cb = CircuitBreaker(failure_threshold=3, recovery_timeout=15)
for i in range(1, 4):
    try:
        cb.call(llm_broken, "physics")
    except TimeoutError:
        info(f"Request {i}: TimeoutError (server was waiting...)")
check(cb.state == State.OPEN, "Circuit is now OPEN after 3 failures")
print()

# TEST 3: Circuit OPEN = instant fallback
print(f"{BOLD}[TEST 3] AFTER fix — circuit OPEN returns instant fallback{RESET}")
start = time.perf_counter()
try:
    cb.call(llm_broken, "chemistry")
except CircuitBreakerOpenError as e:
    elapsed = time.perf_counter() - start
    ok("CircuitBreakerOpenError raised immediately")
    check(elapsed < 0.05, f"Returned in {elapsed*1000:.1f}ms — no waiting!")
    info(f"Message: {e}")
print()

# TEST 4: HALF_OPEN after recovery timeout
print(f"{BOLD}[TEST 4] Recovery — HALF_OPEN probe after timeout{RESET}")
cb = CircuitBreaker(failure_threshold=3, recovery_timeout=1.0, success_threshold=2)
for _ in range(3):
    try: cb.call(llm_broken, "x")
    except: pass
check(cb.state == State.OPEN, "Circuit OPEN after failures")
info("Waiting 1.1s for recovery timeout...")
time.sleep(1.1)
check(cb.state == State.HALF_OPEN, "Transitioned to HALF_OPEN")
cb.call(llm_ok, "probe 1")
check(cb.state == State.HALF_OPEN, "Still HALF_OPEN — need 2 successes")
cb.call(llm_ok, "probe 2")
check(cb.state == State.CLOSED, "Circuit CLOSED — service recovered!")
print()

# TEST 5: HALF_OPEN fails → back to OPEN
print(f"{BOLD}[TEST 5] Recovery probe fails — back to OPEN{RESET}")
cb = CircuitBreaker(failure_threshold=3, recovery_timeout=1.0, success_threshold=2)
for _ in range(3):
    try: cb.call(llm_broken, "x")
    except: pass
time.sleep(1.1)
check(cb.state == State.HALF_OPEN, "Transitioned to HALF_OPEN")
try: cb.call(llm_broken, "probe")
except: pass
check(cb.state == State.OPEN, "Probe failed — circuit back to OPEN")
print()

# Summary
print(f"{BOLD}{'='*60}{RESET}")
total = passed + failed
color = GREEN if failed == 0 else RED
print(f"{color}{BOLD}  Results: {passed}/{total} tests passed{RESET}")
if failed == 0:
    print(f"{GREEN}{BOLD}  All tests passed ✓{RESET}")
print(f"{BOLD}{'='*60}{RESET}\n")