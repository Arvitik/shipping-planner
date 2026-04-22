import os
import sys
import pandas as pd
import numpy as np
import logging
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import r2_score, mean_absolute_error
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="ML Price Prediction Service", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500", "http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger = logging.getLogger(__name__)

model: RandomForestRegressor = None
transport_encoder: LabelEncoder = None
model_metrics: dict = {}

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "raw_data.csv")


def train_model():
    global model, transport_encoder, model_metrics

    logger.info("Загрузка данных для обучения...")
    df = pd.read_csv(DATA_PATH)

    df["actual_price"] = (
        df["base_price"] + df["price_per_km"] * df["distance_km"]
    ).clip(lower=df["min_price"])

    transport_encoder = LabelEncoder()
    df["transport_type_enc"] = transport_encoder.fit_transform(df["transport_type"])

    features = [
        "distance_km",
        "shipment_weight_kg",
        "is_intracity",
        "transport_type_enc",
        "max_weight_kg",
        "avg_speed_kmh",
        "base_price",
        "price_per_km",
        "min_price",
        "estimated_days",
    ]

    df["is_intracity"] = df["is_intracity"].map({True: 1, False: 0, "True": 1, "False": 0})

    X = df[features]
    y = df["actual_price"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    logger.info(f"Обучение RandomForest на {len(X_train)} примерах...")
    model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    r2 = r2_score(y_test, y_pred)
    mae = mean_absolute_error(y_test, y_pred)

    model_metrics = {
        "r2_score": round(r2, 4),
        "mae_rub": round(mae, 2),
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "features": features,
    }

    logger.info(f"Модель обучена. R²={r2:.4f}, MAE={mae:.2f} руб.")


TRANSPORT_TYPES = ["Газель", "Контейнеровоз", "Малотоннажка", "Рефрижератор", "Фура"]


@app.on_event("startup")
def startup_event():
    train_model()


@app.get("/predict-price")
def predict_price(
    distance_km: float = Query(..., gt=0, description="Расстояние в км"),
    weight_kg: int = Query(..., gt=0, description="Вес груза в кг"),
    is_intracity: bool = Query(False, description="Внутригородская перевозка"),
    transport_type: str = Query("Газель", description=f"Тип транспорта: {', '.join(TRANSPORT_TYPES)}"),
    max_weight_kg: int = Query(1500, gt=0, description="Грузоподъёмность транспорта в кг"),
    avg_speed_kmh: int = Query(60, gt=0, description="Средняя скорость транспорта км/ч"),
    base_price: float = Query(3000.0, gt=0, description="Базовая цена тарифа"),
    price_per_km: float = Query(10.0, gt=0, description="Цена за км"),
    min_price: float = Query(3000.0, gt=0, description="Минимальная цена тарифа"),
    estimated_days: int = Query(3, gt=0, description="Расчётное время доставки в днях"),
):
    if model is None:
        raise HTTPException(status_code=503, detail="Модель ещё не обучена")

    if transport_type not in TRANSPORT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Неизвестный тип транспорта. Допустимые: {TRANSPORT_TYPES}"
        )

    transport_enc = transport_encoder.transform([transport_type])[0]

    X = np.array([[
        distance_km,
        weight_kg,
        1 if is_intracity else 0,
        transport_enc,
        max_weight_kg,
        avg_speed_kmh,
        base_price,
        price_per_km,
        min_price,
        estimated_days,
    ]])

    predicted_price = float(model.predict(X)[0])
    formula_price = max(base_price + price_per_km * distance_km, min_price)

    return {
        "predicted_price_rub": round(predicted_price, 2),
        "formula_price_rub": round(formula_price, 2),
        "difference_rub": round(predicted_price - formula_price, 2),
        "input": {
            "distance_km": distance_km,
            "weight_kg": weight_kg,
            "is_intracity": is_intracity,
            "transport_type": transport_type,
        },
    }


@app.get("/model-info")
def model_info():
    if not model_metrics:
        raise HTTPException(status_code=503, detail="Модель ещё не обучена")
    return {
        "model": "RandomForestRegressor",
        "n_estimators": 100,
        "metrics": model_metrics,
        "description": (
            "Модель обучена на исторических данных перевозок. "
            "Предсказывает итоговую стоимость доставки на основе "
            "параметров маршрута, груза и тарифа."
        ),
    }


@app.get("/health")
def health():
    return {"status": "healthy", "service": "ml", "model_ready": model is not None}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)
