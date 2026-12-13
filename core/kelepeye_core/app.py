"""KelepEye Core HTTP servisi (iç ağ; dışarıya açılmaz, yalnızca backend çağırır).

Çalıştırma:  uvicorn kelepeye_core.app:create_app --factory --port 8790
"""
from __future__ import annotations

import hmac
import logging

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from karar import __version__ as engine_version
from karar.models import Analysis, AnalysisContext, Listing

from . import __version__, pipeline
from .config import CoreSettings
from .llm import LLMClient
from .usage import UsageStore

log = logging.getLogger("kelepeye_core")


class AnalyzeRequest(BaseModel):
    listing: Listing
    context: AnalysisContext = Field(default_factory=AnalysisContext)


def create_app(settings: CoreSettings | None = None, llm: LLMClient | None = None,
               usage: UsageStore | None = None) -> FastAPI:
    settings = settings or CoreSettings()
    llm = llm or LLMClient(settings.llm_base_url, settings.llm_api_key, settings.llm_model, settings.llm_timeout_s)
    usage = usage or UsageStore(settings.db_path)
    if not settings.core_key:
        log.warning("KELEPEYE_CORE_KEY boş: Core anahtarsız çalışıyor (yalnızca yerel geliştirme)")

    app = FastAPI(title="KelepEye Core", version=__version__, docs_url=None, redoc_url=None, openapi_url=None)

    def internal(x_core_key: str | None = Header(default=None)) -> None:
        if settings.core_key and not hmac.compare_digest(x_core_key or "", settings.core_key):
            raise HTTPException(401, "Geçersiz iç anahtar")

    @app.get("/health")
    def health():
        return {"ok": True, "core": __version__, "engine": engine_version, "narrator": settings.narrator,
                "model_configured": llm.configured()}

    @app.post("/v1/analyze", response_model=Analysis, response_model_exclude_none=True,
              dependencies=[Depends(internal)])
    def analyze(req: AnalyzeRequest):
        return pipeline.run(req.listing, req.context, settings, llm, usage)

    @app.get("/v1/usage", dependencies=[Depends(internal)])
    def usage_summary():
        return usage.summary()

    app.state.settings, app.state.llm, app.state.usage = settings, llm, usage
    return app

