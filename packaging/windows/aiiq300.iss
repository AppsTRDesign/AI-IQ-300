; AI IQ 300 - Windows installer (Inno Setup 6). Built by packaging/build.py:
;   ISCC.exe /DAppVersion=1.4.3 /DSrc=<staged "AI IQ 300" folder> /DOut=<dist folder> aiiq300.iss
; Per-user install (no admin rights): the app writes its own data/, .venv and node_modules next to itself, exactly
; like the zip. After the files are copied the finish page opens the same setup wizard as install.bat
; (installer.py --wizard): Python 3.12, Git, Node.js and the modules are set up there, never here.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef Src
  #error Pass /DSrc=<the staged AI IQ 300 folder>
#endif
#ifndef Out
  #define Out "..\dist"
#endif

[Setup]
AppId={{6E0C5B7A-3F1D-4B8E-9A2C-5D1A9E300A01}
AppName=AI IQ 300
AppVersion={#AppVersion}
AppVerName=AI IQ 300 {#AppVersion}
AppPublisher=AppsTRDesign
AppPublisherURL=https://github.com/AppsTRDesign/AI-IQ-300
AppSupportURL=https://github.com/AppsTRDesign/AI-IQ-300/issues
AppUpdatesURL=https://github.com/AppsTRDesign/AI-IQ-300/releases
DefaultDirName={localappdata}\Programs\AI IQ 300
DefaultGroupName=AI IQ 300
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
MinVersion=10.0
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#Out}
OutputBaseFilename=AI-IQ-300-Setup-{#AppVersion}
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\packaging\assets\icon.ico
UninstallDisplayName=AI IQ 300
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
WizardSizePercent=110
WizardImageFile=..\assets\wizard-164.bmp,..\assets\wizard-328.bmp
WizardSmallImageFile=..\assets\wizard-small-55.bmp,..\assets\wizard-small-110.bmp
DisableWelcomePage=no
LicenseFile={#Src}\LICENSE
CloseApplications=yes
RestartApplications=no
ChangesEnvironment=no
VersionInfoVersion={#AppVersion}
VersionInfoProductName=AI IQ 300

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "ja"; MessagesFile: "compiler:Languages\Japanese.isl"
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[CustomMessages]
en.RunWizard=Open the setup wizard (Python, Git, Node.js and the modules you pick)
tr.RunWizard=Kurulum sihirbazını aç (Python, Git, Node.js ve seçtiğiniz modüller)
fr.RunWizard=Ouvrir l'assistant d'installation (Python, Git, Node.js et les modules choisis)
ja.RunWizard=セットアップウィザードを開く（Python、Git、Node.js と選択したモジュール）
pt.RunWizard=Abrir o assistente de instalação (Python, Git, Node.js e os módulos escolhidos)
en.Modules=AI IQ 300 - Setup and modules
tr.Modules=AI IQ 300 - Kurulum ve modüller
fr.Modules=AI IQ 300 - Installation et modules
ja.Modules=AI IQ 300 - セットアップとモジュール
pt.Modules=AI IQ 300 - Instalação e módulos
en.KeepData=Also delete your chats, settings, API keys and downloaded models (the data, chat and workspace folders)?%n%nChoose No to keep them for a later install.
tr.KeepData=Sohbetleriniz, ayarlarınız, API anahtarlarınız ve indirilen modeller (data, chat ve workspace klasörleri) de silinsin mi?%n%nSonraki bir kurulum için saklamak isterseniz Hayır'ı seçin.
fr.KeepData=Supprimer aussi vos conversations, réglages, clés d'API et modèles téléchargés (dossiers data, chat et workspace) ?%n%nChoisissez Non pour les garder.
ja.KeepData=チャット、設定、API キー、ダウンロードしたモデル（data、chat、workspace フォルダー）も削除しますか？%n%n残す場合は「いいえ」を選んでください。
pt.KeepData=Apagar também as conversas, configurações, chaves de API e modelos baixados (pastas data, chat e workspace)?%n%nEscolha Não para mantê-los.
en.StopApp=AI IQ 300 is running. It will be closed now.
tr.StopApp=AI IQ 300 çalışıyor. Şimdi kapatılacak.
fr.StopApp=AI IQ 300 est en cours d'exécution. Il va être fermé.
ja.StopApp=AI IQ 300 が実行中です。今すぐ終了します。
pt.StopApp=O AI IQ 300 está em execução. Ele será fechado agora.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#Src}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\assets\icon.ico"; DestDir: "{app}\packaging\assets"; Flags: ignoreversion

[Dirs]
Name: "{app}\data"; Flags: uninsneveruninstall

[Icons]
Name: "{group}\AI IQ 300"; Filename: "{app}\run.bat"; WorkingDir: "{app}"; IconFilename: "{app}\packaging\assets\icon.ico"
Name: "{group}\{cm:Modules}"; Filename: "{app}\install.bat"; WorkingDir: "{app}"; IconFilename: "{app}\packaging\assets\icon.ico"
Name: "{group}\{cm:UninstallProgram,AI IQ 300}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\AI IQ 300"; Filename: "{app}\run.bat"; WorkingDir: "{app}"; IconFilename: "{app}\packaging\assets\icon.ico"; Tasks: desktopicon

[Run]
; install.bat brings Python 3.12 if missing and opens the wizard; finished steps are never repeated on an update
Filename: "{app}\install.bat"; WorkingDir: "{app}"; Description: "{cm:RunWizard}"; Flags: postinstall shellexec nowait skipifsilent

[UninstallRun]
; the running app (launcher.py writes data\app_control.json with its PID) is stopped so its files can be removed; the emptied control
; file tells the process behind "Run in the background" not to start it again, and its sign-in entry goes too; so do the AIQ_* variables
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -Command ""try {{ $c = Get-Content -Raw '{app}\data\app_control.json' | ConvertFrom-Json; Set-Content '{app}\data\app_control.json' '{{}'; Stop-Process -Id $c.pid -Force } catch {{}; Remove-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' 'AI IQ 300' -ErrorAction SilentlyContinue; Push-Location '{app}\backend'; & '{app}\.venv\Scripts\python.exe' -m app.tool_homes --remove"""; Flags: runhidden; RunOnceId: "StopApp"

[UninstallDelete]
; what setup made next to the app (not in this package): rebuilt by the wizard on a new install
Type: filesandordirs; Name: "{app}\.venv"
Type: filesandordirs; Name: "{app}\frontend\node_modules"
Type: filesandordirs; Name: "{app}\frontend\dist"
Type: filesandordirs; Name: "{app}\logs"
Type: filesandordirs; Name: "{app}\backend\__pycache__"

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    { the user's chats, keys and models stay unless the user says otherwise (silent uninstall keeps them) }
    if (not UninstallSilent) and (MsgBox(CustomMessage('KeepData'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES) then
    begin
      DelTree(ExpandConstant('{app}\data'), True, True, True);
      DelTree(ExpandConstant('{app}\chat'), True, True, True);
      DelTree(ExpandConstant('{app}\workspace'), True, True, True);
      RemoveDir(ExpandConstant('{app}'));
    end;
  end;
end;
