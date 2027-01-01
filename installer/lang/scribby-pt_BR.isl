; Scribby installer texts (pt_BR). scribby.iss loads this file after Inno's own
; language file (MessagesFile in [Languages]); build.ps1 passes the folder as LangDir.
; %n = line break, %1..%3 = FmtMessage arguments.

[Messages]
; Inno's own question when unins000.exe is started directly (no /SILENT); its
; Yes/No buttons follow the Windows language. Texts: T16 UX triage, finding 33.
ConfirmUninstall=Começar a remover o %1 agora?%n%nEsta é a última pergunta: depois que a remoção começar, não será possível cancelá-la.

[CustomMessages]
; Texts: local-ai-app-ux-designer, installer plan "Тексты задачи 10".
MsgBtnRetry=Tentar novamente
MsgBtnClose=Fechar
MsgBtnInstallAnyway=&Instalar mesmo assim
MsgBtnOpenLog=Abrir registro
MsgBtnShowDetails=Mostrar detalhes
MsgBtnHideDetails=Ocultar detalhes
MsgLogLocation=O registro da instalação está aqui:%n%1
MsgWelcomeTitle=Instalar o Scribby %1
MsgWelcomeBody=O Scribby transcreve áudio no seu próprio computador e indica quem está falando. Seu áudio nunca sai deste computador.%n%nEste instalador:%n• instala o Scribby apenas para a sua conta do Windows, em %2 — sem precisar de privilégios de administrador;%n• baixa o Python e os pacotes do programa: vários GB, cerca de 15–30 minutos.%n%nVocê precisa de conexão com a internet e de cerca de 13 GB de espaço livre (depois, os modelos ocupam até mais 14 GB). Recomenda-se uma placa de vídeo NVIDIA.
MsgUpdateTitle=Atualizar o Scribby para a versão %2
MsgUpdateBody=O Scribby %1 está instalado neste computador. Este instalador vai atualizá-lo para a versão %2.%n%nSuas configurações, transcrições salvas e modelos baixados continuam como estão. Apenas os arquivos e os pacotes do programa são atualizados. Feche o Scribby antes de continuar.
MsgRepairTitle=Reparar o Scribby %1
MsgRepairBody=O Scribby %1 já está instalado. Se você continuar, a instalação será verificada e tudo o que estiver faltando ou danificado será restaurado.%n%nSuas configurações, transcrições salvas e modelos baixados continuam como estão. Feche o Scribby antes de continuar.
MsgLangPageTitle=Idioma da interface do Scribby
MsgLangPageDesc=O instalador e o Scribby usam idiomas diferentes. Você pode mudar isso depois nas configurações do Scribby.
MsgLangPageQuestion=Qual idioma o Scribby deve usar?
MsgLangKeep=Manter %1
MsgLangSwitch=Mudar para %1
MsgLicenseNote=Durante a instalação, os seguintes itens são baixados da internet: Python (python-build-standalone), pacotes Python do PyPI, PyTorch e NVIDIA cuBLAS (licença da NVIDIA). Os modelos são baixados depois, pelo próprio Scribby, na primeira vez que você os usar.
MsgReadyBody=O Scribby será instalado em:%n%1%n%nO download tem vários GB e leva cerca de 15–30 minutos. Mantenha o computador conectado à internet e não deixe que ele entre em suspensão.
MsgDowngradeTitle=Uma versão mais recente do Scribby já está instalada
MsgDowngradeBody=O Scribby %1 está instalado neste computador. Este instalador contém uma versão mais antiga, a %2, e não pode substituir uma versão mais recente por uma mais antiga.%n%nNada foi alterado. Para continuar usando o Scribby, basta abri-lo como de costume.%n%nSe você realmente precisar da versão %2: primeiro desinstale o Scribby (Configurações → Aplicativos → Aplicativos instalados → Scribby → Desinstalar) e depois execute este instalador novamente.
MsgPreflightTitle=Verificando seu computador
MsgPreflightRunning=Verificando seu computador: espaço livre, placa de vídeo, conexão com a internet e se o Scribby está aberto...
MsgPreflightOk=Tudo pronto. Clique em "Avançar" para continuar.
MsgPreflightBlockedTitle=Ainda não é possível instalar o Scribby. Corrija o problema abaixo e clique em "Tentar novamente".
MsgPreflightWarnTitle=Você pode instalar o Scribby, mas leia isto primeiro:
MsgPreflightHelperFailed=O instalador não conseguiu terminar de verificar seu computador. Clique em "Tentar novamente". Se acontecer de novo, os detalhes estão no registro:%n%1
MsgBlockNoVcruntime=Falta no Windows o Microsoft Visual C++ Redistributable (x64), de que o Scribby precisa para funcionar. Este instalador não pode adicioná-lo, porque isso exige privilégios de administrador.%n%n1. Baixe e execute este arquivo (ou peça a quem administra este computador que faça isso):%nhttps://aka.ms/vs/17/release/vc_redist.x64.exe%n2. Quando terminar, volte aqui e clique em "Tentar novamente".%n%nArquivos ausentes: %1
MsgBlockDiskApp=Não há espaço livre suficiente na unidade %3. O Scribby precisa de cerca de %2 GB nela; há %1 GB livres.%n%nLibere espaço (por exemplo, esvazie a Lixeira ou exclua arquivos grandes de que você não precisa) e clique em "Tentar novamente".
MsgWarnDiskProfile=A unidade %2 tem %1 GB livres. Mais tarde, o Scribby vai armazenar nela os modelos de reconhecimento de voz e de resumo (até 14 GB), então o espaço pode acabar quando ele os baixar. Você pode instalar agora e liberar espaço antes da primeira transcrição.
MsgBlockPathLong=A pasta em que o Scribby é instalado tem um caminho longo demais para o Windows (%1 caracteres). Isso costuma acontecer quando o nome de usuário do Windows é muito longo.%n%nPeça a quem administra este computador que ative o suporte a caminhos longos no Windows ou instale o Scribby em uma conta do Windows com um nome mais curto. Depois, clique em "Tentar novamente".
MsgBlockRunning=O Scribby está aberto. Feche todas as janelas do Scribby (incluindo o modo em tempo real) e clique em "Tentar novamente".
MsgWarnNoNvidia=Nenhuma placa de vídeo NVIDIA foi encontrada. O Scribby é desenvolvido e testado para placas de vídeo NVIDIA. Sem uma, o programa vai transcrever automaticamente no processador — isso é muito mais lento e ainda não foi totalmente testado. Os resumos também serão gerados no processador, só que mais devagar.
MsgBlockNoNvidia=Nenhuma placa de vídeo NVIDIA foi encontrada. Esta versão do Scribby precisa de uma placa de vídeo NVIDIA, então não pode ser instalada neste computador.
MsgWarnDriverOld=Seu driver da NVIDIA é a versão %1; o Scribby é testado com a versão %2 ou mais recente. O Scribby talvez não consiga usar a placa de vídeo. Atualize o driver pelo site nvidia.com (você pode fazer isso depois da instalação).
MsgBlockNoNetwork=Não é possível conectar a %1. O Scribby baixa seus arquivos de lá durante a instalação.%n%nVerifique se a internet está funcionando. Se você usa um proxy, uma VPN ou uma rede corporativa, confira se %1 não está bloqueado. Depois, clique em "Tentar novamente".
MsgWarnNoTorchFiles=Não é possível conectar a %1. O mecanismo de reconhecimento de voz é baixado de lá durante a instalação, então esse download pode falhar se um firewall, um proxy ou uma rede corporativa bloquear %1. Você ainda pode instalar; se falhar nessa etapa, libere o acesso a %1 e execute o instalador novamente.
MsgWarnUiLanguageNotSaved=Não foi possível salvar o idioma da interface. O Scribby vai abrir no idioma que usava antes.
MsgPyDownloadCaption=Baixando o Python (22 MB)
MsgPyDownloadDesc=O Scribby usa a própria cópia do Python, guardada dentro da pasta dele. Nada mais no seu computador é alterado.
MsgPyUnpacking=Descompactando o Python...
MsgErrPyHash=O arquivo do Python baixado não passou na verificação de segurança (não é exatamente o arquivo que o Scribby espera). Ele pode ter sido danificado no caminho. Nada foi instalado.%n%nClique em "Tentar novamente" para baixá-lo de novo. Se isso continuar acontecendo, sua rede pode estar alterando os downloads; tente outra rede.%n%n%1
MsgErrPyNetwork=Não foi possível baixar o Python: a conexão falhou. Nada foi instalado.%n%nVerifique a conexão com a internet e clique em "Tentar novamente".%n%n%1
MsgErrPyInstall=O Python foi baixado, mas não pôde ser descompactado na pasta do Scribby. Sua cópia anterior, se havia uma, foi mantida.%n%nClique em "Tentar novamente". Se falhar de novo, os detalhes estão no registro.%n%n%1
MsgInstallNote=Esta é a parte mais longa: são baixados vários GB, o que pode levar 15–30 minutos. O instalador continua trabalhando mesmo quando a linha abaixo fica um tempo sem mudar — clique em "Mostrar detalhes" para acompanhar. O botão "Cancelar" não está disponível nesta etapa.
MsgStageStarting=Iniciando a instalação...
MsgStageCheck=Verificando este computador...
MsgStageShortcuts=Verificando os atalhos...
MsgStageEngine=Instalando o mecanismo de reconhecimento de voz — a etapa mais longa...
MsgStageGui=Instalando a janela do programa — alguns minutos...
MsgStageVerify=Verificando os pacotes instalados...
MsgStageShortcutsFinal=Criando atalhos no menu Iniciar e na área de trabalho...
MsgStageSummary=Finalizando...
MsgErrTitle=O Scribby não foi instalado por completo
MsgErrTitleNotStarted=A instalação não foi concluída
MsgErrExit2=A instalação parou porque falta algo de que este computador precisa:%n%2%n%nCorrija isso e clique em "Tentar novamente".%n%n%1
MsgErrExit3=O Scribby não conseguiu criar o ambiente de trabalho dele na pasta do programa. Clique em "Tentar novamente" — o instalador vai recriá-lo. Se falhar de novo, reinicie o computador e tente mais uma vez.%n%n%1
MsgErrExit4=Não foi possível baixar os pacotes de que o Scribby precisa. Verifique a conexão com a internet (e seu proxy ou VPN, se usar um) e clique em "Tentar novamente".%n%n%1
MsgErrExit5=Os arquivos do Scribby estão no lugar, mas a verificação final dele falhou, então o Scribby talvez não inicie.%n%nClique em "Tentar novamente" uma vez. Se esta mensagem aparecer de novo, alguns arquivos do programa estão danificados: clique em "Reinstalar do zero". Isso exclui os pacotes Python do Scribby e os baixa novamente (até cerca de 2,5 GB, mais ou menos o mesmo tempo da primeira instalação). Suas configurações, transcrições e modelos de reconhecimento de voz são mantidos.%n%n%1
MsgErrExit5Damaged=Os arquivos do Scribby estão no lugar, mas alguns pacotes Python dele estão danificados, então o Scribby talvez não inicie. "Tentar novamente" não resolve isso.%n%nClique em "Reinstalar do zero". Isso exclui os pacotes Python do Scribby e os baixa novamente (até cerca de 2,5 GB, mais ou menos o mesmo tempo da primeira instalação). Suas configurações, transcrições e modelos de reconhecimento de voz são mantidos.%n%n%1
MsgBtnReinstallClean=Reinstalar do &zero
MsgErrDetails=Detalhes técnicos:%n%1
MsgFinishFailBody=O Scribby não foi instalado por completo.%n%nPara tentar de novo, execute este instalador novamente — ele continua de onde parou.%n%n%1
MsgFinishFailBodyDamaged=O Scribby não foi instalado por completo: alguns arquivos do programa não passaram na verificação final.%n%nExecute este instalador novamente. Se ele parar na mesma verificação, clique em "Reinstalar do zero" na janela dele.%n%n%1
MsgPreflightHelperFailedNoLog=O instalador não conseguiu terminar de verificar seu computador. Clique em "Tentar novamente". Se acontecer de novo, reinicie o computador e execute o instalador novamente.
MsgErrExitOther=Algo inesperado deu errado durante a instalação (código %2). Clique em "Tentar novamente". Se acontecer de novo, os detalhes estão no registro.%n%n%1
MsgErrElevated=Execute o instalador do Scribby como usuário comum, não como administrador. Feche esta janela e clique duas vezes no instalador de novo.
MsgErrCustomDir=Este instalador sempre instala o Scribby nesta pasta:%n%1%n%nUma pasta diferente (por exemplo, da opção de linha de comando /DIR=) não é suportada. Nada foi instalado. Execute o instalador novamente sem essa opção.
MsgFinishTitle=O Scribby está instalado
MsgFinishUpdatedTitle=O Scribby foi atualizado para a versão %1
MsgFinishLaunch=Iniciar o Scribby
MsgFinishModels=Na primeira vez que você transcrever, o Scribby vai baixar o modelo de reconhecimento de voz (até 3 GB) — para isso é preciso internet. O modelo de resumo (até 6,2 GB) é baixado na primeira vez que você pedir um resumo.%n%nPara identificar os falantes, o Scribby precisa de um token gratuito do Hugging Face. O instalador nunca pede esse token; o Scribby explica como obtê-lo quando você precisar.
MsgFinishUpdatedModels=Os modelos que você já baixou são mantidos e não serão baixados de novo.
MsgFinishWarnings=Instalado com avisos:%n%1%n%nOs detalhes estão no registro.
; Uninstaller (windowed uninstall design, screen texts; UnErr*, UnLogLocation, UnBtnCancel
; and the size units are additions of the implementation).
UnTitle=Desinstalar o Scribby
UnRunningBody=O Scribby está aberto. Feche todas as janelas do Scribby (incluindo o modo em tempo real) e clique em "Tentar novamente". Nada foi excluído.
UnConfirmHead=O Scribby e tudo o que ele criou serão excluídos:
UnItemProgram=O programa e o Python dele — %1
UnItemData=Seus dados do Scribby: configurações, predefinições de terminologia, padrões de PII personalizados, templates de resumo, perfis de voz — %1
UnItemTemp=Arquivos temporários e registros da instalação — %1
UnItemShortcuts=Atalhos no menu Iniciar e na área de trabalho
UnItemRecords=Entradas do Windows sobre o Scribby
UnItemEntry=A entrada do Scribby em Aplicativos instalados
UnKept=Suas transcrições e exportações salvas são mantidas.
UnLiveMove=As gravações em tempo real serão movidas para %1.
UnLiveStay=As gravações em tempo real não podem ser movidas para Documentos (não há uma pasta segura lá), então elas ficam em %1 e o Scribby será removido só em parte. Copie ou exclua essa pasta você mesmo.
UnModelsCheck=Excluir também os modelos de reconhecimento de voz do Scribby (%1)
UnModelsWarn=Eles estão em uma pasta que outros programas podem compartilhar. Um programa que os use vai baixá-los de novo.
UnNoCancel=Depois que a exclusão começar, não será possível cancelá-la.
UnBtnUninstall=Desinstalar
UnBtnCancel=Cancelar
UnStLive=Movendo as gravações em tempo real para Documentos...
UnStData=Excluindo seus dados do Scribby e os arquivos temporários...
UnStModels=Excluindo os modelos de reconhecimento de voz (%1)...
UnStProgram=Excluindo os arquivos do programa (%1). Isso pode levar alguns minutos...
UnStFinish=Removendo os atalhos e as entradas do Windows...
UnPreparing=Preparando a desinstalação do Scribby...%nContando os arquivos a remover. Isso costuma levar alguns segundos.
UnStStart=Iniciando a desinstalação...
UnDoneTitle=O Scribby foi removido
UnLeftHead=Mantidos de propósito — remova-os você mesmo se não precisar mais deles:
UnLeftToken=Se você adicionou um token do Hugging Face, revogue-o no site do Hugging Face.
UnBtnToken=Abrir a página de tokens
UnLeftCaches=O cache de downloads do pip e o cache do driver da NVIDIA — outros programas também os usam.
UnLeftMic=Permissão do microfone: Configurações → Privacidade e segurança → Microfone.
UnLeftModels=Modelos de reconhecimento de voz (%1) na pasta compartilhada do Hugging Face.
UnLeftPin=O Scribby continua fixado na barra de tarefas: clique com o botão direito no ícone dele e escolha "Desafixar da barra de tarefas".
UnKeptHead=Não excluídos — o Scribby não conseguiu confirmar que são arquivos dele, então não mexeu neles:
UnKeptModelsNotTouched=Os modelos de reconhecimento de voz não foram tocados: a pasta do Hugging Face definida nas configurações não é um caminho completo.
UnKeptMore=…e mais %1. A lista completa está no registro.
UnPartTitle=O Scribby foi removido só em parte
UnPartBody=Alguns itens não puderam ser removidos (por exemplo, um arquivo está em uso). Feche os programas que possam estar usando esses itens e clique em "Tentar novamente". Você também pode concluir depois: Configurações → Aplicativos → Aplicativos instalados → Scribby → Desinstalar. Suas transcrições não são afetadas.
UnFailTitle=O Scribby não foi removido
UnFailBody=Não foi possível remover o Scribby. Nada foi excluído. Os detalhes estão no registro.
UnErrElevated=Execute o desinstalador do Scribby como usuário comum, não como administrador. Nada foi excluído.%n%nFeche esta janela e desinstale o Scribby em Configurações → Aplicativos → Aplicativos instalados.
UnErrBroken=Não é possível remover o Scribby: faltam arquivos necessários para a remoção. Nada foi excluído.%n%nExecute o instalador do Scribby novamente para repará-lo e depois desinstale o Scribby.
UnLogLocation=O registro da desinstalação está aqui:%n%1
UnDecimalSep=,
UnSizeGB=%1 GB
UnSizeMB=%1 MB
UnSizeKB=%1 KB
