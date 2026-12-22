"""aula-api: multi-tenant attendance & grades API for K-12 schools."""

from fastapi import FastAPI

from app.routers import attendance, auth, grades, groups, reports

app = FastAPI(
    title="aula-api",
    version="1.0.0",
    description="Multi-tenant attendance (QR check-in) and grading API for Mexican K-12 schools.",
)
for r in (auth.router, groups.router, attendance.router, grades.router, reports.router):
    app.include_router(r)


@app.get("/health", tags=["ops"])
def health() -> dict[str, str]:
    return {"status": "ok"}
