from fastapi import FastAPI, HTTPException, Query
import requests
import logging
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Shipping Aggregator", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger = logging.getLogger(__name__)

TARIFF_SERVICE_URL = "http://localhost:8001"


@app.get("/optimal-route")
def find_optimal_route(
    from_city_id: int = Query(..., description="ID города отправления"),
    to_city_id: int = Query(..., description="ID города назначения"),
    weight: int = Query(..., description="Вес груза в кг")
):
    try:
        response = requests.get(
            f"{TARIFF_SERVICE_URL}/optimal-tariff",
            params={
                "from_city_id": from_city_id,
                "to_city_id": to_city_id,
                "weight_kg": weight
            },
            timeout=5
        )

        if response.status_code == 200:
            return response.json()
        else:
            return {
                "success": False,
                "message": f"Tariff service error: {response.status_code}",
                "optimal_tariff": None
            }

    except requests.exceptions.RequestException as e:
        logger.error(f"Service communication error: {e}")
        return {
            "success": False,
            "message": f"Service unavailable: {str(e)}",
            "optimal_tariff": None
        }
    except Exception as e:
        logger.error(f"Error in find_optimal_route: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "aggregator"}


if __name__ == "__main__":
    import uvicorn
    print("=" * 60)
    print("Aggregator Service запускается...")
    print("Порт: 8003")
    print("Документация: http://localhost:8003/docs")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8003)
