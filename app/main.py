
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import APIKeyHeader
from sqlmodel import SQLModel
import secrets

from app.config import get_settings
from app.database import get_engine
from app.routers import patients, appointments


api_key_header = APIKeyHeader(name= "X-Api-Key", auto_error=False)

def validate_api_key(x_api_key: str | None = Depends(api_key_header), 
                     settings = Depends(get_settings)):
    if not x_api_key:
        raise HTTPException(
            status_code= status.HTTP_401_UNAUTHORIZED,
            detail = "Invalid API key"
        )
    incoming_key_bytes = x_api_key.encode("utf-8")
    secret_key_bytes = settings.API_KEY.get_secret_value().encode("utf-8")
    
    # Securely compare byte strings to eliminate 500 errors and timing exploits
    is_valid = secrets.compare_digest(incoming_key_bytes, secret_key_bytes)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )

async def init_db():
    engine = get_engine()
    async with engine.begin() as conn:
          await conn.run_sync(SQLModel.metadata.create_all)
    

@asynccontextmanager
async def lifespan(app: FastAPI):
      settings = get_settings()
      app.title = settings.APP_NAME
      await init_db()
      yield
      await get_engine().dispose()


app = FastAPI(lifespan=lifespan,
              title="Loading API...")

@app.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    return {"status": "ok"}

# mount the router with prefix and OpenAPI tags
app.include_router(
    patients.router,
    dependencies=[Depends(validate_api_key)],
    prefix="/patients",
    tags=["Patients"]
)

app.include_router(
     appointments.router,
     dependencies=[Depends(validate_api_key)],
     prefix="/appointments",
     tags=["Appointments"]
)