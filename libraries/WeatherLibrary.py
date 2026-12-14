"""
Librairie Python personnalisée pour Robot Framework :
Récupère la météo du lendemain (J+1) via l'API Open-Meteo (sans clé API)
et génère un rapport HTML depuis un template.
"""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Any

import requests

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

JOURS_FR = [
    "lundi",
    "mardi",
    "mercredi",
    "jeudi",
    "vendredi",
    "samedi",
    "dimanche",
]
MOIS_FR = [
    "",
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
]

WMO_CODES_FR: dict[int, tuple[str, str]] = {
    0: ("Ciel dégagé", "☀️"),
    1: ("Principalement dégagé", "🌤️"),
    2: ("Partiellement nuageux", "⛅"),
    3: ("Couvert", "☁️"),
    45: ("Brouillard", "🌫️"),
    48: ("Brouillard givrant", "🌫️"),
    51: ("Bruine légère", "🌦️"),
    53: ("Bruine modérée", "🌦️"),
    55: ("Bruine dense", "🌧️"),
    61: ("Pluie faible", "🌦️"),
    63: ("Pluie modérée", "🌧️"),
    65: ("Pluie forte", "🌧️"),
    66: ("Pluie verglaçante faible", "🌨️"),
    67: ("Pluie verglaçante forte", "🌨️"),
    71: ("Chute de neige faible", "❄️"),
    73: ("Chute de neige modérée", "❄️"),
    75: ("Chute de neige forte", "❄️"),
    77: ("Grains de neige", "❄️"),
    80: ("Averses faibles", "🌦️"),
    81: ("Averses modérées", "🌧️"),
    82: ("Averses violentes", "⛈️"),
    85: ("Averses de neige faibles", "🌨️"),
    86: ("Averses de neige fortes", "🌨️"),
    95: ("Orage", "⛈️"),
    96: ("Orage avec grêle légère", "⛈️"),
    99: ("Orage avec forte grêle", "⛈️"),
}


def _format_date_fr(iso_date: str) -> str:
    parsed = dt.date.fromisoformat(iso_date)
    jour = JOURS_FR[parsed.weekday()]
    mois = MOIS_FR[parsed.month]
    return f"{jour.capitalize()} {parsed.day} {mois} {parsed.year}"


def _build_advice(temp_min: float, temp_max: float, rain_prob: int, wind_max: float) -> str:
    tips: list[str] = []
    if rain_prob >= 50:
        tips.append("Pensez à prendre un parapluie ou un imperméable.")
    elif rain_prob >= 25:
        tips.append("Quelques gouttes possibles, un petit parapluie peut être utile.")
    if temp_min <= 5:
        tips.append("Matinée fraîche, prévoyez un manteau chaud.")
    elif temp_max >= 26:
        tips.append("Journée chaude, pensez à bien vous hydrater et à la protection solaire.")
    elif temp_max <= 14:
        tips.append("Températures fraîches, une veste est recommandée.")
    if wind_max >= 45:
        tips.append("Vent soutenu attendu (prudence dans les déplacements).")
    if not tips:
        tips.append("Conditions agréables prévues pour demain, profitez-en !")
    return " ".join(tips)


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", value.strip())
    return cleaned.strip("_") or "ville"


class WeatherLibrary:
    """Librairie Robot Framework pour interroger Open-Meteo et générer le rapport HTML."""

    ROBOT_LIBRARY_SCOPE = "GLOBAL"

    def get_tomorrow_weather_data(self, city: str = "Toulouse") -> dict[str, Any]:
        """Récupère les prévisions météo du lendemain (J+1) pour la ville demandée."""
        geo_resp = requests.get(
            GEOCODING_URL,
            params={"name": city, "count": 5, "language": "fr", "format": "json"},
            timeout=15,
        )
        geo_resp.raise_for_status()
        results = geo_resp.json().get("results") or []
        if not results:
            raise ValueError(f"Ville introuvable sur Open-Meteo : '{city}'")

        # Privilégie une ville française si plusieurs homonymes existent
        place = next(
            (item for item in results if item.get("country_code") == "FR"),
            results[0],
        )

        lat = place["latitude"]
        lon = place["longitude"]

        forecast_resp = requests.get(
            FORECAST_URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "daily": (
                    "weather_code,temperature_2m_max,temperature_2m_min,"
                    "precipitation_probability_max,precipitation_sum,wind_speed_10m_max"
                ),
                "timezone": "auto",
                "forecast_days": 2,
            },
            timeout=15,
        )
        forecast_resp.raise_for_status()
        daily = forecast_resp.json()["daily"]

        tomorrow_iso = daily["time"][1]
        code = int(daily["weather_code"][1])
        temp_min = float(daily["temperature_2m_min"][1])
        temp_max = float(daily["temperature_2m_max"][1])
        rain_prob = int(daily["precipitation_probability_max"][1] or 0)
        rain_sum = float(daily["precipitation_sum"][1] or 0.0)
        wind_max = float(daily["wind_speed_10m_max"][1])

        condition, icon = WMO_CODES_FR.get(code, (f"Code météo {code}", "🌡️"))
        admin1 = place.get("admin1") or ""
        country = place.get("country") or ""
        region_country = ", ".join(part for part in (admin1, country) if part)

        return {
            "city": place["name"],
            "city_slug": _slugify(place["name"]),
            "region_country": region_country,
            "date": tomorrow_iso,
            "date_fr": _format_date_fr(tomorrow_iso),
            "condition": condition,
            "icon": icon,
            "temp_min": f"{temp_min:.1f}",
            "temp_max": f"{temp_max:.1f}",
            "rain_prob": str(rain_prob),
            "rain_sum": f"{rain_sum:.1f}",
            "wind_max": f"{wind_max:.1f}",
            "advice": _build_advice(temp_min, temp_max, rain_prob, wind_max),
            "latitude": f"{lat:.2f}",
            "longitude": f"{lon:.2f}",
            "generated_at": dt.datetime.now().strftime("%d/%m/%Y à %H:%M"),
        }

    def build_weather_powerpoint_report(
        self, weather_data: dict[str, Any], output_path: str
    ) -> str:
        """Génère une présentation PowerPoint 16:9 (3 slides) de la météo du lendemain."""
        from pptx import Presentation
        from pptx.dml.color import RGBColor
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.enum.text import PP_ALIGN
        from pptx.util import Inches, Pt

        bg_dark = RGBColor(15, 23, 42)
        card_dark = RGBColor(30, 41, 59)
        card_border = RGBColor(51, 65, 85)
        text_light = RGBColor(248, 250, 252)
        text_muted = RGBColor(148, 163, 184)
        accent_cyan = RGBColor(56, 189, 248)
        accent_blue = RGBColor(96, 165, 250)
        accent_orange = RGBColor(251, 146, 60)
        accent_purple = RGBColor(129, 140, 248)
        accent_green = RGBColor(52, 211, 153)

        prs = Presentation()
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)
        blank_layout = prs.slide_layouts[6]

        def set_dark_bg(slide) -> None:
            fill = slide.background.fill
            fill.solid()
            fill.fore_color.rgb = bg_dark

        def add_card(slide, left, top, width, height, fill_rgb=card_dark, border_rgb=card_border):
            shape = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
            )
            shape.adjustments[0] = 0.08
            shape.fill.solid()
            shape.fill.fore_color.rgb = fill_rgb
            shape.line.color.rgb = border_rgb
            shape.line.width = Pt(1.2)
            return shape

        def add_text(
            slide,
            left,
            top,
            width,
            height,
            text,
            size=20,
            color=text_light,
            bold=False,
            align=PP_ALIGN.LEFT,
        ):
            box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
            tf = box.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.text = str(text)
            p.alignment = align
            p.font.name = "Segoe UI"
            p.font.size = Pt(size)
            p.font.bold = bold
            p.font.color.rgb = color
            return box

        # ---------------- SLIDE 1 : COUVERTURE ----------------
        s1 = prs.slides.add_slide(blank_layout)
        set_dark_bg(s1)

        add_card(s1, 0.8, 0.7, 5.4, 0.55, fill_rgb=RGBColor(14, 42, 68), border_rgb=accent_cyan)
        add_text(
            s1, 1.0, 0.78, 5.0, 0.4,
            "RAPPORT RPA  •  ROBOT FRAMEWORK (WSL → WINDOWS)",
            size=12, color=accent_cyan, bold=True,
        )

        add_text(s1, 0.8, 1.7, 7.2, 1.3, "Bulletin Météo\ndu Lendemain", size=46, bold=True)
        add_text(
            s1, 0.8, 3.6, 7.2, 0.8,
            f"{weather_data['city']}  ({weather_data['region_country']})",
            size=24, color=accent_cyan, bold=True,
        )
        add_text(s1, 0.8, 4.45, 7.2, 0.6, weather_data["date_fr"], size=20, color=text_muted)

        # Carte résumé à droite
        add_card(s1, 8.3, 1.5, 4.2, 4.4)
        add_text(s1, 8.5, 1.85, 3.8, 1.3, weather_data["icon"], size=72, align=PP_ALIGN.CENTER)
        add_text(
            s1, 8.5, 3.35, 3.8, 0.8,
            weather_data["condition"],
            size=22, color=accent_cyan, bold=True, align=PP_ALIGN.CENTER,
        )
        add_text(
            s1, 8.5, 4.35, 3.8, 0.9,
            f"{weather_data['temp_min']} °C  →  {weather_data['temp_max']} °C",
            size=24, color=text_light, bold=True, align=PP_ALIGN.CENTER,
        )

        add_text(
            s1, 0.8, 6.6, 11.7, 0.4,
            f"Généré automatiquement le {weather_data['generated_at']}  •  Source : Open-Meteo API",
            size=12, color=text_muted,
        )

        # ---------------- SLIDE 2 : INDICATEURS CLÉS ----------------
        s2 = prs.slides.add_slide(blank_layout)
        set_dark_bg(s2)

        add_text(
            s2, 0.8, 0.6, 11.7, 0.7,
            f"Indicateurs clés — {weather_data['city']}",
            size=34, bold=True,
        )
        add_text(s2, 0.8, 1.3, 11.7, 0.45, weather_data["date_fr"], size=16, color=text_muted)

        metrics = [
            ("Température minimale", f"{weather_data['temp_min']} °C", "Prévision matinale", accent_blue, 0.8, 2.1),
            ("Température maximale", f"{weather_data['temp_max']} °C", "Pic de la journée", accent_orange, 6.9, 2.1),
            (
                "Risque de pluie",
                f"{weather_data['rain_prob']} %",
                f"Cumul estimé : {weather_data['rain_sum']} mm",
                accent_purple,
                0.8,
                4.6,
            ),
            ("Vent maximal", f"{weather_data['wind_max']} km/h", "Rafales / vent soutenu", accent_green, 6.9, 4.6),
        ]

        for label, value, sub, color, x, y in metrics:
            add_card(s2, x, y, 5.6, 2.15)
            bar = s2.shapes.add_shape(
                MSO_SHAPE.RECTANGLE, Inches(x + 0.25), Inches(y + 0.22), Inches(0.12), Inches(1.7)
            )
            bar.fill.solid()
            bar.fill.fore_color.rgb = color
            bar.line.fill.background()
            add_text(s2, x + 0.55, y + 0.22, 4.8, 0.4, label, size=15, color=text_muted, bold=True)
            add_text(s2, x + 0.55, y + 0.68, 4.8, 0.8, value, size=36, color=color, bold=True)
            add_text(s2, x + 0.55, y + 1.55, 4.8, 0.35, sub, size=13, color=text_muted)

        # ---------------- SLIDE 3 : CONSEIL RPA & TRAÇABILITÉ ----------------
        s3 = prs.slides.add_slide(blank_layout)
        set_dark_bg(s3)

        add_text(s3, 0.8, 0.6, 11.7, 0.7, "Recommandation RPA & Traçabilité", size=34, bold=True)

        add_card(s3, 0.8, 1.7, 11.7, 2.4, fill_rgb=RGBColor(14, 42, 68), border_rgb=accent_cyan)
        add_text(s3, 1.2, 1.95, 10.9, 0.45, "CONSEIL DU JOUR", size=14, color=accent_cyan, bold=True)
        add_text(s3, 1.2, 2.5, 10.9, 1.3, weather_data["advice"], size=24, color=text_light, bold=True)

        add_card(s3, 0.8, 4.5, 11.7, 2.1)
        add_text(s3, 1.2, 4.75, 10.9, 0.45, "DÉTAILS TECHNIQUES DU PIPELINE RPA", size=13, color=text_muted, bold=True)
        details = (
            f"• Ville ciblée : {weather_data['city']} ({weather_data['latitude']}, {weather_data['longitude']})\n"
            f"• Date analysée : {weather_data['date']} ({weather_data['date_fr']})\n"
            f"• Orchestration : Robot Framework (WSL) → Open-Meteo API → python-pptx → Remote Library Windows\n"
            f"• Horodatage : {weather_data['generated_at']}"
        )
        add_text(s3, 1.2, 5.2, 10.9, 1.3, details, size=14, color=text_light)

        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        prs.save(str(out))
        return str(out)

    def extract_powerpoint_text(self, pptx_path: str) -> str:
        """Extrait tout le texte d'un fichier .pptx pour vérification automatisée."""
        from pptx import Presentation

        prs = Presentation(pptx_path)
        chunks: list[str] = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    chunks.append(shape.text_frame.text)
        return "\n".join(chunks)
