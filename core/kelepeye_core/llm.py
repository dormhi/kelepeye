"""Tek model istemcisi (OpenAI uyumlu `chat/completions`).

Sistemde tek bir dil modeli çalışır (DeepSeek v4.1 flash); model ve uç nokta ortam değişkeniyle
değişir, kod bir sağlayıcıya bağlı değildir. İlkeler (docs/CORE.md):
- Model yalnızca JSON döndürür; JSON şemaya göre doğrulanır, bozuksa bir kez yeniden istenir.
- Yanıta karışan düşünme blokları (`<think>…</think>`) ve JSON dışı metin atılır.
- Hiçbir hata dışarı fırlatılmaz: çağıran `error` alanına bakıp kurallara/şablona düşer (fail-open).
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass

import httpx
import jsonschema

from .usage import Usage

JSON_INSTRUCTION = (
    "\n\nYanıtını YALNIZCA tek bir JSON nesnesi olarak ver; JSON dışında hiçbir metin, açıklama veya "
    "kod bloğu yazma. Nesne şu JSON Şemasına uymalı:\n"
)

_THINK = re.compile(r"<think>.*?(</think>|$)", re.DOTALL | re.IGNORECASE)


@dataclass
class LLMResult:
    data: dict | None
    error: str | None
    model: str | None
    usage: Usage


def extract_json(text: str) -> dict | None:
    """Yanıttan ilk '{' ile son '}' arasını kesip çözer; düşünme bloklarını önce atar."""
    if not text:
        return None
    text = _THINK.sub("", text)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        obj = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


class LLMClient:
    def __init__(self, base_url: str, api_key: str, model: str, timeout_s: float = 30.0,
                 http: httpx.Client | None = None):
        self.base_url = (base_url or "").rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout_s = timeout_s
        self.http = http or httpx.Client(timeout=timeout_s)

    def configured(self) -> bool:
        return bool(self.base_url and self.model)

    def _post(self, body: dict) -> httpx.Response:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return self.http.post(f"{self.base_url}/chat/completions", json=body, headers=headers, timeout=self.timeout_s)

    def chat_json(self, *, step: str, system: str, user: str, schema: dict, max_tokens: int = 2000) -> LLMResult:
        t0 = time.monotonic()
        tokens_in = tokens_out = 0
        model_used = self.model
        last_error = "çağrı yapılmadı"

        def done(data, error, outcome):
            return LLMResult(data=data, error=error, model=model_used, usage=Usage(
                step=step, model=model_used, input_tokens=tokens_in or None, output_tokens=tokens_out or None,
                duration_ms=int((time.monotonic() - t0) * 1000), outcome=outcome, error=error))

        if not self.configured():
            return done(None, "model yapılandırılmamış", "error")

        messages = [
            {"role": "system", "content": system + JSON_INSTRUCTION + json.dumps(schema, ensure_ascii=False)},
            {"role": "user", "content": user},
        ]
        invalid_retries = 1   # şemaya uymayan yanıtta bir kez daha iste
        network_retries = 1   # ağ hatası / 5xx'te bir kez daha dene
        while True:
            body = {"model": self.model, "messages": messages, "temperature": 0.2, "max_tokens": max_tokens,
                    "response_format": {"type": "json_object"}}
            try:
                r = self._post(body)
            except httpx.HTTPError as e:
                last_error = f"bağlantı hatası: {type(e).__name__}"
                if network_retries > 0:
                    network_retries -= 1
                    continue
                return done(None, last_error, "error")
            if r.status_code >= 500 and network_retries > 0:
                network_retries -= 1
                last_error = f"sunucu hatası {r.status_code}"
                continue
            if r.status_code != 200:
                return done(None, f"model hatası {r.status_code}", "error")
            try:
                payload = r.json()
                choice = payload["choices"][0]
                content = choice["message"].get("content") or ""
            except (ValueError, KeyError, IndexError, TypeError):
                return done(None, "beklenmeyen yanıt biçimi", "error")
            u = payload.get("usage") or {}
            tokens_in += int(u.get("prompt_tokens") or 0)
            tokens_out += int(u.get("completion_tokens") or 0)
            model_used = payload.get("model") or self.model
            if choice.get("finish_reason") == "length":
                last_error = "yanıt kesildi"
            else:
                data = extract_json(content)
                if data is None:
                    last_error = "geçersiz JSON"
                else:
                    try:
                        jsonschema.validate(data, schema)
                        return done(data, None, "ok")
                    except jsonschema.ValidationError as e:
                        last_error = f"şemaya uymuyor: {e.message[:120]}"
            if invalid_retries > 0:
                invalid_retries -= 1
                messages = messages + [
                    {"role": "assistant", "content": content[:4000]},
                    {"role": "user", "content": f"Önceki yanıt kullanılamadı ({last_error}). Yalnızca şemaya uyan tek bir JSON nesnesi gönder."},
                ]
                continue
            return done(None, last_error, "invalid_output")
