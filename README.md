# Rider Service

The Rider Service manages customer profiles, contact information, and platform access for riders.

## Features
- Create and manage rider accounts.
- Store user email, phone, and geographic details.

## Tech Stack
- **Framework:** FastAPI
- **Database:** SQLite
- **ORM:** SQLAlchemy (Asynchronous)

## Running Locally

1. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Start the service:
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8001
   ```

## Key Endpoints
- `POST /v1/riders`: Register a new rider.
- `GET /v1/riders/{rider_id}`: Retrieve a specific rider's profile.
- `PUT /v1/riders/{rider_id}`: Update rider details.
