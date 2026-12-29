; Scribby installer texts (es). scribby.iss loads this file after Inno's own
; language file (MessagesFile in [Languages]); build.ps1 passes the folder as LangDir.
; %n = line break, %1..%3 = FmtMessage arguments.

[Messages]
; Inno's own question when unins000.exe is started directly (no /SILENT); its
; Yes/No buttons follow the Windows language. Texts: T16 UX triage, finding 33.
ConfirmUninstall=¿Empezar a desinstalar %1 ahora?%n%nEs la última pregunta: una vez que empiece la desinstalación, ya no se podrá cancelar.

[CustomMessages]
; Texts: local-ai-app-ux-designer, installer plan "Тексты задачи 10".
MsgBtnRetry=Reintentar
MsgBtnClose=Cerrar
MsgBtnInstallAnyway=&Instalar de todos modos
MsgBtnOpenLog=Abrir registro
MsgBtnShowDetails=Mostrar detalles
MsgBtnHideDetails=Ocultar detalles
MsgLogLocation=El registro de instalación está aquí:%n%1
MsgWelcomeTitle=Instalar Scribby %1
MsgWelcomeBody=Scribby transcribe audio en tu propio equipo e indica quién habla. Tu audio nunca sale de este equipo.%n%nEste instalador:%n• instala Scribby solo para tu cuenta de Windows, en %2 — no necesita permisos de administrador;%n• descarga Python y los paquetes del programa: varios GB, unos 15–30 minutos.%n%nNecesitas conexión a internet y unos 13 GB de espacio libre (más adelante, los modelos ocupan hasta 14 GB más). Se recomienda una tarjeta gráfica NVIDIA.
MsgUpdateTitle=Actualizar Scribby a la versión %2
MsgUpdateBody=Scribby %1 está instalado en este equipo. Este instalador lo actualizará a la versión %2.%n%nTu configuración, las transcripciones guardadas y los modelos descargados se mantienen tal como están. Solo se actualizan los archivos y los paquetes del programa. Cierra Scribby antes de continuar.
MsgRepairTitle=Reparar Scribby %1
MsgRepairBody=Scribby %1 ya está instalado. Si continúas, se comprobará la instalación y se restaurará todo lo que falte o esté dañado.%n%nTu configuración, las transcripciones guardadas y los modelos descargados se mantienen tal como están. Cierra Scribby antes de continuar.
MsgLangPageTitle=Idioma de la interfaz de Scribby
MsgLangPageDesc=El instalador y Scribby usan idiomas distintos. Puedes cambiarlo más adelante en la configuración de Scribby.
MsgLangPageQuestion=¿Qué idioma debe usar Scribby?
MsgLangKeep=Mantener %1
MsgLangSwitch=Cambiar a %1
MsgLicenseNote=Durante la instalación se descargan de internet: Python (python-build-standalone), paquetes de Python desde PyPI, PyTorch y NVIDIA cuBLAS (licencia de NVIDIA). Los modelos se descargan más adelante, desde el propio Scribby, la primera vez que los uses.
MsgReadyBody=Scribby se instalará en:%n%1%n%nLa descarga ocupa varios GB y tarda unos 15–30 minutos. Mantén el equipo conectado a internet y no dejes que entre en suspensión.
MsgDowngradeTitle=Ya hay instalada una versión más reciente de Scribby
MsgDowngradeBody=Scribby %1 está instalado en este equipo. Este instalador contiene una versión anterior, la %2, y no puede reemplazar una versión más reciente por una anterior.%n%nNo se ha cambiado nada. Para seguir usando Scribby, ábrelo como siempre.%n%nSi de verdad necesitas la versión %2: primero desinstala Scribby (Configuración → Aplicaciones → Aplicaciones instaladas → Scribby → Desinstalar) y luego vuelve a ejecutar este instalador.
MsgPreflightTitle=Comprobando tu equipo
MsgPreflightRunning=Comprobando tu equipo: espacio libre, tarjeta gráfica, conexión a internet y si Scribby está abierto...
MsgPreflightOk=Todo está listo. Pulsa Siguiente para continuar.
MsgPreflightBlockedTitle=Todavía no se puede instalar Scribby. Soluciona el problema de abajo y pulsa Reintentar.
MsgPreflightWarnTitle=Puedes instalar Scribby, pero antes lee esto:
MsgPreflightHelperFailed=El instalador no pudo terminar de comprobar tu equipo. Pulsa Reintentar. Si vuelve a ocurrir, encontrarás los detalles en el registro:%n%1
MsgBlockNoVcruntime=A Windows le falta Microsoft Visual C++ Redistributable (x64), que Scribby necesita para funcionar. Este instalador no puede añadirlo, porque para eso hacen falta permisos de administrador.%n%n1. Descarga y ejecuta este archivo (o pide a quien administre este equipo que lo haga):%nhttps://aka.ms/vs/17/release/vc_redist.x64.exe%n2. Cuando termine, vuelve aquí y pulsa Reintentar.%n%nArchivos que faltan: %1
MsgBlockDiskApp=No hay suficiente espacio libre en la unidad %3. Scribby necesita allí unos %2 GB; hay %1 GB libres.%n%nLibera espacio (por ejemplo, vacía la Papelera de reciclaje o elimina archivos grandes que no necesites) y pulsa Reintentar.
MsgWarnDiskProfile=La unidad %2 tiene %1 GB libres. Más adelante, Scribby guardará allí sus modelos de reconocimiento de voz y de resumen (hasta 14 GB), así que podría quedarse sin espacio al descargarlos. Puedes instalar ahora y liberar espacio antes de la primera transcripción.
MsgBlockPathLong=La carpeta en la que se instala Scribby tiene una ruta demasiado larga para Windows (%1 caracteres). Suele ocurrir cuando el nombre de usuario de Windows es muy largo.%n%nPide a quien administre este equipo que active la compatibilidad con rutas largas en Windows, o instala Scribby con una cuenta de Windows de nombre más corto. Luego pulsa Reintentar.
MsgBlockRunning=Scribby está abierto. Cierra todas las ventanas de Scribby (incluido el modo en tiempo real) y pulsa Reintentar.
MsgWarnNoNvidia=No se encontró ninguna tarjeta gráfica NVIDIA. Scribby está desarrollado y probado para tarjetas gráficas NVIDIA. Sin una, el programa transcribirá automáticamente con el procesador: es mucho más lento y todavía no se ha probado a fondo. Los resúmenes también se generarán con el procesador, solo que más despacio.
MsgBlockNoNvidia=No se encontró ninguna tarjeta gráfica NVIDIA. Esta versión de Scribby necesita una tarjeta gráfica NVIDIA, así que no se puede instalar en este equipo.
MsgWarnDriverOld=Tu controlador de NVIDIA es la versión %1; Scribby se ha probado con la versión %2 o posterior. Puede que Scribby no consiga usar la tarjeta gráfica. Actualiza el controlador desde nvidia.com (puedes hacerlo después de la instalación).
MsgBlockNoNetwork=No se puede conectar con %1. Scribby descarga sus archivos desde allí durante la instalación.%n%nComprueba que internet funciona. Si usas un proxy, una VPN o una red corporativa, asegúrate de que %1 no esté bloqueado. Luego pulsa Reintentar.
MsgWarnNoTorchFiles=No se puede conectar con %1. El motor de reconocimiento de voz se descarga desde allí durante la instalación, así que esa descarga puede fallar si un firewall, un proxy o una red corporativa bloquea %1. Aun así, puedes instalar; si falla en ese paso, permite el acceso a %1 y vuelve a ejecutar el instalador.
MsgWarnUiLanguageNotSaved=No se pudo guardar el idioma de la interfaz. Scribby se iniciará en el idioma que tenía antes.
MsgPyDownloadCaption=Descargando Python (22 MB)
MsgPyDownloadDesc=Scribby usa su propia copia de Python, guardada dentro de su carpeta. No se cambia nada más en tu equipo.
MsgPyUnpacking=Descomprimiendo Python...
MsgErrPyHash=El archivo de Python descargado no superó la comprobación de seguridad (no es exactamente el archivo que Scribby espera). Puede que se haya dañado por el camino. No se instaló nada.%n%nPulsa Reintentar para descargarlo de nuevo. Si sigue ocurriendo, puede que tu red esté modificando las descargas; prueba con otra red.%n%n%1
MsgErrPyNetwork=No se pudo descargar Python: falló la conexión. No se instaló nada.%n%nComprueba la conexión a internet y pulsa Reintentar.%n%n%1
MsgErrPyInstall=Python se descargó, pero no se pudo descomprimir en la carpeta de Scribby. Si había una copia anterior, se ha conservado.%n%nPulsa Reintentar. Si vuelve a fallar, encontrarás los detalles en el registro.%n%n%1
MsgInstallNote=Esta es la parte más larga: descarga varios GB y puede tardar 15–30 minutos. El instalador sigue trabajando aunque la línea de abajo no cambie durante un rato; pulsa Mostrar detalles para seguirlo. El botón Cancelar no está disponible durante este paso.
MsgStageStarting=Iniciando la instalación...
MsgStageCheck=Comprobando este equipo...
MsgStageShortcuts=Comprobando los accesos directos...
MsgStageEngine=Instalando el motor de reconocimiento de voz — el paso más largo...
MsgStageGui=Instalando la ventana del programa — unos minutos...
MsgStageVerify=Comprobando los paquetes instalados...
MsgStageShortcutsFinal=Creando accesos directos en el menú Inicio y en el escritorio...
MsgStageSummary=Finalizando...
MsgErrTitle=Scribby no se instaló por completo
MsgErrTitleNotStarted=La instalación no terminó
MsgErrExit2=La instalación se detuvo porque falta algo que este equipo necesita:%n%2%n%nSoluciónalo y pulsa Reintentar.%n%n%1
MsgErrExit3=Scribby no pudo crear su entorno de trabajo en la carpeta del programa. Pulsa Reintentar: el instalador lo volverá a crear. Si vuelve a fallar, reinicia el equipo e inténtalo una vez más.%n%n%1
MsgErrExit4=No se pudieron descargar los paquetes que Scribby necesita. Comprueba la conexión a internet (y tu proxy o VPN, si usas alguno) y pulsa Reintentar.%n%n%1
MsgErrExit5=Los archivos de Scribby están en su sitio, pero su comprobación final falló, así que puede que Scribby no se inicie.%n%nPulsa Reintentar una vez. Si este mensaje vuelve a aparecer, algunos archivos del programa están dañados: pulsa Reinstalar desde cero. Así se eliminan los paquetes de Python de Scribby y se descargan de nuevo (hasta unos 2,5 GB; tarda más o menos lo mismo que la primera instalación). Tu configuración, tus transcripciones y tus modelos de reconocimiento de voz se conservan.%n%n%1
MsgErrExit5Damaged=Los archivos de Scribby están en su sitio, pero algunos de sus paquetes de Python están dañados, así que puede que Scribby no se inicie. Reintentar no lo soluciona.%n%nPulsa Reinstalar desde cero. Así se eliminan los paquetes de Python de Scribby y se descargan de nuevo (hasta unos 2,5 GB; tarda más o menos lo mismo que la primera instalación). Tu configuración, tus transcripciones y tus modelos de reconocimiento de voz se conservan.%n%n%1
MsgBtnReinstallClean=Reinstalar desde &cero
MsgErrDetails=Detalles técnicos:%n%1
MsgFinishFailBody=Scribby no se instaló por completo.%n%nPara volver a intentarlo, ejecuta de nuevo este instalador: continuará desde donde se detuvo.%n%n%1
MsgFinishFailBodyDamaged=Scribby no se instaló por completo: algunos archivos del programa no superaron la comprobación final.%n%nVuelve a ejecutar este instalador. Si se detiene en la misma comprobación, pulsa Reinstalar desde cero en su ventana.%n%n%1
MsgPreflightHelperFailedNoLog=El instalador no pudo terminar de comprobar tu equipo. Pulsa Reintentar. Si vuelve a ocurrir, reinicia el equipo y vuelve a ejecutar el instalador.
MsgErrExitOther=Se produjo un error inesperado durante la instalación (código %2). Pulsa Reintentar. Si vuelve a ocurrir, encontrarás los detalles en el registro.%n%n%1
MsgErrElevated=Ejecuta el instalador de Scribby como usuario normal, no como administrador. Cierra esta ventana y vuelve a hacer doble clic en el instalador.
MsgErrCustomDir=Este instalador siempre instala Scribby en esta carpeta:%n%1%n%nNo se admite otra carpeta (por ejemplo, la de la opción de línea de comandos /DIR=). No se instaló nada. Vuelve a ejecutar el instalador sin esa opción.
MsgFinishTitle=Scribby está instalado
MsgFinishUpdatedTitle=Scribby se actualizó a la versión %1
MsgFinishLaunch=Iniciar Scribby
MsgFinishModels=La primera vez que transcribas, Scribby descargará el modelo de reconocimiento de voz (hasta 3 GB); para ello necesita internet. El modelo de resumen (hasta 6,2 GB) se descarga la primera vez que pidas un resumen.%n%nPara identificar a los hablantes, Scribby necesita un token gratuito de Hugging Face. El instalador nunca lo pide; Scribby te explicará cómo conseguirlo cuando lo necesites.
MsgFinishUpdatedModels=Los modelos que ya descargaste se conservan y no se volverán a descargar.
MsgFinishWarnings=Scribby se instaló con advertencias:%n%1%n%nEncontrarás los detalles en el registro.
; Uninstaller (windowed uninstall design, screen texts; UnErr*, UnLogLocation, UnBtnCancel
; and the size units are additions of the implementation).
UnTitle=Desinstalar Scribby
UnRunningBody=Scribby está abierto. Cierra todas las ventanas de Scribby (incluido el modo en tiempo real) y pulsa Reintentar. No se ha eliminado nada.
UnConfirmHead=Se eliminarán Scribby y todo lo que ha creado:
UnItemProgram=El programa y su Python — %1
UnItemData=Tus datos de Scribby: configuración, presets de terminología, patrones PII personalizados, plantillas de resumen, perfiles de voz — %1
UnItemTemp=Archivos temporales y registros de instalación — %1
UnItemShortcuts=Accesos directos en el menú Inicio y en el escritorio
UnItemRecords=Entradas de Windows sobre Scribby
UnItemEntry=La entrada de Scribby en Aplicaciones instaladas
UnKept=Tus transcripciones y exportaciones guardadas se conservan.
UnLiveMove=Las grabaciones en tiempo real se moverán a %1.
UnLiveStay=Las grabaciones en tiempo real no se pueden mover a Documentos (allí no hay una carpeta segura), así que se quedan en %1 y Scribby solo se desinstalará en parte. Copia o elimina esa carpeta por tu cuenta.
UnModelsCheck=Eliminar también los modelos de reconocimiento de voz de Scribby (%1)
UnModelsWarn=Están en una carpeta que otros programas pueden compartir. Un programa que los use los volverá a descargar.
UnNoCancel=Una vez que empiece la eliminación, no se podrá cancelar.
UnBtnUninstall=Desinstalar
UnBtnCancel=Cancelar
UnStLive=Moviendo las grabaciones en tiempo real a Documentos...
UnStData=Eliminando tus datos de Scribby y los archivos temporales...
UnStModels=Eliminando los modelos de reconocimiento de voz (%1)...
UnStProgram=Eliminando los archivos del programa (%1). Puede tardar unos minutos...
UnStFinish=Quitando los accesos directos y las entradas de Windows...
UnPreparing=Preparando la desinstalación de Scribby...%nContando los archivos que se van a eliminar. Suele tardar unos segundos.
UnStStart=Iniciando la desinstalación...
UnDoneTitle=Scribby se ha desinstalado
UnLeftHead=Se dejaron a propósito — elimínalos por tu cuenta si ya no los necesitas:
UnLeftToken=Si añadiste un token de Hugging Face, revócalo en el sitio web de Hugging Face.
UnBtnToken=Abrir página de tokens
UnLeftCaches=La caché de descargas de pip y la caché del controlador de NVIDIA — también las usan otros programas.
UnLeftMic=Permiso del micrófono: Configuración → Privacidad y seguridad → Micrófono.
UnLeftModels=Modelos de reconocimiento de voz (%1) en la carpeta compartida de Hugging Face.
UnLeftPin=Scribby sigue anclado a la barra de tareas: haz clic con el botón derecho en su icono y elige Desanclar de la barra de tareas.
UnKeptHead=No se eliminaron — Scribby no pudo confirmar que fueran sus propios archivos, así que los dejó intactos:
UnKeptModelsNotTouched=Los modelos de reconocimiento de voz no se tocaron: la carpeta de Hugging Face indicada en la configuración no es una ruta completa.
UnKeptMore=…y %1 más. La lista completa está en el registro.
UnPartTitle=Scribby solo se desinstaló en parte
UnPartBody=Algunos elementos no se pudieron eliminar (por ejemplo, un archivo está en uso). Cierra los programas que puedan estar usándolos y pulsa Reintentar. También puedes terminar más tarde: Configuración → Aplicaciones → Aplicaciones instaladas → Scribby → Desinstalar. Tus transcripciones no se ven afectadas.
UnFailTitle=Scribby no se desinstaló
UnFailBody=No se pudo desinstalar Scribby. No se eliminó nada. Encontrarás los detalles en el registro.
UnErrElevated=Ejecuta el desinstalador de Scribby como usuario normal, no como administrador. No se ha eliminado nada.%n%nCierra esta ventana y desinstala Scribby desde Configuración → Aplicaciones → Aplicaciones instaladas.
UnErrBroken=No se puede desinstalar Scribby: faltan archivos que necesita para la desinstalación. No se ha eliminado nada.%n%nVuelve a ejecutar el instalador de Scribby para repararlo y luego desinstala Scribby.
UnLogLocation=El registro de desinstalación está aquí:%n%1
UnDecimalSep=,
UnSizeGB=%1 GB
UnSizeMB=%1 MB
UnSizeKB=%1 KB
