from fastapi import FastAPI
from app.api.sales import router as sales_router

from app.api.auth import router as auth_router
from app.api.categories import router as category_router
from app.api.products import router as product_router


app = FastAPI(
    title="Supermarket Management System",
    version="1.0.0"
)


app.include_router(sales_router, prefix='/api')
app.include_router(auth_router, prefix="/api")
app.include_router(category_router, prefix="/api")
app.include_router(product_router, prefix="/api")


@app.get("/api/health", tags=["Health"])
def health():
    return {
        "status": "ok"
    }
