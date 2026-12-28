# Temiz zip kuralları / Clean zip rules

Komut / command: `python docs/make_clean_zip.py [cikti.zip]` (varsayılan / default: `AI_IQ_300_v<VERSION>.zip` kökte)

## Kurallar / Rules
1. Zip kökü `AI IQ 300/` klasörüdür. / Zip root folder is `AI IQ 300/`.
2. Kullanıcı geçmişi girmez: `data/`, `chat/`, `workspace/`. / No user history.
3. Kök dizindeki kurulum kaldırıcısı (`unins000.exe`, `unins000.dat`) girmez: proje kurulu bir kopyadan çalışabilir (2026-12-16). / The root uninstaller of an installed copy (`unins000.exe`, `unins000.dat`) is left out.
4. `data/` içinden hiçbir dosya girmez, `data/wsl_env.json` da (WSL veritabanı parolasını tutar; 2026-12-15). Betik zipi bitirince yeniden denetler, `data/`, `wsl_env.json` ya da `.env` bulursa zipi siler ve hata verir. Yerelde dosya silinmez. / Nothing from `data/`, `data/wsl_env.json` included (it holds the WSL database password); the script checks the finished zip and deletes it if any slips in. The local file stays.
5. Nokta ile başlayan hiçbir klasör girmez (`.claude`, `.github`, `.playwright-mcp`, `.git` …). / No dot-folders.
6. Girmez / excluded: `__pycache__`, `.pytest_cache`, `node_modules`, `venv/.venv`, `runs/`, `reports/`, `*.zip`, `*.pyc`, `*.log`, `.env`, `settings.local.json`.
7. Geliştiricinin yerel ölçüm klasörü hiç girmez, GitHub'a da gönderilmez; betik bitmiş zipte bulursa zipi siler. / The developer's local measuring folder is never shipped or pushed; the script deletes a zip that contains it.
8. Tanıtım dosyaları girmez: kökteki `tanitim/` klasörü (tanıtım videoları, metinleri). / No promo files: the root `tanitim/` folder.
9. Kurulum paketleri girmez: kökteki `packages/` klasörü (`packaging/build.py` çıktısı: exe, deb, run, pkg, dmg). / No installer packages: the root `packages/` folder.
10. Anahtar, token, şifre asla zipe girmez. / Never ship keys, tokens or passwords.
11. Her düzeltme turundan sonra yeni temiz zip alınır. / Make a fresh clean zip after every fix round.
12. Sürüm `VERSION` dosyasından okunur; önce `set_version.py` ile güncelle. / Version comes from `VERSION`.
13. Devir notları (`docs/DEVIR_*.md`), `docs/aiiq-notice.json` ve `screenshots/media/` pakete girer (2026-12-28, kullanıcı kararı). / Hand-over notes, `docs/aiiq-notice.json` and `screenshots/media/` are shipped.
14. GitHub sürümünde dört dosya bulunur, hepsi sürümsüz adla: `AI-IQ-300-Setup.exe`, `ai-iq-300_all.deb`, `AI-IQ-300-linux.run`, `AI_IQ_300.zip`. Zip bu adla elle yüklenir, diğer üçünü Packages iş akışı adlandırır. Sürümlü adla ikinci bir kopya yüklenmez (2026-12-23, kullanıcı kararı). / A GitHub release holds four files, all without a version in the name; upload the zip as `AI_IQ_300.zip`, the Packages workflow names the other three. Never a second copy with a versioned name.
