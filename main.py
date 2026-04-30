from fastapi import FastAPI, HTTPException, Depends, Request
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
import pandas as pd
import os

from fastapi.responses import Response
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

app = FastAPI(title="Rider Service")

DATABASE_URL = "sqlite+aiosqlite:///./rider_service.db"

engine = create_async_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()


class Rider(Base):
    __tablename__ = "riders"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    email = Column(String)
    phone = Column(String)
    city = Column(String)


class RiderRequest(BaseModel):
    name: str
    email: str
    phone: str
    city: str


class RiderResponse(BaseModel):
    id: int
    name: str
    email: str
    phone: str
    city: str

    class Config:
        from_attributes = True


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db():
    async with SessionLocal() as session:
        yield session


@app.middleware("http")
async def add_correlation_id(request: Request, call_next):
    import uuid
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = correlation_id
    return response


@app.on_event("startup")
async def startup_event():
    await init_db()
    
    # Seed data
    async with SessionLocal() as db:
        result = await db.execute(select(Rider))
        if len(result.scalars().all()) == 0:
            csv_path = os.getenv("RIDERS_CSV_PATH", "../data/ride_riders.csv")
            if os.path.exists(csv_path):
                df = pd.read_csv(csv_path)
                for _, row in df.iterrows():
                    rider = Rider(
                        id=int(row.get("rider_id", row.get("id", 0))),
                        name=str(row.get("name", "")),
                        email=str(row.get("email", "")),
                        phone=str(row.get("phone", "")),
                        city=str(row.get("city", "Jaipur"))
                    )
                    db.add(rider)
                await db.commit()


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/health")
def health():
    return {"service": "rider-service", "status": "UP"}


@app.get("/v1/riders", response_model=list[RiderResponse])
async def get_riders(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Rider))
    return result.scalars().all()


@app.get("/v1/riders/{rider_id}", response_model=RiderResponse)
async def get_rider(rider_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Rider).filter(Rider.id == rider_id))
    rider = result.scalars().first()

    if not rider:
        raise HTTPException(status_code=404, detail="Rider not found")

    return rider


@app.post("/v1/riders", response_model=RiderResponse)
async def create_rider(request: RiderRequest, db: AsyncSession = Depends(get_db)):
    rider = Rider(
        name=request.name,
        email=request.email,
        phone=request.phone,
        city=request.city
    )

    db.add(rider)
    await db.commit()
    await db.refresh(rider)

    return rider


@app.put("/v1/riders/{rider_id}", response_model=RiderResponse)
async def update_rider(rider_id: int, request: RiderRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Rider).filter(Rider.id == rider_id))
    rider = result.scalars().first()

    if not rider:
        raise HTTPException(status_code=404, detail="Rider not found")

    rider.name = request.name
    rider.email = request.email
    rider.phone = request.phone
    rider.city = request.city

    await db.commit()
    await db.refresh(rider)

    return rider


@app.delete("/v1/riders/{rider_id}")
async def delete_rider(rider_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Rider).filter(Rider.id == rider_id))
    rider = result.scalars().first()

    if not rider:
        raise HTTPException(status_code=404, detail="Rider not found")

    await db.delete(rider)
    await db.commit()

    return {"message": "Rider deleted successfully"}