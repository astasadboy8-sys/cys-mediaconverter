#define MyAppName "CYS MediaConverter"
#define MyAppVersion "2.2"
#define MyAppPublisher "Cypress Studio"
#define MyAppExeName "CypressMediaConverter.exe"
#ifndef ProjectRoot
  #define ProjectRoot AddBackslash(SourcePath + "..")
#endif
#define BuildRoot AddBackslash(ProjectRoot)
#define InstalledDist BuildRoot + "dist\CypressMediaConverter_Installed"
#define ReleaseDir BuildRoot + "release"

[Setup]
AppId={{C18A4D2F-4E2C-49B5-B5E3-7F9C1E2D4A99}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
UninstallDisplayName={#MyAppName}
DefaultDirName={localappdata}\Programs\CYSMediaConverter
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir={#ReleaseDir}
OutputBaseFilename=CYSMediaConverter_Setup_v{#MyAppVersion}
SetupIconFile={#BuildRoot}app_icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no
VersionInfoVersion=2.2
VersionInfoCompany=Cypress Studio
VersionInfoDescription=CYS MediaConverter Setup
VersionInfoProductName=CYS MediaConverter
VersionInfoProductVersion=2.2

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "{#InstalledDist}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
