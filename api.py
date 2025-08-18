from flask import Flask, request, jsonify
from datetime import datetime, timedelta
import requests

app = Flask(__name__)

# ---------------- Irrigation Advisor Class ----------------
class IrrigationAdvisor:
    crop_stage_days = {
        'Cotton': {'Germination': 10, 'Vegetative': 40, 'Flowering': 30, 'Maturation': 20},
        'Wheat': {'Germination': 7, 'Vegetative': 25, 'Flowering': 20, 'Maturation': 15},
        'Jowar (Sorghum)': {'Germination': 8, 'Vegetative': 30, 'Flowering': 25, 'Maturation': 20},
        'Soybean': {'Germination': 5, 'Vegetative': 20, 'Flowering': 25, 'Maturation': 20},
        'Green Gram (Moong)': {'Germination': 5, 'Vegetative': 20, 'Flowering': 15, 'Maturation': 10},
        'Urad': {'Germination': 5, 'Vegetative': 20, 'Flowering': 15, 'Maturation': 10},
        'Sesame': {'Germination': 6, 'Vegetative': 20, 'Flowering': 15, 'Maturation': 15},
        'Lentil': {'Germination': 5, 'Vegetative': 20, 'Flowering': 15, 'Maturation': 15},
        'Chili': {'Germination': 10, 'Vegetative': 30, 'Flowering': 25, 'Maturation': 20},
        'Onion': {'Germination': 10, 'Vegetative': 40, 'Flowering': 0, 'Maturation': 30},
        'Sugarcane': {'Germination': 30, 'Vegetative': 120, 'Flowering': 60, 'Maturation': 90},
        'Groundnut': {'Germination': 7, 'Vegetative': 30, 'Flowering': 20, 'Maturation': 30},
        'Tomato': {'Germination': 7, 'Vegetative': 30, 'Flowering': 20, 'Maturation': 30},
        'Brinjal': {'Germination': 7, 'Vegetative': 30, 'Flowering': 20, 'Maturation': 30},
        'Okra (Lady Finger)': {'Germination': 7, 'Vegetative': 30, 'Flowering': 20, 'Maturation': 30},
        'Cucumber': {'Germination': 7, 'Vegetative': 20, 'Flowering': 15, 'Maturation': 20},
        'Bottle Gourd': {'Germination': 7, 'Vegetative': 20, 'Flowering': 15, 'Maturation': 20},
        'Pumpkin': {'Germination': 7, 'Vegetative': 20, 'Flowering': 15, 'Maturation': 20},
        'Watermelon': {'Germination': 7, 'Vegetative': 20, 'Flowering': 15, 'Maturation': 20},
        'Mango': {'Germination': 0, 'Vegetative': 90, 'Flowering': 30, 'Maturation': 60},
        'Grapes': {'Germination': 0, 'Vegetative': 60, 'Flowering': 30, 'Maturation': 50},
        'Banana': {'Germination': 0, 'Vegetative': 80, 'Flowering': 25, 'Maturation': 50},
        'Citrus': {'Germination': 0, 'Vegetative': 90, 'Flowering': 30, 'Maturation': 60},
        'Papaya': {'Germination': 0, 'Vegetative': 60, 'Flowering': 30, 'Maturation': 60},
        'Guava': {'Germination': 0, 'Vegetative': 90, 'Flowering': 30, 'Maturation': 60},
        'Pineapple': {'Germination': 0, 'Vegetative': 120, 'Flowering': 30, 'Maturation': 90},
        'Fallow': {'Germination': 0, 'Vegetative': 0, 'Flowering': 0, 'Maturation': 0}
    }

    soil_factor_map = {
        'Vertisols': 1.2, 'Luvisols': 1.0, 'Podzols': 0.8,
        'Alfisols': 1.0, 'Saline': 0.9, 'Solonetz': 0.9,
        'Leptosols': 0.7
    }

    stage_factor_map = {
        'Germination': 1.5, 'Vegetative': 1.2, 'Flowering': 1.0,
        'Maturation': 0.8, 'Fallow': 0
    }

    def __init__(self, lat, lon):
        self.lat = lat
        self.lon = lon

    def get_soil_type(self):
        url = f"https://api.openepi.io/soil/type?lat={self.lat}&lon={self.lon}"
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        return data["properties"].get("most_probable_soil_type", "Unknown")

    def map_soil_factor(self, soil_type):
        return self.soil_factor_map.get(soil_type, 1.0)

    def get_crop_stage(self, crop_type, planting_date, current_date):
        planting_date = datetime.strptime(planting_date, '%Y-%m-%d')
        current_date = datetime.strptime(current_date, '%Y-%m-%d')
        days_since_planting = (current_date - planting_date).days
        stages = self.crop_stage_days.get(crop_type)
        if not stages:
            raise ValueError(f"Unknown crop type: {crop_type}")
        total_days = sum(stages.values())
        if days_since_planting <= stages['Germination']:
            return 'Germination'
        elif days_since_planting <= stages['Germination'] + stages['Vegetative']:
            return 'Vegetative'
        elif days_since_planting <= stages['Germination'] + stages['Vegetative'] + stages['Flowering']:
            return 'Flowering'
        elif days_since_planting <= total_days:
            return 'Maturation'
        else:
            return 'Fallow'

    def fetch_last_7_days_precip(self, current_date_str):
        current_date = datetime.strptime(current_date_str, "%Y-%m-%d")
        start_date = (current_date - timedelta(days=7)).strftime("%Y-%m-%d")
        end_date = current_date.strftime("%Y-%m-%d")
        url = (
            f"https://power.larc.nasa.gov/api/temporal/daily/point?"
            f"parameters=PRECTOTCORR&community=AG&longitude={self.lon}&latitude={self.lat}"
            f"&start={start_date.replace('-', '')}&end={end_date.replace('-', '')}&format=JSON"
        )
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        daily_precip = data['properties']['parameter']['PRECTOTCORR']
        daily_precip_fixed = {}
        for i in range(7):
            day_str = (current_date - timedelta(days=i+1)).strftime("%Y%m%d")
            val = daily_precip.get(day_str, 0.0)
            if val == -999.0:
                val = 0.0
            daily_precip_fixed[day_str] = val
        total_precip = sum(daily_precip_fixed.values())
        avg_precip = total_precip / 7
        return daily_precip_fixed, total_precip, avg_precip

    def fetch_soil_features_and_moisture(self, start_date, end_date):
        parameters = ["T2M_MAX", "T2M_MIN", "PRECTOTCORR", "WS2M", "RH2M", "ALLSKY_SFC_SW_DWN", "GWETPROF"]
        url = (
            f"https://power.larc.nasa.gov/api/temporal/daily/point?"
            f"parameters={','.join(parameters)}&community=AG&longitude={self.lon}&latitude={self.lat}"
            f"&start={start_date.replace('-', '')}&end={end_date.replace('-', '')}&format=JSON"
        )
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        features = []
        soil_moisture = 0.0
        for param in parameters:
            daily_values = data['properties']['parameter'][param]
            valid_values = {d: v for d, v in daily_values.items() if v != -999.0}
            if valid_values:
                latest_date = max(valid_values.keys())
                latest_val = valid_values[latest_date]
                if param == "GWETPROF":
                    soil_moisture = latest_val / 100.0
                else:
                    features.append(latest_val)
            else:
                features.append(0.0)
        return features, soil_moisture

    # Fetch 5-day rainfall from Open-Meteo
    def fetch_5day_rainfall(self):
        url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={self.lat}&longitude={self.lon}&daily=precipitation_sum&forecast_days=5&timezone=UTC"
        )
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        return data["daily"]["precipitation_sum"]

    def recommend_irrigation(self, sm, soil_factor, crop_stage, avg_precip, days_since_last_irrigation, future_rainfall):
        stage_factor = self.stage_factor_map.get(crop_stage, 1.0)
        effective_sm = sm * soil_factor
        base_days = 10 * stage_factor
        soil_adjust = (1 - effective_sm) * 5
        precip_adjust = -2 if avg_precip >= 5 else 2
        if days_since_last_irrigation <= 2:
            dsl_adjust = 2
        else:
            dsl_adjust = max(0, 5 - 0.3 * (days_since_last_irrigation - 2))
        # NEW: Future 5-day rainfall forecast adjustment
        forecast_rain = sum(future_rainfall)
        if forecast_rain > 20:         # heavy rain expected → postpone irrigation
            forecast_adjust = 4
        elif forecast_rain > 10:       # moderate rain → small delay
            forecast_adjust = 2
        else:                          # little/no rain → irrigate sooner
            forecast_adjust = 0
        recommended_days = base_days - soil_adjust + precip_adjust + dsl_adjust +forecast_adjust
        return max(1, round(recommended_days, 1))


# ---------------- Flask Endpoint ----------------
@app.route("/recommend-irrigation", methods=["POST"])
def recommend_irrigation():
    data = request.json
    advisor = IrrigationAdvisor(data["lat"], data["lon"])

    crop_stage = advisor.get_crop_stage(data["crop_type"], data["planting_date"], data["current_date"])
    soil_type = advisor.get_soil_type()
    soil_factor = advisor.map_soil_factor(soil_type)
    daily_precip, total_precip, avg_precip = advisor.fetch_last_7_days_precip(data["current_date"])
    start_date = (datetime.strptime(data["current_date"], "%Y-%m-%d") - timedelta(days=7)).strftime("%Y-%m-%d")
    end_date = data["current_date"]
    features, sm = advisor.fetch_soil_features_and_moisture(start_date, end_date)
    future_rainfall = advisor.fetch_5day_rainfall()
    next_irrigation_days = advisor.recommend_irrigation(sm, soil_factor, crop_stage, avg_precip, data["days_since_last_irrigation"],future_rainfall)

    return jsonify({
        "crop_type": data["crop_type"],
        "planting_date": data["planting_date"],
        "current_date": data["current_date"],
        "crop_stage": crop_stage,
        "soil_type": soil_type,
        "soil_factor": soil_factor,
        "daily_precipitation": daily_precip,
        "average_precip_mm": avg_precip,
        "future_5day_rainfall_mm": future_rainfall,
        "soil_moisture": sm,
        "recommend_next_irrigation_in_days": next_irrigation_days,
        "features": features
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
