# Temiz zip kuralları / Clean zip rules

Komut / command: `python docs/make_clean_zip.py [cikti.zip]` (varsayılan / default: `AI_IQ_300_v<VERSION>.zip` kökte)

## Kurallar / Rules
1. Zip kökü `AI IQ 300/` klasörüdür. / Zip root folder is `AI IQ 300/`.
2. Kullanıcı geçmişi girmez: `data/`, `chat/`, `workspace/`. / No user history.
3. `data/` içinden hiçbir dosya girmez, `data/wsl_env.json` da (WSL veritabanı parolasını tutar; 2026-12-15). Betik zipi bitirince yeniden denetler, `data/`, `wsl_env.json` ya da `.env` bulursa zipi siler ve hata verir. Yerelde dosya silinmez. / Nothing from `data/`, `data/wsl_env.json` included (it holds the WSL database password); the script checks the finished zip and deletes it if any slips in. The local file stays.
4. Nokta ile başlayan hiçbir klasör girmez (`.claude`, `.github`, `.playwright-mcp`, `.git` …). / No dot-folders.
5. Girmez / excluded: `__pycache__`, `.pytest_cache`, `node_modules`, `venv/.venv`, eval `runs/` ve `reports/`, `*.zip`, `*.pyc`, `*.log`, `.env`, `settings.local.json`. İstisna: benchmark görev girdileri (`eval/agents-benchmark/tasks/`, `fixtures/`) içindeki `data/`, `reports/` ve `*.log` girer. / Exception: benchmark task inputs keep their `data/`, `reports/` and `*.log`.
6. Tanıtım dosyaları girmez: kökteki `tanitim/` klasörü (tanıtım videoları, metinleri). / No promo files: the root `tanitim/` folder.
7. Kurulum paketleri girmez: kökteki `packages/` klasörü (`packaging/build.py` çıktısı: exe, deb, run, pkg, dmg). / No installer packages: the root `packages/` folder.
8. Anahtar, token, şifre asla zipe girmez. / Never ship keys, tokens or passwords.
9. Her düzeltme turundan sonra yeni temiz zip alınır. / Make a fresh clean zip after every fix round.
10. Sürüm `VERSION` dosyasından okunur; önce `set_version.py` ile güncelle. / Version comes from `VERSION`.
