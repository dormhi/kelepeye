"""Karar motorunun girdi/çıktı modelleri. shared/schemas/*.schema.json ile birebir uyumludur."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Category = Literal["gpu", "cpu", "laptop", "desktop", "phone", "other"]


class UserContext(BaseModel):
    use_case: Literal["gaming", "rendering", "ml", "office", "mining", "unknown"] = "unknown"
    target_resolution: Literal["1080p", "1440p", "4k", "unknown"] = "unknown"
    current_cpu: str | None = None
    current_gpu: str | None = None
    budget_max: float | None = None


class Listing(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: Literal["sahibinden", "letgo"]
    listing_id: str
    url: str
    title: str
    price: float = Field(ge=0)
    currency: Literal["TRY", "USD", "EUR"] = "TRY"
    category: Category
    description: str = ""
    attributes: dict[str, str] = Field(default_factory=dict)
    city: str | None = None
    posted_at: str | None = None
    seller_type: Literal["individual", "store", "unknown"] = "unknown"
    store_name: str | None = None
    image_count: int | None = None
    user_context: UserContext | None = None

    @property
    def full_text(self) -> str:
        attrs = "\n".join(f"{k}: {v}" for k, v in self.attributes.items())
        return f"{self.title}\n{self.description}\n{attrs}"


# ---- Bağlam (API Agent tarafından doldurulur) ----

class Evidence(BaseModel):
    id: str | None = None
    source: str
    url: str
    snippet: str | None = None
    title: str | None = None


class Comparables(BaseModel):
    count: int = 0
    p25: float | None = None
    median: float | None = None
    p75: float | None = None


class StoreReviews(BaseModel):
    name: str
    rating: float | None = None
    review_count: int | None = None
    reviews: list[str] = Field(default_factory=list)
    url: str | None = None


class AnalysisContext(BaseModel):
    product_id: str | None = None
    product_confidence: float | None = None
    related_product_ids: list[str] = Field(default_factory=list)  # laptop/masaüstü içindeki CPU/GPU
    new_market_price: float | None = None
    new_market_source: str | None = None
    comparables: Comparables = Field(default_factory=Comparables)
    forum_evidence: list[Evidence] = Field(default_factory=list)
    store_reviews: StoreReviews | None = None
    current_year: int = 2026


# ---- Çıktı ----

FindingKind = Literal["positive", "risk", "suspicious", "value_reducer", "technical", "negotiation"]
Severity = Literal["info", "low", "medium", "high", "critical"]


class Finding(BaseModel):
    kind: FindingKind
    severity: Severity
    title: str
    quote: str | None = None
    explanation: str
    price_impact: float | None = None
    evidence: list[Evidence] = Field(default_factory=list)
    rule_id: str | None = None


class Pricing(BaseModel):
    listed_price: float
    new_market_price: float | None = None
    used_comparables: Comparables = Field(default_factory=Comparables)
    fair_price: float | None = None
    offer_price: float | None = None
    walk_away_price: float | None = None
    basis: str = ""


class Bottleneck(BaseModel):
    paired_with: str
    resolution: str
    assessment: Literal["none", "minor", "significant", "severe"]
    explanation: str


class ProductRef(BaseModel):
    canonical_id: str
    display_name: str
    match_confidence: float


class Analysis(BaseModel):
    product: ProductRef | None = None
    verdict: Literal["buy", "negotiate", "avoid", "insufficient_data"]
    confidence: float
    pricing: Pricing
    findings: list[Finding]
    bottleneck: Bottleneck | None = None
    questions_for_seller: list[str] = Field(default_factory=list)
    inspection_checklist: list[str] = Field(default_factory=list)
    summary: str
    meta: dict = Field(default_factory=dict)
