from fastapi import FastAPI, Request, Response, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.core.config import settings
from app.core.security import verify_password
from app.db.session import engine, AsyncSessionLocal
from app.db.base import Base
from app.routers import auth, tasks, admin
from app.core.limiter import limiter
from jose import jwt, JWTError
from sqlalchemy.future import select
from app.models.user import User

app = FastAPI(title="Task Management API")

# Rate Limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Auth Middleware
class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        authorization: str = request.headers.get("Authorization")
        request.state.user = None
        
        if authorization and authorization.startswith("Bearer "):
            token = authorization.split(" ")[1]
            try:
                payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
                email: str = payload.get("sub")
                if email:
                    # Optional: Fetch full user from DB here if strictly required by 'attach current_user'
                    # For performance, we might just attach payload, but let's try to attach DB object
                    # tailored to the requirement.
                    async with AsyncSessionLocal() as session:
                        result = await session.execute(select(User).filter(User.email == email))
                        user = result.scalars().first()
                        if user:
                            request.state.user = user
            except (JWTError, Exception):
                # Invalid token, we just don't attach user. 
                # If endpoint requires auth, get_current_user dependency will fail.
                pass
        
        response = await call_next(request)
        return response

app.add_middleware(AuthMiddleware)

# DB Startup
@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        # Create tables
        await conn.run_sync(Base.metadata.create_all)

@app.on_event("shutdown")
async def shutdown():
    # Close DB connection
    pass

# Routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Auth"])
app.include_router(tasks.router, prefix="/api/v1/tasks", tags=["Tasks"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["Admin"])
