import pandas as pd
import random
from datetime import datetime, timedelta

cities = [
    ("Москва", "Центральный"),
    ("Санкт-Петербург", "Северо-Западный"),
    ("Казань", "Приволжский"),
    ("Екатеринбург", "Уральский"),
    ("Новосибирск", "Сибирский"),
    ("Сочи", "Южный"),
    ("Владивосток", "Дальневосточный")
]

carriers = [
    ("Быстрая доставка", "+79161234567"),
    ("Городской курьер", "+79035556677"),
    ("Дальнобойщик", "+79251112233"),
    ("Экспресс-Логистика", "+79998887766"),
    ("ТрансГруз", "+79653334455")
]

transport_types = [
    ("Фура", 20000, 80),
    ("Малотоннажка", 3000, 50),
    ("Газель", 1500, 60),
    ("Рефрижератор", 10000, 70),
    ("Контейнеровоз", 25000, 65)
]

data = []
for i in range(100000):
    from_city, from_region = random.choice(cities)
    if random.random() > 0.3:
        to_city, to_region = random.choice([c for c in cities if c[0] != from_city])
        is_intracity = False
        distance = random.randint(300, 2000)
    else:
        to_city, to_region = from_city, from_region
        is_intracity = True
        distance = random.randint(5, 50)

    carrier_name, carrier_phone = random.choice(carriers)
    transport_type, max_weight, avg_speed = random.choice(transport_types)

    if is_intracity:
        base_price = random.randint(200, 800)
        price_per_km = random.randint(20, 40)
        min_price = random.randint(200, 500)
        estimated_days = random.randint(1, 2)
    else:
        base_price = random.randint(2000, 5000)
        price_per_km = random.randint(8, 15)
        min_price = random.randint(3000, 6000)
        estimated_days = random.randint(2, 7)

    shipment_weight = random.randint(100, max_weight - 500)
    shipment_status = random.choice(['created', 'in_progress', 'delivered'])

    created_at = datetime.now() - timedelta(days=random.randint(0, 30))

    data.append({
        'carrier_name': carrier_name,
        'carrier_phone': carrier_phone,
        'transport_type': transport_type,
        'max_weight_kg': max_weight,
        'avg_speed_kmh': avg_speed,
        'from_city': from_city,
        'from_region': from_region,
        'to_city': to_city,
        'to_region': to_region,
        'from_warehouse_address': "ул. " + random.choice(['Ленина', 'Тверская', 'Победы', 'Центральная']) + ", " + str(random.randint(1, 100)),
        'to_warehouse_address': "пр. " + random.choice(['Невский', 'Мира', 'Космонавтов', 'Ленинградский']) + ", " + str(random.randint(1, 100)),
        'base_price': base_price,
        'price_per_km': price_per_km,
        'min_price': min_price,
        'estimated_days': estimated_days,
        'is_intracity': is_intracity,
        'distance_km': distance,
        'shipment_description': random.choice(['Электроника', 'Мебель', 'Документы', 'Одежда', 'Продукты', 'Оборудование']),
        'shipment_weight_kg': shipment_weight,
        'shipment_status': shipment_status,
        'shipment_created_at': created_at.strftime("%Y-%m-%d %H:%M:%S")
    })

df = pd.DataFrame(data)
df.to_csv('data/raw_data.csv', index=False, encoding='utf-8')
print(f"Сгенерировано {len(df)} строк в raw_data.csv")
