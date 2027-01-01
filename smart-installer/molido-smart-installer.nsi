; MOLIDO Store smart unified online installer (bootstrapper)
; Runs on Windows 7 SP1 64-bit and Windows 10/11. Detects the real Windows
; version (RtlGetVersion), downloads the correct edition per the public
; manifest, verifies size + SHA256, then launches that installer.
; Built-in fallback values are used if the manifest cannot be fetched.

Unicode True
ManifestSupportedOS Win7 Win8 Win8.1 Win10
RequestExecutionLevel user
SetCompressor /SOLID lzma
Name "مولیدو فروشگاه"
OutFile "molido-store-smart-setup.exe"
InstallDir "$TEMP\MolidoSmartSetup"
ShowInstDetails show
BrandingText "MOLIDO Store"

!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"
!include "FileFunc.nsh"

!define MANIFEST_URL "https://raw.githubusercontent.com/hidooch980/molido-releases/main/molido-installer-manifest.json"

; Built-in known-good fallback (2027-01-01, main 3.16.76 / win7 3.16.71-win7.19, smart installer v3)

!define FALLBACK_MAIN_VERSION "3.16.76"
!define FALLBACK_MAIN_URL "https://github.com/hidooch980/molido-releases/releases/download/v3.16.76/molido-store-setup-3.16.76.exe"
!define FALLBACK_MAIN_SIZE "261248648"
!define FALLBACK_MAIN_SHA256 "9279d7685e84a301d8f17475b3adf2df6e5214fd2215447c9cce96509892cec5"
!define FALLBACK_WIN7_VERSION "3.16.71-win7.19"
!define FALLBACK_WIN7_URL "https://github.com/hidooch980/molido-releases/releases/download/v3.16.71-win7.19/molido-store-setup-3.16.71-win7.19.exe"
!define FALLBACK_WIN7_SIZE "155172642"
!define FALLBACK_WIN7_SHA256 "a5eaf2a844a652fa6bbcdb6d1c8aa38b2e0d22968ccab23fa98137925f5d66e7"

Var Edition        ; main | win7
Var EdVersion
Var EdUrl
Var EdSize
Var EdSha256
Var ManifestText
Var TmpVal

!define MUI_ABORTWARNING
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN_TEXT "پایان"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "Farsi"

; ---- helpers -------------------------------------------------------------

; Find $R0 (needle) in $R1 (haystack) -> $R2 = index or -1 ; uses $R3,$R4,$R5
Function StrFind
  StrLen $R3 $R0
  StrLen $R4 $R1
  IntOp $R4 $R4 - $R3
  StrCpy $R2 0
  loop:
    IntCmp $R2 $R4 +2 0 notfound
    StrCpy $R5 $R1 $R3 $R2
    StrCmp $R5 $R0 found
    IntOp $R2 $R2 + 1
    Goto loop
  notfound:
    StrCpy $R2 -1
    Return
  found:
FunctionEnd

; Parse manifest value: $R0 = key (e.g. mainUrl) -> $TmpVal ("" if absent)
; Expects flat JSON: "key": "value"  or  "key": 12345
Function ManifestGet
  StrCpy $TmpVal ""
  StrCpy $R1 $ManifestText
  StrCpy $R9 $R0
  StrCpy $R0 '"$R9"'
  Call StrFind
  IntCmp $R2 -1 done
  StrLen $R3 $R0
  IntOp $R2 $R2 + $R3
  ; skip until ':' then spaces
  skip1:
    StrCpy $R5 $ManifestText 1 $R2
    StrCmp $R5 ":" +3
    IntOp $R2 $R2 + 1
    Goto skip1
  IntOp $R2 $R2 + 1
  skip2:
    StrCpy $R5 $ManifestText 1 $R2
    StrCmp $R5 " " 0 +3
    IntOp $R2 $R2 + 1
    Goto skip2
  StrCmp $R5 '"' quoted
  ; number until , or }
  numloop:
    StrCpy $R5 $ManifestText 1 $R2
    StrCmp $R5 "," done
    StrCmp $R5 "}" done
    StrCmp $R5 " " done
    StrCpy $TmpVal "$TmpVal$R5"
    IntOp $R2 $R2 + 1
    Goto numloop
  quoted:
    IntOp $R2 $R2 + 1
  qloop:
    StrCpy $R5 $ManifestText 1 $R2
    StrCmp $R5 '"' done
    StrCmp $R5 "" done
    StrCpy $TmpVal "$TmpVal$R5"
    IntOp $R2 $R2 + 1
    Goto qloop
  done:
FunctionEnd

; SHA256 of file $R0 -> $R1 lowercase hex ("" on failure), via certutil (Win7+)
Function FileSha256
  StrCpy $R1 ""
  nsExec::ExecToStack 'certutil -hashfile "$R0" SHA256'
  Pop $R2 ; exit code
  Pop $R3 ; output
  IntCmp $R2 0 0 fail fail
  ; second line holds the hex (may contain spaces on old versions)
  StrCpy $R4 0
  StrLen $R5 $R3
  ; skip first line
  skip:
    StrCpy $R6 $R3 1 $R4
    IntCmp $R4 $R5 fail
    IntOp $R4 $R4 + 1
    StrCmp $R6 "$\n" collect skip
  collect:
    StrCpy $R6 $R3 1 $R4
    StrCmp $R6 "$\r" done
    StrCmp $R6 "$\n" done
    StrCmp $R6 "" done
    StrCmp $R6 " " next
    StrCpy $R1 "$R1$R6"
  next:
    IntOp $R4 $R4 + 1
    Goto collect
  done:
    StrLen $R5 $R1
    IntCmp $R5 64 ok
    StrCpy $R1 ""
  ok:
    Return
  fail:
    StrCpy $R1 ""
FunctionEnd

Function .onInit
  ; Enable TLS 1.1/1.2 in WinINet for older Windows 7 (KB3140245 setting).
  ; Harmless on Windows 10/11. GitHub requires TLS 1.2+.
  ReadRegDWORD $0 HKCU "Software\Microsoft\Windows\CurrentVersion\Internet Settings" "SecureProtocols"
  IntOp $1 $0 | 0xA80
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Internet Settings" "SecureProtocols" $1
FunctionEnd

Section "نصب مولیدو فروشگاه" SecMain
  SetOutPath "$TEMP\MolidoSmartSetup"

  ${IfNot} ${RunningX64}
    MessageBox MB_OK|MB_ICONSTOP "مولیدو فروشگاه به ویندوز ۶۴بیتی نیاز دارد. این سیستم ۳۲بیتی است و نصب ممکن نیست."
    Abort
  ${EndIf}

  ; True Windows version via RtlGetVersion (immune to compatibility lies)
  System::Alloc 284
  Pop $0
  System::Call "*$0(i 284)"
  System::Call "ntdll::RtlGetVersion(p $0) i .r1"
  System::Call "*$0(i .r2, i .r3, i .r4, i .r5)"
  System::Free $0
  ; $r3=major $r4=minor $r5=build
  DetailPrint "نسخه ویندوز شناسایی شد: $3.$4 (ساخت $5)"

  ${If} $3 >= 10
    StrCpy $Edition "main"
    DetailPrint "ویندوز ۱۰ یا بالاتر است؛ نسخه اصلی مولیدو فروشگاه نصب می‌شود."
  ${ElseIf} $3 == 6
  ${AndIf} $4 >= 1
    StrCpy $Edition "win7"
    DetailPrint "ویندوز ۷/۸ شناسایی شد؛ نسخه سازگار با ویندوز ۷ نصب می‌شود."
  ${Else}
    MessageBox MB_OK|MB_ICONSTOP "این نسخه ویندوز پشتیبانی نمی‌شود. مولیدو فروشگاه به ویندوز ۷ نسخه ۶۴بیتی یا بالاتر نیاز دارد."
    Abort
  ${EndIf}

  ; Defaults, then manifest overrides
  ${If} $Edition == "main"
    StrCpy $EdVersion "${FALLBACK_MAIN_VERSION}"
    StrCpy $EdUrl "${FALLBACK_MAIN_URL}"
    StrCpy $EdSize "${FALLBACK_MAIN_SIZE}"
    StrCpy $EdSha256 "${FALLBACK_MAIN_SHA256}"
  ${Else}
    StrCpy $EdVersion "${FALLBACK_WIN7_VERSION}"
    StrCpy $EdUrl "${FALLBACK_WIN7_URL}"
    StrCpy $EdSize "${FALLBACK_WIN7_SIZE}"
    StrCpy $EdSha256 "${FALLBACK_WIN7_SHA256}"
  ${EndIf}

  DetailPrint "در حال دریافت اطلاعات آخرین نسخه..."
  Delete "$TEMP\MolidoSmartSetup\manifest.json"
  NSISdl::download /TIMEOUT=20000 "${MANIFEST_URL}" "$TEMP\MolidoSmartSetup\manifest.json"
  Pop $0
  ${If} $0 == "success"
    FileOpen $1 "$TEMP\MolidoSmartSetup\manifest.json" r
    StrCpy $ManifestText ""
    readloop:
      FileRead $1 $2
      ${If} $2 == ""
        Goto readdone
      ${EndIf}
      StrCpy $ManifestText "$ManifestText$2"
      Goto readloop
    readdone:
    FileClose $1
    StrCpy $7 "Version"
    StrCpy $R0 "$Edition$7"
    Call ManifestGet
    ${If} $TmpVal != ""
      StrCpy $EdVersion $TmpVal
    ${EndIf}
    StrCpy $7 "Url"
    StrCpy $R0 "$Edition$7"
    Call ManifestGet
    ${If} $TmpVal != ""
      StrCpy $EdUrl $TmpVal
    ${EndIf}
    StrCpy $7 "Size"
    StrCpy $R0 "$Edition$7"
    Call ManifestGet
    ${If} $TmpVal != ""
      StrCpy $EdSize $TmpVal
    ${EndIf}
    StrCpy $7 "Sha256"
    StrCpy $R0 "$Edition$7"
    Call ManifestGet
    ${If} $TmpVal != ""
      StrCpy $EdSha256 $TmpVal
    ${EndIf}
    DetailPrint "آخرین نسخه: $EdVersion"
  ${Else}
    DetailPrint "اطلاعات نسخه دریافت نشد؛ از نسخه شناخته‌شده $EdVersion استفاده می‌شود."
  ${EndIf}

  StrCpy $9 "$TEMP\MolidoSmartSetup\molido-store-setup-$EdVersion.exe"
  DetailPrint "در حال دانلود مولیدو فروشگاه نسخه $EdVersion (حدود ۱۹۰ مگابایت)..."
  DetailPrint "برای نصب به اینترنت نیاز است؛ لطفاً صبر کنید."

  StrCpy $8 0
  download:
    IntOp $8 $8 + 1
    Delete "$9"
    NSISdl::download /TIMEOUT=120000 "$EdUrl" "$9"
    Pop $0
    ${If} $0 == "success"
      Goto verify
    ${EndIf}
    DetailPrint "دانلود کامل نشد ($0). تلاش $8 از ۳..."
    ${If} $8 < 3
      Sleep 3000
      Goto download
    ${EndIf}
    MessageBox MB_OK|MB_ICONSTOP "دانلود انجام نشد. برای نصب به اینترنت نیاز است؛ اتصال اینترنت را بررسی و دوباره تلاش کنید، یا از وب‌سایت مولیدو نسخه مناسب ویندوزتان را مستقیم دانلود کنید."
    Abort

  verify:
    DetailPrint "دانلود تمام شد؛ در حال بررسی سلامت فایل..."
    System::Call 'kernel32::CreateFileW(w "$9", i 0x80000000, i 1, p 0, i 3, i 0, p 0) p .r0'
    System::Call 'kernel32::GetFileSizeEx(p r0, *l .r1) i .r2'
    System::Call 'kernel32::CloseHandle(p r0)'
    StrCpy $0 $1
    ${If} $0 != $EdSize
      DetailPrint "حجم فایل درست نیست ($0 به جای $EdSize)."
      ${If} $8 < 3
        Goto download
      ${EndIf}
      MessageBox MB_OK|MB_ICONSTOP "فایل دانلودشده کامل نیست. اینترنت را بررسی و دوباره تلاش کنید."
      Abort
    ${EndIf}
    StrCpy $R0 "$9"
    Call FileSha256
    ${If} $R1 == ""
      MessageBox MB_OK|MB_ICONSTOP "بررسی سلامت فایل ممکن نشد؛ برای امنیت نصب متوقف شد. دوباره تلاش کنید."
      Abort
    ${EndIf}
    ${If} $R1 != $EdSha256
      DetailPrint "هش فایل با مقدار رسمی یکی نیست."
      ${If} $8 < 3
        Goto download
      ${EndIf}
      MessageBox MB_OK|MB_ICONSTOP "فایل دانلودشده سالم نیست و اجرا نشد. دوباره تلاش کنید یا از وب‌سایت مولیدو مستقیم دانلود کنید."
      Abort
    ${EndIf}
    DetailPrint "سلامت فایل تأیید شد. نصاب مولیدو فروشگاه باز می‌شود..."
    Exec '"$9"'
SectionEnd
VIProductVersion "3.0.0.0"
VIAddVersionKey "ProductName" "MOLIDO Store smart installer v3"
VIAddVersionKey "FileVersion" "3.0.0.0"
VIAddVersionKey "ProductVersion" "3.0.0"
VIAddVersionKey "FileDescription" "MOLIDO Store smart unified online installer v3"





