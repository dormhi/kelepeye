"""Analiz akışı (M0): deterministik motor → anlatım (model veya şablon) → denetim.

Kimlik, ilan türü kapısı ve fiyat zekâsı sonraki kilometre taşlarında bu akışa adım olarak eklenir
(docs/CORE.md §2.2). Her adım `meta.trace`'e yazılır; modelin kullanılamadığı durumlar `meta.degraded`'e.
Model hiçbir zaman sayı üretmez: fiyatlar motordan gelir, özet `narrative.apply_llm` ile denetlenir.
"""
from __future__ import annotations

import time

from karar import analyze as engine_analyze
from karar import narrative
from karar.models import Analysis, AnalysisContext, Listing

from . import __version__
from .config import CoreSettings
from .llm import LLMClient
from .usage import UsageStore


def run(listing: Listing, ctx: AnalysisContext, settings: CoreSettings, llm: LLMClient,
        usage: UsageStore | None = None) -> Analysis:
    trace: list[dict] = []
    degraded: list[str] = []

    t = time.monotonic()
    a = engine_analyze(listing, ctx, use_llm=False)  # motor hiçbir zaman kendi başına model çağırmaz
    trace.append({"step": "engine", "ms": int((time.monotonic() - t) * 1000), "outcome": "ok"})

    if settings.narrator == "llm":
        if not llm.configured():
            degraded.append("model_not_configured")
            trace.append({"step": "narrate", "ms": 0, "outcome": "skipped"})
        else:
            res = llm.chat_json(step="narrate", system=narrative.SYSTEM,
                                user=narrative.build_user_message(a, listing, ctx.forum_evidence, ctx.store_reviews),
                                schema=narrative.OUTPUT_SCHEMA)
            if usage:
                usage.record(res.usage)
            trace.append({"step": "narrate", "ms": res.usage.duration_ms, "outcome": res.usage.outcome})
            if res.data is None:
                degraded.append("model_unavailable")
                a.meta["llm_error"] = res.error
            else:
                t = time.monotonic()
                try:
                    report = narrative.apply_llm(a, listing, ctx.forum_evidence, res.data)
                except Exception as e:  # son güvenlik ağı: denetim çökerse şablonla devam
                    report = {"error": type(e).__name__}
                    degraded.append("validation_failed")
                else:
                    a.meta["narrator"] = res.model
                    if report.get("summary_rejected"):
                        degraded.append("summary_rejected")
                a.meta["validation"] = report
                trace.append({"step": "validate", "ms": int((time.monotonic() - t) * 1000), "outcome": "ok"})

    a.meta["core_version"] = __version__
    a.meta["trace"] = trace
    a.meta["degraded"] = degraded
    return a
