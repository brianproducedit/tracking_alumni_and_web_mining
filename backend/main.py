from fastapi import FastAPI, Request
import time, traceback
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import api_router
from app.core.config import settings
from app.middleware.audit_middleware import add_audit_middleware

app = FastAPI(
    title="Alumni Tracking System",
    description="An Integrated Web Mining and IoT Framework for Enhanced Alumni Relations and Fleet Management",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# NOTE: Temporary diagnostic startup logging to verify correct file is loaded
@app.on_event("startup")
async def startup_diagnostics():
    if not settings.DEBUG_STARTUP_ROUTE_DUMP:
        return
    try:
        print("[STARTUP] main.py loaded from:", __file__)
        for r in list(app.router.routes):
            try:
                print(f"[ROUTE] path={getattr(r, 'path', '?')} name={getattr(r, 'name', '?')}")
            except Exception:
                pass
        print("[STARTUP] Total routes:", len(app.router.routes))
    except Exception as e:
        print("[STARTUP][ERR]", e)

# Set up CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add audit middleware for logging API requests
add_audit_middleware(app, exclude_paths=[
    "/docs", 
    "/redoc", 
    "/openapi.json", 
    "/favicon.ico", 
    "/static", 
    "/health", 
    "/debug/ping"
])

# Simple request logging middleware (temporary instrumentation)
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    try:
        response = await call_next(request)
    except Exception as e:
        if settings.DEBUG_REQUEST_LOGS:
            duration = (time.time() - start) * 1000
            print(f"[REQ][EXC] {request.method} {request.url.path} {type(e).__name__}: {e} ({duration:.2f}ms)")
            traceback.print_exc()
        raise
    if settings.DEBUG_REQUEST_LOGS:
        duration = (time.time() - start) * 1000
        print(f"[REQ] {request.method} {request.url.path} -> {response.status_code} ({duration:.2f}ms)")
    return response

# Include API routes
app.include_router(api_router, prefix="/api/v1")

@app.get("/debug/ping")
async def debug_ping():
    return {"pong": True}

@app.get("/")
async def root():
    return {
        "message": "Alumni Tracking System API",
        "version": "1.0.0",
        "status": "active"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )