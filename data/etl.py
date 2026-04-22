import pandas as pd
import psycopg2
import sys

DB_CONFIG = {
    "host": "localhost",
    "database": "shipping_planning",
    "user": "postgres",
    "password": "postgres",
    "port": "5432"
}


def connect_db():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("Подключение к БД установлено")
        return conn
    except Exception as e:
        print(f"Ошибка подключения: {e}")
        sys.exit(1)


def load_csv():
    try:
        df = pd.read_csv("data/raw_data.csv", encoding='utf-8')
        print(f"Загружено {len(df)} строк из CSV")
        return df
    except Exception as e:
        print(f"Ошибка загрузки CSV: {e}")
        sys.exit(1)


def run_etl(df, conn):
    cur = conn.cursor()

    print("\n=== Начало ETL ===")

    print("1. Загрузка городов...")
    cities_data = []
    for _, row in df.iterrows():
        cities_data.append((row['from_city'], row['from_region']))
        cities_data.append((row['to_city'], row['to_region']))

    cities_unique = list(set(cities_data))
    city_map = {}

    for city_name, region in cities_unique:
        cur.execute("SELECT city_id FROM cities WHERE name = %s", (city_name,))
        existing = cur.fetchone()
        if existing:
            city_map[city_name] = existing[0]
        else:
            cur.execute("INSERT INTO cities (name, region) VALUES (%s, %s) RETURNING city_id",
                        (city_name, region))
            city_map[city_name] = cur.fetchone()[0]

    print(f"   Загружено {len(city_map)} городов")

    print("2. Загрузка перевозчиков...")
    carriers_unique = df[['carrier_name', 'carrier_phone']].drop_duplicates()
    carrier_map = {}

    for _, row in carriers_unique.iterrows():
        cur.execute("SELECT carrier_id FROM carriers WHERE name = %s", (row['carrier_name'],))
        existing = cur.fetchone()
        if existing:
            carrier_map[row['carrier_name']] = existing[0]
        else:
            cur.execute("INSERT INTO carriers (name, contact_phone) VALUES (%s, %s) RETURNING carrier_id",
                        (row['carrier_name'], row['carrier_phone']))
            carrier_map[row['carrier_name']] = cur.fetchone()[0]

    print(f"   Загружено {len(carrier_map)} перевозчиков")

    print("3. Загрузка типов транспорта...")
    transport_types_unique = df[['transport_type', 'max_weight_kg', 'avg_speed_kmh']].drop_duplicates()
    transport_map = {}

    for _, row in transport_types_unique.iterrows():
        cur.execute("SELECT transport_type_id FROM transport_types WHERE name = %s", (row['transport_type'],))
        existing = cur.fetchone()
        if existing:
            transport_map[row['transport_type']] = existing[0]
        else:
            cur.execute(
                "INSERT INTO transport_types (name, max_weight_kg, avg_speed_kmh) VALUES (%s, %s, %s) RETURNING transport_type_id",
                (row['transport_type'], row['max_weight_kg'], row['avg_speed_kmh']))
            transport_map[row['transport_type']] = cur.fetchone()[0]

    print(f"   Загружено {len(transport_map)} типов транспорта")

    print("4. Загрузка складов...")
    warehouses_data = []
    for _, row in df.iterrows():
        warehouses_data.append((city_map[row['from_city']], row['from_warehouse_address']))
        warehouses_data.append((city_map[row['to_city']], row['to_warehouse_address']))

    warehouses_unique = list(set(warehouses_data))
    warehouse_map = {}

    for city_id, address in warehouses_unique:
        cur.execute("SELECT warehouse_id FROM warehouses WHERE city_id = %s AND address = %s", (city_id, address))
        existing = cur.fetchone()
        if existing:
            warehouse_map[(city_id, address)] = existing[0]
        else:
            cur.execute("INSERT INTO warehouses (city_id, address) VALUES (%s, %s) RETURNING warehouse_id",
                        (city_id, address))
            warehouse_map[(city_id, address)] = cur.fetchone()[0]

    print(f"   Загружено {len(warehouse_map)} складов")

    print("5. Загрузка расстояний между городами...")
    for _, row in df.iterrows():
        if not row['is_intracity']:
            from_id = city_map[row['from_city']]
            to_id = city_map[row['to_city']]
            cur.execute("SELECT 1 FROM city_distances WHERE from_city_id = %s AND to_city_id = %s",
                        (from_id, to_id))
            if not cur.fetchone():
                cur.execute(
                    "INSERT INTO city_distances (from_city_id, to_city_id, distance_km) VALUES (%s, %s, %s)",
                    (from_id, to_id, row['distance_km']))

    print("6. Загрузка расстояний между складами...")
    for _, row in df.iterrows():
        from_city_id = city_map[row['from_city']]
        to_city_id = city_map[row['to_city']]

        from_warehouse_id = warehouse_map[(from_city_id, row['from_warehouse_address'])]
        to_warehouse_id = warehouse_map[(to_city_id, row['to_warehouse_address'])]

        cur.execute(
            "SELECT 1 FROM warehouse_distances WHERE warehouse_from_id = %s AND warehouse_to_id = %s",
            (from_warehouse_id, to_warehouse_id))
        if not cur.fetchone():
            cur.execute(
                "INSERT INTO warehouse_distances (warehouse_from_id, warehouse_to_id, distance_km) VALUES (%s, %s, %s)",
                (from_warehouse_id, to_warehouse_id, row['distance_km']))

    print("7. Загрузка тарифов...")
    tariff_map = {}
    for _, row in df.iterrows():
        key = (carrier_map[row['carrier_name']], transport_map[row['transport_type']],
               city_map[row['from_city']], city_map[row['to_city']])

        cur.execute("""SELECT tariff_id FROM tariffs WHERE
                    carrier_id = %s AND transport_type_id = %s AND from_city_id = %s AND to_city_id = %s""", key)
        existing = cur.fetchone()
        if existing:
            tariff_id = existing[0]
        else:
            cur.execute("""INSERT INTO tariffs (carrier_id, transport_type_id, from_city_id, to_city_id,
                          base_price, price_per_km, min_price, estimated_days, is_intracity)
                          VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING tariff_id""",
                        (*key, row['base_price'], row['price_per_km'], row['min_price'],
                         row['estimated_days'], row['is_intracity']))
            tariff_id = cur.fetchone()[0]

        tariff_map[key] = tariff_id

    print(f"   Загружено {len(tariff_map)} тарифов")

    print("8. Загрузка заказов...")
    shipment_count = 0
    for _, row in df.iterrows():
        from_city_id = city_map[row['from_city']]
        to_city_id = city_map[row['to_city']]

        from_warehouse_id = warehouse_map[(from_city_id, row['from_warehouse_address'])]
        to_warehouse_id = warehouse_map[(to_city_id, row['to_warehouse_address'])]

        tariff_key = (carrier_map[row['carrier_name']], transport_map[row['transport_type']],
                      city_map[row['from_city']], city_map[row['to_city']])
        tariff_id = tariff_map[tariff_key]

        distance = row['distance_km']
        final_price = row['base_price'] + (distance * row['price_per_km'])
        final_price = max(final_price, row['min_price'])

        cur.execute("""INSERT INTO shipments (description, weight_kg, from_warehouse_id, to_warehouse_id,
                      selected_tariff_id, final_price, status, created_at)
                      VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                    (row['shipment_description'], row['shipment_weight_kg'],
                     from_warehouse_id, to_warehouse_id,
                     tariff_id, final_price, row['shipment_status'], row['shipment_created_at']))
        shipment_count += 1

    print(f"   Загружено {shipment_count} заказов")

    print("\nETL успешно завершен!")
    conn.commit()
    cur.close()


def main():
    print("=" * 50)
    print("ETL для системы планирования перевозок")
    print("=" * 50)

    conn = connect_db()
    df = load_csv()
    run_etl(df, conn)
    conn.close()

    print("\nВсе операции завершены успешно!")
    print("=" * 50)


if __name__ == "__main__":
    main()
