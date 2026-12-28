# Beceriler ve roller: nereden geliyorlar

[README](../README.tr.md) sayfasına dön · [English](SKILLS.md)

`skills/` içindeki beceriler ve `agents/` içindeki roller AI IQ 300 için yazıldı; araçları da öyle (`skills/<ad>/kit/`, `agents/<ad>/kit/`, `skills/_lib/`). Yazılırken çalışma biçimleri şu açık projelerden öğrenildi. Onların program kodu pakette yoktur; fikirler kendi sözlerimize ve araçlarımıza dönüştürüldü.

| Proje | Lisans | Ne için öğrenildi |
|---|---|---|
| [Modern Web Guidance](https://github.com/GoogleChrome/modern-web-guidance) (Google Chrome) | Apache-2.0 | web-design: betik yerine güncel HTML ve CSS |
| [Strix](https://github.com/usestrix/strix) | Apache-2.0 | security: açık türleri ve her birinin nasıl kanıtlandığı |
| [Marketing Skills](https://github.com/coreyhaines31/marketingskills) | MIT | marketing: teklif, lansman, e-posta, denemeler |
| [Claude SEO](https://github.com/AgriciDaniel/claude-seo) | MIT | seo: denetim sırası, şema |
| [GEO SEO](https://github.com/zubair-trabzada/geo-seo-claude) | MIT | seo: yapay zekâ yanıtlarında bulunmak |
| [Context7](https://github.com/upstash/context7) | MIT | packages: `find_docs` onun açık belge hizmetine sorar |
| [claude-mem](https://github.com/thedotmack/claude-mem) | Apache-2.0 | planner, code-review: çalışma yöntemleri |

README'deki logolar [Simple Icons](https://github.com/simple-icons/simple-icons) (CC0) ve [Lobe Icons](https://github.com/lobehub/lobe-icons) (MIT) kaynaklıdır; markalar sahiplerinindir.

## Araçların sorduğu hizmetler

Yalnız araç kullanıldığında ve sorunun kendisi dışında bir şey göndermeden: Context7 (belgeler), OpenStreetMap ve OSRM (adresler, yollar), Crossref ve Open Library (kaynaklar), Frankfurter (Avrupa Merkez Bankası kurları), Cloudflare DNS (alan adı kayıtları).

## İstenince kurulan programlar

HyperFrames, Remotion ve OpenMontage siz seçince yapımcılarından, kendi lisanslarıyla gelir: Remotion kişilere ve üç kişiye kadar şirketlere ücretsizdir, OpenMontage AGPL-3.0'dır.

## Kendi aracınız

`ad.py` dosyasını `skills/<beceri>/kit/` içine koyun. Dosya bir açıklamayla başlar: ne yaptığı, sonra `Usage: ...`. Bütün modellerin listesine hemen girer ve `python skills/kit.py <beceri>/<ad>` ile çalışır. `@skill-maker` sizin için yazıp denetler.
