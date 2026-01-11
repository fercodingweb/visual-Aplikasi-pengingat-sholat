# src/helpers.py
from datetime import datetime


def hhmm_to_datetime(time_str: str):
    try:
        t = datetime.strptime(time_str.split(' ')[0], '%H:%M')
        now = datetime.now()
        return now.replace(hour=t.hour, minute=t.minute, second=0, microsecond=0)
    except Exception:
        return None


def next_prayer(timings: dict):
    now = datetime.now()
    order = ['Fajr', 'Dhuhr', 'Asr', 'Maghrib', 'Isha']
    for name in order:
        dt = hhmm_to_datetime(timings.get(name) or timings.get(name.capitalize()) or '')
        if dt and dt > now:
            return name, dt
    return None, None
