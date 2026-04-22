from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class City:
    city_id: Optional[int] = None
    name: str = ""
    region: Optional[str] = None

@dataclass
class Carrier:
    carrier_id: Optional[int] = None
    name: str = ""
    contact_phone: Optional[str] = None

@dataclass
class TransportType:
    transport_type_id: Optional[int] = None
    name: str = ""
    max_weight_kg: int = 0
    avg_speed_kmh: int = 0

@dataclass
class Warehouse:
    warehouse_id: Optional[int] = None
    city_id: int = 0
    address: str = ""

@dataclass
class CityDistance:
    city_distance_id: Optional[int] = None
    from_city_id: int = 0
    to_city_id: int = 0
    distance_km: int = 0

@dataclass
class WarehouseDistance:
    distance_id: Optional[int] = None
    warehouse_from_id: int = 0
    warehouse_to_id: int = 0
    distance_km: int = 0

@dataclass
class Tariff:
    tariff_id: Optional[int] = None
    carrier_id: int = 0
    transport_type_id: int = 0
    from_city_id: int = 0
    to_city_id: int = 0
    base_price: float = 0.0
    price_per_km: float = 0.0
    min_price: float = 0.0
    estimated_days: int = 0
    is_intracity: bool = False

@dataclass
class Shipment:
    shipment_id: Optional[int] = None
    description: Optional[str] = None
    weight_kg: int = 0
    from_warehouse_id: int = 0
    to_warehouse_id: int = 0
    selected_tariff_id: int = 0
    final_price: float = 0.0
    status: str = "created"
    created_at: Optional[datetime] = None
