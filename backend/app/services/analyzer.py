import asyncio
import json
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.config import Settings
from app.models import HourSample, SlotWeather


@dataclass(frozen=True)
class AnalysisResult:
    score: int
    summary: str
    best_hours: list[str]
    provider: str


class Analyzer(Protocol):
    provider_name: str

    async def analyze(self, slot_weather: SlotWeather, fish_type: str, context: str) -> AnalysisResult:
        ...


def _clamp(value: float, min_value: float, max_value: float) -> float:
    return max(min_value, min(max_value, value))


def _normalize_fish_name(fish_type: str) -> str:
    return fish_type.strip().lower()


def _sample_score(sample: HourSample, fish: str) -> float:
    score = 0.0
    if 1.5 <= sample.wind_speed_ms <= 5:
        score += 0.7
    if sample.precipitation_mm <= 0.5:
        score += 0.5
    if sample.cloud_cover_pct >= 50:
        score += 0.3

    if "щук" in fish or "pike" in fish:
        if 8 <= sample.temperature_c <= 18:
            score += 0.9
    elif "карп" in fish or "carp" in fish:
        if 18 <= sample.temperature_c <= 27:
            score += 1.0
    elif "судак" in fish or "zander" in fish:
        if 10 <= sample.temperature_c <= 20:
            score += 0.8
    return score


class RulesAnalyzer:
    provider_name = "rules"

    async def analyze(self, slot_weather: SlotWeather, fish_type: str, context: str) -> AnalysisResult:
        fish = _normalize_fish_name(fish_type)
        score = 5.0
        reasons: list[str] = []

        pressure_jump = abs(slot_weather.pressure_delta_mmhg_6h)
        if pressure_jump > 5:
            score -= 2.5
            reasons.append("резкий скачок давления ухудшает активность")
        elif pressure_jump <= 2:
            score += 1.0
            reasons.append("давление стабильно")

        if slot_weather.avg_wind_speed_ms > 8:
            score -= 1.5
            reasons.append("сильный ветер снижает клев")
        elif 1.5 <= slot_weather.avg_wind_speed_ms <= 5:
            score += 0.8
            reasons.append("умеренный ветер благоприятен")

        if slot_weather.avg_precip_mm > 2:
            score -= 1.2
            reasons.append("интенсивные осадки ухудшают условия")

        if 0.35 <= slot_weather.moon_phase_fraction <= 0.65:
            score += 0.4
            reasons.append("фаза луны нейтрально-положительная")

        if "щук" in fish or "pike" in fish:
            if slot_weather.avg_cloud_cover_pct >= 60:
                score += 1.0
                reasons.append("пасмурность повышает шанс для щуки")
            if 8 <= slot_weather.avg_temp_c <= 18:
                score += 0.8
                reasons.append("температура комфортна для щуки")
        elif "карп" in fish or "carp" in fish:
            if 18 <= slot_weather.est_water_temp_c <= 26:
                score += 1.5
                reasons.append("температура воды подходит для карпа")
            else:
                score -= 0.8
                reasons.append("температура воды не оптимальна для карпа")
        elif "судак" in fish or "zander" in fish:
            if slot_weather.slot.value in {"morning", "evening"}:
                score += 1.0
                reasons.append("для судака этот слот обычно активнее")
            if pressure_jump <= 2:
                score += 0.6
                reasons.append("стабильное давление помогает судаку")

        score_int = int(round(_clamp(score, 0, 10)))
        best_hours = self._best_hours(slot_weather.hour_samples, fish)

        if not reasons:
            reasons = ["условия близки к нейтральным"]
        summary = "; ".join(reasons[:3]).strip()
        return AnalysisResult(
            score=score_int,
            summary=summary,
            best_hours=best_hours,
            provider=self.provider_name,
        )

    def _best_hours(self, samples: list[HourSample], fish: str) -> list[str]:
        ranked = sorted(samples, key=lambda s: _sample_score(s, fish), reverse=True)
        best = [s.time.strftime("%H:%M") for s in ranked[:2]]
        return best if best else []


class LLMAnalyzer:
    def __init__(self, client: httpx.AsyncClient, settings: Settings, provider_name: str) -> None:
        self.client = client
        self.settings = settings
        self.provider_name = provider_name
        self._fallback = RulesAnalyzer()

    async def analyze(self, slot_weather: SlotWeather, fish_type: str, context: str) -> AnalysisResult:
        try:
            payload = await self._request_llm(slot_weather, fish_type, context)
            return AnalysisResult(
                score=int(_clamp(int(payload["score"]), 0, 10)),
                summary=str(payload["summary"]),
                best_hours=[str(item) for item in payload.get("best_hours", [])][:4],
                provider=self.provider_name,
            )
        except Exception:
            fallback = await self._fallback.analyze(slot_weather, fish_type, context)
            return AnalysisResult(
                score=fallback.score,
                summary=fallback.summary,
                best_hours=fallback.best_hours,
                provider=f"{self.provider_name}->rules",
            )

    async def _request_llm(self, slot_weather: SlotWeather, fish_type: str, context: str) -> dict:
        prompt = (
            "Ты эксперт-ихтиолог. Проанализируй погодные условия и оцени клев.\n"
            "Верни строго JSON вида: {\"score\": int 0-10, \"summary\": str, "
            "\"best_hours\": [\"HH:MM\", \"HH:MM\"]}.\n"
            f"Рыба: {fish_type}. Регион: {context}. Слот: {slot_weather.slot.value}. Дата: {slot_weather.date}.\n"
            f"Температура воздуха: {slot_weather.avg_temp_c} C; "
            f"Температура воды(оценка): {slot_weather.est_water_temp_c} C; "
            f"Давление: {slot_weather.avg_pressure_hpa} hPa; "
            f"Изменение давления за ~6ч: {slot_weather.pressure_delta_mmhg_6h} мм рт.ст.; "
            f"Ветер: {slot_weather.avg_wind_speed_ms} м/с, направление {slot_weather.avg_wind_dir_deg} град.; "
            f"Осадки: {slot_weather.avg_precip_mm} мм; Облачность: {slot_weather.avg_cloud_cover_pct}%; "
            f"Фаза луны: {slot_weather.moon_phase_fraction}."
        )

        last_error: Exception | None = None
        for attempt in range(self.settings.llm_retries + 1):
            try:
                if self.provider_name == "gemini":
                    return await self._request_gemini(prompt)
                return await self._request_openai(prompt)
            except Exception as exc:  # noqa: BLE001 - single retry path
                last_error = exc
                if attempt >= self.settings.llm_retries:
                    break
                await asyncio.sleep(0.25 * (attempt + 1))

        raise RuntimeError(f"LLM request failed: {last_error}") from last_error

    async def _request_gemini(self, prompt: str) -> dict:
        if not self.settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured")

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.settings.gemini_model}:generateContent"
        )
        params = {"key": self.settings.gemini_api_key}
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "response_mime_type": "application/json",
            },
        }
        response = await self.client.post(url, params=params, json=body)
        response.raise_for_status()
        data = response.json()
        text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
        )
        return _extract_json_object(text)

    async def _request_openai(self, prompt: str) -> dict:
        if not self.settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured")

        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {self.settings.openai_api_key}"}
        body = {
            "model": self.settings.openai_model,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": "Ты эксперт-ихтиолог. Всегда отвечай только корректным JSON.",
                },
                {"role": "user", "content": prompt},
            ],
        }
        response = await self.client.post(url, headers=headers, json=body)
        response.raise_for_status()
        data = response.json()
        text = data["choices"][0]["message"]["content"]
        return _extract_json_object(text)


def _extract_json_object(text: str) -> dict:
    text = text.strip()
    if text.startswith("{") and text.endswith("}"):
        return json.loads(text)

    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        return json.loads(text[start : end + 1])
    raise ValueError("LLM response does not contain JSON object")


def build_analyzer(client: httpx.AsyncClient, settings: Settings) -> Analyzer:
    if settings.analysis_provider == "gemini":
        return LLMAnalyzer(client=client, settings=settings, provider_name="gemini")
    if settings.analysis_provider == "openai":
        return LLMAnalyzer(client=client, settings=settings, provider_name="openai")
    return RulesAnalyzer()

