; Scribby installer texts (fr). scribby.iss loads this file after Inno's own
; language file (MessagesFile in [Languages]); build.ps1 passes the folder as LangDir.
; %n = line break, %1..%3 = FmtMessage arguments.

[Messages]
; Inno's own question when unins000.exe is started directly (no /SILENT); its
; Yes/No buttons follow the Windows language. Texts: T16 UX triage, finding 33.
ConfirmUninstall=Commencer la désinstallation de %1 maintenant ?%n%nC’est la dernière question : une fois la désinstallation commencée, elle ne pourra plus être annulée.

[CustomMessages]
; Texts: local-ai-app-ux-designer, installer plan "Тексты задачи 10".
MsgBtnRetry=Réessayer
MsgBtnClose=Fermer
MsgBtnInstallAnyway=&Installer quand même
MsgBtnOpenLog=Ouvrir le journal
MsgBtnShowDetails=Afficher les détails
MsgBtnHideDetails=Masquer les détails
MsgLogLocation=Le journal d’installation se trouve ici :%n%1
MsgWelcomeTitle=Installer Scribby %1
MsgWelcomeBody=Scribby transcrit l’audio sur votre propre ordinateur et indique qui parle. Votre audio ne quitte jamais cet ordinateur.%n%nCe programme d’installation :%n• installe Scribby pour votre compte Windows uniquement, dans %2 — sans droits d’administrateur ;%n• télécharge Python et les paquets du programme : plusieurs Go, environ 15 à 30 minutes.%n%nIl vous faut une connexion Internet et environ 13 Go d’espace libre (les modèles occuperont ensuite jusqu’à 14 Go de plus). Une carte graphique NVIDIA est recommandée.
MsgUpdateTitle=Mettre à jour Scribby vers la version %2
MsgUpdateBody=Scribby %1 est installé sur cet ordinateur. Ce programme d’installation va le mettre à jour vers la version %2.%n%nVos paramètres, vos transcriptions enregistrées et vos modèles téléchargés restent tels quels. Seuls les fichiers du programme et les paquets sont mis à jour. Fermez Scribby avant de continuer.
MsgRepairTitle=Réparer Scribby %1
MsgRepairBody=Scribby %1 est déjà installé. Si vous continuez, l’installation sera vérifiée et tout ce qui manque ou est endommagé sera restauré.%n%nVos paramètres, vos transcriptions enregistrées et vos modèles téléchargés restent tels quels. Fermez Scribby avant de continuer.
MsgLangPageTitle=Langue de l’interface de Scribby
MsgLangPageDesc=Le programme d’installation et Scribby utilisent des langues différentes. Vous pourrez modifier ce choix plus tard dans les paramètres de Scribby.
MsgLangPageQuestion=Quelle langue Scribby doit-il utiliser ?
MsgLangKeep=Conserver %1
MsgLangSwitch=Passer à %1
MsgLicenseNote=Pendant l’installation, les éléments suivants sont téléchargés depuis Internet : Python (python-build-standalone), des paquets Python depuis PyPI, PyTorch et NVIDIA cuBLAS (licence NVIDIA). Les modèles sont téléchargés plus tard, par Scribby lui-même, lors de leur première utilisation.
MsgReadyBody=Scribby sera installé dans :%n%1%n%nLe téléchargement fait plusieurs Go et prend environ 15 à 30 minutes. Gardez l’ordinateur connecté à Internet et empêchez-le de se mettre en veille.
MsgDowngradeTitle=Une version plus récente de Scribby est déjà installée
MsgDowngradeBody=Scribby %1 est installé sur cet ordinateur. Ce programme d’installation contient une version plus ancienne, %2, et ne peut pas remplacer une version plus récente par une plus ancienne.%n%nRien n’a été modifié. Pour continuer à utiliser Scribby, ouvrez-le simplement comme d’habitude.%n%nSi vous avez vraiment besoin de la version %2 : désinstallez d’abord Scribby (Paramètres → Applications → Applications installées → Scribby → Désinstaller), puis relancez ce programme d’installation.
MsgPreflightTitle=Vérification de votre ordinateur
MsgPreflightRunning=Vérification de votre ordinateur : espace libre, carte graphique, connexion Internet et Scribby ouvert ou non…
MsgPreflightOk=Tout est prêt. Cliquez sur Suivant pour continuer.
MsgPreflightBlockedTitle=Scribby ne peut pas encore être installé. Corrigez le problème ci-dessous, puis cliquez sur Réessayer.
MsgPreflightWarnTitle=Vous pouvez installer Scribby, mais lisez d’abord ceci :
MsgPreflightHelperFailed=Le programme d’installation n’a pas pu terminer la vérification de votre ordinateur. Cliquez sur Réessayer. Si cela se reproduit, le journal contient les détails :%n%1
MsgBlockNoVcruntime=Il manque à Windows le Microsoft Visual C++ Redistributable (x64), dont Scribby a besoin pour fonctionner. Ce programme d’installation ne peut pas l’ajouter, car cela nécessite des droits d’administrateur.%n%n1. Téléchargez et exécutez ce fichier (ou demandez à la personne qui gère cet ordinateur de le faire) :%nhttps://aka.ms/vs/17/release/vc_redist.x64.exe%n2. Une fois l’opération terminée, revenez ici et cliquez sur Réessayer.%n%nFichiers manquants : %1
MsgBlockDiskApp=Espace libre insuffisant sur le lecteur %3. Scribby a besoin d’environ %2 Go sur ce lecteur ; %1 Go sont disponibles.%n%nLibérez de l’espace (par exemple, videz la Corbeille ou supprimez de gros fichiers dont vous n’avez pas besoin), puis cliquez sur Réessayer.
MsgWarnDiskProfile=Le lecteur %2 dispose de %1 Go d’espace libre. Scribby y stockera plus tard ses modèles de reconnaissance vocale et de résumé (jusqu’à 14 Go), l’espace risque donc de manquer lors de leur téléchargement. Vous pouvez installer maintenant et libérer de l’espace avant la première transcription.
MsgBlockPathLong=Le dossier dans lequel Scribby s’installe a un chemin trop long pour Windows (%1 caractères). Cela arrive généralement avec un nom d’utilisateur Windows très long.%n%nDemandez à la personne qui gère cet ordinateur d’activer la prise en charge des chemins longs dans Windows, ou installez Scribby sous un compte Windows dont le nom est plus court. Cliquez ensuite sur Réessayer.
MsgBlockRunning=Scribby est ouvert. Fermez toutes les fenêtres de Scribby (y compris le mode temps réel), puis cliquez sur Réessayer.
MsgWarnNoNvidia=Aucune carte graphique NVIDIA n’a été trouvée. Scribby est conçu et testé pour les cartes graphiques NVIDIA. Sans une telle carte, le programme effectuera automatiquement la transcription sur le processeur — c’est beaucoup plus lent et pas encore entièrement testé. Les résumés seront eux aussi générés sur le processeur, simplement plus lentement.
MsgBlockNoNvidia=Aucune carte graphique NVIDIA n’a été trouvée. Cette version de Scribby nécessite une carte graphique NVIDIA et ne peut donc pas être installée sur cet ordinateur.
MsgWarnDriverOld=Votre pilote NVIDIA est en version %1 ; Scribby est testé avec la version %2 ou plus récente. Scribby risque de ne pas pouvoir utiliser la carte graphique. Mettez à jour le pilote depuis nvidia.com (vous pouvez le faire après l’installation).
MsgBlockNoNetwork=Impossible de se connecter à %1. Scribby y télécharge ses fichiers pendant l’installation.%n%nVérifiez que la connexion Internet fonctionne. Si vous utilisez un proxy, un VPN ou un réseau d’entreprise, assurez-vous que %1 n’est pas bloqué. Cliquez ensuite sur Réessayer.
MsgWarnNoTorchFiles=Impossible de se connecter à %1. Le moteur de reconnaissance vocale est téléchargé depuis ce site pendant l’installation ; ce téléchargement peut donc échouer si un pare-feu, un proxy ou un réseau d’entreprise bloque %1. Vous pouvez tout de même installer ; en cas d’échec à cette étape, autorisez %1 et relancez le programme d’installation.
MsgWarnUiLanguageNotSaved=Impossible d’enregistrer la langue de l’interface. Scribby démarrera dans sa langue précédente.
MsgPyDownloadCaption=Téléchargement de Python (22 Mo)
MsgPyDownloadDesc=Scribby utilise sa propre copie de Python, conservée dans son dossier. Rien d’autre n’est modifié sur votre ordinateur.
MsgPyUnpacking=Décompression de Python…
MsgErrPyHash=Le fichier Python téléchargé n’a pas passé le contrôle de sécurité (ce n’est pas exactement le fichier attendu par Scribby). Il a peut-être été endommagé pendant le transfert. Rien n’a été installé.%n%nCliquez sur Réessayer pour le télécharger à nouveau. Si cela se reproduit, votre réseau modifie peut-être les téléchargements ; essayez un autre réseau.%n%n%1
MsgErrPyNetwork=Python n’a pas pu être téléchargé : la connexion a échoué. Rien n’a été installé.%n%nVérifiez la connexion Internet et cliquez sur Réessayer.%n%n%1
MsgErrPyInstall=Python a été téléchargé, mais n’a pas pu être décompressé dans le dossier de Scribby. Votre copie précédente, s’il y en avait une, a été conservée.%n%nCliquez sur Réessayer. En cas de nouvel échec, le journal contient les détails.%n%n%1
MsgInstallNote=C’est l’étape la plus longue : elle télécharge plusieurs Go et peut prendre 15 à 30 minutes. Le programme d’installation fonctionne même si la ligne ci-dessous ne change pas pendant un moment — cliquez sur Afficher les détails pour suivre son déroulement. Le bouton Annuler n’est pas disponible pendant cette étape.
MsgStageStarting=Démarrage de l’installation…
MsgStageCheck=Vérification de cet ordinateur…
MsgStageShortcuts=Vérification des raccourcis…
MsgStageEngine=Installation du moteur de reconnaissance vocale — l’étape la plus longue…
MsgStageGui=Installation de la fenêtre du programme — quelques minutes…
MsgStageVerify=Vérification des paquets installés…
MsgStageShortcutsFinal=Création des raccourcis dans le menu Démarrer et sur le Bureau…
MsgStageSummary=Finalisation…
MsgErrTitle=Scribby n’a pas été entièrement installé
MsgErrTitleNotStarted=L’installation n’est pas allée jusqu’au bout
MsgErrExit2=L’installation s’est arrêtée, car il manque sur cet ordinateur un élément nécessaire :%n%2%n%nCorrigez le problème, puis cliquez sur Réessayer.%n%n%1
MsgErrExit3=Scribby n’a pas pu créer son environnement de travail dans le dossier du programme. Cliquez sur Réessayer — le programme d’installation le reconstruira. En cas de nouvel échec, redémarrez l’ordinateur et réessayez.%n%n%1
MsgErrExit4=Les paquets nécessaires à Scribby n’ont pas pu être téléchargés. Vérifiez la connexion Internet (ainsi que votre proxy ou VPN, si vous en utilisez un), puis cliquez sur Réessayer.%n%n%1
MsgErrExit5=Les fichiers de Scribby sont en place, mais sa vérification finale a échoué ; Scribby risque donc de ne pas démarrer.%n%nCliquez une fois sur Réessayer. Si ce message réapparaît, certains fichiers du programme sont endommagés : cliquez sur Réinstaller proprement. Cette option supprime les paquets Python de Scribby et les télécharge à nouveau (jusqu’à environ 2,5 Go, à peu près aussi long que la première installation). Vos paramètres, vos transcriptions et vos modèles de reconnaissance vocale sont conservés.%n%n%1
MsgErrExit5Damaged=Les fichiers de Scribby sont en place, mais certains de ses paquets Python sont endommagés ; Scribby risque donc de ne pas démarrer. Réessayer ne résoudra pas le problème.%n%nCliquez sur Réinstaller proprement. Cette option supprime les paquets Python de Scribby et les télécharge à nouveau (jusqu’à environ 2,5 Go, à peu près aussi long que la première installation). Vos paramètres, vos transcriptions et vos modèles de reconnaissance vocale sont conservés.%n%n%1
MsgBtnReinstallClean=Réinstaller &proprement
MsgErrDetails=Détails techniques :%n%1
MsgFinishFailBody=Scribby n’a pas été entièrement installé.%n%nPour réessayer, relancez ce programme d’installation — il reprendra là où il s’est arrêté.%n%n%1
MsgFinishFailBodyDamaged=Scribby n’a pas été entièrement installé : certains fichiers du programme n’ont pas passé la vérification finale.%n%nRelancez ce programme d’installation. S’il s’arrête à la même vérification, cliquez sur Réinstaller proprement dans sa fenêtre.%n%n%1
MsgPreflightHelperFailedNoLog=Le programme d’installation n’a pas pu terminer la vérification de votre ordinateur. Cliquez sur Réessayer. Si cela se reproduit, redémarrez l’ordinateur et relancez le programme d’installation.
MsgErrExitOther=Une erreur inattendue s’est produite pendant l’installation (code %2). Cliquez sur Réessayer. Si cela se reproduit, le journal contient les détails.%n%n%1
MsgErrElevated=Lancez le programme d’installation de Scribby en tant qu’utilisateur standard, et non en tant qu’administrateur. Fermez cette fenêtre et double-cliquez à nouveau sur le programme d’installation.
MsgErrCustomDir=Ce programme d’installation installe toujours Scribby dans ce dossier :%n%1%n%nUn autre dossier (par exemple via l’option de ligne de commande /DIR=) n’est pas pris en charge. Rien n’a été installé. Relancez le programme d’installation sans cette option.
MsgFinishTitle=Scribby est installé
MsgFinishUpdatedTitle=Scribby a été mis à jour vers la version %1
MsgFinishLaunch=Lancer Scribby
MsgFinishModels=Lors de votre première transcription, Scribby téléchargera le modèle de reconnaissance vocale (jusqu’à 3 Go) — une connexion Internet est nécessaire. Le modèle de résumé (jusqu’à 6,2 Go) est téléchargé la première fois que vous demandez un résumé.%n%nPour étiqueter les intervenants, Scribby a besoin d’un jeton Hugging Face gratuit. Le programme d’installation ne le demande jamais ; Scribby vous expliquera comment en obtenir un le moment venu.
MsgFinishUpdatedModels=Les modèles déjà téléchargés sont conservés et ne seront pas téléchargés à nouveau.
MsgFinishWarnings=Installé avec des avertissements :%n%1%n%nLe journal contient les détails.
; Uninstaller (windowed uninstall design, screen texts; UnErr*, UnLogLocation, UnBtnCancel
; and the size units are additions of the implementation).
UnTitle=Désinstaller Scribby
UnRunningBody=Scribby est ouvert. Fermez toutes les fenêtres de Scribby (y compris le mode temps réel), puis cliquez sur Réessayer. Rien n’a été supprimé.
UnConfirmHead=Scribby et tout ce qu’il a créé seront supprimés :
UnItemProgram=Le programme et son Python — %1
UnItemData=Vos données Scribby : paramètres, préréglages de terminologie, motifs PII personnalisés, gabarits de résumé, profils vocaux — %1
UnItemTemp=Fichiers temporaires et journaux d’installation — %1
UnItemShortcuts=Raccourcis dans le menu Démarrer et sur le Bureau
UnItemRecords=Entrées de Scribby dans Windows
UnItemEntry=L’entrée Scribby dans Applications installées
UnKept=Vos transcriptions et exports enregistrés sont conservés.
UnLiveMove=Les enregistrements en temps réel seront déplacés vers %1.
UnLiveStay=Les enregistrements en temps réel ne peuvent pas être déplacés vers Documents (aucun dossier sûr à cet emplacement) ; ils restent donc dans %1 et Scribby ne sera que partiellement désinstallé. Copiez ou supprimez ce dossier vous-même.
UnModelsCheck=Supprimer aussi les modèles de reconnaissance vocale de Scribby (%1)
UnModelsWarn=Ils se trouvent dans un dossier que d’autres programmes peuvent partager. Un programme qui les utilise les téléchargera à nouveau.
UnNoCancel=Une fois la suppression commencée, elle ne peut plus être annulée.
UnBtnUninstall=Désinstaller
UnBtnCancel=Annuler
UnStLive=Déplacement des enregistrements en temps réel vers Documents…
UnStData=Suppression de vos données Scribby et des fichiers temporaires…
UnStModels=Suppression des modèles de reconnaissance vocale (%1)…
UnStProgram=Suppression des fichiers du programme (%1). Cela peut prendre quelques minutes…
UnStFinish=Suppression des raccourcis et des entrées Windows…
UnPreparing=Préparation de la désinstallation de Scribby…%nDécompte des fichiers à supprimer. Cela prend généralement quelques secondes.
UnStStart=Début de la désinstallation…
UnDoneTitle=Scribby a été désinstallé
UnLeftHead=Conservés volontairement — supprimez-les vous-même si vous n’en avez plus besoin :
UnLeftToken=Si vous avez ajouté un jeton Hugging Face, révoquez-le sur le site de Hugging Face.
UnBtnToken=Ouvrir la page des jetons
UnLeftCaches=Le cache de téléchargement de pip et le cache du pilote NVIDIA — d’autres programmes les utilisent aussi.
UnLeftMic=Autorisation du microphone : Paramètres → Confidentialité et sécurité → Microphone.
UnLeftModels=Modèles de reconnaissance vocale (%1) dans le dossier partagé de Hugging Face.
UnLeftPin=Scribby est toujours épinglé à la barre des tâches : cliquez avec le bouton droit sur son icône et choisissez Désépingler de la barre des tâches.
UnKeptHead=Non supprimés — Scribby n’a pas pu confirmer qu’il s’agit de ses propres fichiers, il n’y a donc pas touché :
UnKeptModelsNotTouched=Les modèles de reconnaissance vocale n’ont pas été touchés : le paramètre du dossier Hugging Face n’est pas un chemin complet.
UnKeptMore=…et %1 autres. La liste complète figure dans le journal.
UnPartTitle=Scribby n’a été que partiellement désinstallé
UnPartBody=Certains éléments n’ont pas pu être supprimés (par exemple, un fichier est en cours d’utilisation). Fermez les programmes susceptibles de les utiliser, puis cliquez sur Réessayer. Vous pouvez aussi terminer plus tard : Paramètres → Applications → Applications installées → Scribby → Désinstaller. Vos transcriptions ne sont pas concernées.
UnFailTitle=Scribby n’a pas été désinstallé
UnFailBody=Scribby n’a pas pu être désinstallé. Rien n’a été supprimé. Le journal contient les détails.
UnErrElevated=Lancez le programme de désinstallation de Scribby en tant qu’utilisateur standard, et non en tant qu’administrateur. Rien n’a été supprimé.%n%nFermez cette fenêtre et désinstallez Scribby depuis Paramètres → Applications → Applications installées.
UnErrBroken=Scribby ne peut pas être désinstallé : des fichiers nécessaires à la désinstallation sont manquants. Rien n’a été supprimé.%n%nRelancez le programme d’installation de Scribby pour le réparer, puis désinstallez Scribby.
UnLogLocation=Le journal de désinstallation se trouve ici :%n%1
UnDecimalSep=,
UnSizeGB=%1 Go
UnSizeMB=%1 Mo
UnSizeKB=%1 Ko
