; Instalador de Windows del File Manager (Inno Setup 7, https://jrsoftware.org).
; Lo compila build_windows.bat: ISCC /DAppVersion=1.5.0 infohub-file-manager.iss
; Se instala para el usuario actual (%LOCALAPPDATA%\Programs), sin pedir
; permisos de administrador. Los datos del usuario (config.json, .env, log)
; van en %APPDATA%\InfoHub File Manager y no se borran al desinstalar.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#define AppName "InfoHub File Manager"
#define AppExe "infohub-file-manager.exe"

[Setup]
AppId={{AB42D9F9-862A-4988-A242-CF2AB60FA89E}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=KnowHub
AppPublisherURL=https://knowhub.tech
AppSupportURL=https://knowhub.tech
VersionInfoVersion={#AppVersion}
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
DisableDirPage=auto
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\..\dist\instaladores
; Sin la versión en el nombre: el Chat lo enlaza con releases/latest/download/.
OutputBaseFilename=infohub-file-manager-setup
SetupIconFile=..\icons\infohub-file-manager.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
ShowLanguageDialog=auto

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\..\dist\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\dist\assets\*"; DestDir: "{app}\assets"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /T /IM {#AppExe}"; Flags: runhidden; RunOnceId: "CerrarFileManager"

[Code]
// Al actualizar, cierra el File Manager si está abierto: si no, Windows no
// deja reemplazar el .exe. PyInstaller onefile deja un proceso hijo con el
// mismo nombre, por eso /T y /IM.
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /T /IM {#AppExe}', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Result := '';
end;
