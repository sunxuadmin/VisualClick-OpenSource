#ifndef AppVersion
  #define AppVersion "0.1.1"
#endif
[Setup]
AppId={{176E7780-E2FB-4FAA-B228-084DD439C9C7}
AppName=VisualClick OpenSource
AppVersion={#AppVersion}
AppPublisher=VisualClick
DefaultDirName={localappdata}\Programs\VisualClickOpenSource
DefaultGroupName=VisualClick OpenSource
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
MinVersion=10.0.19041
OutputDir=..\artifacts
OutputBaseFilename=VisualClick-OpenSource-{#AppVersion}-windows-x64-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\VisualClick.exe
CloseApplications=yes
RestartApplications=no
SetupLogging=no
[Files]
Source: "..\dist\VisualClick\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\VisualClick"; Filename: "{app}\VisualClick.exe"
Name: "{group}\无害测试窗口"; Filename: "{app}\VisualClick.exe"; Parameters: "--demo"
Name: "{group}\使用说明"; Filename: "{app}\README.md"
Name: "{group}\User guide (English)"; Filename: "{app}\README.en.md"
[Run]
Filename: "{app}\VisualClick.exe"; Description: "启动 VisualClick（默认预览）"; Flags: nowait postinstall skipifsilent
; No user configuration or task files are installed/deleted by this installer.
; No autostart, privilege escalation, background network registration or update task.
