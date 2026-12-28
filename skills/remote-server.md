---
name: remote-server
area: system
short: SSH, SFTP, FTP: look, change, upload, check
with: security=what the server shows openly;localhost-project=run it here first
title: Remote server (SSH / SFTP / FTP)
title_tr: Uzak sunucu (SSH / SFTP / FTP)
title_en: Remote server (SSH / SFTP / FTP)
description: Connects to a server the user gives, finds and reads files, runs and tests commands, uploads and downloads files over SSH, SFTP or FTP.
description_tr: Kullanıcının verdiği sunucuya bağlanır; dosyaları bulur, okur, komut çalıştırıp test eder, SSH, SFTP veya FTP ile dosya yükler ve indirir.
description_en: Connects to a server the user gives, finds and reads files, runs and tests commands, uploads and downloads files over SSH, SFTP or FTP.
tools: run, write_file, read_file, edit_file, list_dir, todo, fetch_url
title_de: Entfernter Server (SSH / SFTP / FTP)
description_de: Verbindet sich mit einem vom Nutzer genannten Server, findet und liest Dateien, führt Befehle aus und testet sie, lädt Dateien über SSH, SFTP oder FTP hoch und herunter.
title_fr: Serveur distant (SSH / SFTP / FTP)
description_fr: Se connecte à un serveur indiqué par l'utilisateur, trouve et lit des fichiers, exécute et teste des commandes, envoie et télécharge des fichiers via SSH, SFTP ou FTP.
title_pt: Servidor remoto (SSH / SFTP / FTP)
description_pt: Conecta-se a um servidor informado pelo usuário, encontra e lê arquivos, executa e testa comandos, envia e baixa arquivos por SSH, SFTP ou FTP.
title_ar: خادم بعيد (SSH / SFTP / FTP)
description_ar: يتصل بخادم يحدده المستخدم، ويجد الملفات ويقرؤها، ويشغّل الأوامر ويختبرها، ويرفع الملفات وينزّلها عبر SSH أو SFTP أو FTP.
title_ja: リモートサーバー(SSH / SFTP / FTP)
description_ja: ユーザーが指定したサーバーに接続し、ファイルを探して読み、コマンドを実行・テストし、SSH、SFTP、FTP でファイルをアップロード・ダウンロードします。
title_zh: 远程服务器(SSH / SFTP / FTP)
description_zh: 连接用户提供的服务器,查找和读取文件,运行并测试命令,通过 SSH、SFTP 或 FTP 上传和下载文件。
---
Work on the server the user named, with the host, port, user and key or password the user gave. Never store
credentials in files of the project: the one-off script that needs them goes into the task's temp folder (`AIIQ_TASK_TEMP`),
which is emptied when the task ends. Values the user keeps for this project in the Environment panel are there as environment variables. Never print them.

This chat may already work on that server (the place for commands chosen under the message box; the system prompt then says so):
then `run`, `read_file` and `edit_file` act there and you connect to nothing. If the user will work on it for longer, say
that they can choose it there (SSH). Otherwise:

## Connect
OpenSSH with the user's own key: `ssh -o BatchMode=yes user@host "command"`. A password: `SERVER_PASSWORD` in the environment, then the tools below, or
paramiko for a step of your own (`load_system_host_keys()`; a server nobody knows yet is shown to the user with its fingerprint, never accepted blindly).

## The tools
- `remote-server/server_check user@host`: the whole server in one connection (load, disks, services, what listens outside, updates, certificates, last
  errors) and what to look at. In a chat that already works there: `remote-server/server_check script` prints the script to run.
- `remote-server/sync <folder> sftp://user@host/path`: shows what would change; with `--go` it sends only that, after fetching the old files into
  `.server-backup/`. ftps:// and ftp:// too, `--back` from the server to here.
- `remote-server/web_check <domain>`: DNS, certificate, redirects, speed and mail records from outside, before and after.

## Work
1. Learn the server first with server_check; logs of one service: `journalctl -u <name> -n 100`.
2. Find files with `find / -name ... 2>/dev/null | head`, `grep -rn` limited to the app folder.
3. Before changing a file: fetch a copy. Edit locally, `sync` it back, check the settings file (`nginx -t`, `apachectl -t`) before a reload, then
   verify (service status, web_check, the error log).
4. Destructive commands (rm -rf, dropping databases, restarting production services, firewall changes) need the
   user's explicit request for that exact action.
5. Report what was checked, changed (with backup paths) and verified.
