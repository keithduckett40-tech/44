; Inno Setup script: creates MyToolSetup.exe with Start menu + desktop shortcuts and an uninstaller.
[Setup]
AppName=My Tool
AppVersion=1.0
DefaultDirName={autopf}\My Tool
DefaultGroupName=My Tool
OutputBaseFilename=MyToolSetup
Compression=lzma
SolidCompression=yes

[Files]
Source: "dist\MyTool.exe"; DestDir: "{app}"

[Icons]
Name: "{group}\My Tool"; Filename: "{app}\MyTool.exe"
Name: "{autodesktop}\My Tool"; Filename: "{app}\MyTool.exe"; Tasks: desktopicon

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"
