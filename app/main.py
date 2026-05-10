"""
StudySync FastAPI Backend — Problem 3 Fix: Circuit Breaker for LLM API
"""

import time
from contextlib import asynccontextmanager
from pydantic import BaseModel

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.circuit_breaker import CircuitBreaker, CircuitBreakerOpenError

# Global Circuit Breaker instance
llm_breaker = CircuitBreaker(
    failure_threshold=3,
    recovery_timeout=15.0,
    success_threshold=2,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("StudySync API starting up...")
    yield
    print("StudySync API shutting down...")


app = FastAPI(title="StudySync API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── REQUIRED: X-Student-ID header on every response ──────────────────────────
@app.middleware("http")
async def add_student_id_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Student-ID"] = "YOUR-STUDENT-ID"   # ← PUT YOUR REAL ID HERE
    return response


# ── Simulated LLM ─────────────────────────────────────────────────────────────
_llm_should_fail = False


def call_llm_api(prompt: str) -> str:
    if _llm_should_fail:
        time.sleep(0.1)
        raise TimeoutError("LLM API timed out after 60s (simulated)")
    time.sleep(0.05)
    return f"Here is your AI-generated study plan for: '{prompt}'"


FALLBACK_RESPONSE = {
    "answer": (
        "Our AI assistant is temporarily unavailable. "
        "Please try again in a few moments. "
        "In the meantime, check your saved notes!"
    ),
    "source": "fallback",
}


# ── Request body model ────────────────────────────────────────────────────────
class PromptRequest(BaseModel):
    prompt: str = "biology chapter 5"


# ── Routes ────────────────────────────────────────────────────────────────────
@app.get("/")
async def root():
    return {"message": "StudySync API is running", "docs": "/docs"}


@app.post("/api/llm/generate")
async def generate_study_plan(body: PromptRequest):
    prompt = body.prompt

    try:
        result = llm_breaker.call(call_llm_api, prompt)
        return {
            "answer": result,
            "source": "llm",
            "circuit_state": llm_breaker.get_status()["state"],
        }

    except CircuitBreakerOpenError:
        return JSONResponse(
            status_code=200,
            content={**FALLBACK_RESPONSE, "circuit_state": "OPEN"},
        )

    except TimeoutError as e:
        return JSONResponse(
            status_code=503,
            content={
                "error": str(e),
                "circuit_state": llm_breaker.get_status()["state"],
                "hint": "Circuit breaker is counting failures...",
            },
        )


@app.get("/api/circuit-status")
async def circuit_status():
    return llm_breaker.get_status()


@app.post("/admin/llm-fail")
async def set_llm_failing():
    global _llm_should_fail
    _llm_should_fail = True
    return {"message": "LLM API is now simulating failures"}


@app.post("/admin/llm-recover")
async def set_llm_recovering():
    global _llm_should_fail
    _llm_should_fail = False
    return {"message": "LLM API is now recovering"}