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
    from CRUD.models import Carrier
except ImportError:
    try:
        from models import Carrier
    except ImportError:
        from .models import Carrier


class CarrierCRUD:
    def __init__(self, connection):
        self.conn = connection

    def create(self, carrier: Carrier) -> Carrier:
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO carriers (name, contact_phone) VALUES (%s, %s) RETURNING carrier_id",
                (carrier.name, carrier.contact_phone)
            )
            carrier.carrier_id = cur.fetchone()[0]
            self.conn.commit()
            return carrier

    def read(self, carrier_id: int) -> Optional[Carrier]:
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT carrier_id, name, contact_phone FROM carriers WHERE carrier_id = %s",
                (carrier_id,)
            )
            row = cur.fetchone()
            if row:
                return Carrier(carrier_id=row[0], name=row[1], contact_phone=row[2])
            return None

    def read_by_name(self, name: str) -> Optional[Carrier]:
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT carrier_id, name, contact_phone FROM carriers WHERE name = %s",
                (name,)
            )
            row = cur.fetchone()
            if row:
                return Carrier(carrier_id=row[0], name=row[1], contact_phone=row[2])
            return None

    def update(self, carrier: Carrier) -> bool:
        with self.conn.cursor() as cur:
            cur.execute(
                """UPDATE carriers
                SET name = %s, contact_phone = %s
                WHERE carrier_id = %s""",
                (carrier.name, carrier.contact_phone, carrier.carrier_id)
            )
            self.conn.commit()
            return cur.rowcount > 0

    def delete(self, carrier_id: int) -> bool:
        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM carriers WHERE carrier_id = %s", (carrier_id,))
            self.conn.commit()
            return cur.rowcount > 0

    def list(self, limit: int = 100, offset: int = 0) -> List[Carrier]:
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT carrier_id, name, contact_phone FROM carriers ORDER BY name LIMIT %s OFFSET %s",
                (limit, offset)
            )
            return [
                Carrier(carrier_id=row[0], name=row[1], contact_phone=row[2])
                for row in cur.fetchall()
            ]

    def search(self, name_part: str) -> List[Carrier]:
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT carrier_id, name, contact_phone FROM carriers WHERE name ILIKE %s ORDER BY name",
                (f"%{name_part}%",)
            )
            return [
                Carrier(carrier_id=row[0], name=row[1], contact_phone=row[2])
                for row in cur.fetchall()
            ]

    def count(self) -> int:
        with self.conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM carriers")
            return cur.fetchone()[0]
