from fastapi import FastAPI

from app.core.config import get_settings
from app.routers import auth, disputes, households, reviews, users

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description=(
        "API MVP de reputación verificada para compañeros de piso. Incluye reviews doble ciego, "
        "atributos estructurados, disputas/moderación y privacidad by design."
    ),
)

app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(households.router, prefix=settings.api_prefix)
app.include_router(reviews.router, prefix=settings.api_prefix)
app.include_router(disputes.router, prefix=settings.api_prefix)
app.include_router(users.router, prefix=settings.api_prefix)


@app.get("/health")
def health_check():
    return {"status": "ok"}
