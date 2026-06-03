from fastapi import FastAPI

from app.api.routers import companies

app = FastAPI(title="Workspace Reservation Platform")

app.include_router(companies.router, prefix="/companies")


@app.get("/health")
def health_check():
    return {"status": "ok"}
