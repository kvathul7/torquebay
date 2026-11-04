; =====================================================================
;  TorqueBay - NSIS installer customisation
;
;  Two jobs:
;    1. Refuse to install over a running copy, which would leave a half
;       written installation and a JVM still holding the database.
;    2. Never delete the workshop's business data silently. On uninstall
;       the user is asked, and the default answer is to keep everything.
; =====================================================================

!macro customInit
  ; A running instance holds the H2 database open, and replacing files
  ; underneath it is how installations end up corrupted. electron-builder
  ; already prompts when it detects the app running; this is a belt-and-braces
  ; pass that also stops the bundled Java service, which is a separate process
  ; and so is not covered by that check.
  ;
  ; findstr sets the error level to 0 only when the name is actually present,
  ; which avoids needing a string-search macro that is not available here.
  nsExec::Exec 'cmd /c tasklist /FI "IMAGENAME eq TorqueBay.exe" /NH | findstr /I "TorqueBay"'
  Pop $0
  ${If} $0 == 0
    MessageBox MB_OKCANCEL|MB_ICONEXCLAMATION \
      "TorqueBay is currently running.$\r$\n$\r$\n\
       Press OK to close it and continue, or Cancel to stop the installation." \
      IDOK tbCloseRunning
    Abort
    tbCloseRunning:
      DetailPrint "Closing the running copy of TorqueBay"
      nsExec::Exec 'cmd /c taskkill /IM "TorqueBay.exe" /T /F'
      ; Let the bundled service finish closing the database before we write.
      Sleep 3000
  ${EndIf}
!macroend

!macro customInstall
  DetailPrint "TorqueBay keeps your business data in your Windows profile,"
  DetailPrint "separate from this installation folder, so updates never touch it."
!macroend

!macro customUnInstall
  ; $APPDATA\TorqueBay holds the database, the customer photographs, generated
  ; PDFs and every backup. Removing it is the one genuinely irreversible thing
  ; an uninstaller could do, so it is opt-in and the safe answer is default.
  ;
  ; NOTE on the current build: with "oneClick": true, electron-builder runs the
  ; uninstaller non-interactively after its own confirmation prompt, so
  ; ${Silent} is true and this whole block is skipped. The effect is that
  ; business data is ALWAYS kept, which is the outcome we want anyway - a
  ; workshop should never lose its records to a mis-click. The block is kept
  ; because switching back to "oneClick": false restores the prompt, and
  ; because it guarantees data is never touched during the silent uninstall
  ; that a one-click UPDATE performs.
  ${IfNot} ${Silent}
    IfFileExists "$APPDATA\TorqueBay\data\*.*" 0 noBusinessData

      MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 \
        "Keep your business data?$\r$\n$\r$\n\
         Your customers, job cards, invoices, photographs and backups are stored in:$\r$\n$\r$\n\
         $APPDATA\TorqueBay$\r$\n$\r$\n\
         Choose YES to KEEP this data (recommended). You can reinstall TorqueBay later \
         and everything will still be there.$\r$\n$\r$\n\
         Choose NO to PERMANENTLY DELETE all of it. This cannot be undone." \
        /SD IDYES IDYES keepBusinessData

      ; They explicitly chose deletion. Ask once more, because this is final.
      MessageBox MB_YESNO|MB_ICONSTOP|MB_DEFBUTTON2 \
        "Permanently delete every customer, invoice, photograph and backup?$\r$\n$\r$\n\
         There is no way to recover this." \
        /SD IDNO IDNO keepBusinessData

      DetailPrint "Removing business data at the user's request"
      RMDir /r "$APPDATA\TorqueBay\data"
      RMDir /r "$APPDATA\TorqueBay\logs"
      Goto noBusinessData

    keepBusinessData:
      DetailPrint "Business data kept at $APPDATA\TorqueBay"

    noBusinessData:
  ${EndIf}
!macroend
