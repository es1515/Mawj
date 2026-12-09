; =====================================================================
; Mawj (مَوْج) - Alternative Windows Inno Setup Script
; High-performance Audio Visualizer & AI Subtitles Studio
; Created by Eslam Ali (إسلام علي) and Mawj Contributors
; Copyright (C) 2026 Eslam Ali and Mawj Contributors. MIT License.
;
; The official installer is installer/setup_wizard.py (dist/Mawj_Setup.exe).
; This script is an alternative for people who prefer Inno Setup.
; Build the app first (python build_exe.py), then compile with the version
; taken from mawj/__init__.py, for example:
;   ISCC.exe /DMyAppVersion=1.2.0 installer\Mawj_Setup.iss
; =====================================================================

#ifndef MyAppVersion
  #error Pass the version from mawj/__init__.py: ISCC /DMyAppVersion=x.y.z Mawj_Setup.iss
#endif

#define MyAppName "Mawj"
#define MyAppPublisher "Eslam Ali"
#define MyAppURL "https://github.com/es1515/Mawj"
#define MyAppExeName "Mawj.exe"

[Setup]
AppId={{E5849D2B-8C49-4E65-B68C-79F123C0241A}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} v{#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppCopyright=Copyright (C) 2026 Eslam Ali and Mawj Contributors
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
VersionInfoVersion={#MyAppVersion}
VersionInfoCompany=Eslam Ali (Mawj Project)
; Always install into a dedicated folder; the uninstaller only removes what it installed
DefaultDirName={autopf}\{#MyAppName}
AppendDefaultDirName=yes
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=Mawj_InnoSetup_v{#MyAppVersion}
SetupIconFile=..\mawj\assets\logo.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; Remove the previous runtime on upgrade so stale libraries never linger
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\Mawj\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
