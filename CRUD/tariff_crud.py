import psycopg2
from typing import List, Optional, Dict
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
    from CRUD.models import Tariff
except ImportError:
    try:
        from models import Tariff
    except ImportError:
        from .models import Tariff


class TariffCRUD:
    def __init__(self, connection):
        self.conn = connection

    def create(self, tariff: Tariff) -> Tariff:
        with self.conn.cursor() as cur:
            cur.execute(
                """INSERT INTO tariffs
                (carrier_id, transport_type_id, from_city_id, to_city_id,
                 base_price, price_per_km, min_price, estimated_days, is_intracity)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING tariff_id""",
                (tariff.carrier_id, tariff.transport_type_id,
                 tariff.from_city_id, tariff.to_city_id,
                 tariff.base_price, tariff.price_per_km,
                 tariff.min_price, tariff.estimated_days,
                 tariff.is_intracity)
            )
            tariff.tariff_id = cur.fetchone()[0]
            self.conn.commit()
            return tariff

    def read(self, tariff_id: int) -> Optional[Tariff]:
        with self.conn.cursor() as cur:
            cur.execute(
                """SELECT tariff_id, carrier_id, transport_type_id, from_city_id,
                       to_city_id, base_price, price_per_km, min_price,
                       estimated_days, is_intracity
                FROM tariffs WHERE tariff_id = %s""",
                (tariff_id,)
            )
            row = cur.fetchone()
            if row:
                return Tariff(*row)
            return None

    def update(self, tariff: Tariff) -> bool:
        with self.conn.cursor() as cur:
            cur.execute(
                """UPDATE tariffs SET
                carrier_id = %s, transport_type_id = %s, from_city_id = %s,
                to_city_id = %s, base_price = %s, price_per_km = %s,
                min_price = %s, estimated_days = %s, is_intracity = %s
                WHERE tariff_id = %s""",
                (tariff.carrier_id, tariff.transport_type_id,
                 tariff.from_city_id, tariff.to_city_id,
                 tariff.base_price, tariff.price_per_km,
                 tariff.min_price, tariff.estimated_days,
                 tariff.is_intracity, tariff.tariff_id)
            )
            self.conn.commit()
            return cur.rowcount > 0

    def delete(self, tariff_id: int) -> bool:
        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM tariffs WHERE tariff_id = %s", (tariff_id,))
            self.conn.commit()
            return cur.rowcount > 0

    def list(self, limit: int = 100, offset: int = 0) -> List[Tariff]:
        with self.conn.cursor() as cur:
            cur.execute(
                """SELECT tariff_id, carrier_id, transport_type_id, from_city_id,
                       to_city_id, base_price, price_per_km, min_price,
                       estimated_days, is_intracity
                FROM tariffs ORDER BY from_city_id, to_city_id
                LIMIT %s OFFSET %s""",
                (limit, offset)
            )
            return [Tariff(*row) for row in cur.fetchall()]

    def find_tariffs(self, from_city_id: int, to_city_id: int, weight: Optional[int] = None):
        with self.conn.cursor() as cur:
            is_intracity = (from_city_id == to_city_id)

            cur.execute(
                """SELECT t.tariff_id, t.carrier_id, t.transport_type_id,
                        t.from_city_id, t.to_city_id, t.base_price,
                        t.price_per_km, t.min_price, t.estimated_days,
                        t.is_intracity
                FROM tariffs t
                WHERE t.from_city_id = %s AND t.to_city_id = %s
                AND t.is_intracity = %s""",
                (from_city_id, to_city_id, is_intracity)
            )

            tariffs = [Tariff(*row) for row in cur.fetchall()]

            if weight:
                tariffs = [t for t in tariffs if self._check_weight(t.transport_type_id, weight)]

            return tariffs

    def _check_weight(self, transport_type_id: int, weight: int) -> bool:
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT max_weight_kg FROM transport_types WHERE transport_type_id = %s",
                (transport_type_id,)
            )
            result = cur.fetchone()
            if result:
                return weight <= result[0]
            return False

    def calculate_price(self, tariff_id: int, distance_km: float) -> float:
        tariff = self.read(tariff_id)
        if not tariff:
            return 0.0

        price = tariff.base_price + (distance_km * tariff.price_per_km)
        return max(price, tariff.min_price)

    def get_optimal_tariff(self, from_city_id: int, to_city_id: int, weight_kg: int) -> Optional[Dict]:
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    "SELECT distance_km FROM city_distances WHERE from_city_id = %s AND to_city_id = %s",
                    (from_city_id, to_city_id)
                )
                result = cur.fetchone()
                if not result:
                    return None
                distance_km = result[0]

            tariffs = self.find_tariffs(from_city_id, to_city_id, weight_kg)
            if not tariffs:
                return None

            best_tariff = None
            best_price = float('inf')
            best_price_calc = 0.0

            for tariff in tariffs:
                price = tariff.base_price + (distance_km * tariff.price_per_km)
                price = max(price, tariff.min_price)

                if price < best_price:
                    best_price = price
                    best_tariff = tariff
                    best_price_calc = price

            if not best_tariff:
                return None

            with self.conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        c1.name as from_city,
                        c2.name as to_city,
                        car.name as carrier_name,
                        tt.name as transport_name,
                        tt.max_weight_kg
                    FROM tariffs t
                    JOIN cities c1 ON t.from_city_id = c1.city_id
                    JOIN cities c2 ON t.to_city_id = c2.city_id
                    JOIN carriers car ON t.carrier_id = car.carrier_id
                    JOIN transport_types tt ON t.transport_type_id = tt.transport_type_id
                    WHERE t.tariff_id = %s
                """, (best_tariff.tariff_id,))

                details = cur.fetchone()

            return {
                "tariff_id": best_tariff.tariff_id,
                "from_city_id": from_city_id,
                "from_city": details[0],
                "to_city_id": to_city_id,
                "to_city": details[1],
                "carrier": details[2],
                "transport": details[3],
                "distance_km": distance_km,
                "weight_kg": weight_kg,
                "max_weight": details[4],
                "price": round(best_price_calc, 2),
                "estimated_days": best_tariff.estimated_days,
                "calculation": {
                    "base_price": best_tariff.base_price,
                    "price_per_km": best_tariff.price_per_km,
                    "min_price": best_tariff.min_price,
                    "formula": f"{best_tariff.base_price} + ({distance_km} * {best_tariff.price_per_km})"
                }
            }

        except Exception as e:
            print(f"Error in get_optimal_tariff: {e}")
            return None
