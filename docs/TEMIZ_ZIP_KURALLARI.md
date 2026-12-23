# Temiz zip kuralları / Clean zip rules

Komut / command: `python docs/make_clean_zip.py [cikti.zip]` (varsayılan / default: `AI_IQ_300_v<VERSION>.zip` kökte)

## Kurallar / Rules
1. Zip kökü `AI IQ 300/` klasörüdür. / Zip root folder is `AI IQ 300/`.
2. Kullanıcı geçmişi girmez: `data/`, `chat/`, `workspace/`. / No user history.
3. Kök dizindeki kurulum kaldırıcısı (`unins000.exe`, `unins000.dat`) girmez: proje kurulu bir kopyadan çalışabilir (2026-12-16). / The root uninstaller of an installed copy (`unins000.exe`, `unins000.dat`) is left out.
4. `data/` içinden hiçbir dosya girmez, `data/wsl_env.json` da (WSL veritabanı parolasını tutar; 2026-12-15). Betik zipi bitirince yeniden denetler, `data/`, `wsl_env.json` ya da `.env` bulursa zipi siler ve hata verir. Yerelde dosya silinmez. / Nothing from `data/`, `data/wsl_env.json` included (it holds the WSL database password); the script checks the finished zip and deletes it if any slips in. The local file stays.
5. Nokta ile başlayan hiçbir klasör girmez (`.claude`, `.github`, `.playwright-mcp`, `.git` …). / No dot-folders.
6. Girmez / excluded: `__pycache__`, `.pytest_cache`, `node_modules`, `venv/.venv`, `runs/`, `reports/`, `*.zip`, `*.pyc`, `*.log`, `.env`, `settings.local.json`.
7. `eval/` klasörü (benchmark ve test düzeneği) hiç girmez, GitHub'a da gönderilmez; yalnızca geliştiricinin bilgisayarında kalır (2026-12-16, kullanıcı kararı). Betik bitmiş zipte `eval/` bulursa zipi siler. Bir eval testi paylaşılacaksa yalnızca test olarak, ayrıca gönderilir. / The `eval/` folder (benchmark and test harness) is never shipped or pushed; it stays on the developer's computer. The script deletes a zip that contains it. An eval test, if ever shared, goes separately as a test only.
8. Tanıtım dosyaları girmez: kökteki `tanitim/` klasörü (tanıtım videoları, metinleri). / No promo files: the root `tanitim/` folder.
9. Kurulum paketleri girmez: kökteki `packages/` klasörü (`packaging/build.py` çıktısı: exe, deb, run, pkg, dmg). / No installer packages: the root `packages/` folder.
10. Anahtar, token, şifre asla zipe girmez. / Never ship keys, tokens or passwords.
11. Her düzeltme turundan sonra yeni temiz zip alınır. / Make a fresh clean zip after every fix round.
12. Sürüm `VERSION` dosyasından okunur; önce `set_version.py` ile güncelle. / Version comes from `VERSION`.
13. Oturumlar arası devir notları girmez: `docs/DEVIR_*.md` (2026-12-22). / Hand-over notes between work sessions are left out.
14. GitHub sürümünde dört dosya bulunur, hepsi sürümsüz adla: `AI-IQ-300-Setup.exe`, `ai-iq-300_all.deb`, `AI-IQ-300-linux.run`, `AI_IQ_300.zip`. Zip bu adla elle yüklenir, diğer üçünü Packages iş akışı adlandırır. Sürümlü adla ikinci bir kopya yüklenmez (2026-12-23, kullanıcı kararı). / A GitHub release holds four files, all without a version in the name; upload the zip as `AI_IQ_300.zip`, the Packages workflow names the other three. Never a second copy with a versioned name.
