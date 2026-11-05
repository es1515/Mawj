; =====================================================================
; Mawj (مَوْج) - Official Windows Inno Setup Script
; High-performance Audio Visualizer & AI Subtitles Studio
; Developed by: Eslam Ali (إسلام علي)
; Copyright (C) 2026 Eslam Ali. All Rights Reserved.
; =====================================================================

#define MyAppName "Mawj"
#define MyAppNameAr "مَوْج"
#define MyAppVersion "1.2.0"
#define MyAppPublisher "Eslam Ali"
#define MyAppURL "https://github.com/es1515/Mawj"
#define MyAppExeName "Mawj.exe"

[Setup]
AppId={{E5849D2B-8C49-4E65-B68C-79F123C0241A}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} v{#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=Mawj_InnoSetup
SetupIconFile=..\mawj\assets\logo.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\mawj\assets\logo.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\mawj\assets\logo.png"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\mawj\assets\fonts\Cairo.ttf"; DestDir: "{app}\fonts"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\logo.ico"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\logo.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
