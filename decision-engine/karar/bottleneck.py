"""CPU <-> GPU darboğaz ve uyum analizi."""
from __future__ import annotations

from .catalog import Product, best_match
from .models import Bottleneck, Finding, Listing

# GPU'yu besleyebilmek için gereken CPU endeksi = gpu_index * k  (çözünürlük arttıkça CPU yükü azalır)
RES_FACTOR = {"1080p": 0.50, "1440p": 0.38, "4k": 0.25}


def assess(cpu: Product, gpu: Product, resolution: str) -> Bottleneck:
    res = resolution if resolution in RES_FACTOR else "1080p"
    need = gpu.perf_index * RES_FACTOR[res]
    ratio = cpu.perf_index / need
    if ratio >= 1.0:
        a, msg = "none", f"{cpu.name}, {gpu.name} kartını {res} çözünürlükte rahatça besler."
    elif ratio >= 0.85:
        a, msg = "minor", f"{res} çözünürlükte {cpu.name} bazı CPU ağırlıklı oyunlarda {gpu.name} kartını tam besleyemez (yaklaşık %{(1-ratio)*100:.0f} kayıp)."
    elif ratio >= 0.7:
        a, msg = "significant", f"{cpu.name}, {gpu.name} için {res} çözünürlükte belirgin darboğaz yapar (yaklaşık %{(1-ratio)*100:.0f} performans kaybı). Kartın parasının bir kısmı boşa gider."
    else:
        a, msg = "severe", f"{cpu.name} ile {gpu.name} {res} çözünürlükte ciddi darboğaz yapar (%{(1-ratio)*100:.0f}+ kayıp). Önce işlemci yükseltmesi düşünülmeli."
    if a != "none" and res == "1080p":
        msg += " Daha yüksek çözünürlükte (1440p/4K) darboğaz azalır."
    return Bottleneck(paired_with=cpu.name if gpu else gpu.name, resolution=res, assessment=a, explanation=msg)


def analyze(listing: Listing, product: Product | None, related: list[Product]) -> tuple[Bottleneck | None, list[Finding]]:
    findings: list[Finding] = []
    uc = listing.user_context
    res = (uc.target_resolution if uc else "unknown")
    res = "1080p" if res == "unknown" else res

    cpu = gpu = None
    if product and product.kind == "gpu":
        gpu = product
        if uc and uc.current_cpu:
            m = best_match(uc.current_cpu, "cpu")
            cpu = m.product if m else None
    elif product and product.kind == "cpu":
        cpu = product
        if uc and uc.current_gpu:
            m = best_match(uc.current_gpu, "gpu")
            gpu = m.product if m else None
    else:  # laptop/desktop: ilan içindeki parçalar
        cpu = next((p for p in related if p.kind == "cpu"), None)
        gpu = next((p for p in related if p.kind == "gpu"), None)

    # Katalog notları (genel teknik bilgi)
    for p in [x for x in (product, *related) if x]:
        for note in p.notes:
            findings.append(Finding(kind="technical", severity="info", title=f"{p.name}: bilinen nokta",
                                    explanation=note, rule_id="catalog_note"))

    # VRAM uyarısı
    if gpu and gpu.vram_gb is not None:
        if gpu.vram_gb <= 6 or (gpu.vram_gb <= 8 and res in ("1440p", "4k")):
            findings.append(Finding(kind="technical", severity="medium", title=f"{gpu.vram_gb}GB VRAM sınırlı",
                                    explanation=f"{gpu.vram_gb}GB VRAM, güncel oyunlarda {res} yüksek doku ayarlarında takılma/stuttering yapabilir; ayarların düşürülmesi gerekebilir.",
                                    rule_id="vram_limit"))
    # Güç kaynağı uyarısı
    if gpu and gpu.tdp_w and gpu.tdp_w >= 285 and listing.category == "gpu":
        findings.append(Finding(kind="technical", severity="low", title="Güçlü PSU gerekir",
                                explanation=f"{gpu.name} ~{gpu.tdp_w}W çekiyor; en az {max(650, (gpu.tdp_w + 250) // 50 * 50)}W kaliteli (80+ Gold) bir güç kaynağı önerilir.",
                                rule_id="psu_requirement"))
    if uc and uc.use_case == "ml" and gpu and gpu.id.startswith("gpu/amd"):
        findings.append(Finding(kind="technical", severity="medium", title="ML için CUDA yok",
                                explanation="Makine öğrenmesi iş yüklerinde ekosistem büyük ölçüde CUDA'ya dayalı; AMD kartlarda ROCm desteği modele göre değişir.",
                                rule_id="ml_cuda"))

    if cpu and gpu and cpu.perf_index and gpu.perf_index:
        b = assess(cpu, gpu, res)
        b.paired_with = cpu.name if product is gpu else gpu.name
        if b.assessment in ("significant", "severe"):
            findings.append(Finding(kind="technical", severity="high" if b.assessment == "severe" else "medium",
                                    title="Darboğaz", explanation=b.explanation, rule_id="bottleneck"))
        return b, findings
    return None, findings
