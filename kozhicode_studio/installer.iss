; Inno Setup script for Kozhicode Studio
; Build EXE first so dist\KozhicodeStudio.exe exists.

#define MyAppName "Kozhicode Studio"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Kozhicode Team"
#define MyAppExeName "KozhicodeStudio.exe"

[Setup]
AppId={{26D2A8E0-9B5D-4B64-8A22-A77D6D9E4E6D}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
OutputDir=installer_output
OutputBaseFilename=KozhicodeStudioSetup
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop icon"; GroupDescription: "Additional icons:"

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCR; Subkey: ".kozh"; ValueType: string; ValueData: "KozhicodeFile"; Flags: uninsdeletevalue
Root: HKCR; Subkey: "KozhicodeFile"; ValueType: string; ValueData: "Kozhicode Source File"; Flags: uninsdeletekey
Root: HKCR; Subkey: "KozhicodeFile\DefaultIcon"; ValueType: string; ValueData: "{app}\{#MyAppExeName},0"; Flags: uninsdeletekey
Root: HKCR; Subkey: "KozhicodeFile\shell\open\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Flags: uninsdeletekey

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
