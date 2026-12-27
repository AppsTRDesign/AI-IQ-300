---
name: remote-server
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

## Connect (Python, paramiko; works on Windows, macOS, Linux)
```python
import os, paramiko
c = paramiko.SSHClient(); c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(os.environ["H"], port=int(os.environ.get("P", 22)), username=os.environ["U"],
          password=os.environ.get("PW"), key_filename=os.environ.get("KEY"), timeout=15)
def sh(cmd):
    _, o, e = c.exec_command(cmd, timeout=120); code = o.channel.recv_exit_status()
    return code, o.read().decode(errors="replace"), e.read().decode(errors="replace")
print(sh("uname -a; whoami; pwd"))
sftp = c.open_sftp()   # sftp.listdir, sftp.get(remote, local), sftp.put(local, remote), sftp.open(path).read()
```
One script per step (connect, do, print a short result, close). OpenSSH also works: `ssh -o BatchMode=yes`,
`scp`, `sftp -b`. FTP: Python's ftplib (FTP_TLS when available).

## Work
1. Learn the server first: OS, web root, running services (`systemctl list-units --type=service --state=running`,
   `ss -tlnp`), disk (`df -h`), logs (`journalctl -n 100`, nginx/apache error logs).
2. Find files with `find / -name ... 2>/dev/null | head`, `grep -rn` limited to the app folder.
3. Before changing a file: download a backup copy (sftp.get) into the chat folder. Edit locally, upload, then
   verify (service status, `curl -I` the site, tail the error log).
4. Destructive commands (rm -rf, dropping databases, restarting production services, firewall changes) need the
   user's explicit request for that exact action.
5. Report what was checked, changed (with backup paths) and verified.
