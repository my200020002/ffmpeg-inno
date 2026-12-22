#define AppName "FFmpeg"
#define AppVersion "$version"
#define AppCopyright "Copyright © 2026 ffmpeg.org"
#define AppPublisher "https://ffmpeg.org/"
#define AppUrl "https://ffmpeg.org/"
#define AppEmail "ffmpeg-user-owner@ffmpeg.org"
#define InstallBuilder "ProjectSoft"
#define InstallBuilderUrl "https://projectsoft.ru/"

[Setup]
AppId={{EDA1C5CD-B954-4613-9DD4-0B71227E6205}}
AppName={#AppName}
AppVersion={#AppVersion}
AppCopyright={#AppCopyright}
AppMutex={#AppName}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppUrl}
AppSupportURL={#AppUrl}
AppContact={#AppEmail}
AppComments={#AppName}


VersionInfoCompany={#AppName}
VersionInfoDescription={#AppName}
VersionInfoTextVersion={#AppVersion}
VersionInfoCopyright={#AppCopyright}
DefaultDirName={autopf}\ffmpeg
DefaultGroupName={#AppName} 

;Compression=none
SolidCompression=yes
Compression=lzma2/ultra64
LZMAUseSeparateProcess=yes
LZMADictionarySize=1048576
LZMANumFastBytes=273

OutputDir=installer
OutputBaseFilename=ffmpeg_install_{#AppVersion}

WizardImageFile=iss/wizard.bmp
WizardSmallImageFile=iss/icon.bmp

SetupIconFile=iss/ffmpeg.ico
UninstallDisplayName=Uninstall {#AppName}
UninstallDisplayIcon={app}/unins000.exe

DisableWelcomePage=False
DisableReadyPage=False
DisableReadyMemo=true
DisableFinishedPage=false
FlatComponentsList=false
AlwaysShowComponentsList=false
ShowComponentSizes=false
WindowShowCaption=false
WindowResizable=false
UsePreviousAppDir=true
UsePreviousGroup=false
AppendDefaultDirName=false
BackSolid=true
WindowStartMaximized=false
DisableProgramGroupPage=true
DisableDirPage=false
ShowLanguageDialog=no

VersionInfoProductName={#AppName}

VersionInfoProductTextVersion={#AppName} v{#AppVersion}

ArchitecturesAllowed= win64 
ArchitecturesInstallIn64BitMode=win64

PrivilegesRequiredOverridesAllowed=       dialog 
PrivilegesRequired=lowest 
ChangesEnvironment=yes

[Languages]
; 中文属于 Inno 的"非官方翻译"，官方安装包（含 CI 上 choco 装的）不带这个文件，
; 因此随仓库分发 iss\ChineseSimplified.isl（取自 Inno Setup 6.7.1 官方源码仓库，与 CI 编译器版本一致）
Name: chs; MessagesFile: "iss\ChineseSimplified.isl"

[CustomMessages]
chs.AddaPathMessage=在系统变量path中添加应用程序的路径（推荐）

[Files]
; 源文件来自 update.py 下载并解压的 ffmpeg 构建包：$path 会被替换成解压目录名（如 ffmpeg-9.1-full_build-shared）
; shared 构建除 3 个 exe 外还带 avcodec-XX.dll 等动态库，一并装进安装目录，供其他程序调用
Source: $path\bin\ffmpeg.exe; DestDir: {app}; DestName: ffmpeg.exe; Check: Is64BitInstallMode        ; Flags: ignoreversion uninsremovereadonly
Source: $path\bin\ffplay.exe; DestDir: {app}; DestName: ffplay.exe; Check: Is64BitInstallMode             ; Flags: ignoreversion uninsremovereadonly
Source: $path\bin\ffprobe.exe; DestDir: {app}; DestName: ffprobe.exe; Check: Is64BitInstallMode            ; Flags: ignoreversion uninsremovereadonly
Source: $path\bin\*.dll; DestDir: {app}; Flags: ignoreversion uninsremovereadonly

[InstallDelete]
; 升级覆盖安装时先清理旧文件：shared 构建的 DLL 文件名带 ABI 版本号（如 avcodec-61.dll），
; 跨大版本文件名不同、不会被同名覆盖，不清掉会在安装目录越积越多
Type: files; Name: "{app}\*.dll"
Type: files; Name: "{app}\ffmpeg.exe"
Type: files; Name: "{app}\ffplay.exe"
Type: files; Name: "{app}\ffprobe.exe"

[Tasks]
Name: add_ffmpeg_path; Description: "{cm:AddaPathMessage}"
Name: "DesktopIcon"; Description: "创建桌面快捷方式图标" ; Flags: unchecked

; PATH 的增删已由 [Tasks] 的 add_ffmpeg_path 任务配合 [Code] 引入的 modpath.iss 统一处理（含卸载时移除）。
; 不要用 [Registry] 重复写入：旧写法在用户取消勾选时仍会写入，勾选时则写入两次。

[Icons]
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}";
Name: "{autodesktop}\ffmpeg"; Filename: "{app}\ffmpeg.exe"; WorkingDir: "{app}"; Tasks: DesktopIcon

[Run]
Filename: "{sys}\rundll32.exe"; WorkingDir: "{sys}"; Parameters: "user32.dll,UpdatePerUserSystemParameters"; StatusMsg: "Registering Module...";
[UninstallRun]
Filename: "{sys}\rundll32.exe"; WorkingDir: "{sys}"; Parameters: "user32.dll,UpdatePerUserSystemParameters"; StatusMsg: "Registering Module...";

[Code]

const
	ModPathName = 'add_ffmpeg_path';

function ModPathDir(): TArrayOfString;
begin
	setArrayLength(Result, 1)
	Result[0] := ExpandConstant('{app}');
end;

#include "modpath.iss"