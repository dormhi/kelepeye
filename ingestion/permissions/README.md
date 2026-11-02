# İzin belgeleri

Her kaynak için `<kaynak-adı>.md` dosyası oluşturulur ve şunları içerir:

- İzni veren kişi / kurum, tarih
- İzin metni veya e-posta yazışmasının özeti (orijinali şirket arşivinde)
- Kapsam: hangi bölümler, ticari kullanım, saklama süresi, gösterim (alıntı uzunluğu, atıf/link zorunluluğu)
- Teknik koşullar: istek hızı, saat aralığı, User-Agent, döküm/API formatı
- İzin geri çekilirse: `python -m ingest purge <kaynak>` ile tüm veri silinir

Bu dosya olmadan `crawl` ve `import-dump` komutları çalışmaz.
