# src/city_loader.py
import os
import json
import requests
from typing import List

PROV_URL = "https://ibnux.github.io/data-indonesia/1.0/provinsi.json"
KABUPATEN_URL = "https://ibnux.github.io/data-indonesia/1.0/kabupaten/{prov_id}.json"

CACHE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'resources', 'indonesia_cities.json')


def build_or_load_city_list(force_refresh: bool = False) -> List[str]:
    os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
    if os.path.exists(CACHE_PATH) and not force_refresh:
        try:
            with open(CACHE_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list) and data:
                    return data
        except Exception:
            pass

    cities = []
    try:
        prov_resp = requests.get(PROV_URL, timeout=10)
        prov_resp.raise_for_status()
        provinces = prov_resp.json()
        for prov in provinces:
            prov_id = prov.get('id')
            if not prov_id:
                continue
            try:
                url = KABUPATEN_URL.format(prov_id=prov_id)
                r = requests.get(url, timeout=10)
                r.raise_for_status()
                kab_list = r.json()
                for kab in kab_list:
                    name = kab.get('nama') or kab.get('name') or ''
                    if name:
                        cities.append(name)
            except Exception:
                continue
    except Exception as e:
        print('Gagal mengunduh daftar provinsi/kota:', e)

    cities = sorted(list(dict.fromkeys(cities)))
    try:
        with open(CACHE_PATH, 'w', encoding='utf-8') as f:
            json.dump(cities, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    return cities
