from __future__ import annotations

import asyncio
import math
import re
from urllib.parse import quote_plus, urlparse
from typing import Any

import httpx

from models import HospitalOut


PHOTON_URL = "https://photon.komoot.io/api"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
CLEARBIT_SUGGEST_URL = "https://autocomplete.clearbit.com/v1/companies/suggest"
BING_SEARCH_URL = "https://www.bing.com/search"
REQUEST_HEADERS = {
    # Public geocoding endpoints commonly require a descriptive user-agent.
    "User-Agent": "clawbot-symptom-checker/1.0 (educational project)",
    "Accept": "application/json",
}
WEBSITE_EXCLUDED_HOST_TOKENS = {
    "bing",
    "microsoft",
    "google",
    "facebook",
    "instagram",
    "linkedin",
    "twitter",
    "youtube",
    "practo",
    "justdial",
    "yelp",
    "wikipedia",
    "wikidata",
    "map",
    "goibibo",
    "tripadvisor",
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return radius * c


async def geocode_location(location: str) -> tuple[float, float] | None:
    params = {"q": location, "limit": 1}
    async with httpx.AsyncClient(timeout=12) as client:
        try:
            response = await client.get(PHOTON_URL, params=params, headers=REQUEST_HEADERS)
            response.raise_for_status()
            data = response.json()

            features = data.get("features", [])
            if features:
                coordinates = features[0].get("geometry", {}).get("coordinates", [])
                if len(coordinates) == 2:
                    lon, lat = float(coordinates[0]), float(coordinates[1])
                    return lat, lon
        except Exception:
            # Fall through to Nominatim if Photon rejects the request.
            pass

        nominatim_params = {"q": location, "format": "jsonv2", "limit": 1}
        response = await client.get(NOMINATIM_URL, params=nominatim_params, headers=REQUEST_HEADERS)
        response.raise_for_status()
        nominatim_data = response.json()

    if not nominatim_data:
        return None

    first = nominatim_data[0]
    if "lat" not in first or "lon" not in first:
        return None

    lat, lon = float(first["lat"]), float(first["lon"])
    return lat, lon


def _overpass_query(lat: float, lon: float) -> str:
    return f"""
[out:json][timeout:20];
(
  node["amenity"="hospital"](around:10000,{lat},{lon});
  way["amenity"="hospital"](around:10000,{lat},{lon});
  relation["amenity"="hospital"](around:10000,{lat},{lon});
  node["amenity"="clinic"](around:10000,{lat},{lon});
  way["amenity"="clinic"](around:10000,{lat},{lon});
  relation["amenity"="clinic"](around:10000,{lat},{lon});
);
out center tags;
""".strip()


def _extract_lat_lon(element: dict[str, Any]) -> tuple[float, float] | None:
    if "lat" in element and "lon" in element:
        return float(element["lat"]), float(element["lon"])
    center = element.get("center")
    if center and "lat" in center and "lon" in center:
        return float(center["lat"]), float(center["lon"])
    return None


def _normalize_website(raw_url: str | None) -> str:
    if not raw_url:
        return ""

    candidate = raw_url.strip()
    if not candidate:
        return ""

    parsed = urlparse(candidate)
    if not parsed.scheme:
        candidate = f"https://{candidate}"
        parsed = urlparse(candidate)

    if parsed.scheme not in {"http", "https"}:
        return ""

    if not parsed.netloc:
        return ""

    return candidate


def _looks_like_matching_website(hospital_name: str, website_url: str) -> bool:
    parsed = urlparse(website_url)
    host = parsed.netloc.lower().replace("www.", "")
    host_core = host.split(":")[0]
    host_core = ".".join(host_core.split(".")[:-1]) if "." in host_core else host_core
    host_compact = re.sub(r"[^a-z0-9]", "", host_core)

    name_tokens = [
        token
        for token in re.findall(r"[a-z0-9]+", hospital_name.lower())
        if len(token) >= 4 and token not in {"hospital", "clinic", "medical", "health", "care", "center"}
    ]

    if not name_tokens:
        return True

    return any(token in host_compact for token in name_tokens)


def _host_is_excluded(website_url: str) -> bool:
    host = urlparse(website_url).netloc.lower().replace("www.", "")
    return any(token in host for token in WEBSITE_EXCLUDED_HOST_TOKENS)


def _build_website_search_link(hospital_name: str, location: str) -> str:
    query = quote_plus(f"{hospital_name} {location} official website")
    return f"https://www.bing.com/search?q={query}"


async def _discover_official_website(client: httpx.AsyncClient, hospital_name: str, location: str) -> str:
    # 1) Fast company-domain suggestion source.
    try:
        response = await client.get(
            CLEARBIT_SUGGEST_URL,
            params={"query": hospital_name},
            headers=REQUEST_HEADERS,
        )
        response.raise_for_status()
        for entry in response.json():
            normalized = _normalize_website(f"https://{entry.get('domain', '')}")
            if not normalized or _host_is_excluded(normalized):
                continue
            if _looks_like_matching_website(hospital_name, normalized):
                return normalized
    except Exception:
        pass

    # 2) Search fallback.
    query = f"{hospital_name} {location} official website"
    try:
        response = await client.get(
            BING_SEARCH_URL,
            params={"q": query},
            headers={**REQUEST_HEADERS, "User-Agent": "Mozilla/5.0"},
            follow_redirects=True,
        )
        response.raise_for_status()
    except Exception:
        return ""

    html = response.text
    hrefs = re.findall(r'<li class="b_algo"[\s\S]*?<h2><a href="([^"]+)"', html)
    if not hrefs:
        hrefs = re.findall(r'<h2><a href="([^"]+)"', html)

    candidates: list[str] = []
    for href in hrefs[:20]:
        normalized = _normalize_website(href)
        if not normalized or _host_is_excluded(normalized):
            continue
        if _looks_like_matching_website(hospital_name, normalized):
            return normalized
        candidates.append(normalized)

    return candidates[0] if candidates else ""


async def _enrich_hospital_websites(hospitals: list[HospitalOut], location: str) -> list[HospitalOut]:
    missing = [h for h in hospitals if not h.website]
    if not missing:
        return hospitals

    async with httpx.AsyncClient(timeout=15) as client:
        tasks = [_discover_official_website(client, h.name, location) for h in missing]
        discovered = await asyncio.gather(*tasks, return_exceptions=True)

    update_map: dict[str, str] = {}
    for hospital, found in zip(missing, discovered):
        if isinstance(found, str) and found:
            update_map[hospital.maps_link] = found

    enriched: list[HospitalOut] = []
    for item in hospitals:
        website = update_map.get(item.maps_link, item.website)
        if not website:
            website = _build_website_search_link(item.name, location)

        enriched.append(
            HospitalOut(
                name=item.name,
                address=item.address,
                phone=item.phone,
                website=website,
                maps_link=item.maps_link,
                distance_km=item.distance_km,
            )
        )
    return enriched


def _build_maps_link(element: dict[str, Any], lat: float, lon: float) -> str:
    osm_type = element.get("type")
    osm_id = element.get("id")
    if osm_type in {"node", "way", "relation"} and osm_id is not None:
        return f"https://www.openstreetmap.org/{osm_type}/{osm_id}"
    return f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}"


def _to_hospital(element: dict[str, Any], origin_lat: float, origin_lon: float) -> HospitalOut | None:
    coords = _extract_lat_lon(element)
    if not coords:
        return None

    lat, lon = coords
    tags = element.get("tags", {})
    name = tags.get("name") or "Unnamed facility"
    address = ", ".join(
        part
        for part in [
            tags.get("addr:housenumber"),
            tags.get("addr:street"),
            tags.get("addr:city"),
        ]
        if part
    ) or "Address not available"

    phone = tags.get("phone") or tags.get("contact:phone") or "Not listed"
    website = _normalize_website(tags.get("website") or tags.get("contact:website"))
    if website and not _looks_like_matching_website(name, website):
        website = ""
    maps_link = _build_maps_link(element, lat, lon)
    distance_km = round(haversine_km(origin_lat, origin_lon, lat, lon), 2)

    return HospitalOut(
        name=name,
        address=address,
        phone=phone,
        website=website,
        maps_link=maps_link,
        distance_km=distance_km,
    )


def filter_by_specialist(hospitals: list[HospitalOut], specialist: str) -> list[HospitalOut]:
    specialist_lower = specialist.lower()
    keyword_map = {
        "cardio": ["heart", "cardio"],
        "derma": ["skin", "derma"],
        "ent": ["ent", "ear", "nose", "throat"],
        "neurology": ["neuro", "brain"],
        "orthopedic": ["ortho", "bone", "joint"],
        "pediatric": ["child", "pediatric"],
    }

    keywords = ["clinic", "hospital"]
    for key, values in keyword_map.items():
        if key in specialist_lower:
            keywords.extend(values)

    preferred = [
        h for h in hospitals if any(token in h.name.lower() or token in h.address.lower() for token in keywords)
    ]
    return preferred or hospitals


async def fetch_nearby_hospitals(location: str, specialist: str) -> list[HospitalOut]:
    geo = await geocode_location(location)
    if not geo:
        return []

    lat, lon = geo
    query = _overpass_query(lat, lon)

    data: dict[str, Any] | None = None
    async with httpx.AsyncClient(timeout=25) as client:
        for endpoint in OVERPASS_URLS:
            try:
                response = await client.post(endpoint, data={"data": query}, headers=REQUEST_HEADERS)
                response.raise_for_status()
                data = response.json()
                break
            except Exception:
                continue

    if not data:
        return []

    hospitals: list[HospitalOut] = []
    for element in data.get("elements", []):
        hospital = _to_hospital(element, lat, lon)
        if hospital:
            hospitals.append(hospital)

    deduped: dict[str, HospitalOut] = {}
    for item in sorted(hospitals, key=lambda h: h.distance_km):
        # Include rounded distance to avoid merging similarly named hospitals at different locations.
        key = f"{item.name.lower()}:{item.address.lower()}:{round(item.distance_km, 1)}"
        if key not in deduped:
            deduped[key] = item

    filtered = filter_by_specialist(list(deduped.values()), specialist)
    top = sorted(filtered, key=lambda h: h.distance_km)[:10]
    return await _enrich_hospital_websites(top, location)
