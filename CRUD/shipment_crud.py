import psycopg2
from typing import List, Optional, Dict, Any
from datetime import datetime
import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)

if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

crud_dir = current_dir
if crud_dir not in sys.path:
    sys.path.insert(0, crud_dir)

try:
    from CRUD.models import Shipment
except ImportError:
    try:
        from models import Shipment
    except ImportError:
        from .models import Shipment


class ShipmentCRUD:
    def __init__(self, connection):
        self.conn = connection

    def create(self, shipment: Shipment) -> Shipment:
        with self.conn.cursor() as cur:
            cur.execute(
                """INSERT INTO shipments
                (description, weight_kg, from_warehouse_id, to_warehouse_id,
                 selected_tariff_id, final_price, status, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING shipment_id, created_at""",
                (shipment.description, shipment.weight_kg,
                 shipment.from_warehouse_id, shipment.to_warehouse_id,
                 shipment.selected_tariff_id, shipment.final_price,
                 shipment.status, shipment.created_at or datetime.now())
            )
            shipment_id, created_at = cur.fetchone()
            shipment.shipment_id = shipment_id
            shipment.created_at = created_at
            self.conn.commit()
            return shipment

    def read(self, shipment_id: int) -> Optional[Shipment]:
        with self.conn.cursor() as cur:
            cur.execute(
                """SELECT shipment_id, description, weight_kg, from_warehouse_id,
                       to_warehouse_id, selected_tariff_id, final_price, status, created_at
                FROM shipments WHERE shipment_id = %s""",
                (shipment_id,)
            )
            row = cur.fetchone()
            if row:
                return Shipment(*row)
            return None

    def update(self, shipment: Shipment) -> bool:
        with self.conn.cursor() as cur:
            cur.execute(
                """UPDATE shipments SET
                description = %s, weight_kg = %s, status = %s, final_price = %s
                WHERE shipment_id = %s""",
                (shipment.description, shipment.weight_kg,
                 shipment.status, shipment.final_price, shipment.shipment_id)
            )
            self.conn.commit()
            return cur.rowcount > 0

    def delete(self, shipment_id: int) -> bool:
        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM shipments WHERE shipment_id = %s", (shipment_id,))
            self.conn.commit()
            return cur.rowcount > 0

    def list(self, status: Optional[str] = None,
             limit: int = 100, offset: int = 0) -> List[Shipment]:
        with self.conn.cursor() as cur:
            if status:
                cur.execute(
                    """SELECT shipment_id, description, weight_kg, from_warehouse_id,
                           to_warehouse_id, selected_tariff_id, final_price, status, created_at
                    FROM shipments WHERE status = %s
                    ORDER BY created_at DESC LIMIT %s OFFSET %s""",
                    (status, limit, offset)
                )
            else:
                cur.execute(
                    """SELECT shipment_id, description, weight_kg, from_warehouse_id,
                           to_warehouse_id, selected_tariff_id, final_price, status, created_at
                    FROM shipments ORDER BY created_at DESC LIMIT %s OFFSET %s""",
                    (limit, offset)
                )
            return [Shipment(*row) for row in cur.fetchall()]

    def update_status(self, shipment_id: int, new_status: str) -> bool:
        with self.conn.cursor() as cur:
            cur.execute(
                "UPDATE shipments SET status = %s WHERE shipment_id = %s",
                (new_status, shipment_id)
            )
            self.conn.commit()
            return cur.rowcount > 0

    def get_by_period(self, start_date: datetime, end_date: datetime) -> List[Shipment]:
        with self.conn.cursor() as cur:
            cur.execute(
                """SELECT shipment_id, description, weight_kg, from_warehouse_id,
                       to_warehouse_id, selected_tariff_id, final_price, status, created_at
                FROM shipments
                WHERE created_at BETWEEN %s AND %s
                ORDER BY created_at""",
                (start_date, end_date)
            )
            return [Shipment(*row) for row in cur.fetchall()]
