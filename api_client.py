import requests
import datetime

def get_prayer_times_by_city(city: str, country: str = "Indonesia") -> dict:
    """
    Return a dict of prayer times for today for given city and country.
    Example: get_prayer_times_by_city("Jakarta", "Indonesia")
    """
    try:
        today = datetime.date.today().strftime("%d-%m-%Y")
        url = f"https://api.aladhan.com/v1/timingsByCity/{today}?city={city}&country={country}&method=20"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        if data.get("code") == 200 and "data" in data:
            return data["data"]["timings"]
        else:
            print("Gagal mendapatkan data waktu sholat:", data)
            return {}
    except Exception as e:
        print("Terjadi kesalahan saat mengambil data:", e)
        return {}
