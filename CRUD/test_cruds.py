import psycopg2
import sys
import os
from datetime import datetime, timedelta

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)

sys.path.insert(0, parent_dir)
sys.path.insert(0, current_dir)

from models import Carrier, Warehouse, Tariff, Shipment
from carrier_crud import CarrierCRUD
from warehouse_crud import WarehouseCRUD
from tariff_crud import TariffCRUD
from shipment_crud import ShipmentCRUD


def get_connection():
    try:
        conn = psycopg2.connect(
            host="localhost",
            database="shipping_planning",
            user="postgres",
            password="postgres",
            port="5432"
        )
        print("Подключение к БД успешно")
        return conn
    except Exception as e:
        print(f"Ошибка подключения: {e}")
        sys.exit(1)


def test_carrier_crud(conn):
    print("\n=== Тест CarrierCRUD ===")
    crud = CarrierCRUD(conn)

    test_carrier = Carrier(name="Тестовый перевозчик", contact_phone="+79991112233")
    created = crud.create(test_carrier)
    print(f"   Создан перевозчик ID={created.carrier_id}")

    read_carrier = crud.read(created.carrier_id)
    assert read_carrier.name == "Тестовый перевозчик", "Ошибка чтения"
    print(f"   Прочитан: {read_carrier.name}")

    read_carrier.name = "Обновлённый перевозчик"
    updated = crud.update(read_carrier)
    assert updated, "Ошибка обновления"
    print(f"   Обновлён: {crud.read(created.carrier_id).name}")

    found = crud.read_by_name("Обновлённый перевозчик")
    assert found is not None, "Не найден по имени"
    print(f"   Найден по имени: ID={found.carrier_id}")

    search_results = crud.search("перевозчик")
    assert len(search_results) > 0, "Поиск не работает"
    print(f"   Поиск по 'перевозчик': {len(search_results)} результатов")

    all_carriers = crud.list(limit=3)
    assert len(all_carriers) <= 3, "Лимит не работает"
    print(f"   Список (первые 3): {[c.name[:10] for c in all_carriers]}")

    deleted = crud.delete(created.carrier_id)
    assert deleted, "Ошибка удаления"
    assert crud.read(created.carrier_id) is None, "Не удалился"
    print(f"   Удалён: {'Да' if deleted else 'Нет'}")

    print("CarrierCRUD: ВСЕ ТЕСТЫ ПРОЙДЕНЫ")


def test_warehouse_crud(conn):
    print("\n=== Тест WarehouseCRUD ===")
    crud = WarehouseCRUD(conn)

    with conn.cursor() as cur:
        cur.execute("SELECT city_id FROM cities LIMIT 1")
        city_id = cur.fetchone()[0]

    test_warehouse = Warehouse(city_id=city_id, address="ул. Тестовая, д. 1")
    created = crud.create(test_warehouse)
    print(f"   Создан склад ID={created.warehouse_id}")

    read_wh = crud.read(created.warehouse_id)
    assert read_wh.address == "ул. Тестовая, д. 1", "Ошибка чтения"
    print(f"   Прочитан: {read_wh.address}")

    found = crud.find_by_city_and_address(city_id, "ул. Тестовая, д. 1")
    assert found is not None, "Не найден по адресу"
    print(f"   Найден по адресу: ID={found.warehouse_id}")

    warehouses_in_city = crud.list(city_id=city_id, limit=5)
    print(f"   Склады в городе: {len(warehouses_in_city)} шт")

    read_wh.address = "ул. Обновлённая, д. 2"
    updated = crud.update(read_wh)
    assert updated, "Ошибка обновления"
    print(f"   Обновлён адрес: {crud.read(created.warehouse_id).address}")

    deleted = crud.delete(created.warehouse_id)
    assert deleted, "Ошибка удаления"
    print(f"   Удалён: {'Да' if deleted else 'Нет'}")

    print("WarehouseCRUD: ВСЕ ТЕСТЫ ПРОЙДЕНЫ")


def test_tariff_crud(conn):
    print("\n=== Тест TariffCRUD ===")
    crud = TariffCRUD(conn)

    with conn.cursor() as cur:
        cur.execute("SELECT carrier_id FROM carriers LIMIT 1")
        carrier_id = cur.fetchone()[0]

        cur.execute("SELECT transport_type_id FROM transport_types LIMIT 1")
        transport_type_id = cur.fetchone()[0]

        cur.execute("SELECT city_id FROM cities LIMIT 2")
        city1, city2 = cur.fetchall()
        city_id1, city_id2 = city1[0], city2[0]

    test_tariff = Tariff(
        carrier_id=carrier_id,
        transport_type_id=transport_type_id,
        from_city_id=city_id1,
        to_city_id=city_id2,
        base_price=1000.0,
        price_per_km=15.5,
        min_price=1500.0,
        estimated_days=3,
        is_intracity=False
    )
    created = crud.create(test_tariff)
    print(f"   Создан тариф ID={created.tariff_id}")

    read_tariff = crud.read(created.tariff_id)
    assert read_tariff.base_price == 1000.0, "Ошибка чтения"
    print(f"   Прочитан: базовая цена={read_tariff.base_price}")

    tariffs = crud.find_tariffs(city_id1, city_id2)
    assert len(tariffs) > 0, "Не найдены тарифы для маршрута"
    print(f"   Найдено тарифов для маршрута: {len(tariffs)}")

    distance = 500
    price = crud.calculate_price(created.tariff_id, distance)
    expected = max(1000.0 + (500 * 15.5), 1500.0)
    assert price == expected, "Неверный расчёт стоимости"
    print(f"   Расчёт стоимости: {price} руб за {distance} км")

    all_tariffs = crud.list(limit=3)
    print(f"   Все тарифы (первые 3): {len(all_tariffs)} шт")

    deleted = crud.delete(created.tariff_id)
    assert deleted, "Ошибка удаления"
    print(f"   Удалён: {'Да' if deleted else 'Нет'}")

    print("TariffCRUD: ВСЕ ТЕСТЫ ПРОЙДЕНЫ")


def test_shipment_crud(conn):
    print("\n=== Тест ShipmentCRUD ===")
    crud = ShipmentCRUD(conn)

    with conn.cursor() as cur:
        cur.execute("SELECT warehouse_id FROM warehouses LIMIT 2")
        wh1, wh2 = cur.fetchall()
        from_wh, to_wh = wh1[0], wh2[0]

        cur.execute("SELECT tariff_id FROM tariffs LIMIT 1")
        tariff_id = cur.fetchone()[0]

    test_shipment = Shipment(
        description="Тестовый груз",
        weight_kg=500,
        from_warehouse_id=from_wh,
        to_warehouse_id=to_wh,
        selected_tariff_id=tariff_id,
        final_price=2500.0,
        status="created",
        created_at=datetime.now()
    )
    created = crud.create(test_shipment)
    print(f"   Создано отправление ID={created.shipment_id}")

    read_shipment = crud.read(created.shipment_id)
    assert read_shipment.description == "Тестовый груз", "Ошибка чтения"
    print(f"   Прочитано: {read_shipment.description}")

    updated = crud.update_status(created.shipment_id, "in_progress")
    assert updated, "Ошибка обновления статуса"
    print(f"   Статус обновлён: {crud.read(created.shipment_id).status}")

    in_progress = crud.list(status="in_progress", limit=5)
    print(f"   Отправлений в работе: {len(in_progress)}")

    read_shipment.description = "Обновлённое описание"
    read_shipment.weight_kg = 600
    read_shipment.final_price = 3000.0
    full_updated = crud.update(read_shipment)
    assert full_updated, "Ошибка полного обновления"
    print(f"   Полное обновление: {'Успешно' if full_updated else 'Ошибка'}")

    start = datetime.now() - timedelta(days=30)
    end = datetime.now()
    by_period = crud.get_by_period(start, end)
    print(f"   Отправлений за 30 дней: {len(by_period)}")

    deleted = crud.delete(created.shipment_id)
    assert deleted, "Ошибка удаления"
    print(f"   Удалён: {'Да' if deleted else 'Нет'}")

    print("ShipmentCRUD: ВСЕ ТЕСТЫ ПРОЙДЕНЫ")


def main():
    print("=" * 50)
    print("ТЕСТИРОВАНИЕ CRUD-КЛАССОВ")
    print("=" * 50)

    conn = get_connection()

    try:
        test_carrier_crud(conn)
        test_warehouse_crud(conn)
        test_tariff_crud(conn)
        test_shipment_crud(conn)

        print("\n" + "=" * 50)
        print("ВСЕ ТЕСТЫ УСПЕШНО ПРОЙДЕНЫ!")
        print("=" * 50)

    except AssertionError as e:
        print(f"\nТЕСТ НЕ ПРОЙДЕН: {e}")
        import traceback
        traceback.print_exc()
    except Exception as e:
        print(f"\nОШИБКА В ТЕСТАХ: {e}")
        import traceback
        traceback.print_exc()
    finally:
        conn.close()
        print("\nПодключение к БД закрыто")


if __name__ == "__main__":
    main()
