from api.routes import router as predict_router
from fastapi import FastAPI

app = FastAPI(
    title="SwiftOps Fault Prediction",
    version="1.0.0",
    docs_url="/docs",
    redoc_url=None,
    openapi_url="/openapi.json",
)


app.include_router(predict_router, prefix="/api/v1", tags=["Prediction"])


@app.get("/")
def health_check():
    return {"status": "healthy", "service": "swiftops-fault-prediction"}
