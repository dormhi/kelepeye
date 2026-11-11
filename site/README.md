# KelepEye sitesi

`kelepeye.dormhi.com` adresindeki tanıtım sayfası (`index.html`) ve uygulamalı demo (`demo/`).
Statik HTML/CSS/JS; build adımı, framework, çerez, analiz aracı veya dış kaynak (font, CDN) yok.

| Dosya | İçerik |
|---|---|
| `index.html`, `assets/landing.css` | Tanıtım sayfası |
| `demo/` | Kurgusal ilan sitesi "örnekpazar" üzerinde eklenti akışı |
| `demo/data.js` | **Otomatik üretilir.** Demo ilanlarının karar motoru çıktısı |
| `assets/base.css`, `assets/panel.js`, `assets/theme.js` | Ortak tasarım belirteçleri, panel çizimi, tema |
| `tools/build_demo_data.py` | `data.js` üreticisi (yayına girmez) |

`tools/` ve bu README yayına girmez.

## Demo verisi

Demo ilanları ve örnek fiyatlar tek yerde durur: `extension/demo/`. Değiştirdikten sonra:

```bash
KARAR_LLM=off python site/tools/build_demo_data.py
```

CI, `data.js` dosyasının motorun güncel çıktısıyla aynı olduğunu kontrol eder.

## Değişiklik günlüğü

`/changelog/` sayfasının tek kaynağı depo kökündeki `CHANGELOG.md`. Sayfa her yayında yeniden üretilir; CI, depodaki sayfanın dosyayla aynı olduğunu denetler.

```bash
python3 site/tools/build_changelog.py
```

Günlüğe yazılmamış olabilecek commit'leri görmek için (CHANGELOG.md'nin son değiştiği commit'ten sonrakiler):

```bash
python3 site/tools/build_changelog.py --pending
```

## Yerelde açma

```bash
python3 -m http.server 4173 --directory site
```

## Yayın

`main` dalında `site/` değişince `.github/workflows/site.yml` içeriği `web` dalına yayınlar.
`web` dalı yalnızca yayın içindir ve her yayında baştan yazılır; değişiklikler her zaman `main` dalındaki `site/` klasöründe yapılır.
Yerelden elle yayınlamak için: `site/tools/publish-web-branch.sh` (yerel `web` dalını günceller, ardından `git push -f origin web`).
Kurulum (bir kez):

1. GitHub → repo → Settings → Pages → Source: **Deploy from a branch**, Branch: **web** / **(root)**.
2. DNS: `dormhi.com` alan adında `kelepeye` için `CNAME` kaydı → `dormhi.github.io`.
3. Pages ayarında özel alan adı `kelepeye.dormhi.com` görünür (`CNAME` dosyasından gelir); sertifika oluşunca **Enforce HTTPS** açılır.

**Dakika kotası dolarsa:** Repo → Settings → Secrets and variables → Actions → Variables → `RUNNER` = `self-hosted`.
İş akışları kayıtlı self-hosted runner'da çalışır; değişken silinince GitHub sunucularına döner.

## Yasal notlar

- Demo ilan sitesi "örnekpazar" kurgusaldır; gerçek bir ilan sitesinin adını, logosunu veya görünümünü taklit etmez.
- Hiçbir ilan sitesi veya forum adı, bir işbirliği varmış gibi kullanılmaz. Gerçek bir ortaklık olursa yazılı izinle eklenir.
- Site çerez, analiz aracı ve form kullanmaz; dış kaynaktan font veya betik yüklemez (ziyaretçi IP'si üçüncü taraflara gitmez).
