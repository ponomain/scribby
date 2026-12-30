<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="pt_BR" sourcelanguage="en">
<context>
    <name>DoneCard</name>
    <message>
        <location filename="../done_card.py" line="94"/>
        <source>The transcript is empty</source>
        <extracomment>Title of the result card: the run succeeded, but no speech was found, so the transcript has no text.</extracomment>
        <translation>A transcrição está vazia</translation>
    </message>
    <message>
        <location filename="../done_card.py" line="130"/>
        <source>Details</source>
        <translation>Detalhes</translation>
    </message>
    <message>
        <location filename="../done_card.py" line="97"/>
        <source>Transcript ready</source>
        <extracomment>Title of the card shown after a transcription finished successfully.</extracomment>
        <translation>Transcrição pronta</translation>
    </message>
</context>
<context>
    <name>DropZone</name>
    <message>
        <location filename="../task_tab.py" line="230"/>
        <source>mono</source>
        <extracomment>Drop zone subtitle: a one-channel audio file.</extracomment>
        <translation>mono</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="233"/>
        <source>stereo</source>
        <extracomment>Drop zone subtitle: a two-channel audio file.</extracomment>
        <translation>estéreo</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="237"/>
        <source>{count}ch</source>
        <extracomment>Drop zone subtitle: the channel count of an audio file with neither one nor two channels, abbreviated (&quot;6ch&quot;). {count} is the number.</extracomment>
        <translation>{count} canais</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="243"/>
        <source>{khz} kHz · {channels} · {duration}</source>
        <extracomment>Drop zone subtitle under the file name, e.g. &quot;48 kHz · stereo · 00:09:30&quot;. {khz} is the sample rate in kHz, {channels} is &quot;mono&quot;/&quot;stereo&quot;/&quot;6ch&quot;, {duration} is the length (HH:MM:SS, Latin digits).</extracomment>
        <translation>{khz} kHz · {channels} · {duration}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="943"/>
        <location filename="../task_tab.py" line="1150"/>
        <source>Drag an audio or video file here</source>
        <translation>Arraste um arquivo de áudio ou vídeo aqui</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="945"/>
        <location filename="../task_tab.py" line="1151"/>
        <source>wav, mp3, m4a, flac, mp4, mkv — or choose manually</source>
        <translation>wav, mp3, m4a, flac, mp4, mkv — ou escolha manualmente</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="964"/>
        <location filename="../task_tab.py" line="1085"/>
        <source>Browse…</source>
        <translation>Procurar…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1008"/>
        <source>Discard live recording</source>
        <translation>Descartar gravação em tempo real</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1010"/>
        <source>Clear selection</source>
        <translation>Limpar seleção</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1129"/>
        <source>Unsupported format — audio or video only</source>
        <translation>Formato não suportado — apenas áudio ou vídeo</translation>
    </message>
</context>
<context>
    <name>Glossaries</name>
    <message>
        <location filename="../glossaries.py" line="152"/>
        <location filename="../glossaries.py" line="169"/>
        <source>Name and terms can&apos;t be empty.</source>
        <extracomment>Shown in the terminology-preset edit dialog when Save is pressed with an empty name or an empty terms box.</extracomment>
        <translation>O nome e os termos não podem estar vazios.</translation>
    </message>
    <message>
        <location filename="../glossaries.py" line="156"/>
        <location filename="../glossaries.py" line="178"/>
        <source>A preset named &quot;{name}&quot; already exists.</source>
        <extracomment>Terminology-preset edit dialog. {name} is the preset name the user typed.</extracomment>
        <translation>Já existe uma predefinição chamada &quot;{name}&quot;.</translation>
    </message>
    <message>
        <location filename="../glossaries.py" line="173"/>
        <source>Preset &quot;{preset_id}&quot; no longer exists.</source>
        <extracomment>Terminology-preset edit dialog: the preset was deleted (e.g. in another Scribby window) while it was being edited. {preset_id} is its file id.</extracomment>
        <translation>A predefinição &quot;{preset_id}&quot; não existe mais.</translation>
    </message>
</context>
<context>
    <name>GlossaryEditDialog</name>
    <message>
        <location filename="../settings_tab.py" line="449"/>
        <source>Edit terminology preset</source>
        <translation>Editar predefinição de terminologia</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="449"/>
        <source>New terminology preset</source>
        <translation>Nova predefinição de terminologia</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="459"/>
        <source>Name</source>
        <translation>Nome</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="466"/>
        <source>Terms</source>
        <translation>Termos</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="469"/>
        <source>Get prompt</source>
        <translation>Obter prompt</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="474"/>
        <source>Scribby recognizes names, titles and specialized words better when it knows them in advance. Click &quot;Get prompt&quot;, paste it into any chatbot (ChatGPT, Claude, Gemini and so on), copy the list of terms it returns and paste it into the Terms field. Scribby itself sends nothing anywhere. Don&apos;t put personal data in the list.</source>
        <translation>O Scribby reconhece melhor nomes, títulos e palavras especializadas quando os conhece de antemão. Clique em &quot;Obter prompt&quot;, cole-o em qualquer chatbot (ChatGPT, Claude, Gemini etc.), copie a lista de termos que ele retornar e cole-a no campo &quot;Termos&quot;. O próprio Scribby não envia nada para lugar nenhum. Não coloque dados pessoais na lista.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="478"/>
        <source>Help</source>
        <translation>Ajuda</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="490"/>
        <source>Prompt copied. Paste it into any chatbot.</source>
        <translation>Prompt copiado. Cole-o em qualquer chatbot.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="505"/>
        <source>Cancel</source>
        <translation>Cancelar</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="509"/>
        <source>Save</source>
        <translation>Salvar</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="535"/>
        <source>I use a speech-to-text app. Give me a list of terms that are likely to be spoken in recordings on this topic: {name}. Include names, product and company names, abbreviations and specialized words that a speech recognizer could get wrong. Rules: one line, terms separated by commas, no explanations, no numbering; at most 50 terms, most important last; write each term the way it should appear in the transcript (keep English terms in English). If the topic is broader than the title, I will add a few words below.</source>
        <extracomment>Copied to the clipboard by &quot;Get prompt&quot; for the user to paste into a chatbot. {name} is the preset name; keep it as is. Whisper keeps the END of a long term list, so &quot;most important last&quot; must stay last.</extracomment>
        <translation>Uso um aplicativo de conversão de fala em texto. Me dê uma lista de termos que provavelmente serão falados em gravações sobre este assunto: {name}. Inclua nomes de pessoas, de produtos e de empresas, siglas e palavras especializadas que um reconhecedor de fala poderia errar. Regras: uma única linha, termos separados por vírgulas, sem explicações, sem numeração; no máximo 50 termos, os mais importantes por último; escreva cada termo do jeito que ele deve aparecer na transcrição (mantenha em inglês os termos em inglês). Se o assunto for mais amplo que o título, vou acrescentar algumas palavras abaixo.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="551"/>
        <source>Enter a name first: the chatbot uses it to understand the topic.</source>
        <translation>Digite um nome primeiro: o chatbot o usa para entender o assunto.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="561"/>
        <source>Terms: about {n}. Fits.</source>
        <extracomment>Under the Terms box. {n} is the number of terms typed.</extracomment>
        <translation>Termos: cerca de {n}. Dentro do limite.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="565"/>
        <source>Terms: about {n}. Too long: Whisper only uses the last ~224 tokens, the rest will be dropped.</source>
        <extracomment>Under the Terms box; saving still works. {n} is the number of terms typed.</extracomment>
        <translation>Termos: cerca de {n}. Longo demais: o Whisper usa apenas os últimos ~224 tokens; o restante será descartado.</translation>
    </message>
</context>
<context>
    <name>HfAccessDialog</name>
    <message>
        <location filename="../hf_access_dialog.py" line="447"/>
        <source>Set up speaker identification</source>
        <translation>Configurar a identificação de falantes</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="448"/>
        <source>What to do</source>
        <translation>O que fazer</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="449"/>
        <source>About the models</source>
        <translation>Sobre os modelos</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="451"/>
        <source>Create a free Hugging Face account</source>
        <translation>Crie uma conta gratuita no Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="452"/>
        <source>Accept the model&apos;s conditions</source>
        <translation>Aceite as condições do modelo</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="453"/>
        <source>Create a Read token</source>
        <translation>Crie um token do tipo Read</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="454"/>
        <source>Make the token available to Scribby</source>
        <translation>Disponibilize o token para o Scribby</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="457"/>
        <source>Skip this if you already have one.</source>
        <translation>Pule esta etapa se você já tiver uma.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="458"/>
        <source>Open the model page while signed in and fill in the form. It asks for some details about you and how you plan to use the model; read it before you submit. Only you can accept it: Scribby can&apos;t do it for you.</source>
        <translation>Abra a página do modelo já conectado à sua conta e preencha o formulário. Ele pede alguns dados sobre você e sobre como você pretende usar o modelo; leia-o antes de enviar. Só você pode aceitá-lo: o Scribby não pode fazer isso por você.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="462"/>
        <source>On the tokens page choose New token, set its type to Read, give it any name and create it. Copy it when it is shown: Hugging Face shows it only once.</source>
        <extracomment>&quot;New token&quot; and &quot;Read&quot; are the labels on the Hugging Face tokens page. Do not translate &quot;Read&quot;.</extracomment>
        <translation>Na página de tokens, escolha &quot;New token&quot;, defina o tipo como Read, dê qualquer nome e crie o token. Copie-o quando ele for exibido: o Hugging Face o mostra apenas uma vez.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="464"/>
        <source>Pick one of the options below.</source>
        <translation>Escolha uma das opções abaixo.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="467"/>
        <source>Open the sign-up page</source>
        <translation>Abrir a página de cadastro</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="468"/>
        <source>Open the model page</source>
        <translation>Abrir a página do modelo</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="469"/>
        <source>Open the tokens page</source>
        <translation>Abrir a página de tokens</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="480"/>
        <source>Option A (recommended): paste it here</source>
        <translation>Opção A (recomendada): cole aqui</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="483"/>
        <source>Paste the token into the field and press Save and check. Scribby first checks it with Hugging Face, then saves it in the Hugging Face token file, the same file “hf auth login” writes. It isn&apos;t stored anywhere else and is never shown.</source>
        <extracomment>“hf auth login” is a command name. Do not translate it.</extracomment>
        <translation>Cole o token no campo e clique em &quot;Salvar e verificar&quot;. O Scribby primeiro o verifica com o Hugging Face e depois o salva no arquivo de token do Hugging Face, o mesmo arquivo que o &quot;hf auth login&quot; grava. Ele não é armazenado em nenhum outro lugar e nunca é exibido.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="486"/>
        <location filename="../hf_access_dialog.py" line="487"/>
        <source>Hugging Face token</source>
        <translation>Token do Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="488"/>
        <source>Save and check</source>
        <translation>Salvar e verificar</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="491"/>
        <source>A Hugging Face token file already exists on this PC. Replace the token in it with the one you pasted?</source>
        <translation>Já existe um arquivo de token do Hugging Face neste computador. Substituir o token nele pelo que você colou?</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="493"/>
        <source>Replace it</source>
        <translation>Substituir</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="495"/>
        <source>Keep the existing token</source>
        <translation>Manter o token existente</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="498"/>
        <source>Option B: sign in from PowerShell</source>
        <translation>Opção B: fazer login pelo PowerShell</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="502"/>
        <source>Open PowerShell, paste the command below and press Enter. When it asks for the token, paste it and press Enter; nothing is shown while you paste. If it asks about git credentials, answer n. Never type the token into the command itself.</source>
        <extracomment>“n” is the answer the hf command expects. Do not translate it.</extracomment>
        <translation>Abra o PowerShell, cole o comando abaixo e pressione Enter. Quando ele pedir o token, cole-o e pressione Enter; nada é exibido enquanto você cola. Se ele perguntar sobre credenciais do git (git credentials), responda n. Nunca digite o token no próprio comando.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="508"/>
        <source>Sign in with the “hf auth login” command of Scribby&apos;s engine environment, as described in the README. Never type the token into the command itself.</source>
        <extracomment>“hf auth login” is a command name. Do not translate it.</extracomment>
        <translation>Faça login com o comando &quot;hf auth login&quot; do ambiente do mecanismo do Scribby, conforme descrito no README. Nunca digite o token no próprio comando.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="510"/>
        <location filename="../hf_access_dialog.py" line="511"/>
        <source>Copy command</source>
        <translation>Copiar comando</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="513"/>
        <source>Command copied</source>
        <translation>Comando copiado</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="515"/>
        <source>Option C: an environment variable</source>
        <translation>Opção C: uma variável de ambiente</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="518"/>
        <source>Press Start, type “Edit environment variables for your account”, open it, choose New under User variables, enter HF_TOKEN as the name and paste the token as the value. Then close and reopen Scribby: a running program doesn&apos;t see new variables.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it. The quoted text is the Windows Start-menu search entry.</extracomment>
        <translation>Clique em Iniciar, digite &quot;Editar as variáveis de ambiente para sua conta&quot;, abra o item, escolha &quot;Novo&quot; em &quot;Variáveis de usuário&quot;, insira HF_TOKEN como nome e cole o token como valor. Depois feche e abra o Scribby novamente: um programa em execução não vê variáveis novas.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="524"/>
        <source>Speaker identification uses pyannote&apos;s speaker-diarization-community-1 model, released by pyannote under the CC-BY-4.0 licence. Hugging Face lists it as “gated”: you accept its conditions with your own account and Scribby downloads it from Hugging Face to your PC. Scribby doesn&apos;t include or redistribute it.</source>
        <extracomment>Model, licence and format names (pyannote, speaker-diarization-community-1, CC-BY-4.0) stay as they are.</extracomment>
        <translation>A identificação de falantes usa o modelo speaker-diarization-community-1 da pyannote, lançado pela pyannote sob a licença CC-BY-4.0. O Hugging Face o lista como &quot;gated&quot; (de acesso restrito): você aceita as condições dele com sua própria conta e o Scribby o baixa do Hugging Face para o seu computador. O Scribby não o inclui nem o redistribui.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="530"/>
        <source>Speech recognition uses Whisper models (MIT licence) in the faster-whisper format, or GigaAM (MIT licence) or Parakeet (CC-BY-4.0 licence) if you choose them in Settings. The optional summaries use Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct or Vikhr-Qwen-2.5-1.5B-Instruct model files (Apache-2.0 licence). These download without any token.</source>
        <extracomment>Model, licence and format names (Whisper, MIT, faster-whisper, GigaAM, Parakeet, CC-BY-4.0, Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct, Vikhr-Qwen-2.5-1.5B-Instruct, Apache-2.0) stay as they are.</extracomment>
        <translation>O reconhecimento de voz usa modelos Whisper (licença MIT) no formato faster-whisper ou, se você os selecionar nas configurações, GigaAM (licença MIT) ou Parakeet (licença CC-BY-4.0). Os resumos opcionais usam os arquivos de modelo Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct ou Vikhr-Qwen-2.5-1.5B-Instruct (licença Apache-2.0). Eles são baixados sem nenhum token.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="535"/>
        <source>Your audio and transcripts stay on this PC. The only thing Scribby sends to Hugging Face for this setup is your token: when you press Check my setup or Save and check, when you press Start on a run that identifies speakers while the model isn&apos;t downloaded yet, and when a run downloads the gated model.</source>
        <translation>Seu áudio e suas transcrições ficam neste computador. A única coisa que o Scribby envia ao Hugging Face nesta configuração é o seu token: quando você clica em &quot;Verificar minha configuração&quot; ou &quot;Salvar e verificar&quot;, quando você clica em &quot;Iniciar&quot; em uma execução que identifica falantes enquanto o modelo ainda não foi baixado, e quando uma execução baixa o modelo de acesso restrito.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="540"/>
        <source>Checking contacts huggingface.co and sends your token to Hugging Face only. No audio and no file names are sent.</source>
        <translation>A verificação contata huggingface.co e envia seu token somente ao Hugging Face. Nenhum áudio e nenhum nome de arquivo são enviados.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="542"/>
        <source>Transcribe without speaker labels</source>
        <translation>Transcrever sem rótulos de falante</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="544"/>
        <source>Runs this file once without identifying speakers, the same as setting Speakers to Exact = 1. Your Speakers setting isn&apos;t changed.</source>
        <translation>Processa este arquivo uma vez sem identificar falantes, o mesmo que definir &quot;Falantes&quot; como &quot;Exato&quot; = 1. Sua configuração de &quot;Falantes&quot; não é alterada.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="548"/>
        <source>Try anyway</source>
        <translation>Tentar mesmo assim</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="550"/>
        <source>Close</source>
        <translation>Fechar</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="552"/>
        <source>Checking with Hugging Face</source>
        <translation>Verificando com o Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="557"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <location filename="../hf_access_dialog.py" line="769"/>
        <source>Done</source>
        <translation>Concluído</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="562"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <source>To do</source>
        <translation>A fazer</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="563"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <source>Not checked</source>
        <translation>Não verificado</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="575"/>
        <source>Offline mode is on</source>
        <translation>O modo off-line está ativado</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="576"/>
        <source>Scribby can&apos;t check your access while Offline mode is on. Turn it off in Settings → General to check.</source>
        <translation>O Scribby não pode verificar seu acesso enquanto o modo off-line estiver ativado. Desative-o em Configurações → Geral para verificar.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="579"/>
        <source>Checking with Hugging Face…</source>
        <translation>Verificando com o Hugging Face…</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="579"/>
        <source>This takes a few seconds.</source>
        <translation>Isso leva alguns segundos.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="583"/>
        <source>Speaker identification uses a model that Hugging Face gives only to signed-in users who accepted its conditions. Scribby looked for a token in the HF_TOKEN environment variable and in the Hugging Face token file, and found neither. It takes about five minutes and is free.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>A identificação de falantes usa um modelo que o Hugging Face fornece apenas a usuários conectados que aceitaram as condições dele. O Scribby procurou um token na variável de ambiente HF_TOKEN e no arquivo de token do Hugging Face e não encontrou nenhum dos dois. Leva cerca de cinco minutos e é grátis.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="589"/>
        <location filename="../hf_access_dialog.py" line="603"/>
        <source>What you pasted doesn&apos;t look like a Hugging Face token, so nothing was sent or saved. Copy it again from the tokens page.</source>
        <translation>O que você colou não parece um token do Hugging Face, então nada foi enviado nem salvo. Copie-o novamente da página de tokens.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="592"/>
        <source>Nothing was started and no audio was processed.</source>
        <translation>Nada foi iniciado e nenhum áudio foi processado.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="593"/>
        <source>No Hugging Face token found</source>
        <translation>Nenhum token do Hugging Face encontrado</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="596"/>
        <source>It is in the HF_TOKEN environment variable. Scribby hasn&apos;t checked it with Hugging Face yet.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>Ele está na variável de ambiente HF_TOKEN. O Scribby ainda não o verificou com o Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="598"/>
        <source>It is in the Hugging Face token file. Scribby hasn&apos;t checked it with Hugging Face yet.</source>
        <translation>Ele está no arquivo de token do Hugging Face. O Scribby ainda não o verificou com o Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="605"/>
        <source>A token was found</source>
        <translation>Um token foi encontrado</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="609"/>
        <source>Hugging Face rejected the token you pasted, so it wasn&apos;t saved. It may be mistyped, expired or deleted, or it may not be a Read token.</source>
        <translation>O Hugging Face rejeitou o token que você colou, então ele não foi salvo. Ele pode ter sido digitado errado, ter expirado ou sido excluído, ou pode não ser um token do tipo Read.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="614"/>
        <source>The token in the HF_TOKEN environment variable was rejected. It may be mistyped, expired or deleted, or it may not be a Read token. This variable takes priority over the Hugging Face token file.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>O token da variável de ambiente HF_TOKEN foi rejeitado. Ele pode ter sido digitado errado, ter expirado ou sido excluído, ou pode não ser um token do tipo Read. Essa variável tem prioridade sobre o arquivo de token do Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="619"/>
        <source>The token in the Hugging Face token file was rejected. It may be mistyped, expired or deleted, or it may not be a Read token.</source>
        <translation>O token do arquivo de token do Hugging Face foi rejeitado. Ele pode ter sido digitado errado, ter expirado ou sido excluído, ou pode não ser um token do tipo Read.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="621"/>
        <source>Hugging Face didn&apos;t accept the token</source>
        <translation>O Hugging Face não aceitou o token</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="624"/>
        <source>Your token works, but its Hugging Face account hasn&apos;t accepted the conditions for the speaker model yet. Accept them on the model page while signed in to that same account, then check again. A fine-grained token must also be allowed to read gated repositories.</source>
        <translation>Seu token funciona, mas a conta do Hugging Face dele ainda não aceitou as condições do modelo de falantes. Aceite-as na página do modelo conectado a essa mesma conta e verifique novamente. Um token fine-grained também precisa ter permissão para ler repositórios de acesso restrito (gated).</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="628"/>
        <source>One step left: accept the model&apos;s conditions</source>
        <translation>Falta uma etapa: aceitar as condições do modelo</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="630"/>
        <source>Scribby couldn&apos;t check your access, but the speaker model is already on this PC, so a run may still work.</source>
        <translation>O Scribby não conseguiu verificar seu acesso, mas o modelo de falantes já está neste computador, então uma execução ainda pode funcionar.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="632"/>
        <source>Scribby couldn&apos;t check your access. Check your internet connection and try again. The first speaker-identification run needs the internet to download the model.</source>
        <translation>O Scribby não conseguiu verificar seu acesso. Verifique sua conexão com a internet e tente novamente. A primeira execução com identificação de falantes precisa da internet para baixar o modelo.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="635"/>
        <source>Couldn&apos;t reach Hugging Face</source>
        <translation>Não foi possível acessar o Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="639"/>
        <source>Hugging Face answered with an unexpected error (code {code}). Try again in a few minutes.</source>
        <extracomment>{code} is an HTTP status number, e.g. 429 or 503.</extracomment>
        <translation>O Hugging Face respondeu com um erro inesperado (código {code}). Tente novamente em alguns minutos.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="642"/>
        <source>Hugging Face answered with an unexpected error. Try again in a few minutes.</source>
        <translation>O Hugging Face respondeu com um erro inesperado. Tente novamente em alguns minutos.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="643"/>
        <source>Hugging Face returned an error</source>
        <translation>O Hugging Face retornou um erro</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="648"/>
        <source>Hugging Face refused the token you pasted (code 403), so it wasn&apos;t saved. A fine-grained token may not be allowed to read gated repositories: allow that in the token&apos;s settings, or use a Read token, then paste it again.</source>
        <translation>O Hugging Face recusou o token que você colou (código 403), então ele não foi salvo. Um token fine-grained talvez não tenha permissão para ler repositórios de acesso restrito (gated): permita isso nas configurações do token ou use um token do tipo Read e cole-o novamente.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="653"/>
        <source>Hugging Face refused the request (code 403). A fine-grained token may not be allowed to read gated repositories: allow that in the token&apos;s settings, or use a Read token, then check again.</source>
        <translation>O Hugging Face recusou a solicitação (código 403). Um token fine-grained talvez não tenha permissão para ler repositórios de acesso restrito (gated): permita isso nas configurações do token ou use um token do tipo Read e verifique novamente.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="656"/>
        <source>This token can&apos;t read the speaker model</source>
        <translation>Este token não consegue ler o modelo de falantes</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="659"/>
        <source>Your token works and its account can download the speaker model. Checked just now with Hugging Face.</source>
        <translation>Seu token funciona e a conta dele pode baixar o modelo de falantes. Verificado agora mesmo com o Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="662"/>
        <source>Your token works and its account was able to download the speaker model when Scribby last checked.</source>
        <translation>Seu token funciona e a conta dele conseguiu baixar o modelo de falantes na última verificação do Scribby.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="667"/>
        <source>The token you pasted works</source>
        <translation>O token que você colou funciona</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="668"/>
        <source>Speaker identification is ready</source>
        <translation>A identificação de falantes está pronta</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="674"/>
        <source>The token was saved in the Hugging Face token file.</source>
        <translation>O token foi salvo no arquivo de token do Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="678"/>
        <source>The HF_TOKEN environment variable is also set and takes priority over the file, so Scribby keeps using the variable&apos;s token.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>A variável de ambiente HF_TOKEN também está definida e tem prioridade sobre o arquivo, então o Scribby continua usando o token da variável.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="682"/>
        <source>Hugging Face accepted the token, but Scribby couldn&apos;t save it. Try again, or use option B or C.</source>
        <translation>O Hugging Face aceitou o token, mas o Scribby não conseguiu salvá-lo. Tente novamente ou use a opção B ou C.</translation>
    </message>
    <message numerus="yes">
        <location filename="../hf_access_dialog.py" line="690"/>
        <source>Your recording was saved and is kept for %n hour(s), so you can start the transcription as soon as this is set up.</source>
        <extracomment>%n is live_capture.LIVE_FAILED_RETENTION_HOURS.</extracomment>
        <translation>
            <numerusform>Sua gravação foi salva e será mantida por %n hora, então você pode iniciar a transcrição assim que isto estiver configurado.</numerusform>
            <numerusform>Sua gravação foi salva e será mantida por %n horas, então você pode iniciar a transcrição assim que isto estiver configurado.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="756"/>
        <source>Step {n} of {total}, {title}, {state}</source>
        <extracomment>{n} is the step number, {total} the number of steps, {title} the step title, {state} Done/To do/Not checked.</extracomment>
        <translation>Etapa {n} de {total}, {title}, {state}</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="767"/>
        <source>Checking…</source>
        <translation>Verificando…</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="769"/>
        <source>Start transcription</source>
        <translation>Iniciar transcrição</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="771"/>
        <source>Check my setup</source>
        <translation>Verificar minha configuração</translation>
    </message>
</context>
<context>
    <name>Languages</name>
    <message>
        <location filename="../params.py" line="66"/>
        <source>Auto-detect</source>
        <translation>Detecção automática</translation>
    </message>
    <message>
        <location filename="../params.py" line="67"/>
        <source>Afrikaans</source>
        <translation>Africâner</translation>
    </message>
    <message>
        <location filename="../params.py" line="68"/>
        <source>Amharic</source>
        <translation>Amárico</translation>
    </message>
    <message>
        <location filename="../params.py" line="69"/>
        <source>Arabic</source>
        <translation>Árabe</translation>
    </message>
    <message>
        <location filename="../params.py" line="70"/>
        <source>Assamese</source>
        <translation>Assamês</translation>
    </message>
    <message>
        <location filename="../params.py" line="71"/>
        <source>Azerbaijani</source>
        <translation>Azerbaijano</translation>
    </message>
    <message>
        <location filename="../params.py" line="72"/>
        <source>Bashkir</source>
        <translation>Basquir</translation>
    </message>
    <message>
        <location filename="../params.py" line="73"/>
        <source>Belarusian</source>
        <translation>Bielorrusso</translation>
    </message>
    <message>
        <location filename="../params.py" line="74"/>
        <source>Bulgarian</source>
        <translation>Búlgaro</translation>
    </message>
    <message>
        <location filename="../params.py" line="75"/>
        <source>Bengali</source>
        <translation>Bengali</translation>
    </message>
    <message>
        <location filename="../params.py" line="76"/>
        <source>Tibetan</source>
        <translation>Tibetano</translation>
    </message>
    <message>
        <location filename="../params.py" line="77"/>
        <source>Breton</source>
        <translation>Bretão</translation>
    </message>
    <message>
        <location filename="../params.py" line="78"/>
        <source>Bosnian</source>
        <translation>Bósnio</translation>
    </message>
    <message>
        <location filename="../params.py" line="79"/>
        <source>Catalan</source>
        <translation>Catalão</translation>
    </message>
    <message>
        <location filename="../params.py" line="80"/>
        <source>Czech</source>
        <translation>Tcheco</translation>
    </message>
    <message>
        <location filename="../params.py" line="81"/>
        <source>Welsh</source>
        <translation>Galês</translation>
    </message>
    <message>
        <location filename="../params.py" line="82"/>
        <source>Danish</source>
        <translation>Dinamarquês</translation>
    </message>
    <message>
        <location filename="../params.py" line="83"/>
        <source>German</source>
        <translation>Alemão</translation>
    </message>
    <message>
        <location filename="../params.py" line="84"/>
        <source>Greek</source>
        <translation>Grego</translation>
    </message>
    <message>
        <location filename="../params.py" line="85"/>
        <source>English</source>
        <translation>Inglês</translation>
    </message>
    <message>
        <location filename="../params.py" line="86"/>
        <source>Spanish</source>
        <translation>Espanhol</translation>
    </message>
    <message>
        <location filename="../params.py" line="87"/>
        <source>Estonian</source>
        <translation>Estoniano</translation>
    </message>
    <message>
        <location filename="../params.py" line="88"/>
        <source>Basque</source>
        <translation>Basco</translation>
    </message>
    <message>
        <location filename="../params.py" line="89"/>
        <source>Persian</source>
        <translation>Persa</translation>
    </message>
    <message>
        <location filename="../params.py" line="90"/>
        <source>Finnish</source>
        <translation>Finlandês</translation>
    </message>
    <message>
        <location filename="../params.py" line="91"/>
        <source>Faroese</source>
        <translation>Feroês</translation>
    </message>
    <message>
        <location filename="../params.py" line="92"/>
        <source>French</source>
        <translation>Francês</translation>
    </message>
    <message>
        <location filename="../params.py" line="93"/>
        <source>Galician</source>
        <translation>Galego</translation>
    </message>
    <message>
        <location filename="../params.py" line="94"/>
        <source>Gujarati</source>
        <translation>Guzerate</translation>
    </message>
    <message>
        <location filename="../params.py" line="95"/>
        <source>Hausa</source>
        <translation>Hauçá</translation>
    </message>
    <message>
        <location filename="../params.py" line="96"/>
        <source>Hawaiian</source>
        <translation>Havaiano</translation>
    </message>
    <message>
        <location filename="../params.py" line="97"/>
        <source>Hebrew</source>
        <translation>Hebraico</translation>
    </message>
    <message>
        <location filename="../params.py" line="98"/>
        <source>Hindi</source>
        <translation>Hindi</translation>
    </message>
    <message>
        <location filename="../params.py" line="99"/>
        <source>Croatian</source>
        <translation>Croata</translation>
    </message>
    <message>
        <location filename="../params.py" line="100"/>
        <source>Haitian Creole</source>
        <translation>Crioulo haitiano</translation>
    </message>
    <message>
        <location filename="../params.py" line="101"/>
        <source>Hungarian</source>
        <translation>Húngaro</translation>
    </message>
    <message>
        <location filename="../params.py" line="102"/>
        <source>Armenian</source>
        <translation>Armênio</translation>
    </message>
    <message>
        <location filename="../params.py" line="103"/>
        <source>Indonesian</source>
        <translation>Indonésio</translation>
    </message>
    <message>
        <location filename="../params.py" line="104"/>
        <source>Icelandic</source>
        <translation>Islandês</translation>
    </message>
    <message>
        <location filename="../params.py" line="105"/>
        <source>Italian</source>
        <translation>Italiano</translation>
    </message>
    <message>
        <location filename="../params.py" line="106"/>
        <source>Japanese</source>
        <translation>Japonês</translation>
    </message>
    <message>
        <location filename="../params.py" line="107"/>
        <source>Javanese</source>
        <translation>Javanês</translation>
    </message>
    <message>
        <location filename="../params.py" line="108"/>
        <source>Georgian</source>
        <translation>Georgiano</translation>
    </message>
    <message>
        <location filename="../params.py" line="109"/>
        <source>Kazakh</source>
        <translation>Cazaque</translation>
    </message>
    <message>
        <location filename="../params.py" line="110"/>
        <source>Khmer</source>
        <translation>Khmer</translation>
    </message>
    <message>
        <location filename="../params.py" line="111"/>
        <source>Kannada</source>
        <translation>Canarês</translation>
    </message>
    <message>
        <location filename="../params.py" line="112"/>
        <source>Korean</source>
        <translation>Coreano</translation>
    </message>
    <message>
        <location filename="../params.py" line="113"/>
        <source>Latin</source>
        <translation>Latim</translation>
    </message>
    <message>
        <location filename="../params.py" line="114"/>
        <source>Luxembourgish</source>
        <translation>Luxemburguês</translation>
    </message>
    <message>
        <location filename="../params.py" line="115"/>
        <source>Lingala</source>
        <translation>Lingala</translation>
    </message>
    <message>
        <location filename="../params.py" line="116"/>
        <source>Lao</source>
        <translation>Laosiano</translation>
    </message>
    <message>
        <location filename="../params.py" line="117"/>
        <source>Lithuanian</source>
        <translation>Lituano</translation>
    </message>
    <message>
        <location filename="../params.py" line="118"/>
        <source>Latvian</source>
        <translation>Letão</translation>
    </message>
    <message>
        <location filename="../params.py" line="119"/>
        <source>Malagasy</source>
        <translation>Malgaxe</translation>
    </message>
    <message>
        <location filename="../params.py" line="120"/>
        <source>Maori</source>
        <translation>Maori</translation>
    </message>
    <message>
        <location filename="../params.py" line="121"/>
        <source>Macedonian</source>
        <translation>Macedônio</translation>
    </message>
    <message>
        <location filename="../params.py" line="122"/>
        <source>Malayalam</source>
        <translation>Malaiala</translation>
    </message>
    <message>
        <location filename="../params.py" line="123"/>
        <source>Mongolian</source>
        <translation>Mongol</translation>
    </message>
    <message>
        <location filename="../params.py" line="124"/>
        <source>Marathi</source>
        <translation>Marati</translation>
    </message>
    <message>
        <location filename="../params.py" line="125"/>
        <source>Malay</source>
        <translation>Malaio</translation>
    </message>
    <message>
        <location filename="../params.py" line="126"/>
        <source>Maltese</source>
        <translation>Maltês</translation>
    </message>
    <message>
        <location filename="../params.py" line="127"/>
        <source>Myanmar</source>
        <translation>Birmanês</translation>
    </message>
    <message>
        <location filename="../params.py" line="128"/>
        <source>Nepali</source>
        <translation>Nepalês</translation>
    </message>
    <message>
        <location filename="../params.py" line="129"/>
        <source>Dutch</source>
        <translation>Holandês</translation>
    </message>
    <message>
        <location filename="../params.py" line="130"/>
        <source>Nynorsk</source>
        <translation>Norueguês nynorsk</translation>
    </message>
    <message>
        <location filename="../params.py" line="131"/>
        <source>Norwegian</source>
        <translation>Norueguês</translation>
    </message>
    <message>
        <location filename="../params.py" line="132"/>
        <source>Occitan</source>
        <translation>Occitano</translation>
    </message>
    <message>
        <location filename="../params.py" line="133"/>
        <source>Punjabi</source>
        <translation>Punjabi</translation>
    </message>
    <message>
        <location filename="../params.py" line="134"/>
        <source>Polish</source>
        <translation>Polonês</translation>
    </message>
    <message>
        <location filename="../params.py" line="135"/>
        <source>Pashto</source>
        <translation>Pachto</translation>
    </message>
    <message>
        <location filename="../params.py" line="136"/>
        <source>Portuguese</source>
        <translation>Português</translation>
    </message>
    <message>
        <location filename="../params.py" line="137"/>
        <source>Romanian</source>
        <translation>Romeno</translation>
    </message>
    <message>
        <location filename="../params.py" line="138"/>
        <source>Russian</source>
        <translation>Russo</translation>
    </message>
    <message>
        <location filename="../params.py" line="139"/>
        <source>Sanskrit</source>
        <translation>Sânscrito</translation>
    </message>
    <message>
        <location filename="../params.py" line="140"/>
        <source>Sindhi</source>
        <translation>Sindi</translation>
    </message>
    <message>
        <location filename="../params.py" line="141"/>
        <source>Sinhala</source>
        <translation>Cingalês</translation>
    </message>
    <message>
        <location filename="../params.py" line="142"/>
        <source>Slovak</source>
        <translation>Eslovaco</translation>
    </message>
    <message>
        <location filename="../params.py" line="143"/>
        <source>Slovenian</source>
        <translation>Esloveno</translation>
    </message>
    <message>
        <location filename="../params.py" line="144"/>
        <source>Shona</source>
        <translation>Xona</translation>
    </message>
    <message>
        <location filename="../params.py" line="145"/>
        <source>Somali</source>
        <translation>Somali</translation>
    </message>
    <message>
        <location filename="../params.py" line="146"/>
        <source>Albanian</source>
        <translation>Albanês</translation>
    </message>
    <message>
        <location filename="../params.py" line="147"/>
        <source>Serbian</source>
        <translation>Sérvio</translation>
    </message>
    <message>
        <location filename="../params.py" line="148"/>
        <source>Sundanese</source>
        <translation>Sundanês</translation>
    </message>
    <message>
        <location filename="../params.py" line="149"/>
        <source>Swedish</source>
        <translation>Sueco</translation>
    </message>
    <message>
        <location filename="../params.py" line="150"/>
        <source>Swahili</source>
        <translation>Suaíli</translation>
    </message>
    <message>
        <location filename="../params.py" line="151"/>
        <source>Tamil</source>
        <translation>Tâmil</translation>
    </message>
    <message>
        <location filename="../params.py" line="152"/>
        <source>Telugu</source>
        <translation>Telugo</translation>
    </message>
    <message>
        <location filename="../params.py" line="153"/>
        <source>Tajik</source>
        <translation>Tadjique</translation>
    </message>
    <message>
        <location filename="../params.py" line="154"/>
        <source>Thai</source>
        <translation>Tailandês</translation>
    </message>
    <message>
        <location filename="../params.py" line="155"/>
        <source>Turkmen</source>
        <translation>Turcomeno</translation>
    </message>
    <message>
        <location filename="../params.py" line="156"/>
        <source>Tagalog</source>
        <translation>Tagalo</translation>
    </message>
    <message>
        <location filename="../params.py" line="157"/>
        <source>Turkish</source>
        <translation>Turco</translation>
    </message>
    <message>
        <location filename="../params.py" line="158"/>
        <source>Tatar</source>
        <translation>Tártaro</translation>
    </message>
    <message>
        <location filename="../params.py" line="159"/>
        <source>Ukrainian</source>
        <translation>Ucraniano</translation>
    </message>
    <message>
        <location filename="../params.py" line="160"/>
        <source>Urdu</source>
        <translation>Urdu</translation>
    </message>
    <message>
        <location filename="../params.py" line="161"/>
        <source>Uzbek</source>
        <translation>Uzbeque</translation>
    </message>
    <message>
        <location filename="../params.py" line="162"/>
        <source>Vietnamese</source>
        <translation>Vietnamita</translation>
    </message>
    <message>
        <location filename="../params.py" line="163"/>
        <source>Yiddish</source>
        <translation>Iídiche</translation>
    </message>
    <message>
        <location filename="../params.py" line="164"/>
        <source>Yoruba</source>
        <translation>Iorubá</translation>
    </message>
    <message>
        <location filename="../params.py" line="165"/>
        <source>Cantonese</source>
        <translation>Cantonês</translation>
    </message>
    <message>
        <location filename="../params.py" line="166"/>
        <source>Chinese</source>
        <translation>Chinês</translation>
    </message>
</context>
<context>
    <name>LivePanel</name>
    <message>
        <location filename="../task_tab.py" line="2491"/>
        <location filename="../task_tab.py" line="2518"/>
        <source>● Start recording</source>
        <translation>● Iniciar gravação</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2499"/>
        <location filename="../task_tab.py" line="2526"/>
        <source>Live transcript will appear here once recording starts…</source>
        <translation>A transcrição em tempo real vai aparecer aqui assim que a gravação começar…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2518"/>
        <source>■ Stop recording</source>
        <translation>■ Parar gravação</translation>
    </message>
</context>
<context>
    <name>LiveTranscriptionWindow</name>
    <message>
        <location filename="../task_tab.py" line="1825"/>
        <location filename="../task_tab.py" line="1939"/>
        <source>Scribby — Live transcription</source>
        <translation>Scribby — Transcrição em tempo real</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1834"/>
        <location filename="../task_tab.py" line="1940"/>
        <source>Live</source>
        <translation>Em tempo real</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1834"/>
        <location filename="../task_tab.py" line="1940"/>
        <source>Summary</source>
        <translation>Resumo</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1852"/>
        <location filename="../task_tab.py" line="1943"/>
        <source>Search live transcript…</source>
        <translation>Pesquisar na transcrição…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1881"/>
        <location filename="../task_tab.py" line="1944"/>
        <source>Generate summary</source>
        <translation>Gerar resumo</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2034"/>
        <source>Generating summary…</source>
        <translation>Gerando resumo…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2036"/>
        <source>(empty summary)</source>
        <translation>(resumo vazio)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2038"/>
        <source>Summary failed: {error}</source>
        <translation>Não foi possível gerar o resumo: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="2075"/>
        <source>%n match(es)</source>
        <translation>
            <numerusform>%n correspondência</numerusform>
            <numerusform>%n correspondências</numerusform>
        </translation>
    </message>
</context>
<context>
    <name>MainWindow</name>
    <message>
        <location filename="../main.py" line="491"/>
        <source>Stop recording?</source>
        <translation>Parar a gravação?</translation>
    </message>
    <message numerus="yes">
        <location filename="../main.py" line="493"/>
        <source>Scribby is still recording from your microphone. Closing Scribby stops the recording. What was recorded so far is not transcribed: it stays in the temp folder and is deleted automatically after %n hour(s).

Stop recording and close Scribby?</source>
        <translation>
            <numerusform>O Scribby ainda está gravando do seu microfone. Fechar o Scribby interrompe a gravação. O que foi gravado até agora não é transcrito: fica na pasta temporária e é excluído automaticamente após %n hora.

Parar a gravação e fechar o Scribby?</numerusform>
            <numerusform>O Scribby ainda está gravando do seu microfone. Fechar o Scribby interrompe a gravação. O que foi gravado até agora não é transcrito: fica na pasta temporária e é excluído automaticamente após %n horas.

Parar a gravação e fechar o Scribby?</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../main.py" line="507"/>
        <source>Transcription running</source>
        <translation>Transcrição em andamento</translation>
    </message>
    <message>
        <location filename="../main.py" line="508"/>
        <source>Transcription is still running. Stop it and close?</source>
        <translation>A transcrição ainda está em andamento. Parar e fechar?</translation>
    </message>
    <message>
        <location filename="../main.py" line="518"/>
        <source>Summary running</source>
        <translation>Resumo em andamento</translation>
    </message>
    <message>
        <location filename="../main.py" line="520"/>
        <source>Summary generation is still running. Stop it and close?

It may take a few seconds to actually stop -- a single in-progress generation step can&apos;t be interrupted instantly (see SummarizeWorker.stop()).</source>
        <translation>A geração do resumo ainda está em andamento. Parar e fechar?

Parar de fato pode levar alguns segundos — uma etapa de geração já em andamento não pode ser interrompida instantaneamente (veja SummarizeWorker.stop()).</translation>
    </message>
</context>
<context>
    <name>PIIPatternEditDialog</name>
    <message>
        <location filename="../settings_tab.py" line="617"/>
        <source>Edit PII pattern</source>
        <translation>Editar padrão de PII</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="617"/>
        <source>New PII pattern</source>
        <translation>Novo padrão de PII</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="627"/>
        <source>Label</source>
        <translation>Rótulo</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="632"/>
        <source>Pattern (regular expression)</source>
        <translation>Padrão (expressão regular)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="646"/>
        <source>Cancel</source>
        <translation>Cancelar</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="650"/>
        <source>Save</source>
        <translation>Salvar</translation>
    </message>
</context>
<context>
    <name>PIIPatterns</name>
    <message>
        <location filename="../pii_patterns.py" line="172"/>
        <location filename="../pii_patterns.py" line="205"/>
        <source>Label and pattern can&apos;t be empty.</source>
        <extracomment>Shown in the custom PII pattern edit dialog when Save is pressed with an empty label or an empty pattern.</extracomment>
        <translation>O rótulo e o padrão não podem estar vazios.</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="178"/>
        <location filename="../pii_patterns.py" line="211"/>
        <source>Not a valid regular expression: {error}</source>
        <extracomment>Custom PII pattern edit dialog. {error} is Python&apos;s own (English) regex error, e.g. &quot;missing ), unterminated subpattern at position 3&quot;.</extracomment>
        <translation>Expressão regular inválida: {error}</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="182"/>
        <location filename="../pii_patterns.py" line="215"/>
        <source>This pattern contains a repeated group that is itself repeated internally (e.g. &quot;(x+)+&quot;), a shape known to cause catastrophic slowdown on certain input. Rewrite it without nesting a quantifier inside a repeated group.</source>
        <extracomment>Custom PII pattern edit dialog. &quot;(x+)+&quot; is regex syntax: keep it as is.</extracomment>
        <translation>Este padrão contém um grupo repetido que é, ele mesmo, repetido internamente (por exemplo, &quot;(x+)+&quot;), uma forma conhecida por causar lentidão catastrófica em determinadas entradas. Reescreva-o sem aninhar um quantificador dentro de um grupo repetido.</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="192"/>
        <location filename="../pii_patterns.py" line="230"/>
        <source>A pattern labeled &quot;{label}&quot; already exists.</source>
        <extracomment>Custom PII pattern edit dialog. {label} is the label the user typed.</extracomment>
        <translation>Já existe um padrão com o rótulo &quot;{label}&quot;.</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="225"/>
        <source>Pattern &quot;{pattern_id}&quot; no longer exists.</source>
        <extracomment>Custom PII pattern edit dialog: the pattern was deleted (e.g. in another Scribby window) while it was being edited. {pattern_id} is its file id.</extracomment>
        <translation>O padrão &quot;{pattern_id}&quot; não existe mais.</translation>
    </message>
</context>
<context>
    <name>RedactionWorker</name>
    <message>
        <location filename="../workers.py" line="1183"/>
        <source>Failed to start redaction: {error}</source>
        <extracomment>Quoted in the &quot;Couldn&apos;t export redacted transcript&quot; dialog. {error} is the operating system&apos;s error text.</extracomment>
        <translation>Não foi possível iniciar o mascaramento: {error}</translation>
    </message>
    <message>
        <location filename="../workers.py" line="1200"/>
        <source>exit code {code}</source>
        <extracomment>Quoted in the &quot;Couldn&apos;t export redacted transcript&quot; dialog when the redaction helper process failed without saying why. {code} is its numeric exit code.</extracomment>
        <translation>código de saída {code}</translation>
    </message>
</context>
<context>
    <name>RenameSpeakersDialog</name>
    <message>
        <location filename="../task_tab.py" line="2159"/>
        <source>Rename speakers</source>
        <translation>Renomear falantes</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2180"/>
        <source>No transcript result available to rename speakers in — run a transcription first (or check that its _result.json file still exists).</source>
        <translation>Nenhum resultado de transcrição disponível para renomear falantes — execute uma transcrição primeiro (ou verifique se o arquivo _result.json ainda existe).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2198"/>
        <location filename="../task_tab.py" line="2295"/>
        <source>Cancel</source>
        <translation>Cancelar</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2202"/>
        <source>Save</source>
        <translation>Salvar</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2249"/>
        <source>{speaker} →</source>
        <translation>{speaker} →</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2265"/>
        <source>Suggested match: was &quot;{speaker}&quot; — {confidence:.0f}% confidence</source>
        <translation>Correspondência sugerida: era &quot;{speaker}&quot; — {confidence:.0f}% de confiança</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2275"/>
        <source>Save this voice as a profile</source>
        <translation>Salvar esta voz como perfil</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2286"/>
        <source>Replace voice profile?</source>
        <translation>Substituir o perfil de voz?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2292"/>
        <source>The voice profile &quot;{name}&quot; holds only one voiceprint. Replace it with the voice of {speaker}?</source>
        <extracomment>Asked when a profile with this name exists, or when two speakers in the dialog are being saved under one name.</extracomment>
        <translation>O perfil de voz &quot;{name}&quot; guarda apenas uma impressão vocal. Substituí-la pela voz de {speaker}?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2294"/>
        <source>Replace</source>
        <translation>Substituir</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2341"/>
        <source>Couldn&apos;t save renamed speakers</source>
        <translation>Não foi possível salvar os falantes renomeados</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2343"/>
        <source>Renaming failed while writing to disk: {error}

Check that the output files aren&apos;t open in another program and the destination is writable, then try again.</source>
        <translation>Falha ao gravar a renomeação no disco: {error}

Verifique se os arquivos de saída não estão abertos em outro programa e se o destino permite gravação, depois tente novamente.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2319"/>
        <location filename="../task_tab.py" line="2376"/>
        <location filename="../task_tab.py" line="2389"/>
        <source>Couldn&apos;t save voice profile</source>
        <translation>Não foi possível salvar o perfil de voz</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2391"/>
        <source>Saving this voice profile failed while writing to disk: {error}

This can happen if another Scribby window saved a profile with the same name at the same moment. Try again.</source>
        <translation>Falha ao salvar este perfil de voz no disco: {error}

Isso pode acontecer se outra janela do Scribby salvou um perfil com o mesmo nome no mesmo momento. Tente novamente.</translation>
    </message>
</context>
<context>
    <name>SettingsDialog</name>
    <message>
        <location filename="../main.py" line="209"/>
        <location filename="../main.py" line="212"/>
        <source>Settings</source>
        <translation>Configurações</translation>
    </message>
</context>
<context>
    <name>SettingsTab</name>
    <message>
        <location filename="../settings_tab.py" line="802"/>
        <source>Computation precision, trading quality for speed/memory. int8 = most economical, noticeable quality loss. int8_float16 = economical, minimal quality loss (usual GPU choice). float16 = more accurate, more VRAM. float32 = max accuracy, very memory-hungry. On CPU only int8 makes sense.</source>
        <translation>Precisão de cálculo, uma troca entre qualidade e velocidade/memória. int8 = mais econômico, perda de qualidade perceptível. int8_float16 = econômico, perda de qualidade mínima (escolha usual em GPU). float16 = mais preciso, mais VRAM. float32 = precisão máxima, muito exigente em memória. Na CPU, só faz sentido usar int8.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="809"/>
        <source>How many transcription candidates the model considers before picking the best one. 1 = fast but more errors. 5 = default, good balance. 8-10 = slightly more accurate but noticeably slower.</source>
        <translation>Quantos candidatos de transcrição o modelo considera antes de escolher o melhor. 1 = rápido, porém com mais erros. 5 = valor padrão, bom equilíbrio. 8-10 = um pouco mais preciso, porém sensivelmente mais lento.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="814"/>
        <source>Language spoken in the recording. Specifying it is more accurate than auto. auto = model detects it itself, useful when unknown in advance, but can be less accurate on mixed speech. Type to search the full list (faster-whisper&apos;s ~100 supported languages).</source>
        <translation>Idioma falado na gravação. Especificá-lo é mais preciso do que auto. auto = o modelo detecta sozinho, útil quando o idioma não é conhecido de antemão, mas pode ser menos preciso em fala mista. Digite para pesquisar na lista completa (os ~100 idiomas suportados pelo faster-whisper).</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="828"/>
        <source>Where to run computation. cuda = NVIDIA GPU, several times faster. cpu = works everywhere but slowly. If cuda is unavailable, no suitable GPU was found or drivers/libraries are misconfigured.</source>
        <translation>Onde executar o cálculo. cuda = GPU NVIDIA, várias vezes mais rápido. cpu = funciona em qualquer lugar, mas devagar. Se cuda estiver indisponível, nenhuma GPU adequada foi encontrada ou os drivers/bibliotecas estão mal configurados.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="834"/>
        <source>Cuts out silent stretches before recognition. Speeds up processing and removes hallucinated text during pauses. Usually best left on.</source>
        <translation>Remove trechos silenciosos antes do reconhecimento. Acelera o processamento e evita texto alucinado durante as pausas. Geralmente é melhor deixar ativado.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="839"/>
        <source>Use when the recording has speech in two languages: Scribby picks one of the two for each speech segment. Set the main language in &apos;Language&apos; (not auto). Needs the VAD filter (kept on automatically) and is slower, about 1.4x on large-v3, more on smaller models. Live mode uses only the main language.</source>
        <translation>Use quando a gravação tiver fala em dois idiomas: o Scribby escolhe um dos dois para cada trecho de fala. Defina o idioma principal em &quot;Idioma&quot; (não em detecção automática). Requer o filtro VAD (mantido ativado automaticamente) e é mais lento: cerca de 1,4 vez no large-v3, mais em modelos menores. O modo em tempo real usa apenas o idioma principal.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="846"/>
        <source>Translates the speech to English text instead of transcribing it in its original language (faster-whisper&apos;s own task=translate, not a separate translation pass). Output filenames get an &apos;_en&apos; suffix, so a translated run never overwrites a plain transcription of the same file.</source>
        <translation>Traduz a fala para texto em inglês em vez de transcrevê-la no idioma original (o próprio modo task=translate do faster-whisper, não uma etapa de tradução separada). Os nomes dos arquivos de saída recebem o sufixo &quot;_en&quot;, então uma execução traduzida nunca sobrescreve uma transcrição simples do mesmo arquivo.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="853"/>
        <source>After a run, suggests renaming a detected speaker to a name you&apos;ve previously confirmed (e.g. &apos;Speaker 1&apos; -&gt; &apos;Nikolai&apos;), based on voice similarity -- never automatic, always a suggestion you confirm in the Rename speakers dialog. When on, the app computes and can save a voice profile for EVERY speaker in a recording you confirm, not just your own voice -- other participants may not know this is happening. Getting their consent is your responsibility, the same way it already is for recording the conversation at all. Off by default. Saved profiles are listed below and can be deleted at any time, including after turning this off.</source>
        <translation>Após uma execução, sugere renomear um falante detectado para um nome que você já confirmou antes (por exemplo, &quot;Speaker 1&quot; -&gt; &quot;Nikolai&quot;), com base na semelhança de voz — nunca automático, sempre uma sugestão que você confirma na caixa de diálogo Renomear falantes. Quando ativado, o app calcula e pode salvar um perfil de voz para CADA falante de uma gravação que você confirmar, não só a sua própria voz — os demais participantes podem não saber que isso está acontecendo. Obter o consentimento deles é responsabilidade sua, assim como já é para gravar a conversa em si. Desativado por padrão. Os perfis salvos são listados abaixo e podem ser excluídos a qualquer momento, inclusive depois de desativar este recurso.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="879"/>
        <source>After transcription finishes, also generate a text summary using a local LLM (llama.cpp). Runs after speech recognition/diarization are done and their GPU memory is freed, so it doesn&apos;t compete with them for VRAM. Needs a one-time model download (see &apos;Summary model&apos; below for sizes).</source>
        <translation>Depois que a transcrição terminar, também gera um resumo em texto usando um LLM local (llama.cpp). É executado depois que o reconhecimento de voz/a separação de falantes terminam e liberam sua memória de GPU, então não compete com eles pela VRAM. Requer um download de modelo único (veja &quot;Modelo de resumo&quot; abaixo para os tamanhos).</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="892"/>
        <source>Which local LLM to use for the summary. Hover an item in the list for what it&apos;s best for.</source>
        <translation>Qual LLM local usar para o resumo. Passe o cursor sobre um item da lista para ver para que ele é mais indicado.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="898"/>
        <source>The section structure the summary is written to (Overview, Key topics, Decisions, ...). &apos;Add template...&apos; lets you use your own structure from a .md file; &apos;Export&apos; saves the selected template&apos;s markdown so you can inspect or edit it.</source>
        <translation>A estrutura de seções em que o resumo é escrito (Overview, Key topics, Decisions, ...). &quot;Adicionar template...&quot; permite usar sua própria estrutura a partir de um arquivo .md; &quot;Exportar&quot; salva o markdown do template selecionado para que você possa inspecioná-lo ou editá-lo.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="920"/>
        <location filename="../settings_tab.py" line="3025"/>
        <source>Settings</source>
        <translation>Configurações</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="928"/>
        <location filename="../settings_tab.py" line="963"/>
        <location filename="../settings_tab.py" line="3027"/>
        <location filename="../settings_tab.py" line="3032"/>
        <source>Recognition</source>
        <translation>Reconhecimento</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="928"/>
        <location filename="../settings_tab.py" line="3027"/>
        <source>Privacy</source>
        <translation>Privacidade</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="929"/>
        <location filename="../settings_tab.py" line="1290"/>
        <location filename="../settings_tab.py" line="3028"/>
        <location filename="../settings_tab.py" line="3098"/>
        <source>Summarization</source>
        <translation>Geração de resumo</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="929"/>
        <location filename="../settings_tab.py" line="3028"/>
        <source>General</source>
        <translation>Geral</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="975"/>
        <location filename="../settings_tab.py" line="3033"/>
        <source>Engine</source>
        <extracomment>Settings -&gt; Recognition: the choice between Whisper, GigaAM and Parakeet.</extracomment>
        <translation>Mecanismo</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="990"/>
        <location filename="../settings_tab.py" line="3036"/>
        <source>Model</source>
        <translation>Modelo</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="992"/>
        <location filename="../settings_tab.py" line="3038"/>
        <source>Precision</source>
        <translation>Precisão</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="999"/>
        <location filename="../settings_tab.py" line="3040"/>
        <source>Beam size</source>
        <translation>Tamanho do feixe (beam size)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1059"/>
        <location filename="../settings_tab.py" line="3044"/>
        <source>Language</source>
        <translation>Idioma</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1070"/>
        <location filename="../settings_tab.py" line="3046"/>
        <source>Second language</source>
        <translation>Segundo idioma</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1071"/>
        <location filename="../settings_tab.py" line="3047"/>
        <source>The recording has speech in two languages</source>
        <translation>A gravação tem fala em dois idiomas</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1075"/>
        <location filename="../settings_tab.py" line="3049"/>
        <source>Other language</source>
        <translation>Outro idioma</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1085"/>
        <location filename="../settings_tab.py" line="3053"/>
        <source>Translate to English</source>
        <translation>Traduzir para o inglês</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1086"/>
        <location filename="../settings_tab.py" line="3054"/>
        <source>Output text in English instead of the spoken language</source>
        <translation>Gerar o texto em inglês em vez do idioma falado</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1093"/>
        <location filename="../settings_tab.py" line="3056"/>
        <source>Terms glossary</source>
        <translation>Glossário de termos</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1097"/>
        <source>GPU (cuda)</source>
        <translation>GPU (cuda)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1097"/>
        <location filename="../settings_tab.py" line="1545"/>
        <location filename="../settings_tab.py" line="3129"/>
        <source>CPU</source>
        <translation>CPU</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1099"/>
        <location filename="../settings_tab.py" line="3058"/>
        <source>Device</source>
        <translation>Dispositivo</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1106"/>
        <location filename="../settings_tab.py" line="3061"/>
        <source>VAD filter</source>
        <translation>Filtro VAD</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1106"/>
        <location filename="../settings_tab.py" line="3062"/>
        <source>Skip stretches without speech</source>
        <translation>Ignorar trechos sem fala</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1113"/>
        <location filename="../settings_tab.py" line="3064"/>
        <source>Reset to recommended</source>
        <translation>Restaurar para os valores recomendados</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1121"/>
        <location filename="../settings_tab.py" line="1695"/>
        <location filename="../settings_tab.py" line="3066"/>
        <source>Terminology presets</source>
        <translation>Predefinições de terminologia</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1137"/>
        <location filename="../settings_tab.py" line="1268"/>
        <location filename="../settings_tab.py" line="3067"/>
        <location filename="../settings_tab.py" line="3094"/>
        <source>New…</source>
        <translation>Novo…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1140"/>
        <location filename="../settings_tab.py" line="1271"/>
        <location filename="../settings_tab.py" line="3068"/>
        <location filename="../settings_tab.py" line="3095"/>
        <source>Edit…</source>
        <translation>Editar…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1143"/>
        <location filename="../settings_tab.py" line="1211"/>
        <location filename="../settings_tab.py" line="1274"/>
        <location filename="../settings_tab.py" line="3069"/>
        <location filename="../settings_tab.py" line="3084"/>
        <location filename="../settings_tab.py" line="3096"/>
        <source>Delete</source>
        <translation>Excluir</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1165"/>
        <location filename="../settings_tab.py" line="1696"/>
        <location filename="../settings_tab.py" line="3072"/>
        <source>Voice identification</source>
        <translation>Identificação de voz</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1176"/>
        <location filename="../settings_tab.py" line="3073"/>
        <source>Recognize speakers across recordings</source>
        <translation>Reconhecer falantes entre gravações</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1177"/>
        <location filename="../settings_tab.py" line="3074"/>
        <source>Saves a voice profile for everyone in the recording, not just you</source>
        <translation>Salva um perfil de voz de todos os participantes da gravação, não só o seu</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1208"/>
        <location filename="../settings_tab.py" line="3083"/>
        <source>Rename…</source>
        <translation>Renomear…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1233"/>
        <location filename="../settings_tab.py" line="1697"/>
        <location filename="../settings_tab.py" line="3087"/>
        <source>PII masking</source>
        <translation>Mascaramento de dados pessoais</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1244"/>
        <location filename="../settings_tab.py" line="3088"/>
        <source>Mask PII in redacted export</source>
        <translation>Mascarar dados pessoais na exportação com dados mascarados</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1245"/>
        <location filename="../settings_tab.py" line="3089"/>
        <source>Phone/email/card/ID numbers -- built-in patterns plus your own</source>
        <translation>Números de telefone/e-mail/cartão/documento — padrões nativos mais os seus próprios</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1255"/>
        <location filename="../settings_tab.py" line="3092"/>
        <source>Custom patterns (e.g. case numbers, patient IDs) applied in addition to the built-in detectors above.</source>
        <translation>Padrões personalizados (por exemplo, números de processo, IDs de paciente) aplicados além dos detectores nativos acima.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1301"/>
        <location filename="../settings_tab.py" line="3099"/>
        <location filename="../task_tab.py" line="1576"/>
        <source>Generate summary</source>
        <translation>Gerar resumo</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1302"/>
        <location filename="../settings_tab.py" line="3100"/>
        <source>Local LLM, runs after transcription</source>
        <translation>LLM local, executa depois da transcrição</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1349"/>
        <location filename="../settings_tab.py" line="3102"/>
        <source>Summary model</source>
        <translation>Modelo de resumo</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1350"/>
        <location filename="../settings_tab.py" line="2261"/>
        <source>Picked automatically for this PC</source>
        <translation>Escolhido automaticamente para este computador</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1392"/>
        <location filename="../settings_tab.py" line="3107"/>
        <source>Add template…</source>
        <translation>Adicionar template…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1395"/>
        <location filename="../settings_tab.py" line="3108"/>
        <source>Export</source>
        <translation>Exportar</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1381"/>
        <location filename="../settings_tab.py" line="3105"/>
        <source>Summary template</source>
        <translation>Template de resumo</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="820"/>
        <source>Hints the model about expected terminology, so English terms don&apos;t turn into phonetic mush. none = no hint. In a file, the hint affects only the first 30 seconds of speech, unless &apos;Language&apos; is Chinese or Auto-detect and no &apos;Second language&apos; is set. Also used by summarization (see &apos;Summary model&apos; below) if enabled, so the summary doesn&apos;t mangle the same terms.</source>
        <translation>Dá ao modelo uma dica sobre a terminologia esperada, para que os termos em inglês não virem uma papa fonética. none = sem dica. Em um arquivo, a dica afeta só os primeiros 30 segundos de fala, a menos que &quot;Idioma&quot; esteja em &quot;Chinês&quot; ou &quot;Detecção automática&quot; e nenhum &quot;Segundo idioma&quot; esteja definido. Também usado na geração de resumo (veja &quot;Modelo de resumo&quot; abaixo), se ativada, para que o resumo não distorça os mesmos termos.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="866"/>
        <source>Regex-only first pass over common, well-structured PII shapes -- phone numbers, email addresses, credit/debit card numbers, and SSN/passport-shaped national IDs -- plus any custom patterns you add below. This is a best-effort detector, not a guarantee: it can both miss real PII in an unusual format and flag ordinary numbers (a date, a case number) that happen to look like one of these shapes -- always review a redacted export before sharing it. When on, a new &apos;Export redacted&apos; button appears next to the other export buttons; it never changes the existing TXT/SRT/VTT/DOCX/PDF exports, which always stay the full, unredacted transcript.</source>
        <translation>Primeira passagem baseada apenas em expressões regulares sobre formatos comuns e bem estruturados de dados pessoais — números de telefone, endereços de e-mail, números de cartão de crédito/débito e documentos de identidade no formato SSN/passaporte — além de quaisquer padrões personalizados que você adicionar abaixo. Este é um detector de melhor esforço, não uma garantia: ele pode tanto deixar passar dados pessoais reais em um formato incomum quanto marcar números comuns (uma data, um número de processo) que por acaso se pareçam com um desses formatos — sempre revise uma exportação com dados mascarados antes de compartilhá-la. Quando ativado, um novo botão &quot;Exportar com dados mascarados&quot; aparece ao lado dos outros botões de exportação; ele nunca altera as exportações existentes em TXT/SRT/VTT/DOCX/PDF, que sempre permanecem como a transcrição completa, sem mascaramento.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="907"/>
        <source>Use only models that are already downloaded. Scribby will not contact Hugging Face or GitHub: no downloads, no online integrity checks and no update check. A model that isn&apos;t downloaded yet stops the run with an error until you turn this off.</source>
        <extracomment>Tooltip of Settings -&gt; General -&gt; &quot;Offline mode&quot;. Hugging Face is the model hosting site, GitHub hosts Scribby&apos;s releases (the update check); keep both names as is.</extracomment>
        <translation>Usa apenas os modelos que já foram baixados. O Scribby não entrará em contato com o Hugging Face nem com o GitHub: sem downloads, sem verificações de integridade pela internet e sem verificação de atualizações. Um modelo que ainda não foi baixado interrompe a execução com um erro até você desativar esta opção.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1191"/>
        <location filename="../settings_tab.py" line="3077"/>
        <source>Saved voice profiles. These identify real people. Deleting a profile also removes that voice from the _speakers.json file it was saved from (if Scribby recorded that file). Other _speakers.json files next to your transcripts keep every speaker&apos;s voice until you delete them -- turning this feature off doesn&apos;t delete them.</source>
        <translation>Perfis de voz salvos. Eles identificam pessoas reais. Ao excluir um perfil, essa voz também é removida do arquivo _speakers.json a partir do qual ele foi salvo (se o Scribby registrou o caminho desse arquivo). Os demais arquivos _speakers.json ao lado das suas transcrições mantêm a voz de cada falante até que você exclua esses arquivos — desativar este recurso não os exclui.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1414"/>
        <location filename="../settings_tab.py" line="1424"/>
        <location filename="../settings_tab.py" line="3110"/>
        <location filename="../settings_tab.py" line="3111"/>
        <source>Appearance</source>
        <translation>Aparência</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1434"/>
        <location filename="../settings_tab.py" line="3112"/>
        <source>Interface language</source>
        <translation>Idioma da interface</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1448"/>
        <location filename="../settings_tab.py" line="3114"/>
        <source>Network</source>
        <extracomment>Settings -&gt; General section header (the Offline mode switch).</extracomment>
        <translation>Rede</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1458"/>
        <location filename="../settings_tab.py" line="3115"/>
        <source>Offline mode</source>
        <translation>Modo off-line</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1460"/>
        <location filename="../settings_tab.py" line="3116"/>
        <source>Use only downloaded models, never go online</source>
        <extracomment>Caption under the &quot;Offline mode&quot; switch.</extracomment>
        <translation>Usar apenas modelos baixados, sem nunca se conectar à internet</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1479"/>
        <location filename="../settings_tab.py" line="3119"/>
        <source>Updates</source>
        <extracomment>Settings -&gt; General section header: the installed version and the check for a newer Scribby release.</extracomment>
        <translation>Atualizações</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1489"/>
        <location filename="../settings_tab.py" line="3121"/>
        <source>Check for updates</source>
        <extracomment>Settings -&gt; General -&gt; Updates button: asks GitHub whether a newer Scribby release exists.</extracomment>
        <translation>Verificar atualizações</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1512"/>
        <location filename="../settings_tab.py" line="3122"/>
        <source>Open release page</source>
        <extracomment>Settings -&gt; General -&gt; Updates link shown with a newer version: opens the Scribby releases page on GitHub in the browser.</extracomment>
        <translation>Abrir página da versão</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1523"/>
        <location filename="../settings_tab.py" line="3123"/>
        <source>Check every week</source>
        <extracomment>Settings -&gt; General -&gt; Updates switch: the automatic check.</extracomment>
        <translation>Verificar toda semana</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1525"/>
        <location filename="../settings_tab.py" line="3124"/>
        <source>When Scribby starts, at most once a week. Never in Offline mode.</source>
        <extracomment>Caption under &quot;Check every week&quot;.</extracomment>
        <translation>Ao iniciar o Scribby, no máximo uma vez por semana. Nunca no modo off-line.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1535"/>
        <location filename="../settings_tab.py" line="3127"/>
        <source>System</source>
        <translation>Sistema</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1535"/>
        <location filename="../settings_tab.py" line="3128"/>
        <source>Rescan</source>
        <translation>Reescanear</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1545"/>
        <location filename="../settings_tab.py" line="3129"/>
        <source>GPU</source>
        <translation>GPU</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1545"/>
        <location filename="../settings_tab.py" line="3129"/>
        <source>RAM</source>
        <translation>RAM</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1672"/>
        <source>Dark theme</source>
        <extracomment>Screen-reader name of the Appearance switch (&quot;checked&quot; means dark).</extracomment>
        <translation>Tema escuro</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1680"/>
        <source>Help</source>
        <extracomment>Screen-reader name of the &quot;?&quot; help buttons next to setting labels; the button&apos;s description is the help text itself.</extracomment>
        <translation>Ajuda</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1971"/>
        <source>{engine} doesn&apos;t recognize {language}, so this run uses Whisper.</source>
        <extracomment>Shown before a run, on the Task tab and in Settings. {engine} is GigaAM or Parakeet, {language} a name from the &quot;Languages&quot; context.</extracomment>
        <translation>{engine} não reconhece o idioma selecionado ({language}), por isso esta execução usa o Whisper.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1990"/>
        <source>With {engine}, Language and Precision affect only Live mode. If {engine} doesn&apos;t recognize the chosen language, Whisper is used instead.</source>
        <extracomment>Shown while GigaAM or Parakeet is selected; {engine} is its name. &quot;Language&quot; and &quot;Precision&quot; are the names of two settings on the same page; &quot;Live mode&quot; is the live microphone transcription.</extracomment>
        <translation>Com {engine}, &quot;Idioma&quot; e &quot;Precisão&quot; afetam apenas o modo em tempo real. Se {engine} não reconhecer o idioma selecionado, o Whisper será usado no lugar.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2105"/>
        <source>{engine} can&apos;t translate. Set Engine to Whisper.</source>
        <extracomment>Tooltip. &quot;Engine&quot; is the name of the choice above.</extracomment>
        <translation>{engine} não consegue traduzir. Mude &quot;Mecanismo&quot; para Whisper.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2333"/>
        <source>None</source>
        <translation>Nenhum</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2150"/>
        <source>Pick a specific Language first: two languages can&apos;t be combined with Auto-detect.</source>
        <translation>Escolha primeiro um idioma específico: não é possível combinar um segundo idioma com a detecção automática do idioma.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="794"/>
        <source>Speech recognition model size. Bigger = more accurate but slower and more memory-hungry. tiny/base = rough draft, small/medium = good balance, large-v2/large-v3 = max accuracy, needs a powerful GPU. large-v3-turbo = much faster than large-v3, but it can&apos;t translate to English and is weak on Hindi. With Language on Auto-detect, Scribby can&apos;t warn you about Hindi in advance.</source>
        <translation>Tamanho do modelo de reconhecimento de voz. Maior = mais preciso, porém mais lento e mais exigente em memória. tiny/base = rascunho, small/medium = bom equilíbrio, large-v2/large-v3 = precisão máxima, exige uma GPU potente. large-v3-turbo = muito mais rápido que o large-v3, mas não traduz para o inglês e é fraco em hindi. Com &quot;Idioma&quot; em &quot;Detecção automática&quot;, o Scribby não consegue avisar sobre o hindi com antecedência.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1979"/>
        <source>Russian and English. No terms glossary or translation.</source>
        <extracomment>Under the choice of recognition model in Settings -&gt; Recognition.</extracomment>
        <translation>Russo e inglês. Sem glossário de termos nem tradução.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1981"/>
        <source>25 European languages; no Chinese, Hindi or Arabic. No terms glossary or translation.</source>
        <translation>25 idiomas europeus; sem chinês, hindi ou árabe. Sem glossário de termos nem tradução.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1977"/>
        <source>About 100 languages.</source>
        <translation>Cerca de 100 idiomas.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1834"/>
        <source>Can&apos;t translate to English; on Hindi it can skip sentences.</source>
        <extracomment>Settings -&gt; Recognition, under &quot;Model&quot; while large-v3-turbo is selected.</extracomment>
        <translation>Não traduz para o inglês; em hindi, pode pular frases.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1839"/>
        <source>rough draft</source>
        <extracomment>Follows a model name in the &quot;Model&quot; list: &quot;tiny — rough draft · 75 MB&quot;.</extracomment>
        <translation>rascunho</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1842"/>
        <source>balanced</source>
        <extracomment>Follows a model name in the &quot;Model&quot; list: &quot;small — balanced · 484 MB&quot; (between speed and accuracy).</extracomment>
        <translation>equilibrado</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1846"/>
        <source>previous large version</source>
        <extracomment>Follows the model name &quot;large-v2&quot; in the &quot;Model&quot; list.</extracomment>
        <translation>versão anterior do large</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1848"/>
        <source>most accurate</source>
        <extracomment>Follows the model name &quot;large-v3&quot; in the &quot;Model&quot; list.</extracomment>
        <translation>o mais preciso</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1850"/>
        <source>fast, no translation, weak on Hindi</source>
        <extracomment>Follows the model name &quot;large-v3-turbo&quot; in the &quot;Model&quot; list. Keep it short.</extracomment>
        <translation>rápido, sem tradução, fraco em hindi</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1856"/>
        <source>{mb} MB</source>
        <extracomment>Download size of a model, e.g. &quot;484 MB&quot;.</extracomment>
        <translation>{mb} MB</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1864"/>
        <source>downloaded</source>
        <extracomment>Last part of an item in the &quot;Model&quot; list: this model is already on this computer.</extracomment>
        <translation>baixado</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1872"/>
        <source>Economy (int8)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>Econômica (int8)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1874"/>
        <source>Balanced (int8_float16)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>Equilibrada (int8_float16)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1876"/>
        <source>High (float16)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>Alta (float16)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1878"/>
        <source>Maximum (float32)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>Máxima (float32)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1888"/>
        <source>won&apos;t fit (~{gb} GB)</source>
        <extracomment>Settings -&gt; Recognition: why a model or a precision can&apos;t be picked, e.g. &quot;won&apos;t fit (~4.1 GB)&quot;. {gb} is the video memory it needs, or the RAM on the CPU.</extracomment>
        <translation>não cabe (~{gb} GB)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1937"/>
        <source>Not supported on CPU.</source>
        <translation>Não é compatível com CPU.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2006"/>
        <location filename="../settings_tab.py" line="2142"/>
        <source>{engine} doesn&apos;t use this setting.</source>
        <extracomment>Tooltip of a turned-off setting. {engine} is GigaAM or Parakeet.</extracomment>
        <translation>{engine} não usa esta configuração.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2019"/>
        <source>{engine} doesn&apos;t use the glossary. Summaries still do.</source>
        <translation>{engine} não usa o glossário. Os resumos continuam usando.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2108"/>
        <source>The large-v3-turbo model can&apos;t translate. Pick another model, for example large-v3.</source>
        <translation>O modelo large-v3-turbo não consegue traduzir. Escolha outro modelo, por exemplo, large-v3.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2146"/>
        <source>Always on with {engine}.</source>
        <extracomment>Tooltip of the VAD filter switch. {engine} is GigaAM or Parakeet.</extracomment>
        <translation>Sempre ativado com {engine}.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2152"/>
        <source>A second language spoken in the recording. VAD filter stays on.</source>
        <translation>Um segundo idioma falado na gravação. O filtro VAD permanece ativado.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2156"/>
        <source>Always on while a second language is set.</source>
        <translation>Sempre ativado enquanto um segundo idioma estiver definido.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2265"/>
        <source>Recommended for this PC: {model}</source>
        <translation>Recomendado para este computador: {model}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2394"/>
        <source>Delete terminology preset</source>
        <translation>Excluir predefinição de terminologia</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2395"/>
        <location filename="../settings_tab.py" line="2544"/>
        <source>Delete &quot;{name}&quot;? This can&apos;t be undone.</source>
        <translation>Excluir &quot;{name}&quot;? Esta ação não pode ser desfeita.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2419"/>
        <source>{name}  ·  saved {date}</source>
        <translation>{name}  ·  salvo em {date}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2453"/>
        <source>Rename voice profile</source>
        <translation>Renomear perfil de voz</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2453"/>
        <source>Name</source>
        <translation>Nome</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2459"/>
        <source>Couldn&apos;t rename profile</source>
        <translation>Não foi possível renomear o perfil</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2470"/>
        <source>Delete voice profile</source>
        <translation>Excluir perfil de voz</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2472"/>
        <source>Delete the saved voice profile &quot;{name}&quot;? This can&apos;t be undone -- the app will no longer suggest this name for that voice in future recordings.</source>
        <translation>Excluir o perfil de voz salvo &quot;{name}&quot;? Esta ação não pode ser desfeita — o app deixará de sugerir esse nome para essa voz em gravações futuras.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2543"/>
        <source>Delete PII pattern</source>
        <translation>Excluir padrão de PII</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2602"/>
        <source>Add summary template</source>
        <translation>Adicionar template de resumo</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2602"/>
        <location filename="../settings_tab.py" line="2628"/>
        <source>Markdown files (*.md)</source>
        <translation>Arquivos Markdown (*.md)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2609"/>
        <source>Add template</source>
        <translation>Adicionar template</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2621"/>
        <location filename="../settings_tab.py" line="2639"/>
        <source>Export template</source>
        <translation>Exportar template</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2626"/>
        <source>Export summary template</source>
        <translation>Exportar template de resumo</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2639"/>
        <source>Couldn&apos;t save &apos;{path}&apos;: {error}</source>
        <translation>Não foi possível salvar &quot;{path}&quot;: {error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2672"/>
        <source>Scanning (first run, ~10s)…</source>
        <translation>Verificando (primeira execução, ~10s)…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2672"/>
        <source>Scanning…</source>
        <translation>Verificando…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2718"/>
        <source>Failed to run: {error}</source>
        <extracomment>Settings -&gt; System, the GPU row after the hardware scan could not be started. {error} is the operating system&apos;s error text.</extracomment>
        <translation>Falha ao executar: {error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2722"/>
        <source>empty output</source>
        <extracomment>Settings -&gt; System, the GPU row after the hardware scan ended without printing a result. Shown after &quot;Error: &quot;.</extracomment>
        <translation>saída vazia</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2725"/>
        <source>Error: {error}</source>
        <translation>Erro: {error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2735"/>
        <source>{gpu} · CUDA not working</source>
        <translation>{gpu} · CUDA não está funcionando</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2737"/>
        <source>No CUDA detected</source>
        <translation>Nenhuma CUDA detectada</translation>
    </message>
    <message numerus="yes">
        <location filename="../settings_tab.py" line="2742"/>
        <source>%n thread(s)</source>
        <extracomment>Settings -&gt; System, the CPU row: the number of logical processor threads.</extracomment>
        <translation>
            <numerusform>%n thread</numerusform>
            <numerusform>%n threads</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2761"/>
        <source>Installed version: {version}</source>
        <extracomment>Settings -&gt; General -&gt; Updates, first row. {version} is the installed Scribby version, digits and dots like 0.1.0.</extracomment>
        <translation>Versão instalada: {version}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2767"/>
        <source>Turn off Offline mode to check for updates.</source>
        <extracomment>Caption under the installed version while Offline mode is on (the &quot;Check for updates&quot; button is disabled then).</extracomment>
        <translation>Desative o modo off-line para verificar atualizações.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2772"/>
        <source>Asks GitHub for the latest version number. GitHub sees your IP address and that the request is from Scribby; no files or settings are sent.</source>
        <extracomment>Caption under the installed version: what the check sends. GitHub is the site that hosts Scribby, keep the name as is. Must stay literally true: the request carries the IP address (as every connection does) and a fixed &quot;Scribby&quot; User-Agent, nothing else.</extracomment>
        <translation>Pergunta ao GitHub qual é o número da versão mais recente. O GitHub vê seu endereço IP e que a solicitação vem do Scribby; nenhum arquivo ou configuração é enviado.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2780"/>
        <source>Version {version} is available.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result. {version} is the newer version, digits and dots like 0.2.0.</extracomment>
        <translation>A versão {version} está disponível.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2783"/>
        <source>You have the latest version.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: nothing newer exists.</extracomment>
        <translation>Você tem a versão mais recente.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2787"/>
        <source>No releases have been published yet.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: the project has not published any release on GitHub yet.</extracomment>
        <translation>Nenhuma versão foi publicada ainda.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2790"/>
        <source>Couldn&apos;t check for updates. Try again later.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: no network, GitHub did not answer, or the answer could not be read.</extracomment>
        <translation>Não foi possível verificar atualizações. Tente novamente mais tarde.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2823"/>
        <source>Checking for updates…</source>
        <extracomment>Settings -&gt; General -&gt; Updates, while a check the user started runs.</extracomment>
        <translation>Verificando atualizações…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1859"/>
        <location filename="../settings_tab.py" line="2732"/>
        <location filename="../settings_tab.py" line="2740"/>
        <source>{gb} GB</source>
        <extracomment>Download size of a model, e.g. &quot;1.5 GB&quot;.</extracomment>
        <translation>{gb} GB</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2747"/>
        <location filename="../settings_tab.py" line="3060"/>
        <source>CUDA not detected</source>
        <translation>CUDA não detectada</translation>
    </message>
</context>
<context>
    <name>SpeakerProfiles</name>
    <message>
        <location filename="../speaker_profiles.py" line="168"/>
        <source>Timed out waiting for another Scribby window to finish saving a voice profile. Try again.</source>
        <extracomment>Shown when saving or renaming a voice profile while another Scribby window holds the profile lock for too long.</extracomment>
        <translation>Tempo esgotado ao esperar outra janela do Scribby terminar de salvar um perfil de voz. Tente novamente.</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="346"/>
        <location filename="../speaker_profiles.py" line="382"/>
        <source>Name can&apos;t be empty.</source>
        <extracomment>Voice profile save/rename: the name field is empty.</extracomment>
        <translation>O nome não pode estar vazio.</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="388"/>
        <source>Profile &quot;{profile_id}&quot; no longer exists.</source>
        <extracomment>Renaming a voice profile that was deleted meanwhile (e.g. in another Scribby window). {profile_id} is the profile&apos;s file id.</extracomment>
        <translation>O perfil &quot;{profile_id}&quot; não existe mais.</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="356"/>
        <location filename="../speaker_profiles.py" line="395"/>
        <source>A profile named &quot;{name}&quot; already exists.</source>
        <extracomment>Renaming a voice profile. {name} is the new name the user typed.</extracomment>
        <translation>Já existe um perfil chamado &quot;{name}&quot;.</translation>
    </message>
</context>
<context>
    <name>SpeakersControl</name>
    <message>
        <location filename="../task_tab.py" line="820"/>
        <location filename="../task_tab.py" line="837"/>
        <location filename="../task_tab.py" line="851"/>
        <location filename="../task_tab.py" line="881"/>
        <source>Auto</source>
        <translation>Automático</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="820"/>
        <location filename="../task_tab.py" line="881"/>
        <source>Exact</source>
        <translation>Exato</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="820"/>
        <location filename="../task_tab.py" line="881"/>
        <source>Range</source>
        <translation>Intervalo</translation>
    </message>
</context>
<context>
    <name>Stepper</name>
    <message>
        <location filename="../task_tab.py" line="752"/>
        <source>Decrease</source>
        <extracomment>Screen-reader name of the &quot;−&quot; button of a numeric stepper (e.g. the speaker count).</extracomment>
        <translation>Diminuir</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="754"/>
        <source>Increase</source>
        <extracomment>Screen-reader name of the &quot;+&quot; button of a numeric stepper (e.g. the speaker count).</extracomment>
        <translation>Aumentar</translation>
    </message>
</context>
<context>
    <name>SummarizeErrors</name>
    <message>
        <location filename="../summary_errors.py" line="59"/>
        <source>The built-in default summary template is missing from the installation (expected at &apos;{path}&apos;).</source>
        <extracomment>The bundled summary template file is missing (a broken installation). {path} is the full path where it was expected; keep it as is.</extracomment>
        <translation>O template de resumo padrão integrado está ausente da instalação (esperado em &quot;{path}&quot;).</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="67"/>
        <source>Couldn&apos;t read summary template &apos;{template}&apos;: {error}</source>
        <extracomment>A summary template file could not be read while making a summary or exporting the template. {template} is the template&apos;s name as shown in Settings; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>Não foi possível ler o template de resumo &quot;{template}&quot;: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="75"/>
        <source>Summary template &apos;{template}&apos; is %n byte(s), over the {limit}-byte limit for a summary template.</source>
        <extracomment>A summary template in the templates folder is too large to use. %n is the file size in bytes; {template} is the template&apos;s name as shown in Settings; {limit} is the maximum size in bytes (a whole number).</extracomment>
        <translation>
            <numerusform>O template de resumo &quot;{template}&quot; tem %n byte, acima do limite para um template de resumo (limite em bytes: {limit}).</numerusform>
            <numerusform>O template de resumo &quot;{template}&quot; tem %n bytes, acima do limite para um template de resumo (limite em bytes: {limit}).</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="83"/>
        <source>Summary template &apos;{template}&apos; is empty.</source>
        <extracomment>The chosen summary template file has no text. {template} is the template&apos;s name as shown in Settings.</extracomment>
        <translation>O template de resumo &quot;{template}&quot; está vazio.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="89"/>
        <source>Unknown summary template &apos;{key}&apos;.</source>
        <extracomment>Settings -&gt; Export template: the selected template no longer exists. {key} is the template&apos;s file name without &quot;.md&quot;.</extracomment>
        <translation>Template de resumo desconhecido &quot;{key}&quot;.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="95"/>
        <source>&apos;{name}&apos; is not a .md (Markdown) file.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked is not a Markdown file. {name} is the file name. Keep &quot;.md&quot; as is.</extracomment>
        <translation>&quot;{name}&quot; não é um arquivo Markdown (.md).</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="102"/>
        <source>Couldn&apos;t read &apos;{path}&apos;: {error}</source>
        <extracomment>Settings -&gt; Add template: the file the user picked could not be read. {path} is its full path; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>Não foi possível ler &quot;{path}&quot;: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="109"/>
        <source>&apos;{name}&apos; is %n byte(s) -- summary templates are short structural instructions (section headings + brief notes), not full documents. The limit is {limit} bytes.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked is too large to be a summary template. %n is its size in bytes; {name} is the file name; {limit} is the maximum size in bytes (a whole number).</extracomment>
        <translation>
            <numerusform>&quot;{name}&quot; tem %n byte — os templates de resumo são instruções estruturais curtas (títulos de seção e breves anotações), não documentos completos. O limite, em bytes, é {limit}.</numerusform>
            <numerusform>&quot;{name}&quot; tem %n bytes — os templates de resumo são instruções estruturais curtas (títulos de seção e breves anotações), não documentos completos. O limite, em bytes, é {limit}.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="117"/>
        <source>&apos;{name}&apos; is empty.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked has no text. {name} is the file name.</extracomment>
        <translation>&quot;{name}&quot; está vazio.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="124"/>
        <source>Couldn&apos;t copy &apos;{name}&apos; into the templates folder: {error}</source>
        <extracomment>Settings -&gt; Add template: the picked file could not be copied into Scribby&apos;s own templates folder. {name} is the file name; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>Não foi possível copiar &quot;{name}&quot; para a pasta de templates: {error}</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="134"/>
        <source>The downloaded summary model file &apos;{filename}&apos; ({model}) does not match the SHA256 Hugging Face publishes for it.
  expected: {expected}
  actual:   {actual}
This means a corrupted download or a modified file in the Hugging Face cache. Delete the cached copy (for example with `hf cache delete`) and let Scribby download it again.</source>
        <extracomment>A downloaded summary model file failed its integrity check. {filename} is the model file name; {model} is the model&apos;s name as shown in Settings; {expected} and {actual} are SHA256 checksums (keep the two aligned lines and the indentation). Keep `hf cache delete` as is: it is a command.</extracomment>
        <translation>O arquivo baixado do modelo de resumo &quot;{filename}&quot; ({model}) não corresponde ao SHA256 que o Hugging Face publica para ele.
  esperado: {expected}
  obtido:   {actual}
Isso significa que o download está corrompido ou que um arquivo no cache do Hugging Face foi modificado. Exclua a cópia em cache (por exemplo, com `hf cache delete`) e deixe o Scribby baixá-la novamente.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="151"/>
        <source>Offline mode is on, and the summary model &apos;{model}&apos; ({repo}) is not downloaded yet, so no summary was made. Turn off Offline mode in Settings -&gt; General to download it (~{gb} GB) with the next summary. You can turn Offline mode back on afterwards.</source>
        <extracomment>Offline mode is on and the summary model has never been downloaded. {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {gb} is the download size in gigabytes, already formatted for your language. &quot;Offline mode&quot;, &quot;Settings&quot; and &quot;General&quot; are the names of the switch, the window and its section: use the same words as there.</extracomment>
        <translation>O modo off-line está ativado e o modelo de resumo &quot;{model}&quot; ({repo}) ainda não foi baixado, então nenhum resumo foi gerado. Desative o modo off-line em Configurações → Geral para baixá-lo (~{gb} GB) no próximo resumo. Depois, você pode reativar o modo off-line.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="162"/>
        <source>Couldn&apos;t download the summary model &apos;{model}&apos; from Hugging Face ({repo}): {error}. Check your internet connection and try again.</source>
        <extracomment>Downloading the summary model failed. {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {error} is the download library&apos;s error text (English).</extracomment>
        <translation>Não foi possível baixar o modelo de resumo &quot;{model}&quot; do Hugging Face ({repo}): {error}. Verifique sua conexão com a internet e tente novamente.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="172"/>
        <source>Couldn&apos;t download the summary model &apos;{model}&apos; from Hugging Face ({repo}) because of an unexpected error: {error}. Try again; if it happens again, please report this message.</source>
        <extracomment>Downloading the summary model failed for a reason that is NOT a connection problem (e.g. a bug). {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {error} is the error&apos;s type and text (English, keep as is).</extracomment>
        <translation>Não foi possível baixar o modelo de resumo &quot;{model}&quot; do Hugging Face ({repo}) por causa de um erro inesperado: {error}. Tente novamente; se acontecer de novo, informe esta mensagem.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="182"/>
        <source>Summaries need NVIDIA&apos;s CUDA 13 cuBLAS libraries (cublas64_13.dll and cublasLt64_13.dll), and they were not found. To fix it, run setup.ps1 again, or reinstall them from the Scribby folder with: {command} -- then restart Scribby. Alternatively, install the NVIDIA CUDA Toolkit 13.x and restart Scribby. Transcription doesn&apos;t need them and still works.</source>
        <extracomment>Summaries need NVIDIA libraries that are not installed. Keep the file names (cublas64_13.dll, cublasLt64_13.dll, setup.ps1) as is. {command} is a command line the user can copy and run: keep it as is.</extracomment>
        <translation>Os resumos precisam das bibliotecas cuBLAS do CUDA 13 da NVIDIA (cublas64_13.dll e cublasLt64_13.dll), e elas não foram encontradas. Para corrigir, execute setup.ps1 novamente ou reinstale-as a partir da pasta do Scribby com: {command} — e reinicie o Scribby. Como alternativa, instale o NVIDIA CUDA Toolkit 13.x e reinicie o Scribby. A transcrição não precisa delas e continua funcionando.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="193"/>
        <source>Couldn&apos;t start the summary runtime (llama.cpp): {error}</source>
        <extracomment>The local summary runtime (llama.cpp, keep the name) could not start. {error} is the library&apos;s error text (English).</extracomment>
        <translation>Não foi possível iniciar o runtime de resumo (llama.cpp): {error}</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="200"/>
        <source>Couldn&apos;t load the summary model on GPU or CPU: {error}. The GPU may be out of memory (close other GPU-heavy apps and try again), or the downloaded file may be corrupted (delete it from the Hugging Face cache and let it re-download).</source>
        <extracomment>The summary model could not be loaded, neither on the graphics card (GPU) nor on the processor (CPU). {error} is the library&apos;s error text (English).</extracomment>
        <translation>Não foi possível carregar o modelo de resumo nem na GPU nem na CPU: {error}. A GPU pode estar sem memória (feche outros aplicativos que usam muito a GPU e tente novamente) ou o arquivo baixado pode estar corrompido (exclua-o do cache do Hugging Face e deixe-o ser baixado de novo).</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="208"/>
        <source>Summary generation failed: {error}</source>
        <extracomment>The summary model failed while writing the summary. {error} is the library&apos;s error text (English).</extracomment>
        <translation>Erro ao gerar o resumo: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="217"/>
        <source>The transcript can&apos;t be summarized within this model&apos;s %n-token context window: the summary instructions (template and terminology) leave too little room. Try a shorter summary template or terminology preset, or free GPU memory so the model can load with its full context.</source>
        <extracomment>The summary instructions do not leave room for the transcript in the model&apos;s context window. %n is the window size in tokens (for example 4096). &quot;template&quot; and &quot;terminology preset&quot; are the summary template and the terminology preset chosen in Settings.</extracomment>
        <translation>
            <numerusform>Não é possível resumir a transcrição dentro da janela de contexto deste modelo (%n token): as instruções do resumo (template e terminologia) deixam pouco espaço. Tente um template de resumo ou uma predefinição de terminologia mais curtos, ou libere memória de GPU para que o modelo possa ser carregado com todo o seu contexto.</numerusform>
            <numerusform>Não é possível resumir a transcrição dentro da janela de contexto deste modelo (%n tokens): as instruções do resumo (template e terminologia) deixam pouco espaço. Tente um template de resumo ou uma predefinição de terminologia mais curtos, ou libere memória de GPU para que o modelo possa ser carregado com todo o seu contexto.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="225"/>
        <source>Unknown summary model &apos;{model}&apos;.</source>
        <extracomment>The summary model saved in the settings is not one Scribby knows. {model} is the saved model id (keep as is).</extracomment>
        <translation>Modelo de resumo desconhecido &quot;{model}&quot;.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="230"/>
        <source>The transcript is empty -- nothing to summarize.</source>
        <extracomment>Summary requested for a transcript with no text in it.</extracomment>
        <translation>A transcrição está vazia — não há nada para resumir.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="237"/>
        <source>Summary was generated but couldn&apos;t be saved to &apos;{path}&apos;: {error}</source>
        <extracomment>The summary was made but writing the summary file failed. {path} is the file&apos;s full path; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>O resumo foi gerado, mas não foi possível salvá-lo em &quot;{path}&quot;: {error}</translation>
    </message>
</context>
<context>
    <name>SummarizeWorker</name>
    <message>
        <location filename="../workers.py" line="972"/>
        <source>Unexpected error during summarization: {error}</source>
        <extracomment>Shown as the reason in &quot;Summary failed: {error}&quot;. {error} is the underlying (English) Python error text.</extracomment>
        <translation>Erro inesperado durante a geração do resumo: {error}</translation>
    </message>
</context>
<context>
    <name>TaskTab</name>
    <message>
        <location filename="../task_tab.py" line="2798"/>
        <location filename="../task_tab.py" line="6351"/>
        <source>Transcription</source>
        <translation>Transcrição</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2807"/>
        <location filename="../task_tab.py" line="6352"/>
        <source>Local transcription with speaker labels</source>
        <translation>Transcrição local com rótulos de falante</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2821"/>
        <location filename="../task_tab.py" line="6354"/>
        <source>Live</source>
        <translation>Em tempo real</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2832"/>
        <location filename="../task_tab.py" line="6353"/>
        <source>Settings</source>
        <translation>Configurações</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2888"/>
        <location filename="../task_tab.py" line="6361"/>
        <source>Save to</source>
        <translation>Salvar em</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2889"/>
        <location filename="../task_tab.py" line="6362"/>
        <source>Next to the source file by default</source>
        <translation>Ao lado do arquivo de origem por padrão</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2895"/>
        <location filename="../task_tab.py" line="6363"/>
        <source>Not selected</source>
        <translation>Não selecionado</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2900"/>
        <location filename="../task_tab.py" line="6364"/>
        <source>Browse…</source>
        <translation>Procurar…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2912"/>
        <location filename="../task_tab.py" line="6365"/>
        <source>Speakers</source>
        <translation>Falantes</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2940"/>
        <location filename="../task_tab.py" line="6369"/>
        <source>Profile</source>
        <translation>Perfil</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2948"/>
        <location filename="../task_tab.py" line="6370"/>
        <source>Change…</source>
        <translation>Alterar…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2963"/>
        <location filename="../task_tab.py" line="6371"/>
        <source>Set up speaker identification…</source>
        <translation>Configurar a identificação de falantes…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2984"/>
        <location filename="../task_tab.py" line="4596"/>
        <source>▶  Start</source>
        <translation>▶  Iniciar</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3028"/>
        <location filename="../task_tab.py" line="6378"/>
        <source>Overall progress</source>
        <translation>Progresso geral</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3065"/>
        <location filename="../task_tab.py" line="6380"/>
        <source>Log</source>
        <translation>Registro</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3041"/>
        <location filename="../task_tab.py" line="6381"/>
        <source>Rename speakers…</source>
        <translation>Renomear falantes…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3043"/>
        <location filename="../task_tab.py" line="6382"/>
        <source>Export as DOCX</source>
        <translation>Exportar como DOCX</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3045"/>
        <location filename="../task_tab.py" line="6383"/>
        <source>Export as PDF</source>
        <translation>Exportar como PDF</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3049"/>
        <location filename="../task_tab.py" line="6384"/>
        <source>Export redacted</source>
        <translation>Exportar com dados mascarados</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3181"/>
        <source>Audio and video files ({exts})</source>
        <translation>Arquivos de áudio e vídeo ({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3182"/>
        <source>Audio files ({exts})</source>
        <translation>Arquivos de áudio ({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3183"/>
        <source>Video files ({exts})</source>
        <translation>Arquivos de vídeo ({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3184"/>
        <source>All files (*.*)</source>
        <translation>Todos os arquivos (*.*)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3187"/>
        <source>Choose audio or video files</source>
        <translation>Escolha arquivos de áudio ou vídeo</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3248"/>
        <source>Discard %n live recording(s)?</source>
        <extracomment>%n is the number of kept live recordings that will be deleted.</extracomment>
        <translation>
            <numerusform>Descartar a gravação em tempo real?</numerusform>
            <numerusform>Descartar %n gravações em tempo real?</numerusform>
        </translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3251"/>
        <source>%n live recording(s) haven&apos;t been transcribed yet and aren&apos;t saved anywhere else. Discarding deletes them permanently.

Discard?</source>
        <extracomment>%n is the number of kept live recordings that will be deleted.</extracomment>
        <translation>
            <numerusform>Sua gravação em tempo real ainda não foi transcrita e não está salva em nenhum outro lugar. Ao descartá-la, ela será excluída permanentemente.

Deseja descartá-la?</numerusform>
            <numerusform>%n gravações em tempo real ainda não foram transcritas e não estão salvas em nenhum outro lugar. Ao descartá-las, elas serão excluídas permanentemente.

Deseja descartá-las?</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3448"/>
        <source>Stop recording?</source>
        <translation>Parar a gravação?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3450"/>
        <source>Scribby is still recording from your microphone. Closing this window stops the recording; what was recorded so far is then transcribed as usual.

Stop recording and close this window?</source>
        <translation>O Scribby ainda está gravando do seu microfone. Fechar esta janela interrompe a gravação; o que foi gravado até agora será transcrito normalmente em seguida.

Parar a gravação e fechar esta janela?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3522"/>
        <source>Before you record</source>
        <translation>Antes de gravar</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3554"/>
        <source>Preview clips in the temp folder are deleted when you stop. The recording is saved in {folder}, with its transcript and summaries unless you set a “Save to” folder (Live-window summaries always stay there). Scribby never deletes transcripts or summaries automatically. With “Recognize speakers across recordings” on (off by default), everyone&apos;s voice data is saved too.</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (what is stored where, must match what the app really does). {folder} is the Live recordings temp folder path (keep it). The quoted “Save to” and “Recognize speakers across recordings” are UI labels: use this locale&apos;s translation of those labels. Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>Os trechos de pré-visualização na pasta temporária são excluídos quando você para a gravação. A gravação é salva em {folder}, junto com sua transcrição e seus resumos, a menos que você defina uma pasta em &quot;Salvar em&quot; (os resumos da janela em tempo real sempre ficam lá). O Scribby nunca exclui transcrições ou resumos automaticamente. Com &quot;Reconhecer falantes entre gravações&quot; ativado (desativado por padrão), os dados de voz de todos os falantes também são salvos.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3567"/>
        <source>The raw recording is deleted once it is transcribed; otherwise it is kept for a retry until you discard it or %n hour(s) after recording ended (checked only while Scribby is open, at start and every {minutes} minutes, so it can stay longer). Audio and transcripts never leave this device; Scribby goes online only for model downloads and their integrity checks (huggingface.co) and for update checks (api.github.com). Shown once (again if it changes).</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (retention and network promise, must match what the app really does). %n is live_capture.LIVE_FAILED_RETENTION_HOURS, {minutes} is how often the running app re-checks it (keep both). Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>
            <numerusform>A gravação bruta é excluída assim que é transcrita; caso contrário, é mantida para uma nova tentativa até que você a descarte ou até %n hora após o fim da gravação (verificado apenas enquanto o Scribby está aberto, ao iniciar e a cada {minutes} minutos, portanto pode permanecer por mais tempo). O áudio e as transcrições nunca saem deste dispositivo; o Scribby só se conecta à internet para baixar modelos e verificar a integridade deles (huggingface.co) e para verificar se há atualizações (api.github.com). Exibido uma única vez (novamente se mudar).</numerusform>
            <numerusform>A gravação bruta é excluída assim que é transcrita; caso contrário, é mantida para uma nova tentativa até que você a descarte ou até %n horas após o fim da gravação (verificado apenas enquanto o Scribby está aberto, ao iniciar e a cada {minutes} minutos, portanto pode permanecer por mais tempo). O áudio e as transcrições nunca saem deste dispositivo; o Scribby só se conecta à internet para baixar modelos e verificar a integridade deles (huggingface.co) e para verificar se há atualizações (api.github.com). Exibido uma única vez (novamente se mudar).</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3631"/>
        <source>Can&apos;t start live transcription</source>
        <extracomment>Title of the message shown when Live can&apos;t start (see the next message).</extracomment>
        <translation>Não foi possível iniciar a transcrição em tempo real</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3636"/>
        <source>The live transcription model ({model}) isn&apos;t downloaded yet, and Offline mode is on. Turn off Offline mode in Settings → General to download it (~{mb} MB).</source>
        <extracomment>{model} is the live speech-recognition model&apos;s name (&quot;small&quot;), {mb} its download size in megabytes. &quot;Offline mode&quot; and &quot;Settings → General&quot; are UI labels: use the same translation as everywhere else.</extracomment>
        <translation>O modelo de transcrição em tempo real ({model}) ainda não foi baixado e o modo off-line está ativado. Desative o modo off-line em Configurações → Geral para baixá-lo (~{mb} MB).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3701"/>
        <source>Scribby can&apos;t read audio in this microphone&apos;s format.</source>
        <extracomment>Microphone error, fills {message} in &quot;Microphone error: {message}&quot; and &quot;Recording from the microphone failed: {message}&quot;. The audio driver reports a sample format Scribby&apos;s recording library can&apos;t use.</extracomment>
        <translation>O Scribby não consegue ler o áudio no formato deste microfone.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3707"/>
        <source>Windows didn&apos;t give a reason</source>
        <extracomment>Microphone error, fills {message} in &quot;Microphone error: {message}&quot; and &quot;Recording from the microphone failed: {message}&quot; when Windows reported the failure without any explanation.</extracomment>
        <translation>O Windows não informou o motivo</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3717"/>
        <source>Microphone error: {message}</source>
        <translation>Erro no microfone: {message}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3721"/>
        <source>Recording from the microphone failed: {message}

Recording has stopped. The audio recorded before the error will be transcribed.</source>
        <translation>Falha na gravação pelo microfone: {message}

A gravação foi interrompida. O áudio gravado antes do erro será transcrito.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3726"/>
        <source>Recording from the microphone failed: {message}

Recording has stopped. No audio was recorded, so there is nothing to transcribe.</source>
        <translation>Falha na gravação pelo microfone: {message}

A gravação foi interrompida. Nenhum áudio foi gravado, então não há nada para transcrever.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3733"/>
        <source>Try another microphone (Windows Settings → System → Sound → Input), or record with another app and open the file with Browse….</source>
        <extracomment>Advice under a microphone error. The arrows are the path in Windows Settings; &quot;Browse…&quot; is the Task tab&apos;s button for choosing a file.</extracomment>
        <translation>Tente outro microfone (Configurações do Windows → Sistema → Som → Entrada) ou grave com outro aplicativo e abra o arquivo com Procurar….</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3736"/>
        <source>Microphone error</source>
        <translation>Erro no microfone</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3762"/>
        <source>Live transcription stopped</source>
        <extracomment>Title of the warning shown when the live engine ends on its own during a recording (the recording is then stopped too).</extracomment>
        <translation>Transcrição em tempo real interrompida</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3764"/>
        <source>The live transcription engine could not be started, so recording was stopped.</source>
        <translation>Não foi possível iniciar o mecanismo de transcrição em tempo real, por isso a gravação foi interrompida.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3766"/>
        <source>The live transcription engine stopped unexpectedly, so recording was stopped.</source>
        <translation>O mecanismo de transcrição em tempo real parou inesperadamente, por isso a gravação foi interrompida.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3830"/>
        <source>Nothing was recorded, so there is nothing to transcribe.</source>
        <translation>Nada foi gravado, então não há nada para transcrever.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3907"/>
        <source>Live recording queued — it will be transcribed after the current run finishes.</source>
        <translation>Gravação em tempo real na fila — ela será transcrita quando a execução atual terminar.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="4044"/>
        <location filename="../task_tab.py" line="5508"/>
        <source>%n more file(s) queued</source>
        <translation>
            <numerusform>mais %n arquivo na fila</numerusform>
            <numerusform>mais %n arquivos na fila</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4065"/>
        <source>Remove from queue</source>
        <translation>Remover da fila</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3943"/>
        <location filename="../task_tab.py" line="4178"/>
        <source>Stopped. Your live recording is kept in {folder} (deleted automatically after %n hour(s)) — press Start to transcribe it, or ✕ to discard it.</source>
        <translation>
            <numerusform>Parado. Sua gravação em tempo real está guardada em {folder} (excluída automaticamente após %n hora) — clique em Iniciar para transcrevê-la ou em ✕ para descartá-la.</numerusform>
            <numerusform>Parado. Sua gravação em tempo real está guardada em {folder} (excluída automaticamente após %n horas) — clique em Iniciar para transcrevê-la ou em ✕ para descartá-la.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4196"/>
        <source>Choose a folder to save the result in</source>
        <translation>Escolha uma pasta para salvar o resultado</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4360"/>
        <source>no VAD</source>
        <extracomment>Task tab chip: Settings -&gt; VAD filter is off. Keep &quot;VAD&quot; as is and keep it short.</extracomment>
        <translation>sem VAD</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4366"/>
        <source>beam {size}</source>
        <extracomment>Task tab chip: the beam size setting, e.g. &quot;beam 5&quot;. {size} is the number. Keep it short.</extracomment>
        <translation>feixe {size}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4375"/>
        <source>Translate → EN</source>
        <extracomment>Task tab chip: Settings -&gt; &quot;Translate to English&quot; is on. &quot;EN&quot; is the target language code; keep the chip short.</extracomment>
        <translation>Traduzir → EN</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4379"/>
        <source>Offline</source>
        <extracomment>Task tab chip shown while Settings -&gt; General -&gt; Offline mode is on (no downloads, no network). Keep it one short word.</extracomment>
        <translation>Off-line</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4425"/>
        <source>⛔ Expected load ~{needed} GB exceeds available VRAM ({vram} GB). Pick a lighter model or a cheaper precision.</source>
        <translation>⛔ A carga prevista de ~{needed} GB excede a VRAM disponível ({vram} GB). Escolha um modelo mais leve ou uma precisão mais econômica.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4438"/>
        <source>⚠ Expected load ~{needed} GB is close to the VRAM limit ({vram} GB). Keep other heavy apps closed.</source>
        <translation>⚠ A carga prevista de ~{needed} GB está próxima do limite de VRAM ({vram} GB). Feche outros aplicativos pesados.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4444"/>
        <source>⛔ float16 isn&apos;t supported on CPU — pick int8 (fast) or float32 (slow and very heavy).</source>
        <translation>⛔ float16 não é compatível com CPU — escolha int8 (rápido) ou float32 (lento e muito pesado).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4449"/>
        <source>⚠ Model {model} runs very slowly on CPU: an hour of audio can take several hours to process.</source>
        <translation>⚠ O modelo {model} roda muito devagar na CPU: uma hora de áudio pode levar várias horas para ser processada.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4455"/>
        <source>⚠ Expected load ~{needed} GB is large for {ram} GB of RAM — the system may start swapping and hang.</source>
        <translation>⚠ A carga prevista de ~{needed} GB é grande para {ram} GB de RAM — o sistema pode começar a usar memória de troca (swap) e travar.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4466"/>
        <source>⚠ Beam size {beam} will noticeably slow things down.</source>
        <translation>⚠ Um tamanho do feixe (beam size) de {beam} vai deixar o processo visivelmente mais lento.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4474"/>
        <source>⛔ Model {model} isn&apos;t downloaded yet, and Offline mode is on — the run will fail. Turn off Offline mode in Settings → General to download it (~{mb} MB).</source>
        <translation>⛔ O modelo {model} ainda não foi baixado e o modo off-line está ativado — a execução vai falhar. Desative o modo off-line em Configurações → Geral para baixá-lo (~{mb} MB).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4479"/>
        <source>ℹ Model {model} isn&apos;t downloaded yet — needs ~{mb} MB and an internet connection.</source>
        <translation>ℹ O modelo {model} ainda não foi baixado — precisa de ~{mb} MB e conexão com a internet.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4502"/>
        <source>⚠ Summary model {model} isn&apos;t downloaded yet, and Offline mode is on — no summary will be made. Turn off Offline mode in Settings → General to download it (~{gb} GB).</source>
        <translation>⚠ O modelo de resumo {model} ainda não foi baixado e o modo off-line está ativado — nenhum resumo será gerado. Desative o modo off-line em Configurações → Geral para baixá-lo (~{gb} GB).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4508"/>
        <source>ℹ Summary model {model} isn&apos;t downloaded yet — the first summary downloads ~{gb} GB and needs an internet connection.</source>
        <translation>ℹ O modelo de resumo {model} ainda não foi baixado — o primeiro resumo baixa ~{gb} GB e precisa de conexão com a internet.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4530"/>
        <source>⛔ No Hugging Face token found — diarization won&apos;t be able to download its model. Set the HF_TOKEN environment variable or sign in with “hf auth login”.</source>
        <translation>⛔ Nenhum token do Hugging Face encontrado — a separação de falantes não poderá baixar seu modelo. Defina a variável de ambiente HF_TOKEN ou faça login com &quot;hf auth login&quot;.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5727"/>
        <source>Elapsed: {time}</source>
        <extracomment>Progress timer. {time} is the elapsed time, H:MM:SS or M:SS (Latin digits).</extracomment>
        <translation>Decorrido: {time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5731"/>
        <source>Elapsed: {elapsed}   |   Remaining (approx.): {remaining}</source>
        <extracomment>Progress timer with an estimate. {elapsed} and {remaining} are times, H:MM:SS or M:SS (Latin digits); the &quot;|&quot; only separates the two parts.</extracomment>
        <translation>Decorrido: {elapsed}   |   Restante (aprox.): {remaining}</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="5931"/>
        <source>Stopped (code {code}). Your live recording is kept in {folder} (deleted automatically after %n hour(s)) — press Start to retry, or ✕ to discard it.</source>
        <translation>
            <numerusform>Parado (código {code}). Sua gravação em tempo real está guardada em {folder} (excluída automaticamente após %n hora) — clique em Iniciar para tentar de novo ou em ✕ para descartá-la.</numerusform>
            <numerusform>Parado (código {code}). Sua gravação em tempo real está guardada em {folder} (excluída automaticamente após %n horas) — clique em Iniciar para tentar de novo ou em ✕ para descartá-la.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4639"/>
        <location filename="../task_tab.py" line="4654"/>
        <location filename="../task_tab.py" line="4662"/>
        <location filename="../task_tab.py" line="4669"/>
        <location filename="../task_tab.py" line="4676"/>
        <source>No transcript available yet — finish a run first.</source>
        <translation>Ainda não há transcrição disponível — conclua uma execução primeiro.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4652"/>
        <source>This transcript has no speaker labels — there are no speakers to rename.</source>
        <translation>Esta transcrição não tem rótulos de falante — não há falantes para renomear.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4758"/>
        <location filename="../task_tab.py" line="4795"/>
        <location filename="../task_tab.py" line="4846"/>
        <source>Nothing to export</source>
        <translation>Nada para exportar</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4760"/>
        <location filename="../task_tab.py" line="4797"/>
        <location filename="../task_tab.py" line="4848"/>
        <source>No transcript result available to export — run a transcription first (or check that its _result.json file still exists).</source>
        <translation>Nenhum resultado de transcrição disponível para exportar — execute uma transcrição primeiro (ou verifique se o arquivo _result.json ainda existe).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4770"/>
        <source>Couldn&apos;t export DOCX</source>
        <translation>Não foi possível exportar para DOCX</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4772"/>
        <location filename="../task_tab.py" line="4809"/>
        <source>Export failed while writing to disk: {error}

Check that the destination isn&apos;t open in another program and is writable, then try again.</source>
        <translation>Falha ao gravar a exportação no disco: {error}

Verifique se o destino não está aberto em outro programa e se permite gravação, depois tente novamente.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4778"/>
        <location filename="../task_tab.py" line="4814"/>
        <location filename="../task_tab.py" line="4871"/>
        <source>Exported {filename}</source>
        <translation>{filename} exportado</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4807"/>
        <source>Couldn&apos;t export PDF</source>
        <translation>Não foi possível exportar para PDF</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4858"/>
        <source>Redacting…</source>
        <translation>Mascarando dados…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4880"/>
        <source>Redaction timed out — nothing exported</source>
        <translation>Tempo esgotado no mascaramento — nada foi exportado</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4887"/>
        <source>Redaction timed out</source>
        <translation>Tempo esgotado no mascaramento</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4899"/>
        <source>Redaction failed — see message</source>
        <translation>Falha no mascaramento — veja a mensagem</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4901"/>
        <source>Couldn&apos;t export redacted transcript</source>
        <translation>Não foi possível exportar a transcrição com dados mascarados</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4903"/>
        <source>Export failed: {error}

Check that the destination isn&apos;t open in another program and is writable, then try again.</source>
        <translation>Falha na exportação: {error}

Verifique se o destino não está aberto em outro programa e se permite gravação, depois tente novamente.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5039"/>
        <source>Stopping summary…</source>
        <translation>Parando o resumo…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2921"/>
        <location filename="../task_tab.py" line="6366"/>
        <source>Detect automatically or set the count; 1 = no speaker labels</source>
        <translation>Detectar automaticamente ou definir a quantidade; 1 = sem rótulos de falante</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3268"/>
        <source>Couldn&apos;t delete the live recording (it may be in use). Scribby deletes it automatically later.</source>
        <translation>Não foi possível excluir a gravação em tempo real (ela pode estar em uso). O Scribby a exclui automaticamente mais tarde.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3372"/>
        <location filename="../task_tab.py" line="4097"/>
        <source>Live recording discarded</source>
        <translation>Gravação em tempo real descartada</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3506"/>
        <source>Your live recording was deleted: it was kept for %n hour(s) without being transcribed.</source>
        <translation>
            <numerusform>Sua gravação em tempo real foi excluída: ela ficou guardada por %n hora sem ser transcrita.</numerusform>
            <numerusform>Sua gravação em tempo real foi excluída: ela ficou guardada por %n horas sem ser transcrita.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3538"/>
        <source>Live mode records new audio from your microphone, including the voices of anyone else on the call or in the room -- not just your own. They may not know this is happening, and recording other people without their knowledge or consent may be restricted or illegal where you are (recording-consent laws vary by country and state, and by context -- a casual conversation is often treated differently than a work call). Getting the appropriate consent from everyone being recorded is your responsibility, not something this app verifies for you.</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (recording-consent warning). Translate faithfully and conservatively: do not soften or strengthen any obligation, keep the &quot;may be restricted or illegal&quot; hedge. Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>O modo em tempo real grava áudio novo do seu microfone, incluindo as vozes de qualquer outra pessoa na chamada ou na sala, e não apenas a sua. Elas podem não saber que isso está acontecendo, e gravar outras pessoas sem o conhecimento ou o consentimento delas pode ser restrito ou ilegal onde você está (as leis sobre consentimento para gravação variam conforme o país e o estado, e conforme o contexto: uma conversa informal costuma ser tratada de forma diferente de uma chamada de trabalho). Obter o consentimento adequado de todas as pessoas gravadas é responsabilidade sua, e não algo que este aplicativo verifica por você.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4063"/>
        <source>Discard live recording</source>
        <translation>Descartar gravação em tempo real</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4491"/>
        <source>ℹ The summary model {old} is no longer included, for licensing reasons. Summaries now use {new}; you can choose another model in Settings → Summarization.</source>
        <translation>ℹ O modelo de resumo {old} não está mais incluído, por motivos de licenciamento. Os resumos agora usam {new}; você pode escolher outro modelo em Configurações → Geração de resumo.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="4889"/>
        <source>Redaction took longer than %n second(s) and was stopped before finishing, so nothing was exported. This usually means one of the custom PII patterns in Settings → Privacy → &quot;PII masking&quot; is pathologically slow on this transcript&apos;s text — try removing or simplifying the most recently added one and export again.</source>
        <translation>
            <numerusform>O mascaramento levou mais de %n segundo e foi interrompido antes de terminar, então nada foi exportado. Isso geralmente significa que um dos seus padrões de PII personalizados em Configurações → Privacidade → &quot;Mascaramento de dados pessoais&quot; está extremamente lento no texto desta transcrição — tente remover ou simplificar o último padrão adicionado e exporte novamente.</numerusform>
            <numerusform>O mascaramento levou mais de %n segundos e foi interrompido antes de terminar, então nada foi exportado. Isso geralmente significa que um dos seus padrões de PII personalizados em Configurações → Privacidade → &quot;Mascaramento de dados pessoais&quot; está extremamente lento no texto desta transcrição — tente remover ou simplificar o último padrão adicionado e exporte novamente.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5023"/>
        <source>Check cancelled. Nothing was started.</source>
        <translation>Verificação cancelada. Nada foi iniciado.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5055"/>
        <source>Choose an existing audio or video file</source>
        <translation>Escolha um arquivo de áudio ou vídeo existente</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5076"/>
        <source>Possible problems</source>
        <translation>Possíveis problemas</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5077"/>
        <source>Serious warnings were found:

{warnings}

Run anyway?</source>
        <translation>Foram encontrados avisos sérios:

{warnings}

Executar mesmo assim?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3022"/>
        <location filename="../task_tab.py" line="5132"/>
        <location filename="../task_tab.py" line="5194"/>
        <source>Checking access to the speaker model…</source>
        <translation>Verificando o acesso ao modelo de falantes…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3039"/>
        <location filename="../task_tab.py" line="6386"/>
        <source>Open transcript</source>
        <translation>Abrir transcrição</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3051"/>
        <location filename="../task_tab.py" line="6385"/>
        <source>Open folder</source>
        <translation>Abrir pasta</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4409"/>
        <source>⛔ GPU is selected, but no working CUDA was detected — the run will almost certainly fail. Switch Device to CPU in Settings → Recognition.</source>
        <translation>⛔ GPU está selecionado, mas nenhuma instalação de CUDA funcional foi detectada — a execução quase certamente falhará. Mude &quot;Dispositivo&quot; para CPU em Configurações → Reconhecimento.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4419"/>
        <source>⛔ {engine} needs ~{needed} GB of video memory, and this graphics card has {vram} GB. Switch Device to CPU in Settings → Recognition.</source>
        <extracomment>{engine} is GigaAM or Parakeet, which have no smaller model to pick, or Whisper when even its smallest does not fit.</extracomment>
        <translation>⛔ {engine} precisa de ~{needed} GB de memória de vídeo, e esta placa de vídeo tem {vram} GB. Mude &quot;Dispositivo&quot; para CPU em Configurações → Reconhecimento.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4433"/>
        <source>If the recording has one speaker, set Speakers to “Exact” and 1: without speaker detection it needs ~{needed} GB.</source>
        <extracomment>Added after a &quot;not enough video memory&quot; warning. &quot;Speakers&quot; and &quot;Exact&quot; are the control&apos;s label and option on the Task tab.</extracomment>
        <translation>Se a gravação tiver um só falante, defina &quot;Falantes&quot; como &quot;Exato&quot; = 1: sem a detecção de falantes, são necessários ~{needed} GB.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4461"/>
        <source>⚠ Model {model} is weak on Hindi: it makes more mistakes and can skip whole sentences. For Hindi, large-v3 is better.</source>
        <translation>⚠ O modelo {model} é fraco em hindi: comete mais erros e pode pular frases inteiras. Para hindi, o large-v3 é melhor.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4596"/>
        <source>■  Stop</source>
        <translation>■  Parar</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5201"/>
        <source>Downloading a model…</source>
        <translation>Baixando um modelo…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5208"/>
        <source>Downloading the speech recognition model (~{gb} GB). This happens only once.</source>
        <translation>Baixando o modelo de reconhecimento de voz (~{gb} GB). Isso acontece só uma vez.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5212"/>
        <source>Downloading the speaker identification model. This happens only once.</source>
        <translation>Baixando o modelo de falantes. Isso acontece só uma vez.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5218"/>
        <source>Couldn&apos;t reach the model download server. Check your internet connection and run again.</source>
        <translation>Não foi possível acessar o servidor de download do modelo. Verifique sua conexão com a internet e execute novamente.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5221"/>
        <source>The model download didn&apos;t finish. See the details below.</source>
        <translation>O download do modelo não foi concluído. Veja os detalhes abaixo.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5229"/>
        <source>Stopped: the GPU ran out of memory. Switch Device to CPU in Settings → Recognition, or close other GPU-heavy programs. Details are in the log below.</source>
        <extracomment>As the next message, for a run with GigaAM or Parakeet: they have no smaller Model or lighter Precision to choose.</extracomment>
        <translation>Parado: a GPU ficou sem memória. Mude &quot;Dispositivo&quot; para CPU em Configurações → Reconhecimento, ou feche outros programas que usam muito a GPU. Os detalhes estão no registro abaixo.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5236"/>
        <source>Stopped: the GPU ran out of memory. Choose a smaller Model or a lighter Precision in Settings → Recognition, or close other GPU-heavy programs. Details are in the log below.</source>
        <extracomment>Status line after a transcription failed because the graphics card (GPU) ran out of memory. &quot;Settings → Recognition&quot;, &quot;Model&quot; and &quot;Precision&quot; are the names of that settings page and its controls.</extracomment>
        <translation>Parado: a GPU ficou sem memória. Escolha um &quot;Modelo&quot; menor ou uma &quot;Precisão&quot; mais leve em Configurações → Reconhecimento, ou feche outros programas que usam muito a GPU. Os detalhes estão no registro abaixo.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5244"/>
        <source>Stopped: the GPU (CUDA) isn&apos;t working on this computer. Switch Device to CPU in Settings → Recognition, or update the NVIDIA driver. Details are in the log below.</source>
        <extracomment>Status line after a transcription failed because CUDA (the NVIDIA GPU runtime, keep the name) doesn&apos;t work: no GPU, a driver or library error. &quot;Settings → Recognition&quot; and &quot;Device&quot; are the names of that settings page and its control.</extracomment>
        <translation>Parado: a GPU (CUDA) não está funcionando neste computador. Mude &quot;Dispositivo&quot; para CPU em Configurações → Reconhecimento ou atualize o driver da NVIDIA. Os detalhes estão no registro abaixo.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5314"/>
        <source>Batch paused: speaker identification isn&apos;t set up. Fix it, then press Start.</source>
        <translation>Lote pausado: a identificação de falantes não está configurada. Corrija isso e clique em &quot;Iniciar&quot;.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5338"/>
        <source>Not started: speaker identification isn&apos;t ready.</source>
        <extracomment>TaskTab status line after Start with speaker labels failed the Hugging Face access check (no token, invalid token, no access, or Hugging Face unreachable) and the user closed the setup dialog without starting. &quot;isn&apos;t ready&quot; covers all of these causes, not only &quot;not configured&quot;; keep it that general.</extracomment>
        <translation>Não iniciado: a identificação de falantes não está pronta.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5401"/>
        <source>Check cancelled, but the pasted token stayed in the Hugging Face token file.</source>
        <extracomment>TaskTab status line, shown after the user closed the speaker setup dialog while a pasted token was being saved and putting the token file back failed. &quot;Hugging Face token file&quot; as elsewhere.</extracomment>
        <translation>Verificação cancelada, mas o token que você colou continua no arquivo de token do Hugging Face.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5469"/>
        <source>Replace edited transcript?</source>
        <translation>Substituir a transcrição editada?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5471"/>
        <source>A transcript of &quot;{filename}&quot; with renamed speakers already exists in:
{folder}

Running it again replaces that transcript, and the speaker names you entered will be lost. Replace it?</source>
        <translation>Já existe uma transcrição de &quot;{filename}&quot; com falantes renomeados em:
{folder}

Executar novamente substituirá essa transcrição, e os nomes de falantes que você digitou serão perdidos. Substituí-la?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5498"/>
        <source>Starting (loading the model may take a while)…</source>
        <translation>Iniciando (carregar o modelo pode levar um tempo)…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5508"/>
        <source>last file in this batch</source>
        <translation>último arquivo deste lote</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5509"/>
        <source>▶ Batch: {filename} — {more}</source>
        <translation>▶ Lote: {filename} — {more}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5577"/>
        <source>No news from the speech engine for {time}. It may still be downloading or loading the model. If this doesn&apos;t change in a few minutes, press Stop and try again.</source>
        <extracomment>Status line, shown (not a dialog) when the speech engine has printed nothing for a while; the run keeps going. {time} is how long, M:SS or H:MM:SS (Latin digits). &quot;Stop&quot; is the Stop button.</extracomment>
        <translation>Sem notícias do mecanismo de reconhecimento de voz há {time}. Ele ainda pode estar baixando ou carregando o modelo. Se isso não mudar em alguns minutos, pressione Parar e tente novamente.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5649"/>
        <source>Speech recognition</source>
        <translation>Reconhecimento de voz</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5651"/>
        <source>Speaker detection</source>
        <translation>Detecção de falantes</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5653"/>
        <source>Assembling result</source>
        <translation>Montando o resultado</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5668"/>
        <source>{title}{sub_suffix}: {percent:.0f}%</source>
        <translation>{title}{sub_suffix}: {percent:.0f}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5851"/>
        <location filename="../task_tab.py" line="6218"/>
        <source>Done</source>
        <translation>Concluído</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5852"/>
        <location filename="../task_tab.py" line="6148"/>
        <source>Took: {time}</source>
        <translation>Duração: {time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5944"/>
        <source>Stopped.</source>
        <extracomment>Status line after the user pressed Stop during a transcription.</extracomment>
        <translation>Interrompido.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5946"/>
        <source>Stopped by you.</source>
        <extracomment>Log line after the user pressed Stop during a transcription.</extracomment>
        <translation>Interrompido por você.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5957"/>
        <source>Stopped with an error (code {code}) — see the log below</source>
        <translation>Parado com um erro (código {code}) — veja o registro abaixo</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5958"/>
        <source>Stopped after: {time}</source>
        <translation>Parado após: {time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5982"/>
        <source>Summarizing — starting…</source>
        <translation>Gerando resumo — iniciando…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6007"/>
        <source>Downloading model</source>
        <translation>Baixando modelo</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6009"/>
        <source>Loading model</source>
        <translation>Carregando modelo</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6011"/>
        <source>Generating summary</source>
        <translation>Gerando resumo</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6024"/>
        <source>Summarizing — {title}: {percent:.0f}%</source>
        <translation>Gerando resumo — {title}: {percent:.0f}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6033"/>
        <source>one-time download of ~{gb} GB</source>
        <translation>download único de ~{gb} GB</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6043"/>
        <source>the first summary after Scribby starts can take up to a minute while the graphics card gets ready; later ones are much faster.</source>
        <translation>o primeiro resumo depois que o Scribby inicia pode levar até um minuto enquanto a placa de vídeo se prepara; os seguintes são muito mais rápidos.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6055"/>
        <source>Done — summary ready</source>
        <translation>Concluído — resumo pronto</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6070"/>
        <source>Done (summary failed — see Details)</source>
        <translation>Concluído (falha ao gerar o resumo — veja &quot;Detalhes&quot;)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6087"/>
        <source>Done (summary cancelled)</source>
        <translation>Concluído (geração do resumo cancelada)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6154"/>
        <source>Writing the summary… {percent}%</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card while the summary is generated.</extracomment>
        <translation>Gerando resumo… {percent}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6157"/>
        <source>Summary saved</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card: the summary file is on disk.</extracomment>
        <translation>Resumo salvo</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6161"/>
        <source>No summary — see Details</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card: the summary failed or was stopped. &quot;Details&quot; is the button below that opens the log.</extracomment>
        <translation>Sem resumo — veja &quot;Detalhes&quot;</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6224"/>
        <source>Ready to start</source>
        <translation>Pronto para iniciar</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6226"/>
        <source>No file selected</source>
        <translation>Nenhum arquivo selecionado</translation>
    </message>
</context>
<context>
    <name>TranscriptWindow</name>
    <message>
        <location filename="../task_tab.py" line="1475"/>
        <source>Transcript</source>
        <translation>Transcrição</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1475"/>
        <source>Summary</source>
        <translation>Resumo</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1477"/>
        <source>Search transcript…</source>
        <translation>Pesquisar na transcrição…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1481"/>
        <source>Transcript not available — couldn&apos;t find or read the transcript output files (_result.json or .srt). Check the Log panel for details.</source>
        <extracomment>Shown instead of the transcript when it could not be loaded. &quot;_result.json&quot; and &quot;.srt&quot; are file names/extensions, keep them as is.</extracomment>
        <translation>Transcrição indisponível — não foi possível encontrar ou ler os arquivos de saída da transcrição (_result.json ou .srt). Consulte o painel Registro para ver os detalhes.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1483"/>
        <source>No lines match your search.</source>
        <translation>Nenhuma linha corresponde à pesquisa.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1492"/>
        <source>Scribby — Transcript — {title_hint}</source>
        <extracomment>Window title. {title_hint} is the transcript&apos;s output file name (e.g. &quot;meeting_transcript_speakers.txt&quot;); keep it verbatim.</extracomment>
        <translation>Scribby — Transcrição — {title_hint}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1494"/>
        <source>Scribby — Transcript</source>
        <translation>Scribby — Transcrição</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1500"/>
        <source>All</source>
        <extracomment>Speaker filter chip that shows the lines of every speaker (the other chips are the speaker codes S1, S2, ...).</extracomment>
        <translation>Todos</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1581"/>
        <source>Summary wasn&apos;t enabled for this run. Turn on &quot;{setting}&quot; in Settings, then run the transcription again.</source>
        <extracomment>{setting} is the name of the &quot;Generate summary&quot; switch in Settings, inserted already translated; keep the quotes around it (use your language&apos;s quotation marks).</extracomment>
        <translation>O resumo não estava ativado nesta execução. Ative &quot;{setting}&quot; em Configurações e execute a transcrição novamente.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1588"/>
        <source>Generating summary… {percent}%

This can take a while the first time (downloading and loading the model).</source>
        <extracomment>{percent} is a whole number 0-100 (Latin digits). The &quot;%&quot; sign is part of this text: place and space it as your language writes percentages.</extracomment>
        <translation>Gerando resumo… {percent}%

Isso pode demorar um pouco na primeira vez (download e carregamento do modelo).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1595"/>
        <source>(empty summary)</source>
        <translation>(resumo vazio)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1599"/>
        <source>Summary failed: {error}</source>
        <extracomment>{error} is the reason, already translated (an error text from the system or a library inside it stays English); keep it as is.</extracomment>
        <translation>Não foi possível gerar o resumo: {error}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1602"/>
        <source>Summary generation was cancelled.</source>
        <translation>A geração do resumo foi cancelada.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1604"/>
        <source>The summary will be generated after transcription finishes.</source>
        <translation>O resumo será gerado quando a transcrição terminar.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="1741"/>
        <source>Showing {shown} of %n line(s)</source>
        <extracomment>Line counter above the transcript. %n is the TOTAL number of lines and picks the plural form (e.g. ru &quot;из %n строки/строк&quot;); {shown} is how many of them match the current search/speaker filter (0 to %n).</extracomment>
        <translation>
            <numerusform>Mostrando {shown} de %n linha</numerusform>
            <numerusform>Mostrando {shown} de %n linhas</numerusform>
        </translation>
    </message>
</context>
<context>
    <name>UpdateNoticeBar</name>
    <message>
        <location filename="../main.py" line="337"/>
        <source>Scribby {version} is available.</source>
        <extracomment>Notice bar at the top of the main window after the weekly check. {version} is the new version, digits and dots like 0.2.0.</extracomment>
        <translation>O Scribby {version} está disponível.</translation>
    </message>
    <message>
        <location filename="../main.py" line="341"/>
        <source>Open release page</source>
        <extracomment>Notice bar button: opens the Scribby releases page on GitHub.</extracomment>
        <translation>Abrir página da versão</translation>
    </message>
    <message>
        <location filename="../main.py" line="344"/>
        <source>Close</source>
        <extracomment>Notice bar button: hides the notice (it returns after the next weekly check).</extracomment>
        <translation>Fechar</translation>
    </message>
    <message>
        <location filename="../main.py" line="346"/>
        <source>Close the update notice</source>
        <extracomment>Screen-reader name of the notice bar&apos;s &quot;Close&quot; button.</extracomment>
        <translation>Fechar o aviso de atualização</translation>
    </message>
</context>
<context>
    <name>_ScrollableModalDialog</name>
    <message>
        <location filename="../main.py" line="170"/>
        <location filename="../main.py" line="182"/>
        <source>Done</source>
        <translation>Concluído</translation>
    </message>
</context>
</TS>
