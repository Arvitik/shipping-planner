import sys
import os
import psycopg2
import logging

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from CRUD.shipment_crud import ShipmentCRUD
from CRUD.models import Shipment
from fastapi import FastAPI, HTTPException, Query
from datetime import datetime, timedelta
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Tracking Service", version="1.0")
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


@app.get("/shipments/{shipment_id}")
def get_shipment(shipment_id: int):
    conn = None
    try:
        conn = get_db_connection()
        crud = ShipmentCRUD(conn)
        shipment = crud.read(shipment_id)

        if not shipment:
            raise HTTPException(status_code=404, detail="Shipment not found")

        return shipment
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in get_shipment: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            conn.close()


@app.get("/shipments")
def list_shipments(
    status: str = Query(None, description="Фильтр по статусу"),
    limit: int = Query(100, ge=1, le=1000),
    days: int = Query(30, description="За последние N дней")
):
    conn = None
    try:
        conn = get_db_connection()
        crud = ShipmentCRUD(conn)

        if days:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            shipments = crud.get_by_period(start_date, end_date)

            if status:
                shipments = [s for s in shipments if s.status == status]
            shipments = shipments[:limit]
        else:
            shipments = crud.list(status=status, limit=limit)

        return {"shipments": shipments, "count": len(shipments)}
    except Exception as e:
        logger.error(f"Error in list_shipments: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            conn.close()


@app.patch("/shipments/{shipment_id}/status")
def update_shipment_status(shipment_id: int, new_status: str):
    conn = None
    try:
        conn = get_db_connection()
        crud = ShipmentCRUD(conn)

        success = crud.update_status(shipment_id, new_status)
        if not success:
            raise HTTPException(status_code=404, detail="Shipment not found")

        return {"message": "Status updated", "shipment_id": shipment_id, "new_status": new_status}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in update_status: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            conn.close()


@app.get("/stats/daily")
def daily_stats():
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            today = datetime.now().date()

            cur.execute("""
                SELECT
                    COUNT(*) as total,
                    SUM(final_price) as total_revenue,
                    AVG(final_price) as avg_price,
                    COUNT(CASE WHEN status = 'delivered' THEN 1 END) as delivered
                FROM shipments
                WHERE DATE(created_at) = %s
            """, (today,))

            result = cur.fetchone()

            return {
                "date": str(today),
                "total_shipments": result[0] or 0,
                "total_revenue": float(result[1] or 0),
                "average_price": float(result[2] or 0),
                "delivered": result[3] or 0
            }
    except Exception as e:
        logger.error(f"Error in daily_stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            conn.close()


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "tracking"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
