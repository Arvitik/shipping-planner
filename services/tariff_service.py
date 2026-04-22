import sys
import os
import psycopg2
import logging

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from CRUD.tariff_crud import TariffCRUD
from CRUD.models import Tariff
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Tariff Service", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500", "http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger = logging.getLogger(__name__)


def get_db_connection():
    return psycopg2.connect(
        host="localhost",
        database="shipping_planning",
        user="postgres",
        password="postgres",
        port="5432"
    )


@app.get("/cities")
def get_cities():
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT city_id, name, region FROM cities ORDER BY name")
            cities = []
            for row in cur.fetchall():
                cities.append({
                    "city_id": row[0],
                    "name": row[1],
                    "region": row[2]
                })
            return {"cities": cities}
    except Exception as e:
        logger.error(f"Error in get_cities: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            conn.close()


@app.get("/optimal-tariff")
def get_optimal_tariff(
    from_city_id: int = Query(..., description="ID города отправления"),
    to_city_id: int = Query(..., description="ID города назначения"),
    weight_kg: int = Query(..., description="Вес груза в кг")
):
    conn = None
    try:
        conn = get_db_connection()
        crud = TariffCRUD(conn)

        optimal = crud.get_optimal_tariff(from_city_id, to_city_id, weight_kg)

        if not optimal:
            return {
                "success": False,
                "message": "Нет доступных тарифов для данного маршрута",
                "suggestions": [
                    "Проверьте правильность ID городов",
                    "Вес груза может превышать доступные лимиты",
                    "Маршрут может быть не обслуживается"
                ]
            }

        return {
            "success": True,
            "optimal_tariff": optimal
        }

    except Exception as e:
        logger.error(f"Error in get_optimal_tariff: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            conn.close()


@app.get("/tariffs")
def get_tariffs(
    from_city_id: int = Query(None, description="ID города отправления"),
    to_city_id: int = Query(None, description="ID города назначения"),
    weight: int = Query(None, description="Вес груза в кг"),
    limit: int = Query(100, ge=1, le=1000)
):
    conn = None
    try:
        conn = get_db_connection()
        crud = TariffCRUD(conn)

        if from_city_id and to_city_id:
            tariffs = crud.find_tariffs(from_city_id, to_city_id, weight)
        else:
            tariffs = crud.list(limit=limit)

        return {"tariffs": tariffs, "count": len(tariffs)}
    except Exception as e:
        logger.error(f"Error in get_tariffs: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            conn.close()


@app.get("/tariffs/{tariff_id}")
def get_tariff(tariff_id: int):
    conn = None
    try:
        conn = get_db_connection()
        crud = TariffCRUD(conn)
        tariff = crud.read(tariff_id)

        if not tariff:
            raise HTTPException(status_code=404, detail="Tariff not found")

        return tariff
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in get_tariff: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            conn.close()


@app.post("/calculate")
def calculate_price(
    tariff_id: int,
    distance_km: float = Query(..., ge=0),
    weight: int = Query(None, ge=1)
):
    conn = None
    try:
        conn = get_db_connection()
        crud = TariffCRUD(conn)

        tariff = crud.read(tariff_id)
        if not tariff:
            raise HTTPException(status_code=404, detail="Tariff not found")

        if weight and not crud._check_weight(tariff.transport_type_id, weight):
            raise HTTPException(status_code=400, detail="Weight exceeds transport capacity")

        price = crud.calculate_price(tariff_id, distance_km)

        return {
            "tariff_id": tariff_id,
            "distance_km": distance_km,
            "weight_kg": weight,
            "calculated_price": price,
            "currency": "RUB"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in calculate_price: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            conn.close()


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "tariff"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
