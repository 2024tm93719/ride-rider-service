from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker
import pandas as pd
import os

from fastapi.responses import Response
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

app = FastAPI(title="Rider Service")

DATABASE_URL = "sqlite:///./rider_service.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)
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


Base.metadata.create_all(bind=engine)


def seed_data():
    db = SessionLocal()

    if db.query(Rider).count() == 0:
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

            db.commit()

    db.close()


seed_data()


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/health")
def health():
    return {"service": "rider-service", "status": "UP"}


@app.get("/v1/riders")
def get_riders():
    db = SessionLocal()
    riders = db.query(Rider).all()
    db.close()
    return riders


@app.get("/v1/riders/{rider_id}")
def get_rider(rider_id: int):
    db = SessionLocal()
    rider = db.query(Rider).filter(Rider.id == rider_id).first()
    db.close()

    if not rider:
        raise HTTPException(status_code=404, detail="Rider not found")

    return rider


@app.post("/v1/riders")
def create_rider(request: RiderRequest):
    db = SessionLocal()

    rider = Rider(
        name=request.name,
        email=request.email,
        phone=request.phone,
        city=request.city
    )

    db.add(rider)
    db.commit()
    db.refresh(rider)
    db.close()

    return rider


@app.put("/v1/riders/{rider_id}")
def update_rider(rider_id: int, request: RiderRequest):
    db = SessionLocal()
    rider = db.query(Rider).filter(Rider.id == rider_id).first()

    if not rider:
        db.close()
        raise HTTPException(status_code=404, detail="Rider not found")

    rider.name = request.name
    rider.email = request.email
    rider.phone = request.phone
    rider.city = request.city

    db.commit()
    db.refresh(rider)
    db.close()

    return rider


@app.delete("/v1/riders/{rider_id}")
def delete_rider(rider_id: int):
    db = SessionLocal()
    rider = db.query(Rider).filter(Rider.id == rider_id).first()

    if not rider:
        db.close()
        raise HTTPException(status_code=404, detail="Rider not found")

    db.delete(rider)
    db.commit()
    db.close()

    return {"message": "Rider deleted successfully"}