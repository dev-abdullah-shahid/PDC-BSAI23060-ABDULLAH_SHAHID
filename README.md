Abdullah Shahid | BSAI23060

## PDC-Sp24-[YOUR-ID]-[YOUR-LASTNAME]

Course: Parallel and Distributed Computing (PDC)
Assignment: Building Resilient Distributed Systems
Problem Solved: Problem 3 — Circuit Breaker for LLM API Fault Tolerance

---

## How to Run

1. Install dependencies:
   pip install -r requirements.txt

2. Start the server:
   uvicorn app.main:app --reload

3. Open browser at:
   http://localhost:8000/docs

---

## How to Run Tests

   python test_circuit_breaker.py

---

## How to Demo

Simulate LLM going down:
   POST /admin/llm-fail

Send requests to see it fail then open:
   POST /api/llm/generate   body: {"prompt": "biology"}

Check circuit state:
   GET /api/circuit-status

Simulate recovery:
   POST /admin/llm-recover

---

## Custom Header

Every response includes: X-Student-ID: YOUR-STUDENT-ID