; Scribby installer texts (de). scribby.iss loads this file after Inno's own
; language file (MessagesFile in [Languages]); build.ps1 passes the folder as LangDir.
; %n = line break, %1..%3 = FmtMessage arguments.

[Messages]
; Inno's own question when unins000.exe is started directly (no /SILENT); its
; Yes/No buttons follow the Windows language. Texts: T16 UX triage, finding 33.
ConfirmUninstall=Jetzt mit dem Entfernen von %1 beginnen?%n%nDies ist die letzte Frage: Sobald das Entfernen begonnen hat, kann es nicht mehr abgebrochen werden.

[CustomMessages]
; Texts: local-ai-app-ux-designer, installer plan "Тексты задачи 10".
MsgBtnRetry=Wiederholen
MsgBtnClose=Schließen
MsgBtnInstallAnyway=&Trotzdem installieren
MsgBtnOpenLog=Protokoll öffnen
MsgBtnShowDetails=Details anzeigen
MsgBtnHideDetails=Details ausblenden
MsgLogLocation=Das Installationsprotokoll befindet sich hier:%n%1
MsgWelcomeTitle=Scribby %1 installieren
MsgWelcomeBody=Scribby transkribiert Audio auf Ihrem eigenen Computer und kennzeichnet, wer spricht. Ihre Audiodaten verlassen diesen Computer nie.%n%nDieses Setup:%n• installiert Scribby nur für Ihr Windows-Konto, in %2 – ohne Administratorrechte;%n• lädt Python und die Pakete des Programms herunter: mehrere GB, etwa 15–30 Minuten.%n%nSie benötigen eine Internetverbindung und etwa 13 GB freien Speicherplatz (Modelle belegen später bis zu 11 GB zusätzlich). Eine NVIDIA-Grafikkarte wird empfohlen.
MsgUpdateTitle=Scribby auf Version %2 aktualisieren
MsgUpdateBody=Scribby %1 ist auf diesem Computer installiert. Dieses Setup aktualisiert es auf Version %2.%n%nIhre Einstellungen, gespeicherten Transkripte und heruntergeladenen Modelle bleiben unverändert. Nur die Programmdateien und Pakete werden aktualisiert. Schließen Sie Scribby, bevor Sie fortfahren.
MsgRepairTitle=Scribby %1 reparieren
MsgRepairBody=Scribby %1 ist bereits installiert. Wenn Sie fortfahren, wird die Installation geprüft und alles Fehlende oder Beschädigte wiederhergestellt.%n%nIhre Einstellungen, gespeicherten Transkripte und heruntergeladenen Modelle bleiben unverändert. Schließen Sie Scribby, bevor Sie fortfahren.
MsgLangPageTitle=Sprache der Scribby-Oberfläche
MsgLangPageDesc=Setup und Scribby verwenden unterschiedliche Sprachen. Sie können dies später in den Einstellungen von Scribby ändern.
MsgLangPageQuestion=Welche Sprache soll Scribby verwenden?
MsgLangKeep=%1 beibehalten
MsgLangSwitch=Zu %1 wechseln
MsgLicenseNote=Während der Installation wird Folgendes aus dem Internet heruntergeladen: Python (python-build-standalone), Python-Pakete von PyPI, PyTorch und NVIDIA cuBLAS (NVIDIA-Lizenz). Modelle lädt Scribby später selbst herunter, wenn Sie sie zum ersten Mal verwenden.
MsgReadyBody=Scribby wird installiert in:%n%1%n%nDer Download umfasst mehrere GB und dauert etwa 15–30 Minuten. Lassen Sie den Computer mit dem Internet verbunden und nicht in den Energiesparmodus wechseln.
MsgDowngradeTitle=Eine neuere Scribby-Version ist bereits installiert
MsgDowngradeBody=Scribby %1 ist auf diesem Computer installiert. Dieses Setup enthält eine ältere Version, %2, und kann eine neuere Version nicht durch eine ältere ersetzen.%n%nEs wurde nichts geändert. Um Scribby weiter zu verwenden, öffnen Sie es einfach wie gewohnt.%n%nWenn Sie wirklich Version %2 benötigen: Entfernen Sie zuerst Scribby (Einstellungen → Apps → Installierte Apps → Scribby → Deinstallieren) und führen Sie dieses Setup dann erneut aus.
MsgPreflightTitle=Ihr Computer wird geprüft
MsgPreflightRunning=Ihr Computer wird geprüft: freier Speicherplatz, Grafikkarte, Internetverbindung und ob Scribby geöffnet ist…
MsgPreflightOk=Alles ist bereit. Klicken Sie auf „Weiter“, um fortzufahren.
MsgPreflightBlockedTitle=Scribby kann noch nicht installiert werden. Beheben Sie das unten stehende Problem und klicken Sie dann auf „Wiederholen“.
MsgPreflightWarnTitle=Sie können Scribby installieren, lesen Sie aber bitte zuerst Folgendes:
MsgPreflightHelperFailed=Das Setup konnte die Prüfung Ihres Computers nicht abschließen. Klicken Sie auf „Wiederholen“. Wenn das erneut passiert, finden Sie Details im Protokoll:%n%1
MsgBlockNoVcruntime=In Windows fehlt das Microsoft Visual C++ Redistributable (x64), das Scribby zum Ausführen benötigt. Dieses Setup kann es nicht hinzufügen, da dafür Administratorrechte erforderlich sind.%n%n1. Laden Sie diese Datei herunter und führen Sie sie aus (oder bitten Sie die Person, die diesen Computer verwaltet, dies zu tun):%nhttps://aka.ms/vs/17/release/vc_redist.x64.exe%n2. Wenn das abgeschlossen ist, kehren Sie hierher zurück und klicken Sie auf „Wiederholen“.%n%nFehlende Dateien: %1
MsgBlockDiskApp=Nicht genügend freier Speicherplatz auf Laufwerk %3. Scribby benötigt dort etwa %2 GB; frei sind %1 GB.%n%nGeben Sie Speicherplatz frei (leeren Sie zum Beispiel den Papierkorb oder löschen Sie große Dateien, die Sie nicht benötigen) und klicken Sie dann auf „Wiederholen“.
MsgWarnDiskProfile=Auf Laufwerk %2 sind %1 GB frei. Scribby speichert dort später seine Spracherkennungs- und Zusammenfassungsmodelle (bis zu 11 GB), daher kann beim Herunterladen der Speicherplatz knapp werden. Sie können jetzt installieren und vor der ersten Transkription Speicherplatz freigeben.
MsgBlockPathLong=Der Ordner, in den Scribby installiert wird, hat einen Pfad, der für Windows zu lang ist (%1 Zeichen). Das passiert meist bei einem sehr langen Windows-Benutzernamen.%n%nBitten Sie die Person, die diesen Computer verwaltet, die Unterstützung langer Pfade in Windows zu aktivieren, oder installieren Sie Scribby unter einem Windows-Konto mit kürzerem Namen. Klicken Sie dann auf „Wiederholen“.
MsgBlockRunning=Scribby ist geöffnet. Schließen Sie alle Scribby-Fenster (auch den Live-Modus) und klicken Sie dann auf „Wiederholen“.
MsgWarnNoNvidia=Es wurde keine NVIDIA-Grafikkarte gefunden. Scribby ist für NVIDIA-Grafikkarten entwickelt und getestet. Ohne eine solche Karte transkribiert das Programm automatisch auf dem Prozessor – das ist deutlich langsamer und noch nicht vollständig getestet. Auch Zusammenfassungen laufen dann auf dem Prozessor, nur langsamer.
MsgBlockNoNvidia=Es wurde keine NVIDIA-Grafikkarte gefunden. Diese Scribby-Version benötigt eine NVIDIA-Grafikkarte und kann daher auf diesem Computer nicht installiert werden.
MsgWarnDriverOld=Ihr NVIDIA-Treiber hat die Version %1; Scribby ist mit Version %2 oder neuer getestet. Möglicherweise kann Scribby die Grafikkarte nicht nutzen. Aktualisieren Sie den Treiber über nvidia.com (das ist auch nach der Installation möglich).
MsgBlockNoNetwork=Keine Verbindung zu %1. Scribby lädt während der Installation seine Dateien von dort herunter.%n%nPrüfen Sie, ob das Internet funktioniert. Wenn Sie einen Proxy, ein VPN oder ein Firmennetzwerk verwenden, stellen Sie sicher, dass %1 nicht blockiert ist. Klicken Sie dann auf „Wiederholen“.
MsgWarnNoTorchFiles=Keine Verbindung zu %1. Die Engine für die Spracherkennung wird während der Installation von dort heruntergeladen; dieser Download kann daher fehlschlagen, wenn eine Firewall, ein Proxy oder ein Firmennetzwerk %1 blockiert. Sie können trotzdem installieren; schlägt dieser Schritt fehl, geben Sie %1 frei und führen Sie das Setup erneut aus.
MsgWarnUiLanguageNotSaved=Die Sprache der Oberfläche konnte nicht gespeichert werden. Scribby startet in der bisherigen Sprache.
MsgPyDownloadCaption=Python wird heruntergeladen (22 MB)
MsgPyDownloadDesc=Scribby verwendet eine eigene Kopie von Python, die in seinem Ordner liegt. Sonst wird auf Ihrem Computer nichts verändert.
MsgPyUnpacking=Python wird entpackt…
MsgErrPyHash=Die heruntergeladene Python-Datei hat die Sicherheitsprüfung nicht bestanden (es ist nicht genau die Datei, die Scribby erwartet). Möglicherweise wurde sie bei der Übertragung beschädigt. Es wurde nichts installiert.%n%nKlicken Sie auf „Wiederholen“, um sie erneut herunterzuladen. Wenn das immer wieder passiert, verändert Ihr Netzwerk möglicherweise Downloads; versuchen Sie es mit einem anderen Netzwerk.%n%n%1
MsgErrPyNetwork=Python konnte nicht heruntergeladen werden: Die Verbindung ist fehlgeschlagen. Es wurde nichts installiert.%n%nPrüfen Sie die Internetverbindung und klicken Sie auf „Wiederholen“.%n%n%1
MsgErrPyInstall=Python wurde heruntergeladen, konnte aber nicht in den Scribby-Ordner entpackt werden. Ihre bisherige Kopie wurde, falls vorhanden, beibehalten.%n%nKlicken Sie auf „Wiederholen“. Schlägt es erneut fehl, finden Sie Details im Protokoll.%n%n%1
MsgInstallNote=Dies ist der längste Teil: Es werden mehrere GB heruntergeladen, was 15–30 Minuten dauern kann. Das Setup arbeitet auch dann, wenn sich die Zeile unten eine Weile nicht ändert – klicken Sie auf „Details anzeigen“, um den Fortschritt zu verfolgen. „Abbrechen“ ist während dieses Schritts nicht verfügbar.
MsgStageStarting=Installation wird gestartet…
MsgStageCheck=Dieser Computer wird geprüft…
MsgStageShortcuts=Verknüpfungen werden geprüft…
MsgStageEngine=Engine für die Spracherkennung wird installiert – der längste Schritt…
MsgStageGui=Programmfenster wird installiert – einige Minuten…
MsgStageVerify=Installierte Pakete werden geprüft…
MsgStageShortcutsFinal=Verknüpfungen im Startmenü und auf dem Desktop werden erstellt…
MsgStageSummary=Wird abgeschlossen…
MsgErrTitle=Scribby wurde nicht vollständig installiert
MsgErrTitleNotStarted=Die Installation wurde nicht abgeschlossen
MsgErrExit2=Die Installation wurde angehalten, weil diesem Computer etwas Erforderliches fehlt:%n%2%n%nBeheben Sie das und klicken Sie dann auf „Wiederholen“.%n%n%1
MsgErrExit3=Scribby konnte seine Arbeitsumgebung im Programmordner nicht erstellen. Klicken Sie auf „Wiederholen“ – das Setup baut sie neu auf. Schlägt es erneut fehl, starten Sie den Computer neu und versuchen Sie es noch einmal.%n%n%1
MsgErrExit4=Die Pakete, die Scribby benötigt, konnten nicht heruntergeladen werden. Prüfen Sie die Internetverbindung (und gegebenenfalls Ihren Proxy oder Ihr VPN) und klicken Sie dann auf „Wiederholen“.%n%n%1
MsgErrExit5=Die Dateien von Scribby sind vorhanden, aber die abschließende Selbstprüfung ist fehlgeschlagen, daher startet Scribby möglicherweise nicht.%n%nKlicken Sie einmal auf „Wiederholen“. Erscheint diese Meldung erneut, sind einige Programmdateien beschädigt: Klicken Sie auf „Sauber neu installieren“. Dabei werden die Python-Pakete von Scribby gelöscht und erneut heruntergeladen (bis zu etwa 2,5 GB, ungefähr so lange wie die erste Installation). Ihre Einstellungen, Transkripte und Spracherkennungsmodelle bleiben erhalten.%n%n%1
MsgErrExit5Damaged=Die Dateien von Scribby sind vorhanden, aber einige seiner Python-Pakete sind beschädigt, daher startet Scribby möglicherweise nicht. „Wiederholen“ behebt das nicht.%n%nKlicken Sie auf „Sauber neu installieren“. Dabei werden die Python-Pakete von Scribby gelöscht und erneut heruntergeladen (bis zu etwa 2,5 GB, ungefähr so lange wie die erste Installation). Ihre Einstellungen, Transkripte und Spracherkennungsmodelle bleiben erhalten.%n%n%1
MsgBtnReinstallClean=&Sauber neu installieren
MsgErrDetails=Technische Details:%n%1
MsgFinishFailBody=Scribby wurde nicht vollständig installiert.%n%nUm es erneut zu versuchen, führen Sie dieses Setup noch einmal aus – es setzt dort fort, wo es angehalten hat.%n%n%1
MsgFinishFailBodyDamaged=Scribby wurde nicht vollständig installiert: Einige Programmdateien haben die abschließende Prüfung nicht bestanden.%n%nFühren Sie dieses Setup erneut aus. Bleibt es bei derselben Prüfung stehen, klicken Sie in seinem Fenster auf „Sauber neu installieren“.%n%n%1
MsgPreflightHelperFailedNoLog=Das Setup konnte die Prüfung Ihres Computers nicht abschließen. Klicken Sie auf „Wiederholen“. Wenn das erneut passiert, starten Sie den Computer neu und führen Sie das Setup noch einmal aus.
MsgErrExitOther=Während der Installation ist ein unerwarteter Fehler aufgetreten (Code %2). Klicken Sie auf „Wiederholen“. Wenn das erneut passiert, finden Sie Details im Protokoll.%n%n%1
MsgErrElevated=Bitte führen Sie das Scribby-Setup als normaler Benutzer aus, nicht als Administrator. Schließen Sie dieses Fenster und doppelklicken Sie erneut auf das Setup.
MsgErrCustomDir=Dieses Setup installiert Scribby immer in diesen Ordner:%n%1%n%nEin anderer Ordner (zum Beispiel über die Befehlszeilenoption /DIR=) wird nicht unterstützt. Es wurde nichts installiert. Führen Sie das Setup ohne diese Option erneut aus.
MsgFinishTitle=Scribby ist installiert
MsgFinishUpdatedTitle=Scribby wurde auf Version %1 aktualisiert
MsgFinishLaunch=Scribby starten
MsgFinishModels=Bei der ersten Transkription lädt Scribby das Spracherkennungsmodell herunter (bis zu 3 GB) – dafür ist eine Internetverbindung nötig. Das Zusammenfassungsmodell (bis zu 6,2 GB) wird heruntergeladen, wenn Sie zum ersten Mal eine Zusammenfassung anfordern.%n%nFür die Sprecherzuordnung benötigt Scribby einen kostenlosen Hugging-Face-Token. Das Setup fragt nie danach; Scribby erklärt Ihnen, wie Sie einen erhalten, sobald Sie ihn brauchen.
MsgFinishUpdatedModels=Bereits heruntergeladene Modelle bleiben erhalten und werden nicht erneut heruntergeladen.
MsgFinishWarnings=Mit Warnungen installiert:%n%1%n%nDetails finden Sie im Protokoll.
; Uninstaller (windowed uninstall design, screen texts; UnErr*, UnLogLocation, UnBtnCancel
; and the size units are additions of the implementation).
UnTitle=Scribby deinstallieren
UnRunningBody=Scribby ist geöffnet. Schließen Sie alle Scribby-Fenster (auch den Live-Modus) und klicken Sie dann auf „Wiederholen“. Es wurde nichts gelöscht.
UnConfirmHead=Scribby und alles, was es erstellt hat, wird gelöscht:
UnItemProgram=Programm und sein Python – %1
UnItemData=Ihre Scribby-Daten: Einstellungen, Terminologie-Presets, eigene PII-Muster, Zusammenfassungsvorlagen, Sprachprofile – %1
UnItemTemp=Temporäre Dateien und Setup-Protokolle – %1
UnItemShortcuts=Verknüpfungen im Startmenü und auf dem Desktop
UnItemRecords=Windows-Einträge zu Scribby
UnItemEntry=Der Scribby-Eintrag unter „Installierte Apps“
UnKept=Ihre gespeicherten Transkripte und Exporte bleiben erhalten.
UnLiveMove=Live-Aufnahmen werden nach %1 verschoben.
UnLiveStay=Live-Aufnahmen können nicht nach „Dokumente“ verschoben werden (dort gibt es keinen sicheren Ordner), daher bleiben sie in %1, und Scribby wird nur teilweise entfernt. Kopieren oder löschen Sie diesen Ordner selbst.
UnModelsCheck=Auch die Spracherkennungsmodelle von Scribby löschen (%1)
UnModelsWarn=Sie liegen in einem Ordner, den auch andere Programme nutzen können. Ein Programm, das sie verwendet, lädt sie erneut herunter.
UnNoCancel=Sobald das Löschen begonnen hat, kann es nicht mehr abgebrochen werden.
UnBtnUninstall=Deinstallieren
UnBtnCancel=Abbrechen
UnStLive=Live-Aufnahmen werden nach „Dokumente“ verschoben…
UnStData=Ihre Scribby-Daten und temporären Dateien werden gelöscht…
UnStModels=Spracherkennungsmodelle werden gelöscht (%1)…
UnStProgram=Programmdateien werden gelöscht (%1). Dies kann einige Minuten dauern…
UnStFinish=Verknüpfungen und Windows-Einträge werden entfernt…
UnPreparing=Deinstallation von Scribby wird vorbereitet…%nDie zu entfernenden Dateien werden gezählt. Das dauert meist nur einige Sekunden.
UnStStart=Deinstallation wird gestartet…
UnDoneTitle=Scribby wurde entfernt
UnLeftHead=Absichtlich behalten – entfernen Sie diese Elemente selbst, wenn Sie sie nicht mehr benötigen:
UnLeftToken=Wenn Sie einen Hugging-Face-Token hinzugefügt haben, widerrufen Sie ihn auf der Website von Hugging Face.
UnBtnToken=Token-Seite öffnen
UnLeftCaches=Der Download-Cache von pip und der Cache des NVIDIA-Treibers – auch andere Programme nutzen sie.
UnLeftMic=Mikrofonberechtigung: Einstellungen → Datenschutz und Sicherheit → Mikrofon.
UnLeftModels=Spracherkennungsmodelle (%1) im gemeinsam genutzten Hugging-Face-Ordner.
UnLeftPin=Scribby ist noch an die Taskleiste angeheftet: Klicken Sie mit der rechten Maustaste auf das Symbol und wählen Sie „Von Taskleiste lösen“.
UnKeptHead=Nicht gelöscht – Scribby konnte nicht bestätigen, dass es sich um seine eigenen Dateien handelt, und hat sie daher nicht angerührt:
UnKeptModelsNotTouched=Die Spracherkennungsmodelle wurden nicht angerührt: Die Einstellung für den Hugging-Face-Ordner ist kein vollständiger Pfad.
UnKeptMore=…und %1 weitere. Die vollständige Liste steht im Protokoll.
UnPartTitle=Scribby wurde nur teilweise entfernt
UnPartBody=Einige Elemente konnten nicht entfernt werden (zum Beispiel, weil eine Datei verwendet wird). Schließen Sie Programme, die sie verwenden könnten, und klicken Sie dann auf „Wiederholen“. Sie können den Vorgang auch später abschließen: Einstellungen → Apps → Installierte Apps → Scribby → Deinstallieren. Ihre Transkripte sind nicht betroffen.
UnFailTitle=Scribby wurde nicht entfernt
UnFailBody=Scribby konnte nicht entfernt werden. Es wurde nichts gelöscht. Details finden Sie im Protokoll.
UnErrElevated=Bitte führen Sie das Scribby-Deinstallationsprogramm als normaler Benutzer aus, nicht als Administrator. Es wurde nichts gelöscht.%n%nSchließen Sie dieses Fenster und deinstallieren Sie Scribby über Einstellungen → Apps → Installierte Apps.
UnErrBroken=Scribby kann nicht entfernt werden: Für das Entfernen benötigte Dateien fehlen. Es wurde nichts gelöscht.%n%nFühren Sie das Scribby-Setup erneut aus, um es zu reparieren, und deinstallieren Sie Scribby dann.
UnLogLocation=Das Deinstallationsprotokoll befindet sich hier:%n%1
UnDecimalSep=,
UnSizeGB=%1 GB
UnSizeMB=%1 MB
UnSizeKB=%1 KB
