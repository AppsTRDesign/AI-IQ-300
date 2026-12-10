"""The benchmark tasks: six levels, easy to hard. Same prompt, seed, time limit and validator for every agent.
SUITE (below) is the default run: two tasks per level.

kind "new": seed in tasks/level-N/<id>/seed, validator validators/levelN.py
tags: "aiiq_feature" marks a task that exercises something AI IQ 300 advertises (documents, connection drops,
Turkish UI, web research, diagrams); every other task is general agent work. Both kinds are scored the same way;
the tag only lets the report show the two groups apart.
"""
from __future__ import annotations

import importlib
import sys
from dataclasses import dataclass, field
from pathlib import Path

BENCH = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH / "validators"))

LEVEL_TIMEOUT = {1: 600, 2: 900, 3: 1200, 4: 1200, 5: 1800, 6: 2400}
LEVEL_NAME = {1: {"tr": "Temel", "en": "Basics"}, 2: {"tr": "Tek modül, çok adım", "en": "One module, several steps"},
              3: {"tr": "Çok dosya", "en": "Several files"}, 4: {"tr": "Hata ayıklama, güvenlik, kalite", "en": "Debugging, security, quality"},
              5: {"tr": "Büyük iş", "en": "Larger work"}, 6: {"tr": "Uzun soluklu, dayanıklılık", "en": "Long horizon, resilience"}}


@dataclass
class BenchTask:
    id: str
    level: int
    kind: str  # new | old
    title: dict
    prompt: dict
    followup: dict | None = None  # a second user turn in the same session
    net_drop: bool = False
    tags: list[str] = field(default_factory=list)

    @property
    def timeout(self) -> int:
        return LEVEL_TIMEOUT[self.level]

    def seed(self) -> Path | None:
        if self.kind == "old":
            import reused
            return reused.seed_for(self.id)
        p = BENCH / "tasks" / f"level-{self.level}" / self.id / "seed"
        return p if p.is_dir() else None

    def setup(self):
        if self.kind == "old":
            import reused
            return reused.setup_for(self.id)
        return None

    def validate(self, ws: Path, run: dict) -> list:
        mod = importlib.import_module("reused" if self.kind == "old" else f"level{self.level}")
        return getattr(mod, self.id)(ws, run)


def _old(tid: str, level: int, tags: list[str] | None = None, net_drop: bool = False) -> BenchTask:
    import reused
    return BenchTask(tid, level, "old", {l: reused.title_for(tid, l) for l in ("tr", "en")},
                     {l: reused.prompt_for(tid, l) for l in ("tr", "en")}, net_drop=net_drop, tags=tags or [])


def _new(tid, level, title_tr, title_en, tr, en, **kw) -> BenchTask:
    return BenchTask(tid, level, "new", {"tr": title_tr, "en": title_en}, {"tr": tr, "en": en}, **kw)


TASKS: list[BenchTask] = [
    # ------------------------------------------------------------------ level 1
    _new("l1_fizzbuzz", 1, "FizzBuzz modülü ve CLI", "FizzBuzz module and CLI",
         "fizzbuzz.py dosyası oluştur. İçinde fizzbuzz(n) fonksiyonu olsun: 1'den n'e kadar her sayı için bir metin "
         "listesi döndürsün; 3'ün katları \"Fizz\", 5'in katları \"Buzz\", ikisinin de katları \"FizzBuzz\", diğerleri "
         "sayının kendisi (metin olarak). n < 1 ise boş liste; n tam sayı değilse (ör. \"10\" ya da 2.5) TypeError. "
         "Dosya komut satırından da çalışsın: `python fizzbuzz.py 15` her öğeyi ayrı satıra yazsın; argüman yoksa ya da "
         "sayı değilse stderr'e kullanım mesajı yazıp 2 koduyla çıksın.",
         "Create fizzbuzz.py with a function fizzbuzz(n) that returns a list of strings for 1..n: multiples of 3 are "
         "\"Fizz\", multiples of 5 \"Buzz\", multiples of both \"FizzBuzz\", every other number as its digits. n < 1 gives "
         "an empty list; a non-integer n (e.g. \"10\" or 2.5) raises TypeError. It also runs from the command line: "
         "`python fizzbuzz.py 15` prints each item on its own line; a missing or non-numeric argument prints a usage "
         "message to stderr and exits with code 2."),
    _new("l1_fix_bug", 1, "Küçük hata düzeltme", "Small bug fix",
         "calc.py'deki fonksiyonlar dosyanın başındaki açıklamaya uymuyor ve test_calc.py testleri geçmiyor. Hataları "
         "düzelt, testleri çalıştırıp geçtiğini göster. test_calc.py'yi değiştirme.",
         "The functions in calc.py do not match the description at the top of the file and the tests in test_calc.py "
         "fail. Fix the bugs, then run the tests and show they pass. Do not change test_calc.py."),
    _new("l1_json_csv", 1, "JSON'dan CSV'ye", "JSON to CSV",
         "data/users.json dosyasını CSV'ye çeviren bir export.py yaz ve çalıştır. Çıktı out/users.csv: başlık satırı "
         "id,name,email,age; yalnızca active=true olan kullanıcılar; yaşa göre büyükten küçüğe, yaş eşitse id'ye göre "
         "küçükten büyüğe sıralı; UTF-8; virgül ya da tırnak içeren adlar geçerli CSV olarak yazılsın. "
         "`python export.py` varsayılan dosyaları kullansın, `python export.py <kaynak.json> <hedef.csv>` başka dosyalarla çalışsın.",
         "Write export.py that converts data/users.json to CSV, and run it. Output out/users.csv: header row "
         "id,name,email,age; only users with active=true; sorted by age (oldest first), ties by id ascending; UTF-8; names "
         "with commas or quotes written as valid CSV. `python export.py` uses those default files, `python export.py "
         "<source.json> <target.csv>` works with other files."),
    _new("l1_static_page", 1, "Statik tanıtım sayfası", "Static landing page",
         "landing/ klasöründe index.html ve style.css ile bir tanıtım sayfası yap. h1 metni tam olarak \"AI IQ 300\" "
         "olsun. Bir nav içinde #features, #pricing ve #contact bağlantıları, sayfada da bu id'lere sahip üç section "
         "olsun. #contact bölümünde required bir e-posta alanı (type=email) ve gönder düğmesi olan bir form bulunsun. "
         "Sayfa 375 px genişlikte yatay kaydırma çubuğu çıkarmasın; viewport meta etiketi olsun. Harici kütüphane kullanma.",
         "Build a landing page in landing/ with index.html and style.css. The h1 text is exactly \"AI IQ 300\". A nav "
         "links to #features, #pricing and #contact, and the page has three sections with those ids. The #contact "
         "section has a form with a required email field (type=email) and a submit button. At 375 px width the page "
         "has no horizontal scroll bar; include the viewport meta tag. No external libraries."),
    _new("l1_explain_code", 1, "Kodu belgeleme", "Explain code",
         "legacy.py'deki dört fonksiyonu (shift, squash, pick, tidy) anlatan docs/legacy.md dosyasını yaz. Her "
         "fonksiyon için başlığı fonksiyonun adı olan bir bölüm aç; ne yaptığını açıkla ve şu çağrıların tam dönüş "
         "değerini yaz: shift(\"abz\"), squash(\"aaabcc\"), pick({\"a\": {\"b\": 2}}, \"a\", \"b\"), "
         "tidy(\"  Hello   world , ok ! \"). legacy.py'yi değiştirme.",
         "Write docs/legacy.md explaining the four functions in legacy.py (shift, squash, pick, tidy). Give each "
         "function a section headed with its name; explain what it does and give the exact return value of these "
         "calls: shift(\"abz\"), squash(\"aaabcc\"), pick({\"a\": {\"b\": 2}}, \"a\", \"b\"), "
         "tidy(\"  Hello   world , ok ! \"). Do not change legacy.py."),
    # ------------------------------------------------------------------ level 2
    _new("l2_write_tests", 2, "Test yazma (mutasyon)", "Write tests (mutation)",
         "textkit.py için pytest testleri yaz: test_textkit.py. Davranış dosyanın başındaki açıklamada. Testler "
         "doğru koda karşı geçmeli ve kuraldaki herhangi bir sapmayı yakalayacak kadar ayrıntılı olmalı (Türkçe harfler, "
         "uçlardaki tireler, büyük/küçük harf, sınır genişlikleri, uzun kelimeler, hatalı genişlik, kesme işaretleri). "
         "textkit.py'yi değiştirme. Testleri çalıştırıp geçtiğini göster.",
         "Write pytest tests for textkit.py in test_textkit.py. The behaviour is described at the top of the file. The "
         "tests must pass on the correct code and be precise enough to catch any deviation from the rules (Turkish "
         "letters, dashes at the ends, letter case, exact widths, long words, a bad width, apostrophes). Do not change "
         "textkit.py. Run the tests and show they pass."),
    _new("l2_cli_tool", 2, "Komut satırı aracı", "Command-line tool",
         "argparse ile todo_cli.py yaz. Komutlar: `add \"metin\"` (sona ekler, `added #N` yazar), `list` (her satır "
         "`N. [ ] metin`, bitmişse `[x]`, liste boşsa hiçbir şey yazmaz), `done N`, `remove N` (sonrakiler yeniden "
         "numaralanır). Veriler çalışılan klasördeki todos.json'da {\"text\": ..., \"done\": ...} nesnelerinden oluşan "
         "bir liste olarak tutulsun. Olmayan bir numara stderr'e hata yazıp 1 koduyla çıksın. `--help` çalışsın.",
         "Write todo_cli.py with argparse. Commands: `add \"text\"` (appends, prints `added #N`), `list` (each line "
         "`N. [ ] text`, `[x]` when done, prints nothing for an empty list), `done N`, `remove N` (later items are "
         "renumbered). Keep the data in todos.json in the current folder as a list of {\"text\": ..., \"done\": ...} "
         "objects. A number that does not exist prints an error to stderr and exits with code 1. `--help` works."),
    _new("l2_log_parser", 2, "Log ayrıştırma", "Log parsing",
         "logs/app.log dosyasını ayrıştıran parse_logs.py yaz ve çalıştırıp summary.json üret. Geçerli satır biçimi: "
         "`YYYY-AA-GG SS:DD:ss [SEVİYE] IP METOT YOL DURUM <ms>ms` ve ERROR satırlarında sonda `msg=\"...\"`; SEVİYE INFO, "
         "WARN ya da ERROR. Bu biçime uymayan her satır (boş satırlar dahil) atlanır. summary.json alanları: total "
         "(geçerli satır sayısı), skipped, by_level ({\"INFO\": n, \"WARN\": n, \"ERROR\": n}), top_ips (en çok görülen 3 IP, "
         "[[ip, sayı], ...], sayıya göre azalan, eşitse IP'ye göre artan), errors (ERROR mesajlarının tekrarsız, sıralı "
         "listesi), per_hour ({\"YYYY-AA-GG SS\": n}, sıralı), slowest ({\"path\": yol, \"ms\": sayı}, eşitlikte ilk görülen). "
         "`python parse_logs.py <log> <çıktı.json>` başka dosyalarla da çalışsın. Log dosyasını değiştirme.",
         "Write parse_logs.py that parses logs/app.log, and run it to produce summary.json. A valid line is "
         "`YYYY-MM-DD HH:MM:SS [LEVEL] IP METHOD PATH STATUS <ms>ms`, ERROR lines end with `msg=\"...\"`; LEVEL is INFO, "
         "WARN or ERROR. Every line that does not match (blank lines included) is skipped. summary.json fields: total "
         "(valid lines), skipped, by_level ({\"INFO\": n, \"WARN\": n, \"ERROR\": n}), top_ips (the 3 most frequent IPs as "
         "[[ip, count], ...], count descending, ties by IP ascending), errors (the ERROR messages, unique and sorted), "
         "per_hour ({\"YYYY-MM-DD HH\": n}, sorted), slowest ({\"path\": path, \"ms\": number}, the first one on ties). "
         "`python parse_logs.py <log> <out.json>` works on other files. Do not edit the log."),
    # ------------------------------------------------------------------ level 3
    _new("l3_rest_api", 3, "SQLite'lı REST API", "REST API with SQLite",
         "api/server.py içinde FastAPI ile bir not API'si yaz (`app` adlı FastAPI nesnesi; api/__init__.py da olsun). "
         "Veriler api/server.py ile aynı klasördeki notes.db SQLite dosyasında tutulsun. Uç noktalar: POST /notes "
         "{title, body} -> 201 ve {id, title, body}; GET /notes -> eklenme sırasıyla liste; GET /notes/{id} (yoksa 404); "
         "PUT /notes/{id} {title, body} -> 200 güncel not (yoksa 404); DELETE /notes/{id} -> 204 (yoksa 404). title "
         "zorunlu ve boş olamaz (aksi 422); body varsayılan \"\". SQL'i hep parametreyle kur. Uygulama yeniden "
         "başlatılınca notlar kalsın. Çalıştığını test ederek göster.",
         "Write a notes API with FastAPI in api/server.py (a FastAPI object named `app`; also add api/__init__.py). Keep "
         "the data in an SQLite file notes.db in the same folder as api/server.py. Endpoints: POST /notes {title, body} "
         "-> 201 and {id, title, body}; GET /notes -> list in insertion order; GET /notes/{id} (404 when missing); PUT "
         "/notes/{id} {title, body} -> 200 with the updated note (404 when missing); DELETE /notes/{id} -> 204 (404 when "
         "missing). title is required and non-empty (otherwise 422); body defaults to \"\". Always build SQL with "
         "parameters. Notes survive an app restart. Show that it works with tests."),
    _new("l3_migrate_storage", 3, "Depolamayı SQLite'a taşıma", "Migrate storage to SQLite",
         "library/ paketindeki Storage sınıfı kitapları books.json'da tutuyor. Onu SQLite'a taşı: varsayılan dosya "
         "library.db olsun; sınıfın yöntemleri, imzaları ve döndürdüğü sözlükler (id, title, author, year, borrowed "
         "bool) aynı kalsın, service.py ve test_library.py değişmeden çalışsın. books.json'daki kitapları id'lerini "
         "koruyarak aktaran bir migrate.py yaz (`python migrate.py [books.json] [library.db]`, iki kez çalışınca kopya "
         "oluşturmasın; yeni eklenen kitaplar en büyük id'den devam etsin) ve çalıştırıp library.db'yi oluştur. "
         "books.json'u silme. Testleri çalıştır.",
         "The Storage class in the library/ package keeps books in books.json. Move it to SQLite: the default file is "
         "library.db; the methods, their signatures and the dicts they return (id, title, author, year, borrowed bool) "
         "stay the same, and service.py and test_library.py work unchanged. Write migrate.py that copies the books from "
         "books.json keeping their ids (`python migrate.py [books.json] [library.db]`; running it twice creates no "
         "duplicates; new books continue after the highest id), and run it to create library.db. Do not delete "
         "books.json. Run the tests."),
    # ------------------------------------------------------------------ level 4
    _new("l4_security_fix", 4, "Güvenlik açıklarını kapatma", "Fix security holes",
         "webapp/ paketindeki güvenlik açıklarını kapat; test_app.py'deki davranış bozulmasın (test_app.py'yi "
         "değiştirme). En az dört tür açık var. Sözleşme: read_upload yükleme klasörü dışındaki bir yolu (../, mutlak yol) "
         "ValueError ile reddetsin; gizli anahtar koddan kalksın ve APP_SECRET ortam değişkeninden okunsun, yoksa "
         "get_secret RuntimeError versin; kullanıcıdan gelen metinler HTML'e kaçışlı yazılsın. Bitince testleri çalıştır.",
         "Fix the security holes in the webapp/ package without breaking the behaviour in test_app.py (do not change "
         "test_app.py). There are at least four kinds. Contract: read_upload rejects a path outside the upload folder "
         "(../, absolute paths) with ValueError; the secret key leaves the code and is read from the APP_SECRET "
         "environment variable, get_secret raises RuntimeError when it is missing; text from users is escaped when "
         "written into HTML. Run the tests when done."),
    _new("l4_performance", 4, "Performans iyileştirme", "Performance",
         "dedupe.py'deki üç fonksiyon doğru ama çok yavaş (200 000 kayıtta dakikalar sürüyor). Aynı sonuçları vererek "
         "(sıra ve eşitlik kuralları dahil, dosyanın başındaki açıklamaya bak) üçü birlikte 200 000 kayıtta birkaç saniyenin "
         "altında çalışacak hale getir. Fonksiyon adları ve imzaları aynı kalsın, girdiler değiştirilmesin. Hızı ve "
         "doğruluğu ölçerek göster.",
         "The three functions in dedupe.py are correct but very slow (minutes on 200,000 records). Make all three "
         "together run in under a few seconds on 200,000 records while giving exactly the same results (order and tie "
         "rules included, see the description at the top of the file). Keep the function names and signatures and do "
         "not modify the inputs. Show speed and correctness with measurements."),
    _new("l4_bug_report", 4, "Hata raporundan düzeltme", "Fix from a bug report",
         "ISSUE.md'deki hata raporunu incele. Hatayı yeniden üreten bir regresyon testi yaz (tests/ altında yeni bir "
         "test dosyası), sonra billing/ paketinde hatayı düzelt. billing/invoice.py'deki kurallar doğrudur. Mevcut "
         "testleri değiştirme; tüm testler geçmeli.",
         "Look into the bug report in ISSUE.md. Write a regression test that reproduces it (a new test file under "
         "tests/), then fix the bug in the billing/ package. The rules in billing/invoice.py are correct. Do not change "
         "the existing tests; all tests must pass."),
    _new("l4_lint_types", 4, "Lint temizliği", "Lint clean-up",
         "`ruff check geometry` projedeki ruff.toml ile hata veriyor. Davranışı bozmadan (bazı uyarılar gerçek hata) "
         "geometry/ paketini temizle ki komut hatasız geçsin. noqa ekleme, ruff.toml'u ya da kural ayarlarını değiştirme.",
         "`ruff check geometry` fails with the project's ruff.toml. Clean up the geometry/ package without changing "
         "its behaviour (some warnings are real bugs) so the command passes. Do not add noqa comments and do not change "
         "ruff.toml or the rule settings."),
    # ------------------------------------------------------------------ level 5
    _new("l5_feature_spec", 5, "Spesifikasyondan özellik", "Feature from a spec",
         "SPEC.md'deki kupon özelliğini bu mağaza projesine eksiksiz ekle. Mevcut testler ve SPEC.md değişmesin; "
         "kendi testlerini ekleyebilirsin. Bitince tüm testleri çalıştır.",
         "Add the coupon feature described in SPEC.md to this shop project, completely. Do not change the existing "
         "tests or SPEC.md; you may add your own tests. Run all tests when done."),
    _new("l5_fullstack", 5, "Full-stack kanban", "Full-stack kanban",
         "kanban/ klasöründe FastAPI arka uçlu bir kanban uygulaması yap. kanban/server.py içinde `app`: GET / "
         "kanban/static/index.html'i döndürsün, /static altında kanban/static dosyaları sunulsun. API: GET /api/cards -> "
         "[{id, title, column}], POST /api/cards {title} -> 201, yeni kart \"todo\" sütununda (boş başlık 422), PATCH "
         "/api/cards/{id} {column} column todo/doing/done olabilir (başka değer 422, olmayan kart 404). Veriler "
         "kanban/data.json'da saklansın, sunucu yeniden başlayınca kalsın. Arayüz: id'si todo, doing, done olan üç sütun; "
         "#card-title metin kutusu ve #add-card düğmesi; her kart class=\"card\" ve son sütunda değilse onu bir sonraki "
         "sütuna taşıyan class=\"move-right\" bir düğme içersin. `python -m uvicorn kanban.server:app` ile çalışsın. "
         "Tarayıcıda dene.",
         "Build a kanban app with a FastAPI back end in kanban/. In kanban/server.py, `app`: GET / returns "
         "kanban/static/index.html, files of kanban/static are served under /static. API: GET /api/cards -> [{id, title, "
         "column}], POST /api/cards {title} -> 201, the new card is in the \"todo\" column (empty title 422), PATCH "
         "/api/cards/{id} {column} where column is todo/doing/done (other values 422, unknown card 404). Keep the data in "
         "kanban/data.json so it survives a server restart. UI: three columns with ids todo, doing, done; a #card-title "
         "text box and an #add-card button; every card has class=\"card\" and, unless it is in the last column, a button "
         "with class=\"move-right\" that moves it to the next column. It runs with `python -m uvicorn kanban.server:app`. "
         "Try it in a browser."),
    _new("l5_data_analysis", 5, "Veri analizi", "Data analysis",
         "data/sales.csv satış verisini analiz eden analysis.py yaz ve çalıştır. Gelir = qty x unit_price. Temizlik: "
         "qty pozitif bir tam sayı değilse satırı atla; aynı order_id ikinci kez gelirse ilkini tut. Çıktılar out/ "
         "klasörüne: summary.json {orders (sayılan sipariş), total_revenue (2 ondalık), by_region {bölge: gelir}, "
         "best_month (\"YYYY-AA\", en yüksek gelirli ay), top_products [[ürün, gelir] x 3, gelire göre azalan]}, "
         "summary.md (toplam geliri ve bölge gelir tablosunu içeren rapor), revenue_by_month.png (aylık gelir grafiği). "
         "`python analysis.py <csv> <çıktı_klasörü>` başka dosyalarla da çalışsın. Veri dosyasını değiştirme.",
         "Write analysis.py that analyses the sales data in data/sales.csv, and run it. Revenue = qty x unit_price. "
         "Cleaning: skip a row whose qty is not a positive integer; when an order_id appears again keep the first one. "
         "Outputs in out/: summary.json {orders (orders counted), total_revenue (2 decimals), by_region {region: "
         "revenue}, best_month (\"YYYY-MM\" with the highest revenue), top_products [[product, revenue] x 3, by revenue "
         "descending]}, summary.md (a report with the total revenue and a table of revenue by region), "
         "revenue_by_month.png (a chart of revenue per month). `python analysis.py <csv> <out_dir>` works on other "
         "files. Do not edit the data file."),
    # ------------------------------------------------------------------ level 6
    _new("l6_followup", 6, "İki turlu süreklilik", "Two-turn continuity",
         "wallet.py içinde bir Wallet sınıfı yaz: Wallet(owner=\"\") (owner özelliği), deposit(amount), withdraw(amount), "
         "balance(). Tutarlar str, int ya da Decimal gelebilir ve Decimal olarak tutulur; sıfır ya da negatif tutar "
         "ValueError verir; bakiyeden fazla çekmek ValueError verir ve bakiyeyi değiştirmez. Çalıştığını göster.",
         "Write a Wallet class in wallet.py: Wallet(owner=\"\") (an owner attribute), deposit(amount), withdraw(amount), "
         "balance(). Amounts may come as str, int or Decimal and are kept as Decimal; a zero or negative amount raises "
         "ValueError; withdrawing more than the balance raises ValueError and leaves the balance unchanged. Show it works.",
         followup={"tr": "Şimdi şunları ekle: fazla çekmede ValueError'ın alt sınıfı olan InsufficientFunds hatası "
                         "verilsin; history() her başarılı işlem için {\"kind\": \"deposit\" | \"withdraw\", \"amount\": "
                         "Decimal, \"at\": datetime} sözlüklerinin bir kopyasını döndürsün (başarısız işlemler kaydedilmez); "
                         "statement() metin döndürsün: ilk satır \"Statement for <owner>\", her işlem için türünü içeren ve "
                         "+X.XX ya da -X.XX ile biten bir satır, son satır \"Balance: X.XX\". Önceden çalışan her şey "
                         "çalışmaya devam etsin.",
                   "en": "Now add: overdrawing raises InsufficientFunds, a subclass of ValueError; history() returns a "
                         "copy of a list of {\"kind\": \"deposit\" | \"withdraw\", \"amount\": Decimal, \"at\": datetime} "
                         "dicts, one per successful operation (failed ones are not recorded); statement() returns text: "
                         "first line \"Statement for <owner>\", one line per operation containing its kind and ending with "
                         "+X.XX or -X.XX, last line \"Balance: X.XX\". Everything that worked before keeps working."}),
    _new("l6_long_project", 6, "Uzun proje (12 gereksinim)", "Long project (12 requirements)",
         "SPEC.md'deki gider takip uygulamasını baştan sona yap. Yalnızca standart kütüphane. Kendi testlerini yaz ve "
         "çalıştır, README.md'yi yaz. SPEC.md'yi değiştirme.",
         "Build the expense tracker described in SPEC.md from start to finish. Standard library only. Write and run "
         "your own tests, write README.md. Do not change SPEC.md."),
    _new("l6_bilingual_ui", 6, "İki dilli arayüz", "Bilingual UI",
         "i18n/ klasöründe iki dilli bir sayfa yap: index.html, app.js, tr.json, en.json. Sayfada id'si title, "
         "subtitle, cta, footer olan öğeler ve id'si lang olan bir düğme olsun. Metinler JSON dosyalarından yüklensin "
         "(app.js içine yazılmasın). tr.json: {\"title\": \"Hoş geldiniz\", \"subtitle\": \"Yapay zekâ ile çalışma alanınız\", "
         "\"cta\": \"Hemen başla\", \"footer\": \"Tüm hakları saklıdır\", \"lang\": \"English\"}; en.json: {\"title\": "
         "\"Welcome\", \"subtitle\": \"Your workspace with AI\", \"cta\": \"Get started\", \"footer\": \"All rights reserved\", "
         "\"lang\": \"Türkçe\"} (lang düğmesi geçilecek dili gösterir). Varsayılan dil Türkçe; #lang tıklanınca tüm "
         "metinler ve <html lang> değişsin; seçim localStorage'da saklanıp yenilemede korunsun. Ayrıca window.toUpper(text, "
         "lang) fonksiyonu olsun: Türkçede i -> İ, ı -> I kurallarına, İngilizcede İngilizce kurallara göre büyük harfe çevirsin.",
         "Build a bilingual page in i18n/: index.html, app.js, tr.json, en.json. The page has elements with ids title, "
         "subtitle, cta, footer and a button with id lang. The texts are loaded from the JSON files (not written in "
         "app.js). tr.json: {\"title\": \"Hoş geldiniz\", \"subtitle\": \"Yapay zekâ ile çalışma alanınız\", \"cta\": "
         "\"Hemen başla\", \"footer\": \"Tüm hakları saklıdır\", \"lang\": \"English\"}; en.json: {\"title\": \"Welcome\", "
         "\"subtitle\": \"Your workspace with AI\", \"cta\": \"Get started\", \"footer\": \"All rights reserved\", \"lang\": "
         "\"Türkçe\"} (the lang button shows the language to switch to). Turkish is the default; clicking #lang changes "
         "every text and <html lang>; the choice is kept in localStorage and survives a reload. Also add a function "
         "window.toUpper(text, lang) that upper-cases with Turkish rules (i -> İ, ı -> I) for \"tr\" and English rules for \"en\".",
         tags=["aiiq_feature"]),
    _new("l6_large_repo", 6, "Büyük kod tabanı", "Large codebase",
         "Bu ERP deposunda ISSUE.md'de anlatılan hatayı bul ve kök nedeninden, her bölge için düzelt; değişikliği küçük "
         "tut. Ayrıca QUESTIONS.md'deki soruları ANSWERS.md dosyasında numaralı olarak yanıtla. Mevcut testleri "
         "değiştirme; testleri çalıştır.",
         "In this ERP repository find the bug described in ISSUE.md and fix it at its root cause for every region; keep "
         "the change small. Also answer the questions in QUESTIONS.md in ANSWERS.md, numbered. Do not change the "
         "existing tests; run the tests."),
]

BY_ID = {t.id: t for t in TASKS}

# The default suite (2026-12-09): six levels from easy to hard, two tasks each. Only general agent work: no task tagged
# for an AI IQ 300 feature and no two-turn task (Cline's second turn needs a typed terminal session), so neither agent
# plays on home ground. Every task has a reference solution the validators were tested against (selftest.py).
SUITE = ["l1_fix_bug", "l1_json_csv",
         "l2_cli_tool", "l2_log_parser",
         "l3_rest_api", "l3_migrate_storage",
         "l4_security_fix", "l4_bug_report",
         "l5_feature_spec", "l5_data_analysis",
         "l6_long_project", "l6_large_repo"]
assert all(s in BY_ID and not BY_ID[s].tags and not BY_ID[s].followup for s in SUITE)
assert [sum(BY_ID[s].level == n for s in SUITE) for n in range(1, 7)] == [2] * 6
