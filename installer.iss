; Inno Setup script for Mechanic Shop Manager
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#define AppName "Mechanic Shop Manager"
#define AppExe "MechanicShopManager.exe"

[Setup]
AppId={{B6C3A7E2-5D41-4F0B-9A55-3C1D2E7F8A10}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={autopf}\MechanicShopManager
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=installer_output
OutputBaseFilename=MechanicShopManager_Setup
SetupIconFile=app.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "dist\MechanicShopManager\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Launch {#AppName}"; Flags: nowait postinstall skipifsilent

; Customer data lives in the user's folder (MechanicShopManager\shop.db),
; so updating or uninstalling never deletes records.
