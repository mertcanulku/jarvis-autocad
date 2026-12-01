; Inno Setup 7 (6 da olur): dist\Jarvis klasörünü tek kurulum dosyası yapar. Çalıştır: paket\derle.bat
#define Surum "0.2.3"

[Setup]
AppId={{6B0E6F0C-4E7A-4C55-9D8B-1A2C3E4F5A61}
AppName=Jarvis
AppVersion={#Surum}
AppPublisher=MertBuilds
DefaultDirName={localappdata}\Programs\Jarvis
DefaultGroupName=Jarvis
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=JarvisKurulum-{#Surum}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=..\jarvis\kurulum\web\jarvis.ico
LicenseFile=BILGILENDIRME.txt
UninstallDisplayName=Jarvis (Telegram'dan AutoCAD sayımı)
UninstallDisplayIcon={app}\Jarvis.exe
CloseApplications=force

[Languages]
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"

[Files]
Source: "..\dist\Jarvis\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Jarvis"; Filename: "{app}\Jarvis.exe"
Name: "{group}\Jarvis ayarları"; Filename: "{app}\JarvisKurulum.exe"
Name: "{group}\Jarvis'i kaldır"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\JarvisKurulum.exe"; Description: "Kurulum sihirbazını başlat"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/IM Jarvis.exe /F"; Flags: runhidden; RunOnceId: "JarvisKapat"

[UninstallDelete]
Type: files; Name: "{userstartup}\Jarvis.lnk"
Type: filesandordirs; Name: "{localappdata}\Jarvis\webview"
