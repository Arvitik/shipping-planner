import psycopg2
from typing import List, Optional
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
    from CRUD.models import Warehouse
except ImportError:
    try:
        from models import Warehouse
    except ImportError:
        from .models import Warehouse


class WarehouseCRUD:
    def __init__(self, connection):
        self.conn = connection

    def create(self, warehouse: Warehouse) -> Warehouse:
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO warehouses (city_id, address) VALUES (%s, %s) RETURNING warehouse_id",
                (warehouse.city_id, warehouse.address)
            )
            warehouse.warehouse_id = cur.fetchone()[0]
            self.conn.commit()
            return warehouse

    def read(self, warehouse_id: int) -> Optional[Warehouse]:
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT warehouse_id, city_id, address FROM warehouses WHERE warehouse_id = %s",
                (warehouse_id,)
            )
            row = cur.fetchone()
            if row:
                return Warehouse(warehouse_id=row[0], city_id=row[1], address=row[2])
            return None

    def update(self, warehouse: Warehouse) -> bool:
        with self.conn.cursor() as cur:
            cur.execute(
                "UPDATE warehouses SET city_id = %s, address = %s WHERE warehouse_id = %s",
                (warehouse.city_id, warehouse.address, warehouse.warehouse_id)
            )
            self.conn.commit()
            return cur.rowcount > 0

    def delete(self, warehouse_id: int) -> bool:
        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM warehouses WHERE warehouse_id = %s", (warehouse_id,))
            self.conn.commit()
            return cur.rowcount > 0

    def list(self, city_id: Optional[int] = None,
             limit: int = 100, offset: int = 0) -> List[Warehouse]:
        with self.conn.cursor() as cur:
            if city_id:
                cur.execute(
                    """SELECT warehouse_id, city_id, address
                    FROM warehouses WHERE city_id = %s
                    ORDER BY address LIMIT %s OFFSET %s""",
                    (city_id, limit, offset)
                )
            else:
                cur.execute(
                    """SELECT warehouse_id, city_id, address
                    FROM warehouses ORDER BY city_id, address
                    LIMIT %s OFFSET %s""",
                    (limit, offset)
                )
            return [
                Warehouse(warehouse_id=row[0], city_id=row[1], address=row[2])
                for row in cur.fetchall()
            ]

    def find_by_city_and_address(self, city_id: int, address: str) -> Optional[Warehouse]:
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT warehouse_id, city_id, address FROM warehouses WHERE city_id = %s AND address = %s",
                (city_id, address)
            )
            row = cur.fetchone()
            if row:
                return Warehouse(warehouse_id=row[0], city_id=row[1], address=row[2])
            return None

    def get_warehouses_in_city(self, city_id: int) -> List[Warehouse]:
        return self.list(city_id=city_id, limit=1000, offset=0)

    def count_in_city(self, city_id: int) -> int:
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM warehouses WHERE city_id = %s",
                (city_id,)
            )
            return cur.fetchone()[0]
