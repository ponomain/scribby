<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="fr" sourcelanguage="en">
<context>
    <name>DoneCard</name>
    <message>
        <location filename="../done_card.py" line="94"/>
        <source>The transcript is empty</source>
        <extracomment>Title of the result card: the run succeeded, but no speech was found, so the transcript has no text.</extracomment>
        <translation>La transcription est vide</translation>
    </message>
    <message>
        <location filename="../done_card.py" line="130"/>
        <source>Details</source>
        <translation>Détails</translation>
    </message>
    <message>
        <location filename="../done_card.py" line="97"/>
        <source>Transcript ready</source>
        <extracomment>Title of the card shown after a transcription finished successfully.</extracomment>
        <translation>Transcription prête</translation>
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
        <translation>stéréo</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="237"/>
        <source>{count}ch</source>
        <extracomment>Drop zone subtitle: the channel count of an audio file with neither one nor two channels, abbreviated (&quot;6ch&quot;). {count} is the number.</extracomment>
        <translation>{count} canaux</translation>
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
        <translation>Faites glisser un fichier audio ou vidéo ici</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="945"/>
        <location filename="../task_tab.py" line="1151"/>
        <source>wav, mp3, m4a, flac, mp4, mkv — or choose manually</source>
        <translation>wav, mp3, m4a, flac, mp4, mkv — ou choisissez-le manuellement</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="964"/>
        <location filename="../task_tab.py" line="1085"/>
        <source>Browse…</source>
        <translation>Parcourir…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1008"/>
        <source>Discard live recording</source>
        <translation>Supprimer l’enregistrement en temps réel</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1010"/>
        <source>Clear selection</source>
        <translation>Effacer la sélection</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1129"/>
        <source>Unsupported format — audio or video only</source>
        <translation>Format non pris en charge — audio ou vidéo uniquement</translation>
    </message>
</context>
<context>
    <name>Glossaries</name>
    <message>
        <location filename="../glossaries.py" line="152"/>
        <location filename="../glossaries.py" line="169"/>
        <source>Name and terms can&apos;t be empty.</source>
        <extracomment>Shown in the terminology-preset edit dialog when Save is pressed with an empty name or an empty terms box.</extracomment>
        <translation>Le nom et les termes ne peuvent pas être vides.</translation>
    </message>
    <message>
        <location filename="../glossaries.py" line="156"/>
        <location filename="../glossaries.py" line="178"/>
        <source>A preset named &quot;{name}&quot; already exists.</source>
        <extracomment>Terminology-preset edit dialog. {name} is the preset name the user typed.</extracomment>
        <translation>Un préréglage nommé «&#xa0;{name}&#xa0;» existe déjà.</translation>
    </message>
    <message>
        <location filename="../glossaries.py" line="173"/>
        <source>Preset &quot;{preset_id}&quot; no longer exists.</source>
        <extracomment>Terminology-preset edit dialog: the preset was deleted (e.g. in another Scribby window) while it was being edited. {preset_id} is its file id.</extracomment>
        <translation>Le préréglage «&#xa0;{preset_id}&#xa0;» n’existe plus.</translation>
    </message>
</context>
<context>
    <name>GlossaryEditDialog</name>
    <message>
        <location filename="../settings_tab.py" line="449"/>
        <source>Edit terminology preset</source>
        <translation>Modifier le préréglage de terminologie</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="449"/>
        <source>New terminology preset</source>
        <translation>Nouveau préréglage de terminologie</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="459"/>
        <source>Name</source>
        <translation>Nom</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="466"/>
        <source>Terms</source>
        <translation>Termes</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="469"/>
        <source>Get prompt</source>
        <translation>Obtenir le prompt</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="474"/>
        <source>Scribby recognizes names, titles and specialized words better when it knows them in advance. Click &quot;Get prompt&quot;, paste it into any chatbot (ChatGPT, Claude, Gemini and so on), copy the list of terms it returns and paste it into the Terms field. Scribby itself sends nothing anywhere. Don&apos;t put personal data in the list.</source>
        <translation>Scribby reconnaît mieux les noms, les titres et les mots spécialisés quand il les connaît à l’avance. Cliquez sur «&#xa0;Obtenir le prompt&#xa0;», collez-le dans n’importe quel chatbot (ChatGPT, Claude, Gemini, etc.), copiez la liste de termes qu’il renvoie et collez-la dans le champ «&#xa0;Termes&#xa0;». Scribby lui-même n’envoie rien nulle part. Ne mettez pas de données personnelles dans la liste.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="478"/>
        <source>Help</source>
        <translation>Aide</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="490"/>
        <source>Prompt copied. Paste it into any chatbot.</source>
        <translation>Prompt copié. Collez-le dans n’importe quel chatbot.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="505"/>
        <source>Cancel</source>
        <translation>Annuler</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="509"/>
        <source>Save</source>
        <translation>Enregistrer</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="535"/>
        <source>I use a speech-to-text app. Give me a list of terms that are likely to be spoken in recordings on this topic: {name}. Include names, product and company names, abbreviations and specialized words that a speech recognizer could get wrong. Rules: one line, terms separated by commas, no explanations, no numbering; at most 50 terms, most important last; write each term the way it should appear in the transcript (keep English terms in English). If the topic is broader than the title, I will add a few words below.</source>
        <extracomment>Copied to the clipboard by &quot;Get prompt&quot; for the user to paste into a chatbot. {name} is the preset name; keep it as is. Whisper keeps the END of a long term list, so &quot;most important last&quot; must stay last.</extracomment>
        <translation>J’utilise une application de transcription de la parole en texte. Donne-moi une liste de termes susceptibles d’être prononcés dans des enregistrements sur ce sujet&#xa0;: {name}. Inclus les noms de personnes, de produits et d’entreprises, les abréviations et les mots spécialisés qu’un système de reconnaissance vocale pourrait mal comprendre. Règles&#xa0;: une seule ligne, termes séparés par des virgules, sans explications ni numérotation&#xa0;; 50 termes au maximum, les plus importants en dernier&#xa0;; écris chaque terme tel qu’il doit apparaître dans la transcription (garde les termes anglais en anglais). Si le sujet est plus large que le titre, j’ajouterai quelques mots ci-dessous.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="551"/>
        <source>Enter a name first: the chatbot uses it to understand the topic.</source>
        <translation>Saisissez d’abord un nom&#xa0;: le chatbot s’en sert pour comprendre le sujet.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="561"/>
        <source>Terms: about {n}. Fits.</source>
        <extracomment>Under the Terms box. {n} is the number of terms typed.</extracomment>
        <translation>Termes&#xa0;: environ {n}. Dans la limite.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="565"/>
        <source>Terms: about {n}. Too long: Whisper only uses the last ~224 tokens, the rest will be dropped.</source>
        <extracomment>Under the Terms box; saving still works. {n} is the number of terms typed.</extracomment>
        <translation>Termes&#xa0;: environ {n}. Trop long&#xa0;: Whisper n’utilise que les ~224 derniers jetons, le reste sera ignoré.</translation>
    </message>
</context>
<context>
    <name>HfAccessDialog</name>
    <message>
        <location filename="../hf_access_dialog.py" line="447"/>
        <source>Set up speaker identification</source>
        <translation>Configurer l’identification des intervenants</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="448"/>
        <source>What to do</source>
        <translation>Ce qu’il faut faire</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="449"/>
        <source>About the models</source>
        <translation>À propos des modèles</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="451"/>
        <source>Create a free Hugging Face account</source>
        <translation>Créez un compte Hugging Face gratuit</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="452"/>
        <source>Accept the model&apos;s conditions</source>
        <translation>Acceptez les conditions du modèle</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="453"/>
        <source>Create a Read token</source>
        <translation>Créez un jeton de type Read</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="454"/>
        <source>Make the token available to Scribby</source>
        <translation>Rendez le jeton accessible à Scribby</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="457"/>
        <source>Skip this if you already have one.</source>
        <translation>Ignorez cette étape si vous en avez déjà un.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="458"/>
        <source>Open the model page while signed in and fill in the form. It asks for some details about you and how you plan to use the model; read it before you submit. Only you can accept it: Scribby can&apos;t do it for you.</source>
        <translation>Ouvrez la page du modèle en étant connecté et remplissez le formulaire. Il demande quelques informations sur vous et sur l’usage que vous comptez faire du modèle&#xa0;; lisez-le avant de l’envoyer. Vous seul pouvez l’accepter&#xa0;: Scribby ne peut pas le faire à votre place.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="462"/>
        <source>On the tokens page choose New token, set its type to Read, give it any name and create it. Copy it when it is shown: Hugging Face shows it only once.</source>
        <extracomment>&quot;New token&quot; and &quot;Read&quot; are the labels on the Hugging Face tokens page. Do not translate &quot;Read&quot;.</extracomment>
        <translation>Sur la page des jetons, choisissez «&#xa0;New token&#xa0;», définissez son type sur Read, donnez-lui un nom quelconque et créez-le. Copiez-le dès qu’il s’affiche&#xa0;: Hugging Face ne l’affiche qu’une seule fois.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="464"/>
        <source>Pick one of the options below.</source>
        <translation>Choisissez l’une des options ci-dessous.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="467"/>
        <source>Open the sign-up page</source>
        <translation>Ouvrir la page d’inscription</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="468"/>
        <source>Open the model page</source>
        <translation>Ouvrir la page du modèle</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="469"/>
        <source>Open the tokens page</source>
        <translation>Ouvrir la page des jetons</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="480"/>
        <source>Option A (recommended): paste it here</source>
        <translation>Option A (recommandée)&#xa0;: collez-le ici</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="483"/>
        <source>Paste the token into the field and press Save and check. Scribby first checks it with Hugging Face, then saves it in the Hugging Face token file, the same file “hf auth login” writes. It isn&apos;t stored anywhere else and is never shown.</source>
        <extracomment>“hf auth login” is a command name. Do not translate it.</extracomment>
        <translation>Collez le jeton dans le champ et cliquez sur «&#xa0;Enregistrer et vérifier&#xa0;». Scribby le vérifie d’abord auprès de Hugging Face, puis l’enregistre dans le fichier de jeton Hugging Face, le même fichier que celui qu’écrit «&#xa0;hf auth login&#xa0;». Il n’est stocké nulle part ailleurs et n’est jamais affiché.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="486"/>
        <location filename="../hf_access_dialog.py" line="487"/>
        <source>Hugging Face token</source>
        <translation>Jeton Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="488"/>
        <source>Save and check</source>
        <translation>Enregistrer et vérifier</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="491"/>
        <source>A Hugging Face token file already exists on this PC. Replace the token in it with the one you pasted?</source>
        <translation>Un fichier de jeton Hugging Face existe déjà sur ce PC. Remplacer le jeton qu’il contient par celui que vous avez collé&#xa0;?</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="493"/>
        <source>Replace it</source>
        <translation>Le remplacer</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="495"/>
        <source>Keep the existing token</source>
        <translation>Conserver le jeton existant</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="498"/>
        <source>Option B: sign in from PowerShell</source>
        <translation>Option B&#xa0;: se connecter depuis PowerShell</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="502"/>
        <source>Open PowerShell, paste the command below and press Enter. When it asks for the token, paste it and press Enter; nothing is shown while you paste. If it asks about git credentials, answer n. Never type the token into the command itself.</source>
        <extracomment>“n” is the answer the hf command expects. Do not translate it.</extracomment>
        <translation>Ouvrez PowerShell, collez la commande ci-dessous et appuyez sur Entrée. Quand le jeton est demandé, collez-le et appuyez sur Entrée&#xa0;; rien ne s’affiche pendant le collage. Si une question porte sur les identifiants git (git credentials), répondez n. Ne saisissez jamais le jeton dans la commande elle-même.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="508"/>
        <source>Sign in with the “hf auth login” command of Scribby&apos;s engine environment, as described in the README. Never type the token into the command itself.</source>
        <extracomment>“hf auth login” is a command name. Do not translate it.</extracomment>
        <translation>Connectez-vous avec la commande «&#xa0;hf auth login&#xa0;» de l’environnement du moteur de Scribby, comme décrit dans le README. Ne saisissez jamais le jeton dans la commande elle-même.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="510"/>
        <location filename="../hf_access_dialog.py" line="511"/>
        <source>Copy command</source>
        <translation>Copier la commande</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="513"/>
        <source>Command copied</source>
        <translation>Commande copiée</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="515"/>
        <source>Option C: an environment variable</source>
        <translation>Option C&#xa0;: une variable d’environnement</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="518"/>
        <source>Press Start, type “Edit environment variables for your account”, open it, choose New under User variables, enter HF_TOKEN as the name and paste the token as the value. Then close and reopen Scribby: a running program doesn&apos;t see new variables.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it. The quoted text is the Windows Start-menu search entry.</extracomment>
        <translation>Cliquez sur Démarrer, tapez «&#xa0;Modifier les variables d’environnement pour votre compte&#xa0;», ouvrez cette entrée, choisissez «&#xa0;Nouvelle&#xa0;» sous «&#xa0;Variables utilisateur&#xa0;», saisissez HF_TOKEN comme nom et collez le jeton comme valeur. Fermez ensuite Scribby et rouvrez-le&#xa0;: un programme en cours d’exécution ne voit pas les nouvelles variables.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="524"/>
        <source>Speaker identification uses pyannote&apos;s speaker-diarization-community-1 model, released by pyannote under the CC-BY-4.0 licence. Hugging Face lists it as “gated”: you accept its conditions with your own account and Scribby downloads it from Hugging Face to your PC. Scribby doesn&apos;t include or redistribute it.</source>
        <extracomment>Model, licence and format names (pyannote, speaker-diarization-community-1, CC-BY-4.0) stay as they are.</extracomment>
        <translation>L’identification des intervenants utilise le modèle speaker-diarization-community-1 de pyannote, publié par pyannote sous la licence CC-BY-4.0. Hugging Face le classe comme «&#xa0;gated&#xa0;» (à accès restreint)&#xa0;: vous acceptez ses conditions avec votre propre compte et Scribby le télécharge depuis Hugging Face sur votre PC. Scribby ne l’inclut pas et ne le redistribue pas.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="530"/>
        <source>Speech recognition uses Whisper models (MIT licence) in the faster-whisper format, or GigaAM (MIT licence) or Parakeet (CC-BY-4.0 licence) if you choose them in Settings. The optional summaries use Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct or Vikhr-Qwen-2.5-1.5B-Instruct model files (Apache-2.0 licence). These download without any token.</source>
        <extracomment>Model, licence and format names (Whisper, MIT, faster-whisper, GigaAM, Parakeet, CC-BY-4.0, Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct, Vikhr-Qwen-2.5-1.5B-Instruct, Apache-2.0) stay as they are.</extracomment>
        <translation>La reconnaissance vocale utilise des modèles Whisper (licence MIT) au format faster-whisper, ou bien GigaAM (licence MIT) ou Parakeet (licence CC-BY-4.0) si vous les choisissez dans les paramètres. Les résumés facultatifs utilisent les fichiers de modèle Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct ou Vikhr-Qwen-2.5-1.5B-Instruct (licence Apache-2.0). Ceux-ci se téléchargent sans aucun jeton.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="535"/>
        <source>Your audio and transcripts stay on this PC. The only thing Scribby sends to Hugging Face for this setup is your token: when you press Check my setup or Save and check, when you press Start on a run that identifies speakers while the model isn&apos;t downloaded yet, and when a run downloads the gated model.</source>
        <translation>Vos fichiers audio et vos transcriptions restent sur ce PC. La seule chose que Scribby envoie à Hugging Face pour cette configuration est votre jeton&#xa0;: quand vous cliquez sur «&#xa0;Vérifier ma configuration&#xa0;» ou «&#xa0;Enregistrer et vérifier&#xa0;», quand vous cliquez sur «&#xa0;Démarrer&#xa0;» pour une exécution qui identifie les intervenants alors que le modèle n’est pas encore téléchargé, et quand une exécution télécharge le modèle à accès restreint.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="540"/>
        <source>Checking contacts huggingface.co and sends your token to Hugging Face only. No audio and no file names are sent.</source>
        <translation>La vérification contacte huggingface.co et envoie votre jeton uniquement à Hugging Face. Aucun audio ni aucun nom de fichier n’est envoyé.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="542"/>
        <source>Transcribe without speaker labels</source>
        <translation>Transcrire sans étiquettes d’intervenants</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="544"/>
        <source>Runs this file once without identifying speakers, the same as setting Speakers to Exact = 1. Your Speakers setting isn&apos;t changed.</source>
        <translation>Traite ce fichier une seule fois sans identifier les intervenants, comme si «&#xa0;Intervenants&#xa0;» était réglé sur «&#xa0;Exact&#xa0;» = 1. Votre réglage «&#xa0;Intervenants&#xa0;» n’est pas modifié.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="548"/>
        <source>Try anyway</source>
        <translation>Essayer quand même</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="550"/>
        <source>Close</source>
        <translation>Fermer</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="552"/>
        <source>Checking with Hugging Face</source>
        <translation>Vérification auprès de Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="557"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <location filename="../hf_access_dialog.py" line="769"/>
        <source>Done</source>
        <translation>Fait</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="562"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <source>To do</source>
        <translation>À faire</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="563"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <source>Not checked</source>
        <translation>Non vérifié</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="575"/>
        <source>Offline mode is on</source>
        <translation>Le mode hors ligne est activé</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="576"/>
        <source>Scribby can&apos;t check your access while Offline mode is on. Turn it off in Settings → General to check.</source>
        <translation>Scribby ne peut pas vérifier votre accès tant que le mode hors ligne est activé. Désactivez-le dans Paramètres → Général pour lancer la vérification.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="579"/>
        <source>Checking with Hugging Face…</source>
        <translation>Vérification auprès de Hugging Face…</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="579"/>
        <source>This takes a few seconds.</source>
        <translation>Cela prend quelques secondes.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="583"/>
        <source>Speaker identification uses a model that Hugging Face gives only to signed-in users who accepted its conditions. Scribby looked for a token in the HF_TOKEN environment variable and in the Hugging Face token file, and found neither. It takes about five minutes and is free.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>L’identification des intervenants utilise un modèle que Hugging Face ne fournit qu’aux utilisateurs connectés qui ont accepté ses conditions. Scribby a cherché un jeton dans la variable d’environnement HF_TOKEN et dans le fichier de jeton Hugging Face, et n’en a trouvé aucun. Cela prend environ cinq minutes et c’est gratuit.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="589"/>
        <location filename="../hf_access_dialog.py" line="603"/>
        <source>What you pasted doesn&apos;t look like a Hugging Face token, so nothing was sent or saved. Copy it again from the tokens page.</source>
        <translation>Ce que vous avez collé ne ressemble pas à un jeton Hugging Face, donc rien n’a été envoyé ni enregistré. Copiez-le à nouveau depuis la page des jetons.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="592"/>
        <source>Nothing was started and no audio was processed.</source>
        <translation>Rien n’a été lancé et aucun audio n’a été traité.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="593"/>
        <source>No Hugging Face token found</source>
        <translation>Aucun jeton Hugging Face trouvé</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="596"/>
        <source>It is in the HF_TOKEN environment variable. Scribby hasn&apos;t checked it with Hugging Face yet.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>Il se trouve dans la variable d’environnement HF_TOKEN. Scribby ne l’a pas encore vérifié auprès de Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="598"/>
        <source>It is in the Hugging Face token file. Scribby hasn&apos;t checked it with Hugging Face yet.</source>
        <translation>Il se trouve dans le fichier de jeton Hugging Face. Scribby ne l’a pas encore vérifié auprès de Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="605"/>
        <source>A token was found</source>
        <translation>Un jeton a été trouvé</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="609"/>
        <source>Hugging Face rejected the token you pasted, so it wasn&apos;t saved. It may be mistyped, expired or deleted, or it may not be a Read token.</source>
        <translation>Hugging Face a refusé le jeton que vous avez collé, il n’a donc pas été enregistré. Il est peut-être mal saisi, expiré ou supprimé, ou ce n’est peut-être pas un jeton de type Read.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="614"/>
        <source>The token in the HF_TOKEN environment variable was rejected. It may be mistyped, expired or deleted, or it may not be a Read token. This variable takes priority over the Hugging Face token file.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>Le jeton de la variable d’environnement HF_TOKEN a été refusé. Il est peut-être mal saisi, expiré ou supprimé, ou ce n’est peut-être pas un jeton de type Read. Cette variable est prioritaire sur le fichier de jeton Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="619"/>
        <source>The token in the Hugging Face token file was rejected. It may be mistyped, expired or deleted, or it may not be a Read token.</source>
        <translation>Le jeton du fichier de jeton Hugging Face a été refusé. Il est peut-être mal saisi, expiré ou supprimé, ou ce n’est peut-être pas un jeton de type Read.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="621"/>
        <source>Hugging Face didn&apos;t accept the token</source>
        <translation>Hugging Face n’a pas accepté le jeton</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="624"/>
        <source>Your token works, but its Hugging Face account hasn&apos;t accepted the conditions for the speaker model yet. Accept them on the model page while signed in to that same account, then check again. A fine-grained token must also be allowed to read gated repositories.</source>
        <translation>Votre jeton fonctionne, mais son compte Hugging Face n’a pas encore accepté les conditions du modèle d’identification des intervenants. Acceptez-les sur la page du modèle en étant connecté à ce même compte, puis vérifiez à nouveau. Un jeton à granularité fine (fine-grained) doit aussi être autorisé à lire les dépôts à accès restreint (gated).</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="628"/>
        <source>One step left: accept the model&apos;s conditions</source>
        <translation>Plus qu’une étape&#xa0;: accepter les conditions du modèle</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="630"/>
        <source>Scribby couldn&apos;t check your access, but the speaker model is already on this PC, so a run may still work.</source>
        <translation>Scribby n’a pas pu vérifier votre accès, mais le modèle d’identification des intervenants est déjà sur ce PC, une exécution peut donc quand même fonctionner.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="632"/>
        <source>Scribby couldn&apos;t check your access. Check your internet connection and try again. The first speaker-identification run needs the internet to download the model.</source>
        <translation>Scribby n’a pas pu vérifier votre accès. Vérifiez votre connexion Internet et réessayez. La première exécution avec identification des intervenants a besoin d’Internet pour télécharger le modèle.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="635"/>
        <source>Couldn&apos;t reach Hugging Face</source>
        <translation>Impossible de joindre Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="639"/>
        <source>Hugging Face answered with an unexpected error (code {code}). Try again in a few minutes.</source>
        <extracomment>{code} is an HTTP status number, e.g. 429 or 503.</extracomment>
        <translation>Hugging Face a répondu par une erreur inattendue (code {code}). Réessayez dans quelques minutes.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="642"/>
        <source>Hugging Face answered with an unexpected error. Try again in a few minutes.</source>
        <translation>Hugging Face a répondu par une erreur inattendue. Réessayez dans quelques minutes.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="643"/>
        <source>Hugging Face returned an error</source>
        <translation>Hugging Face a renvoyé une erreur</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="648"/>
        <source>Hugging Face refused the token you pasted (code 403), so it wasn&apos;t saved. A fine-grained token may not be allowed to read gated repositories: allow that in the token&apos;s settings, or use a Read token, then paste it again.</source>
        <translation>Hugging Face a refusé le jeton que vous avez collé (code 403), il n’a donc pas été enregistré. Un jeton à granularité fine (fine-grained) n’est peut-être pas autorisé à lire les dépôts à accès restreint (gated)&#xa0;: activez cette autorisation dans les paramètres du jeton ou utilisez un jeton de type Read, puis collez-le à nouveau.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="653"/>
        <source>Hugging Face refused the request (code 403). A fine-grained token may not be allowed to read gated repositories: allow that in the token&apos;s settings, or use a Read token, then check again.</source>
        <translation>Hugging Face a refusé la requête (code 403). Un jeton à granularité fine (fine-grained) n’est peut-être pas autorisé à lire les dépôts à accès restreint (gated)&#xa0;: activez cette autorisation dans les paramètres du jeton ou utilisez un jeton de type Read, puis vérifiez à nouveau.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="656"/>
        <source>This token can&apos;t read the speaker model</source>
        <translation>Ce jeton ne peut pas lire le modèle d’identification des intervenants</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="659"/>
        <source>Your token works and its account can download the speaker model. Checked just now with Hugging Face.</source>
        <translation>Votre jeton fonctionne et son compte peut télécharger le modèle d’identification des intervenants. Vérifié à l’instant auprès de Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="662"/>
        <source>Your token works and its account was able to download the speaker model when Scribby last checked.</source>
        <translation>Votre jeton fonctionne et son compte pouvait télécharger le modèle d’identification des intervenants lors de la dernière vérification de Scribby.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="667"/>
        <source>The token you pasted works</source>
        <translation>Le jeton que vous avez collé fonctionne</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="668"/>
        <source>Speaker identification is ready</source>
        <translation>L’identification des intervenants est prête</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="674"/>
        <source>The token was saved in the Hugging Face token file.</source>
        <translation>Le jeton a été enregistré dans le fichier de jeton Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="678"/>
        <source>The HF_TOKEN environment variable is also set and takes priority over the file, so Scribby keeps using the variable&apos;s token.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>La variable d’environnement HF_TOKEN est également définie et est prioritaire sur le fichier, Scribby continue donc d’utiliser le jeton de la variable.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="682"/>
        <source>Hugging Face accepted the token, but Scribby couldn&apos;t save it. Try again, or use option B or C.</source>
        <translation>Hugging Face a accepté le jeton, mais Scribby n’a pas pu l’enregistrer. Réessayez ou utilisez l’option B ou C.</translation>
    </message>
    <message numerus="yes">
        <location filename="../hf_access_dialog.py" line="690"/>
        <source>Your recording was saved and is kept for %n hour(s), so you can start the transcription as soon as this is set up.</source>
        <extracomment>%n is live_capture.LIVE_FAILED_RETENTION_HOURS.</extracomment>
        <translation>
            <numerusform>Votre enregistrement a été sauvegardé et est conservé pendant %n heure, vous pouvez donc lancer la transcription dès que la configuration est terminée.</numerusform>
            <numerusform>Votre enregistrement a été sauvegardé et est conservé pendant %n heures, vous pouvez donc lancer la transcription dès que la configuration est terminée.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="756"/>
        <source>Step {n} of {total}, {title}, {state}</source>
        <extracomment>{n} is the step number, {total} the number of steps, {title} the step title, {state} Done/To do/Not checked.</extracomment>
        <translation>Étape {n} sur {total}, {title}, {state}</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="767"/>
        <source>Checking…</source>
        <translation>Vérification…</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="769"/>
        <source>Start transcription</source>
        <translation>Lancer la transcription</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="771"/>
        <source>Check my setup</source>
        <translation>Vérifier ma configuration</translation>
    </message>
</context>
<context>
    <name>Languages</name>
    <message>
        <location filename="../params.py" line="66"/>
        <source>Auto-detect</source>
        <translation>Détection automatique</translation>
    </message>
    <message>
        <location filename="../params.py" line="67"/>
        <source>Afrikaans</source>
        <translation>Afrikaans</translation>
    </message>
    <message>
        <location filename="../params.py" line="68"/>
        <source>Amharic</source>
        <translation>Amharique</translation>
    </message>
    <message>
        <location filename="../params.py" line="69"/>
        <source>Arabic</source>
        <translation>Arabe</translation>
    </message>
    <message>
        <location filename="../params.py" line="70"/>
        <source>Assamese</source>
        <translation>Assamais</translation>
    </message>
    <message>
        <location filename="../params.py" line="71"/>
        <source>Azerbaijani</source>
        <translation>Azéri</translation>
    </message>
    <message>
        <location filename="../params.py" line="72"/>
        <source>Bashkir</source>
        <translation>Bachkir</translation>
    </message>
    <message>
        <location filename="../params.py" line="73"/>
        <source>Belarusian</source>
        <translation>Biélorusse</translation>
    </message>
    <message>
        <location filename="../params.py" line="74"/>
        <source>Bulgarian</source>
        <translation>Bulgare</translation>
    </message>
    <message>
        <location filename="../params.py" line="75"/>
        <source>Bengali</source>
        <translation>Bengali</translation>
    </message>
    <message>
        <location filename="../params.py" line="76"/>
        <source>Tibetan</source>
        <translation>Tibétain</translation>
    </message>
    <message>
        <location filename="../params.py" line="77"/>
        <source>Breton</source>
        <translation>Breton</translation>
    </message>
    <message>
        <location filename="../params.py" line="78"/>
        <source>Bosnian</source>
        <translation>Bosniaque</translation>
    </message>
    <message>
        <location filename="../params.py" line="79"/>
        <source>Catalan</source>
        <translation>Catalan</translation>
    </message>
    <message>
        <location filename="../params.py" line="80"/>
        <source>Czech</source>
        <translation>Tchèque</translation>
    </message>
    <message>
        <location filename="../params.py" line="81"/>
        <source>Welsh</source>
        <translation>Gallois</translation>
    </message>
    <message>
        <location filename="../params.py" line="82"/>
        <source>Danish</source>
        <translation>Danois</translation>
    </message>
    <message>
        <location filename="../params.py" line="83"/>
        <source>German</source>
        <translation>Allemand</translation>
    </message>
    <message>
        <location filename="../params.py" line="84"/>
        <source>Greek</source>
        <translation>Grec</translation>
    </message>
    <message>
        <location filename="../params.py" line="85"/>
        <source>English</source>
        <translation>Anglais</translation>
    </message>
    <message>
        <location filename="../params.py" line="86"/>
        <source>Spanish</source>
        <translation>Espagnol</translation>
    </message>
    <message>
        <location filename="../params.py" line="87"/>
        <source>Estonian</source>
        <translation>Estonien</translation>
    </message>
    <message>
        <location filename="../params.py" line="88"/>
        <source>Basque</source>
        <translation>Basque</translation>
    </message>
    <message>
        <location filename="../params.py" line="89"/>
        <source>Persian</source>
        <translation>Persan</translation>
    </message>
    <message>
        <location filename="../params.py" line="90"/>
        <source>Finnish</source>
        <translation>Finnois</translation>
    </message>
    <message>
        <location filename="../params.py" line="91"/>
        <source>Faroese</source>
        <translation>Féroïen</translation>
    </message>
    <message>
        <location filename="../params.py" line="92"/>
        <source>French</source>
        <translation>Français</translation>
    </message>
    <message>
        <location filename="../params.py" line="93"/>
        <source>Galician</source>
        <translation>Galicien</translation>
    </message>
    <message>
        <location filename="../params.py" line="94"/>
        <source>Gujarati</source>
        <translation>Gujarati</translation>
    </message>
    <message>
        <location filename="../params.py" line="95"/>
        <source>Hausa</source>
        <translation>Haoussa</translation>
    </message>
    <message>
        <location filename="../params.py" line="96"/>
        <source>Hawaiian</source>
        <translation>Hawaïen</translation>
    </message>
    <message>
        <location filename="../params.py" line="97"/>
        <source>Hebrew</source>
        <translation>Hébreu</translation>
    </message>
    <message>
        <location filename="../params.py" line="98"/>
        <source>Hindi</source>
        <translation>Hindi</translation>
    </message>
    <message>
        <location filename="../params.py" line="99"/>
        <source>Croatian</source>
        <translation>Croate</translation>
    </message>
    <message>
        <location filename="../params.py" line="100"/>
        <source>Haitian Creole</source>
        <translation>Créole haïtien</translation>
    </message>
    <message>
        <location filename="../params.py" line="101"/>
        <source>Hungarian</source>
        <translation>Hongrois</translation>
    </message>
    <message>
        <location filename="../params.py" line="102"/>
        <source>Armenian</source>
        <translation>Arménien</translation>
    </message>
    <message>
        <location filename="../params.py" line="103"/>
        <source>Indonesian</source>
        <translation>Indonésien</translation>
    </message>
    <message>
        <location filename="../params.py" line="104"/>
        <source>Icelandic</source>
        <translation>Islandais</translation>
    </message>
    <message>
        <location filename="../params.py" line="105"/>
        <source>Italian</source>
        <translation>Italien</translation>
    </message>
    <message>
        <location filename="../params.py" line="106"/>
        <source>Japanese</source>
        <translation>Japonais</translation>
    </message>
    <message>
        <location filename="../params.py" line="107"/>
        <source>Javanese</source>
        <translation>Javanais</translation>
    </message>
    <message>
        <location filename="../params.py" line="108"/>
        <source>Georgian</source>
        <translation>Géorgien</translation>
    </message>
    <message>
        <location filename="../params.py" line="109"/>
        <source>Kazakh</source>
        <translation>Kazakh</translation>
    </message>
    <message>
        <location filename="../params.py" line="110"/>
        <source>Khmer</source>
        <translation>Khmer</translation>
    </message>
    <message>
        <location filename="../params.py" line="111"/>
        <source>Kannada</source>
        <translation>Kannada</translation>
    </message>
    <message>
        <location filename="../params.py" line="112"/>
        <source>Korean</source>
        <translation>Coréen</translation>
    </message>
    <message>
        <location filename="../params.py" line="113"/>
        <source>Latin</source>
        <translation>Latin</translation>
    </message>
    <message>
        <location filename="../params.py" line="114"/>
        <source>Luxembourgish</source>
        <translation>Luxembourgeois</translation>
    </message>
    <message>
        <location filename="../params.py" line="115"/>
        <source>Lingala</source>
        <translation>Lingala</translation>
    </message>
    <message>
        <location filename="../params.py" line="116"/>
        <source>Lao</source>
        <translation>Lao</translation>
    </message>
    <message>
        <location filename="../params.py" line="117"/>
        <source>Lithuanian</source>
        <translation>Lituanien</translation>
    </message>
    <message>
        <location filename="../params.py" line="118"/>
        <source>Latvian</source>
        <translation>Letton</translation>
    </message>
    <message>
        <location filename="../params.py" line="119"/>
        <source>Malagasy</source>
        <translation>Malgache</translation>
    </message>
    <message>
        <location filename="../params.py" line="120"/>
        <source>Maori</source>
        <translation>Maori</translation>
    </message>
    <message>
        <location filename="../params.py" line="121"/>
        <source>Macedonian</source>
        <translation>Macédonien</translation>
    </message>
    <message>
        <location filename="../params.py" line="122"/>
        <source>Malayalam</source>
        <translation>Malayalam</translation>
    </message>
    <message>
        <location filename="../params.py" line="123"/>
        <source>Mongolian</source>
        <translation>Mongol</translation>
    </message>
    <message>
        <location filename="../params.py" line="124"/>
        <source>Marathi</source>
        <translation>Marathi</translation>
    </message>
    <message>
        <location filename="../params.py" line="125"/>
        <source>Malay</source>
        <translation>Malais</translation>
    </message>
    <message>
        <location filename="../params.py" line="126"/>
        <source>Maltese</source>
        <translation>Maltais</translation>
    </message>
    <message>
        <location filename="../params.py" line="127"/>
        <source>Myanmar</source>
        <translation>Birman</translation>
    </message>
    <message>
        <location filename="../params.py" line="128"/>
        <source>Nepali</source>
        <translation>Népalais</translation>
    </message>
    <message>
        <location filename="../params.py" line="129"/>
        <source>Dutch</source>
        <translation>Néerlandais</translation>
    </message>
    <message>
        <location filename="../params.py" line="130"/>
        <source>Nynorsk</source>
        <translation>Norvégien nynorsk</translation>
    </message>
    <message>
        <location filename="../params.py" line="131"/>
        <source>Norwegian</source>
        <translation>Norvégien</translation>
    </message>
    <message>
        <location filename="../params.py" line="132"/>
        <source>Occitan</source>
        <translation>Occitan</translation>
    </message>
    <message>
        <location filename="../params.py" line="133"/>
        <source>Punjabi</source>
        <translation>Pendjabi</translation>
    </message>
    <message>
        <location filename="../params.py" line="134"/>
        <source>Polish</source>
        <translation>Polonais</translation>
    </message>
    <message>
        <location filename="../params.py" line="135"/>
        <source>Pashto</source>
        <translation>Pachto</translation>
    </message>
    <message>
        <location filename="../params.py" line="136"/>
        <source>Portuguese</source>
        <translation>Portugais</translation>
    </message>
    <message>
        <location filename="../params.py" line="137"/>
        <source>Romanian</source>
        <translation>Roumain</translation>
    </message>
    <message>
        <location filename="../params.py" line="138"/>
        <source>Russian</source>
        <translation>Russe</translation>
    </message>
    <message>
        <location filename="../params.py" line="139"/>
        <source>Sanskrit</source>
        <translation>Sanskrit</translation>
    </message>
    <message>
        <location filename="../params.py" line="140"/>
        <source>Sindhi</source>
        <translation>Sindhi</translation>
    </message>
    <message>
        <location filename="../params.py" line="141"/>
        <source>Sinhala</source>
        <translation>Cingalais</translation>
    </message>
    <message>
        <location filename="../params.py" line="142"/>
        <source>Slovak</source>
        <translation>Slovaque</translation>
    </message>
    <message>
        <location filename="../params.py" line="143"/>
        <source>Slovenian</source>
        <translation>Slovène</translation>
    </message>
    <message>
        <location filename="../params.py" line="144"/>
        <source>Shona</source>
        <translation>Shona</translation>
    </message>
    <message>
        <location filename="../params.py" line="145"/>
        <source>Somali</source>
        <translation>Somali</translation>
    </message>
    <message>
        <location filename="../params.py" line="146"/>
        <source>Albanian</source>
        <translation>Albanais</translation>
    </message>
    <message>
        <location filename="../params.py" line="147"/>
        <source>Serbian</source>
        <translation>Serbe</translation>
    </message>
    <message>
        <location filename="../params.py" line="148"/>
        <source>Sundanese</source>
        <translation>Soundanais</translation>
    </message>
    <message>
        <location filename="../params.py" line="149"/>
        <source>Swedish</source>
        <translation>Suédois</translation>
    </message>
    <message>
        <location filename="../params.py" line="150"/>
        <source>Swahili</source>
        <translation>Swahili</translation>
    </message>
    <message>
        <location filename="../params.py" line="151"/>
        <source>Tamil</source>
        <translation>Tamoul</translation>
    </message>
    <message>
        <location filename="../params.py" line="152"/>
        <source>Telugu</source>
        <translation>Télougou</translation>
    </message>
    <message>
        <location filename="../params.py" line="153"/>
        <source>Tajik</source>
        <translation>Tadjik</translation>
    </message>
    <message>
        <location filename="../params.py" line="154"/>
        <source>Thai</source>
        <translation>Thaï</translation>
    </message>
    <message>
        <location filename="../params.py" line="155"/>
        <source>Turkmen</source>
        <translation>Turkmène</translation>
    </message>
    <message>
        <location filename="../params.py" line="156"/>
        <source>Tagalog</source>
        <translation>Tagalog</translation>
    </message>
    <message>
        <location filename="../params.py" line="157"/>
        <source>Turkish</source>
        <translation>Turc</translation>
    </message>
    <message>
        <location filename="../params.py" line="158"/>
        <source>Tatar</source>
        <translation>Tatar</translation>
    </message>
    <message>
        <location filename="../params.py" line="159"/>
        <source>Ukrainian</source>
        <translation>Ukrainien</translation>
    </message>
    <message>
        <location filename="../params.py" line="160"/>
        <source>Urdu</source>
        <translation>Ourdou</translation>
    </message>
    <message>
        <location filename="../params.py" line="161"/>
        <source>Uzbek</source>
        <translation>Ouzbek</translation>
    </message>
    <message>
        <location filename="../params.py" line="162"/>
        <source>Vietnamese</source>
        <translation>Vietnamien</translation>
    </message>
    <message>
        <location filename="../params.py" line="163"/>
        <source>Yiddish</source>
        <translation>Yiddish</translation>
    </message>
    <message>
        <location filename="../params.py" line="164"/>
        <source>Yoruba</source>
        <translation>Yoruba</translation>
    </message>
    <message>
        <location filename="../params.py" line="165"/>
        <source>Cantonese</source>
        <translation>Cantonais</translation>
    </message>
    <message>
        <location filename="../params.py" line="166"/>
        <source>Chinese</source>
        <translation>Chinois</translation>
    </message>
</context>
<context>
    <name>LivePanel</name>
    <message>
        <location filename="../task_tab.py" line="2491"/>
        <location filename="../task_tab.py" line="2518"/>
        <source>● Start recording</source>
        <translation>● Démarrer l’enregistrement</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2499"/>
        <location filename="../task_tab.py" line="2526"/>
        <source>Live transcript will appear here once recording starts…</source>
        <translation>La transcription en temps réel apparaîtra ici dès le début de l’enregistrement…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2518"/>
        <source>■ Stop recording</source>
        <translation>■ Arrêter l’enregistrement</translation>
    </message>
</context>
<context>
    <name>LiveTranscriptionWindow</name>
    <message>
        <location filename="../task_tab.py" line="1825"/>
        <location filename="../task_tab.py" line="1939"/>
        <source>Scribby — Live transcription</source>
        <translation>Scribby — Transcription en temps réel</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1834"/>
        <location filename="../task_tab.py" line="1940"/>
        <source>Live</source>
        <translation>En temps réel</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1834"/>
        <location filename="../task_tab.py" line="1940"/>
        <source>Summary</source>
        <translation>Résumé</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1852"/>
        <location filename="../task_tab.py" line="1943"/>
        <source>Search live transcript…</source>
        <translation>Rechercher dans la transcription…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1881"/>
        <location filename="../task_tab.py" line="1944"/>
        <source>Generate summary</source>
        <translation>Générer un résumé</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2034"/>
        <source>Generating summary…</source>
        <translation>Génération du résumé…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2036"/>
        <source>(empty summary)</source>
        <translation>(résumé vide)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2038"/>
        <source>Summary failed: {error}</source>
        <translation>Impossible de générer le résumé&#xa0;: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="2075"/>
        <source>%n match(es)</source>
        <translation>
            <numerusform>%n correspondance</numerusform>
            <numerusform>%n correspondances</numerusform>
        </translation>
    </message>
</context>
<context>
    <name>MainWindow</name>
    <message>
        <location filename="../main.py" line="491"/>
        <source>Stop recording?</source>
        <translation>Arrêter l’enregistrement&#xa0;?</translation>
    </message>
    <message numerus="yes">
        <location filename="../main.py" line="493"/>
        <source>Scribby is still recording from your microphone. Closing Scribby stops the recording. What was recorded so far is not transcribed: it stays in the temp folder and is deleted automatically after %n hour(s).

Stop recording and close Scribby?</source>
        <translation>
            <numerusform>Scribby enregistre toujours depuis votre microphone. La fermeture de Scribby arrête l’enregistrement. Ce qui a été enregistré jusqu’ici n’est pas transcrit&#xa0;: cela reste dans le dossier temporaire et est supprimé automatiquement après %n heure.

Arrêter l’enregistrement et fermer Scribby&#xa0;?</numerusform>
            <numerusform>Scribby enregistre toujours depuis votre microphone. La fermeture de Scribby arrête l’enregistrement. Ce qui a été enregistré jusqu’ici n’est pas transcrit&#xa0;: cela reste dans le dossier temporaire et est supprimé automatiquement après %n heures.

Arrêter l’enregistrement et fermer Scribby&#xa0;?</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../main.py" line="507"/>
        <source>Transcription running</source>
        <translation>Transcription en cours</translation>
    </message>
    <message>
        <location filename="../main.py" line="508"/>
        <source>Transcription is still running. Stop it and close?</source>
        <translation>La transcription est toujours en cours. L’arrêter et fermer&#xa0;?</translation>
    </message>
    <message>
        <location filename="../main.py" line="518"/>
        <source>Summary running</source>
        <translation>Génération du résumé en cours</translation>
    </message>
    <message>
        <location filename="../main.py" line="520"/>
        <source>Summary generation is still running. Stop it and close?

It may take a few seconds to actually stop -- a single in-progress generation step can&apos;t be interrupted instantly (see SummarizeWorker.stop()).</source>
        <translation>La génération du résumé est toujours en cours. L’arrêter et fermer&#xa0;?

L’arrêt peut prendre quelques secondes — une étape de génération déjà en cours ne peut pas être interrompue instantanément (voir SummarizeWorker.stop()).</translation>
    </message>
</context>
<context>
    <name>PIIPatternEditDialog</name>
    <message>
        <location filename="../settings_tab.py" line="617"/>
        <source>Edit PII pattern</source>
        <translation>Modifier le motif PII</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="617"/>
        <source>New PII pattern</source>
        <translation>Nouveau motif PII</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="627"/>
        <source>Label</source>
        <translation>Libellé</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="632"/>
        <source>Pattern (regular expression)</source>
        <translation>Motif (expression régulière)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="646"/>
        <source>Cancel</source>
        <translation>Annuler</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="650"/>
        <source>Save</source>
        <translation>Enregistrer</translation>
    </message>
</context>
<context>
    <name>PIIPatterns</name>
    <message>
        <location filename="../pii_patterns.py" line="172"/>
        <location filename="../pii_patterns.py" line="205"/>
        <source>Label and pattern can&apos;t be empty.</source>
        <extracomment>Shown in the custom PII pattern edit dialog when Save is pressed with an empty label or an empty pattern.</extracomment>
        <translation>Le libellé et le motif ne peuvent pas être vides.</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="178"/>
        <location filename="../pii_patterns.py" line="211"/>
        <source>Not a valid regular expression: {error}</source>
        <extracomment>Custom PII pattern edit dialog. {error} is Python&apos;s own (English) regex error, e.g. &quot;missing ), unterminated subpattern at position 3&quot;.</extracomment>
        <translation>Expression régulière non valide&#xa0;: {error}</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="182"/>
        <location filename="../pii_patterns.py" line="215"/>
        <source>This pattern contains a repeated group that is itself repeated internally (e.g. &quot;(x+)+&quot;), a shape known to cause catastrophic slowdown on certain input. Rewrite it without nesting a quantifier inside a repeated group.</source>
        <extracomment>Custom PII pattern edit dialog. &quot;(x+)+&quot; is regex syntax: keep it as is.</extracomment>
        <translation>Ce motif contient un groupe répété qui est lui-même répété en interne (par exemple «&#xa0;(x+)+&#xa0;»), une forme connue pour provoquer un ralentissement catastrophique sur certaines entrées. Réécrivez-le sans imbriquer de quantificateur dans un groupe répété.</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="192"/>
        <location filename="../pii_patterns.py" line="230"/>
        <source>A pattern labeled &quot;{label}&quot; already exists.</source>
        <extracomment>Custom PII pattern edit dialog. {label} is the label the user typed.</extracomment>
        <translation>Un motif libellé «&#xa0;{label}&#xa0;» existe déjà.</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="225"/>
        <source>Pattern &quot;{pattern_id}&quot; no longer exists.</source>
        <extracomment>Custom PII pattern edit dialog: the pattern was deleted (e.g. in another Scribby window) while it was being edited. {pattern_id} is its file id.</extracomment>
        <translation>Le motif «&#xa0;{pattern_id}&#xa0;» n’existe plus.</translation>
    </message>
</context>
<context>
    <name>RedactionWorker</name>
    <message>
        <location filename="../workers.py" line="1183"/>
        <source>Failed to start redaction: {error}</source>
        <extracomment>Quoted in the &quot;Couldn&apos;t export redacted transcript&quot; dialog. {error} is the operating system&apos;s error text.</extracomment>
        <translation>Impossible de démarrer le masquage&#xa0;: {error}</translation>
    </message>
    <message>
        <location filename="../workers.py" line="1200"/>
        <source>exit code {code}</source>
        <extracomment>Quoted in the &quot;Couldn&apos;t export redacted transcript&quot; dialog when the redaction helper process failed without saying why. {code} is its numeric exit code.</extracomment>
        <translation>code de sortie {code}</translation>
    </message>
</context>
<context>
    <name>RenameSpeakersDialog</name>
    <message>
        <location filename="../task_tab.py" line="2159"/>
        <source>Rename speakers</source>
        <translation>Renommer les intervenants</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2180"/>
        <source>No transcript result available to rename speakers in — run a transcription first (or check that its _result.json file still exists).</source>
        <translation>Aucun résultat de transcription disponible pour renommer les intervenants — lancez d&apos;abord une transcription (ou vérifiez que son fichier _result.json existe toujours).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2198"/>
        <location filename="../task_tab.py" line="2295"/>
        <source>Cancel</source>
        <translation>Annuler</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2202"/>
        <source>Save</source>
        <translation>Enregistrer</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2249"/>
        <source>{speaker} →</source>
        <translation>{speaker} →</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2265"/>
        <source>Suggested match: was &quot;{speaker}&quot; — {confidence:.0f}% confidence</source>
        <translation>Correspondance suggérée&#xa0;: c’était «&#xa0;{speaker}&#xa0;» — confiance de {confidence:.0f}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2275"/>
        <source>Save this voice as a profile</source>
        <translation>Enregistrer cette voix comme profil</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2286"/>
        <source>Replace voice profile?</source>
        <translation>Remplacer le profil vocal&#xa0;?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2292"/>
        <source>The voice profile &quot;{name}&quot; holds only one voiceprint. Replace it with the voice of {speaker}?</source>
        <extracomment>Asked when a profile with this name exists, or when two speakers in the dialog are being saved under one name.</extracomment>
        <translation>Le profil vocal «&#xa0;{name}&#xa0;» ne contient qu’une seule empreinte vocale. La remplacer par la voix de {speaker}&#xa0;?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2294"/>
        <source>Replace</source>
        <translation>Remplacer</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2341"/>
        <source>Couldn&apos;t save renamed speakers</source>
        <translation>Impossible d’enregistrer les intervenants renommés</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2343"/>
        <source>Renaming failed while writing to disk: {error}

Check that the output files aren&apos;t open in another program and the destination is writable, then try again.</source>
        <translation>Échec de l&apos;écriture du renommage sur le disque&#xa0;: {error}

Vérifiez que les fichiers de sortie ne sont pas ouverts dans un autre programme et que la destination est accessible en écriture, puis réessayez.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2319"/>
        <location filename="../task_tab.py" line="2376"/>
        <location filename="../task_tab.py" line="2389"/>
        <source>Couldn&apos;t save voice profile</source>
        <translation>Impossible d’enregistrer le profil vocal</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2391"/>
        <source>Saving this voice profile failed while writing to disk: {error}

This can happen if another Scribby window saved a profile with the same name at the same moment. Try again.</source>
        <translation>Échec de l’enregistrement de ce profil vocal sur le disque&#xa0;: {error}

Cela peut se produire si une autre fenêtre de Scribby a enregistré un profil du même nom au même moment. Réessayez.</translation>
    </message>
</context>
<context>
    <name>SettingsDialog</name>
    <message>
        <location filename="../main.py" line="209"/>
        <location filename="../main.py" line="212"/>
        <source>Settings</source>
        <translation>Paramètres</translation>
    </message>
</context>
<context>
    <name>SettingsTab</name>
    <message>
        <location filename="../settings_tab.py" line="802"/>
        <source>Computation precision, trading quality for speed/memory. int8 = most economical, noticeable quality loss. int8_float16 = economical, minimal quality loss (usual GPU choice). float16 = more accurate, more VRAM. float32 = max accuracy, very memory-hungry. On CPU only int8 makes sense.</source>
        <translation>Précision de calcul, un compromis entre qualité et vitesse/mémoire. int8 = le plus économique, perte de qualité notable. int8_float16 = économique, perte de qualité minime (choix courant sur GPU). float16 = plus précis, plus de VRAM. float32 = précision maximale, très gourmand en mémoire. Sur CPU, seul int8 a du sens.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="809"/>
        <source>How many transcription candidates the model considers before picking the best one. 1 = fast but more errors. 5 = default, good balance. 8-10 = slightly more accurate but noticeably slower.</source>
        <translation>Nombre de candidats de transcription que le modèle envisage avant de choisir le meilleur. 1 = rapide mais plus d&apos;erreurs. 5 = valeur par défaut, bon compromis. 8-10 = un peu plus précis mais nettement plus lent.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="814"/>
        <source>Language spoken in the recording. Specifying it is more accurate than auto. auto = model detects it itself, useful when unknown in advance, but can be less accurate on mixed speech. Type to search the full list (faster-whisper&apos;s ~100 supported languages).</source>
        <translation>Langue parlée dans l&apos;enregistrement. La préciser est plus fiable que auto. auto = le modèle la détecte lui-même, utile quand elle est inconnue à l&apos;avance, mais peut être moins précis sur de la parole mixte. Tapez pour rechercher dans la liste complète (les ~100 langues prises en charge par faster-whisper).</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="828"/>
        <source>Where to run computation. cuda = NVIDIA GPU, several times faster. cpu = works everywhere but slowly. If cuda is unavailable, no suitable GPU was found or drivers/libraries are misconfigured.</source>
        <translation>Où exécuter les calculs. cuda = GPU NVIDIA, plusieurs fois plus rapide. cpu = fonctionne partout mais lentement. Si cuda est indisponible, aucun GPU adapté n&apos;a été trouvé ou les pilotes/bibliothèques sont mal configurés.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="834"/>
        <source>Cuts out silent stretches before recognition. Speeds up processing and removes hallucinated text during pauses. Usually best left on.</source>
        <translation>Supprime les passages silencieux avant la reconnaissance. Accélère le traitement et évite le texte halluciné pendant les pauses. En général, mieux vaut le laisser activé.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="839"/>
        <source>Use when the recording has speech in two languages: Scribby picks one of the two for each speech segment. Set the main language in &apos;Language&apos; (not auto). Needs the VAD filter (kept on automatically) and is slower, about 1.4x on large-v3, more on smaller models. Live mode uses only the main language.</source>
        <translation>À utiliser lorsque l’enregistrement contient de la parole dans deux langues&#xa0;: Scribby choisit l’une des deux pour chaque segment de parole. Définissez la langue principale dans «&#xa0;Langue&#xa0;» (pas en détection automatique). Nécessite le filtre VAD (maintenu activé automatiquement) et ralentit le traitement&#xa0;: environ 1,4 fois sur large-v3, davantage sur les modèles plus petits. Le mode en temps réel n’utilise que la langue principale.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="846"/>
        <source>Translates the speech to English text instead of transcribing it in its original language (faster-whisper&apos;s own task=translate, not a separate translation pass). Output filenames get an &apos;_en&apos; suffix, so a translated run never overwrites a plain transcription of the same file.</source>
        <translation>Traduit la parole en texte anglais au lieu de la transcrire dans sa langue d&apos;origine (le mode task=translate propre à faster-whisper, pas une passe de traduction séparée). Les noms des fichiers de sortie reçoivent le suffixe «&#xa0;_en&#xa0;», donc un lancement traduit n&apos;écrase jamais une transcription simple du même fichier.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="853"/>
        <source>After a run, suggests renaming a detected speaker to a name you&apos;ve previously confirmed (e.g. &apos;Speaker 1&apos; -&gt; &apos;Nikolai&apos;), based on voice similarity -- never automatic, always a suggestion you confirm in the Rename speakers dialog. When on, the app computes and can save a voice profile for EVERY speaker in a recording you confirm, not just your own voice -- other participants may not know this is happening. Getting their consent is your responsibility, the same way it already is for recording the conversation at all. Off by default. Saved profiles are listed below and can be deleted at any time, including after turning this off.</source>
        <translation>Après un lancement, propose de renommer un intervenant détecté avec un nom que vous avez déjà confirmé auparavant (par exemple «&#xa0;Speaker 1&#xa0;» -&gt; «&#xa0;Nikolai&#xa0;»), sur la base de la similarité vocale — jamais automatique, toujours une suggestion que vous confirmez dans la boîte de dialogue Renommer les intervenants. Une fois activée, l&apos;application calcule et peut enregistrer un profil vocal pour CHAQUE intervenant d&apos;un enregistrement que vous confirmez, pas seulement votre propre voix — les autres participants peuvent ne pas savoir que cela se produit. Obtenir leur consentement est de votre responsabilité, tout comme pour l&apos;enregistrement de la conversation elle-même. Désactivé par défaut. Les profils enregistrés sont listés ci-dessous et peuvent être supprimés à tout moment, y compris après la désactivation de cette fonction.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="879"/>
        <source>After transcription finishes, also generate a text summary using a local LLM (llama.cpp). Runs after speech recognition/diarization are done and their GPU memory is freed, so it doesn&apos;t compete with them for VRAM. Needs a one-time model download (see &apos;Summary model&apos; below for sizes).</source>
        <translation>Une fois la transcription terminée, génère aussi un résumé texte à l&apos;aide d&apos;un LLM local (llama.cpp). S&apos;exécute une fois la reconnaissance vocale/la diarisation terminées et leur mémoire GPU libérée, donc n&apos;entre pas en concurrence avec elles pour la VRAM. Nécessite un téléchargement de modèle ponctuel (voir «&#xa0;Modèle de résumé&#xa0;» ci-dessous pour les tailles).</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="892"/>
        <source>Which local LLM to use for the summary. Hover an item in the list for what it&apos;s best for.</source>
        <translation>Quel LLM local utiliser pour le résumé. Survolez un élément de la liste pour voir à quoi il est le mieux adapté.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="898"/>
        <source>The section structure the summary is written to (Overview, Key topics, Decisions, ...). &apos;Add template...&apos; lets you use your own structure from a .md file; &apos;Export&apos; saves the selected template&apos;s markdown so you can inspect or edit it.</source>
        <translation>La structure de sections dans laquelle le résumé est rédigé (Overview, Key topics, Decisions, ...). «&#xa0;Ajouter un gabarit...&#xa0;» permet d&apos;utiliser votre propre structure depuis un fichier .md&#xa0;; «&#xa0;Exporter&#xa0;» enregistre le markdown du gabarit sélectionné pour pouvoir l&apos;inspecter ou le modifier.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="920"/>
        <location filename="../settings_tab.py" line="3025"/>
        <source>Settings</source>
        <translation>Paramètres</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="928"/>
        <location filename="../settings_tab.py" line="963"/>
        <location filename="../settings_tab.py" line="3027"/>
        <location filename="../settings_tab.py" line="3032"/>
        <source>Recognition</source>
        <translation>Reconnaissance</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="928"/>
        <location filename="../settings_tab.py" line="3027"/>
        <source>Privacy</source>
        <translation>Confidentialité</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="929"/>
        <location filename="../settings_tab.py" line="1290"/>
        <location filename="../settings_tab.py" line="3028"/>
        <location filename="../settings_tab.py" line="3098"/>
        <source>Summarization</source>
        <translation>Génération de résumé</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="929"/>
        <location filename="../settings_tab.py" line="3028"/>
        <source>General</source>
        <translation>Général</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="975"/>
        <location filename="../settings_tab.py" line="3033"/>
        <source>Engine</source>
        <extracomment>Settings -&gt; Recognition: the choice between Whisper, GigaAM and Parakeet.</extracomment>
        <translation>Moteur</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="990"/>
        <location filename="../settings_tab.py" line="3036"/>
        <source>Model</source>
        <translation>Modèle</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="992"/>
        <location filename="../settings_tab.py" line="3038"/>
        <source>Precision</source>
        <translation>Précision</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="999"/>
        <location filename="../settings_tab.py" line="3040"/>
        <source>Beam size</source>
        <translation>Taille du faisceau (beam size)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1059"/>
        <location filename="../settings_tab.py" line="3044"/>
        <source>Language</source>
        <translation>Langue</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1070"/>
        <location filename="../settings_tab.py" line="3046"/>
        <source>Second language</source>
        <translation>Seconde langue</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1071"/>
        <location filename="../settings_tab.py" line="3047"/>
        <source>The recording has speech in two languages</source>
        <translation>L’enregistrement contient de la parole dans deux langues</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1075"/>
        <location filename="../settings_tab.py" line="3049"/>
        <source>Other language</source>
        <translation>Autre langue</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1085"/>
        <location filename="../settings_tab.py" line="3053"/>
        <source>Translate to English</source>
        <translation>Traduire en anglais</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1086"/>
        <location filename="../settings_tab.py" line="3054"/>
        <source>Output text in English instead of the spoken language</source>
        <translation>Afficher le texte en anglais au lieu de la langue parlée</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1093"/>
        <location filename="../settings_tab.py" line="3056"/>
        <source>Terms glossary</source>
        <translation>Glossaire de termes</translation>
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
        <translation>Périphérique</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1106"/>
        <location filename="../settings_tab.py" line="3061"/>
        <source>VAD filter</source>
        <translation>Filtre VAD</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1106"/>
        <location filename="../settings_tab.py" line="3062"/>
        <source>Skip stretches without speech</source>
        <translation>Ignorer les passages sans parole</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1113"/>
        <location filename="../settings_tab.py" line="3064"/>
        <source>Reset to recommended</source>
        <translation>Réinitialiser aux valeurs recommandées</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1121"/>
        <location filename="../settings_tab.py" line="1695"/>
        <location filename="../settings_tab.py" line="3066"/>
        <source>Terminology presets</source>
        <translation>Préréglages de terminologie</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1137"/>
        <location filename="../settings_tab.py" line="1268"/>
        <location filename="../settings_tab.py" line="3067"/>
        <location filename="../settings_tab.py" line="3094"/>
        <source>New…</source>
        <translation>Nouveau…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1140"/>
        <location filename="../settings_tab.py" line="1271"/>
        <location filename="../settings_tab.py" line="3068"/>
        <location filename="../settings_tab.py" line="3095"/>
        <source>Edit…</source>
        <translation>Modifier…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1143"/>
        <location filename="../settings_tab.py" line="1211"/>
        <location filename="../settings_tab.py" line="1274"/>
        <location filename="../settings_tab.py" line="3069"/>
        <location filename="../settings_tab.py" line="3084"/>
        <location filename="../settings_tab.py" line="3096"/>
        <source>Delete</source>
        <translation>Supprimer</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1165"/>
        <location filename="../settings_tab.py" line="1696"/>
        <location filename="../settings_tab.py" line="3072"/>
        <source>Voice identification</source>
        <translation>Identification vocale</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1176"/>
        <location filename="../settings_tab.py" line="3073"/>
        <source>Recognize speakers across recordings</source>
        <translation>Reconnaître les intervenants d’un enregistrement à l’autre</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1177"/>
        <location filename="../settings_tab.py" line="3074"/>
        <source>Saves a voice profile for everyone in the recording, not just you</source>
        <translation>Enregistre un profil vocal pour tous les participants de l’enregistrement, pas seulement le vôtre</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1208"/>
        <location filename="../settings_tab.py" line="3083"/>
        <source>Rename…</source>
        <translation>Renommer…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1233"/>
        <location filename="../settings_tab.py" line="1697"/>
        <location filename="../settings_tab.py" line="3087"/>
        <source>PII masking</source>
        <translation>Masquage des données personnelles</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1244"/>
        <location filename="../settings_tab.py" line="3088"/>
        <source>Mask PII in redacted export</source>
        <translation>Masquer les données personnelles dans l’export masqué</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1245"/>
        <location filename="../settings_tab.py" line="3089"/>
        <source>Phone/email/card/ID numbers -- built-in patterns plus your own</source>
        <translation>Numéros de téléphone/e-mail/carte/pièce d’identité — motifs intégrés plus les vôtres</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1255"/>
        <location filename="../settings_tab.py" line="3092"/>
        <source>Custom patterns (e.g. case numbers, patient IDs) applied in addition to the built-in detectors above.</source>
        <translation>Motifs personnalisés (par exemple, numéros de dossier, identifiants patient) appliqués en plus des détecteurs intégrés ci-dessus.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1301"/>
        <location filename="../settings_tab.py" line="3099"/>
        <location filename="../task_tab.py" line="1576"/>
        <source>Generate summary</source>
        <translation>Générer un résumé</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1302"/>
        <location filename="../settings_tab.py" line="3100"/>
        <source>Local LLM, runs after transcription</source>
        <translation>LLM local, s’exécute après la transcription</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1349"/>
        <location filename="../settings_tab.py" line="3102"/>
        <source>Summary model</source>
        <translation>Modèle de résumé</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1350"/>
        <location filename="../settings_tab.py" line="2261"/>
        <source>Picked automatically for this PC</source>
        <translation>Choisi automatiquement pour ce PC</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1392"/>
        <location filename="../settings_tab.py" line="3107"/>
        <source>Add template…</source>
        <translation>Ajouter un gabarit…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1395"/>
        <location filename="../settings_tab.py" line="3108"/>
        <source>Export</source>
        <translation>Exporter</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1381"/>
        <location filename="../settings_tab.py" line="3105"/>
        <source>Summary template</source>
        <translation>Gabarit de résumé</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="820"/>
        <source>Hints the model about expected terminology, so English terms don&apos;t turn into phonetic mush. none = no hint. In a file, the hint affects only the first 30 seconds of speech, unless &apos;Language&apos; is Chinese or Auto-detect and no &apos;Second language&apos; is set. Also used by summarization (see &apos;Summary model&apos; below) if enabled, so the summary doesn&apos;t mangle the same terms.</source>
        <translation>Indique au modèle la terminologie attendue, pour que les termes anglais ne se transforment pas en bouillie phonétique. none = aucune indication. Dans un fichier, l’indication n’agit que sur les 30 premières secondes de parole, sauf si «&#xa0;Langue&#xa0;» est sur «&#xa0;Chinois&#xa0;» ou «&#xa0;Détection automatique&#xa0;» et qu’aucune «&#xa0;Seconde langue&#xa0;» n’est définie. Également utilisé par la génération de résumé (voir «&#xa0;Modèle de résumé&#xa0;» ci-dessous) si elle est activée, pour que le résumé ne déforme pas les mêmes termes.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="866"/>
        <source>Regex-only first pass over common, well-structured PII shapes -- phone numbers, email addresses, credit/debit card numbers, and SSN/passport-shaped national IDs -- plus any custom patterns you add below. This is a best-effort detector, not a guarantee: it can both miss real PII in an unusual format and flag ordinary numbers (a date, a case number) that happen to look like one of these shapes -- always review a redacted export before sharing it. When on, a new &apos;Export redacted&apos; button appears next to the other export buttons; it never changes the existing TXT/SRT/VTT/DOCX/PDF exports, which always stay the full, unredacted transcript.</source>
        <translation>Premier passage basé uniquement sur des expressions régulières, portant sur des formes de données personnelles courantes et bien structurées — numéros de téléphone, adresses e-mail, numéros de carte bancaire et identifiants nationaux au format SSN/passeport — ainsi que sur les motifs personnalisés que vous ajoutez ci-dessous. Ce détecteur fait de son mieux et n’offre aucune garantie&#xa0;: il peut aussi bien manquer des données personnelles réelles dans un format inhabituel que signaler des nombres ordinaires (une date, un numéro de dossier) qui ressemblent par hasard à l’une de ces formes — vérifiez toujours un export masqué avant de le partager. Une fois activé, un nouveau bouton «&#xa0;Exporter en masqué&#xa0;» apparaît à côté des autres boutons d’export&#xa0;; il ne modifie jamais les exports TXT/SRT/VTT/DOCX/PDF existants, qui restent toujours la transcription complète, non masquée.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="907"/>
        <source>Use only models that are already downloaded. Scribby will not contact Hugging Face or GitHub: no downloads, no online integrity checks and no update check. A model that isn&apos;t downloaded yet stops the run with an error until you turn this off.</source>
        <extracomment>Tooltip of Settings -&gt; General -&gt; &quot;Offline mode&quot;. Hugging Face is the model hosting site, GitHub hosts Scribby&apos;s releases (the update check); keep both names as is.</extracomment>
        <translation>Utilise uniquement les modèles déjà téléchargés. Scribby ne contactera ni Hugging Face ni GitHub&#xa0;: ni téléchargements, ni vérifications d’intégrité en ligne, ni recherche de mises à jour. Un modèle pas encore téléchargé interrompt l’exécution avec une erreur jusqu’à ce que vous désactiviez ce mode.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1191"/>
        <location filename="../settings_tab.py" line="3077"/>
        <source>Saved voice profiles. These identify real people. Deleting a profile also removes that voice from the _speakers.json file it was saved from (if Scribby recorded that file). Other _speakers.json files next to your transcripts keep every speaker&apos;s voice until you delete them -- turning this feature off doesn&apos;t delete them.</source>
        <translation>Profils vocaux enregistrés. Ils identifient des personnes réelles. Supprimer un profil retire aussi cette voix du fichier _speakers.json à partir duquel il a été enregistré (si Scribby a mémorisé le chemin de ce fichier). Les autres fichiers _speakers.json situés à côté de vos transcriptions conservent la voix de chaque intervenant jusqu’à ce que vous supprimiez ces fichiers — désactiver cette fonction ne les supprime pas.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1414"/>
        <location filename="../settings_tab.py" line="1424"/>
        <location filename="../settings_tab.py" line="3110"/>
        <location filename="../settings_tab.py" line="3111"/>
        <source>Appearance</source>
        <translation>Apparence</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1434"/>
        <location filename="../settings_tab.py" line="3112"/>
        <source>Interface language</source>
        <translation>Langue de l’interface</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1448"/>
        <location filename="../settings_tab.py" line="3114"/>
        <source>Network</source>
        <extracomment>Settings -&gt; General section header (the Offline mode switch).</extracomment>
        <translation>Réseau</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1458"/>
        <location filename="../settings_tab.py" line="3115"/>
        <source>Offline mode</source>
        <translation>Mode hors ligne</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1460"/>
        <location filename="../settings_tab.py" line="3116"/>
        <source>Use only downloaded models, never go online</source>
        <extracomment>Caption under the &quot;Offline mode&quot; switch.</extracomment>
        <translation>Modèles téléchargés uniquement, jamais en ligne</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1479"/>
        <location filename="../settings_tab.py" line="3119"/>
        <source>Updates</source>
        <extracomment>Settings -&gt; General section header: the installed version and the check for a newer Scribby release.</extracomment>
        <translation>Mises à jour</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1489"/>
        <location filename="../settings_tab.py" line="3121"/>
        <source>Check for updates</source>
        <extracomment>Settings -&gt; General -&gt; Updates button: asks GitHub whether a newer Scribby release exists.</extracomment>
        <translation>Rechercher des mises à jour</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1512"/>
        <location filename="../settings_tab.py" line="3122"/>
        <source>Open release page</source>
        <extracomment>Settings -&gt; General -&gt; Updates link shown with a newer version: opens the Scribby releases page on GitHub in the browser.</extracomment>
        <translation>Ouvrir la page de la version</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1523"/>
        <location filename="../settings_tab.py" line="3123"/>
        <source>Check every week</source>
        <extracomment>Settings -&gt; General -&gt; Updates switch: the automatic check.</extracomment>
        <translation>Vérifier chaque semaine</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1525"/>
        <location filename="../settings_tab.py" line="3124"/>
        <source>When Scribby starts, at most once a week. Never in Offline mode.</source>
        <extracomment>Caption under &quot;Check every week&quot;.</extracomment>
        <translation>Au démarrage de Scribby, au plus une fois par semaine. Jamais en mode hors ligne.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1535"/>
        <location filename="../settings_tab.py" line="3127"/>
        <source>System</source>
        <translation>Système</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1535"/>
        <location filename="../settings_tab.py" line="3128"/>
        <source>Rescan</source>
        <translation>Rescanner</translation>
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
        <translation>Thème sombre</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1680"/>
        <source>Help</source>
        <extracomment>Screen-reader name of the &quot;?&quot; help buttons next to setting labels; the button&apos;s description is the help text itself.</extracomment>
        <translation>Aide</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1971"/>
        <source>{engine} doesn&apos;t recognize {language}, so this run uses Whisper.</source>
        <extracomment>Shown before a run, on the Task tab and in Settings. {engine} is GigaAM or Parakeet, {language} a name from the &quot;Languages&quot; context.</extracomment>
        <translation>{engine} ne reconnaît pas la langue choisie ({language}), cette exécution utilise donc Whisper.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1990"/>
        <source>With {engine}, Language and Precision affect only Live mode. If {engine} doesn&apos;t recognize the chosen language, Whisper is used instead.</source>
        <extracomment>Shown while GigaAM or Parakeet is selected; {engine} is its name. &quot;Language&quot; and &quot;Precision&quot; are the names of two settings on the same page; &quot;Live mode&quot; is the live microphone transcription.</extracomment>
        <translation>Avec {engine}, «&#xa0;Langue&#xa0;» et «&#xa0;Précision&#xa0;» n’affectent que le mode en temps réel. Si {engine} ne reconnaît pas la langue choisie, Whisper est utilisé à la place.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2105"/>
        <source>{engine} can&apos;t translate. Set Engine to Whisper.</source>
        <extracomment>Tooltip. &quot;Engine&quot; is the name of the choice above.</extracomment>
        <translation>{engine} ne peut pas traduire. Réglez «&#xa0;Moteur&#xa0;» sur Whisper.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2333"/>
        <source>None</source>
        <translation>Aucun</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2150"/>
        <source>Pick a specific Language first: two languages can&apos;t be combined with Auto-detect.</source>
        <translation>Choisissez d’abord une langue précise&#xa0;: une seconde langue ne peut pas être combinée avec la détection automatique de la langue.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="794"/>
        <source>Speech recognition model size. Bigger = more accurate but slower and more memory-hungry. tiny/base = rough draft, small/medium = good balance, large-v2/large-v3 = max accuracy, needs a powerful GPU. large-v3-turbo = much faster than large-v3, but it can&apos;t translate to English and is weak on Hindi. With Language on Auto-detect, Scribby can&apos;t warn you about Hindi in advance.</source>
        <translation>Taille du modèle de reconnaissance vocale. Plus grand = plus précis mais plus lent et plus gourmand en mémoire. tiny/base = brouillon, small/medium = bon compromis, large-v2/large-v3 = précision maximale, nécessite un GPU puissant. large-v3-turbo = beaucoup plus rapide que large-v3, mais ne peut pas traduire en anglais et reconnaît mal le hindi. Si «&#xa0;Langue&#xa0;» est sur «&#xa0;Détection automatique&#xa0;», Scribby ne peut pas vous avertir à l’avance pour le hindi.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1979"/>
        <source>Russian and English. No terms glossary or translation.</source>
        <extracomment>Under the choice of recognition model in Settings -&gt; Recognition.</extracomment>
        <translation>Russe et anglais. Sans glossaire de termes ni traduction.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1981"/>
        <source>25 European languages; no Chinese, Hindi or Arabic. No terms glossary or translation.</source>
        <translation>25 langues européennes&#xa0;; ni chinois, ni hindi, ni arabe. Sans glossaire de termes ni traduction.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1977"/>
        <source>About 100 languages.</source>
        <translation>Environ 100 langues.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1834"/>
        <source>Can&apos;t translate to English; on Hindi it can skip sentences.</source>
        <extracomment>Settings -&gt; Recognition, under &quot;Model&quot; while large-v3-turbo is selected.</extracomment>
        <translation>Ne peut pas traduire en anglais&#xa0;; peut sauter des phrases en hindi.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1839"/>
        <source>rough draft</source>
        <extracomment>Follows a model name in the &quot;Model&quot; list: &quot;tiny — rough draft · 75 MB&quot;.</extracomment>
        <translation>brouillon</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1842"/>
        <source>balanced</source>
        <extracomment>Follows a model name in the &quot;Model&quot; list: &quot;small — balanced · 484 MB&quot; (between speed and accuracy).</extracomment>
        <translation>équilibré</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1846"/>
        <source>previous large version</source>
        <extracomment>Follows the model name &quot;large-v2&quot; in the &quot;Model&quot; list.</extracomment>
        <translation>version précédente de large</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1848"/>
        <source>most accurate</source>
        <extracomment>Follows the model name &quot;large-v3&quot; in the &quot;Model&quot; list.</extracomment>
        <translation>le plus précis</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1850"/>
        <source>fast, no translation, weak on Hindi</source>
        <extracomment>Follows the model name &quot;large-v3-turbo&quot; in the &quot;Model&quot; list. Keep it short.</extracomment>
        <translation>rapide, sans traduction, hindi mal reconnu</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1856"/>
        <source>{mb} MB</source>
        <extracomment>Download size of a model, e.g. &quot;484 MB&quot;.</extracomment>
        <translation>{mb} Mo</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1864"/>
        <source>downloaded</source>
        <extracomment>Last part of an item in the &quot;Model&quot; list: this model is already on this computer.</extracomment>
        <translation>téléchargé</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1872"/>
        <source>Economy (int8)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>Économique (int8)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1874"/>
        <source>Balanced (int8_float16)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>Équilibrée (int8_float16)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1876"/>
        <source>High (float16)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>Élevée (float16)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1878"/>
        <source>Maximum (float32)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>Maximale (float32)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1888"/>
        <source>won&apos;t fit (~{gb} GB)</source>
        <extracomment>Settings -&gt; Recognition: why a model or a precision can&apos;t be picked, e.g. &quot;won&apos;t fit (~4.1 GB)&quot;. {gb} is the video memory it needs, or the RAM on the CPU.</extracomment>
        <translation>ne tient pas (environ {gb} Go)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1937"/>
        <source>Not supported on CPU.</source>
        <translation>Non prise en charge sur CPU.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2006"/>
        <location filename="../settings_tab.py" line="2142"/>
        <source>{engine} doesn&apos;t use this setting.</source>
        <extracomment>Tooltip of a turned-off setting. {engine} is GigaAM or Parakeet.</extracomment>
        <translation>{engine} n’utilise pas ce réglage.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2019"/>
        <source>{engine} doesn&apos;t use the glossary. Summaries still do.</source>
        <translation>{engine} n’utilise pas le glossaire. Les résumés l’utilisent toujours.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2108"/>
        <source>The large-v3-turbo model can&apos;t translate. Pick another model, for example large-v3.</source>
        <translation>Le modèle large-v3-turbo ne peut pas traduire. Choisissez un autre modèle, par exemple large-v3.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2146"/>
        <source>Always on with {engine}.</source>
        <extracomment>Tooltip of the VAD filter switch. {engine} is GigaAM or Parakeet.</extracomment>
        <translation>Toujours activé avec {engine}.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2152"/>
        <source>A second language spoken in the recording. VAD filter stays on.</source>
        <translation>Une seconde langue parlée dans l’enregistrement. Le filtre VAD reste activé.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2156"/>
        <source>Always on while a second language is set.</source>
        <translation>Toujours activé tant qu’une seconde langue est définie.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2265"/>
        <source>Recommended for this PC: {model}</source>
        <translation>Recommandé pour ce PC&#xa0;: {model}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2394"/>
        <source>Delete terminology preset</source>
        <translation>Supprimer le préréglage de terminologie</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2395"/>
        <location filename="../settings_tab.py" line="2544"/>
        <source>Delete &quot;{name}&quot;? This can&apos;t be undone.</source>
        <translation>Supprimer «&#xa0;{name}&#xa0;»&#xa0;? Cette action est irréversible.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2419"/>
        <source>{name}  ·  saved {date}</source>
        <translation>{name}  ·  enregistré le {date}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2453"/>
        <source>Rename voice profile</source>
        <translation>Renommer le profil vocal</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2453"/>
        <source>Name</source>
        <translation>Nom</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2459"/>
        <source>Couldn&apos;t rename profile</source>
        <translation>Impossible de renommer le profil</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2470"/>
        <source>Delete voice profile</source>
        <translation>Supprimer le profil vocal</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2472"/>
        <source>Delete the saved voice profile &quot;{name}&quot;? This can&apos;t be undone -- the app will no longer suggest this name for that voice in future recordings.</source>
        <translation>Supprimer le profil vocal enregistré «&#xa0;{name}&#xa0;»&#xa0;? Cette action est irréversible — l’application ne suggérera plus ce nom pour cette voix dans les futurs enregistrements.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2543"/>
        <source>Delete PII pattern</source>
        <translation>Supprimer le motif PII</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2602"/>
        <source>Add summary template</source>
        <translation>Ajouter un gabarit de résumé</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2602"/>
        <location filename="../settings_tab.py" line="2628"/>
        <source>Markdown files (*.md)</source>
        <translation>Fichiers Markdown (*.md)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2609"/>
        <source>Add template</source>
        <translation>Ajouter le gabarit</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2621"/>
        <location filename="../settings_tab.py" line="2639"/>
        <source>Export template</source>
        <translation>Exporter le gabarit</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2626"/>
        <source>Export summary template</source>
        <translation>Exporter le gabarit de résumé</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2639"/>
        <source>Couldn&apos;t save &apos;{path}&apos;: {error}</source>
        <translation>Impossible d&apos;enregistrer «&#xa0;{path}&#xa0;»&#xa0;: {error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2672"/>
        <source>Scanning (first run, ~10s)…</source>
        <translation>Analyse en cours (premier lancement, ~10 s)…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2672"/>
        <source>Scanning…</source>
        <translation>Analyse en cours…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2718"/>
        <source>Failed to run: {error}</source>
        <extracomment>Settings -&gt; System, the GPU row after the hardware scan could not be started. {error} is the operating system&apos;s error text.</extracomment>
        <translation>Échec de l’exécution&#xa0;: {error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2722"/>
        <source>empty output</source>
        <extracomment>Settings -&gt; System, the GPU row after the hardware scan ended without printing a result. Shown after &quot;Error: &quot;.</extracomment>
        <translation>sortie vide</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2725"/>
        <source>Error: {error}</source>
        <translation>Erreur&#xa0;: {error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2735"/>
        <source>{gpu} · CUDA not working</source>
        <translation>{gpu} · CUDA ne fonctionne pas</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2737"/>
        <source>No CUDA detected</source>
        <translation>Aucune CUDA détectée</translation>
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
        <translation>Version installée&#xa0;: {version}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2767"/>
        <source>Turn off Offline mode to check for updates.</source>
        <extracomment>Caption under the installed version while Offline mode is on (the &quot;Check for updates&quot; button is disabled then).</extracomment>
        <translation>Désactivez le mode hors ligne pour rechercher des mises à jour.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2772"/>
        <source>Asks GitHub for the latest version number. GitHub sees your IP address and that the request is from Scribby; no files or settings are sent.</source>
        <extracomment>Caption under the installed version: what the check sends. GitHub is the site that hosts Scribby, keep the name as is. Must stay literally true: the request carries the IP address (as every connection does) and a fixed &quot;Scribby&quot; User-Agent, nothing else.</extracomment>
        <translation>Demande à GitHub le numéro de la dernière version. GitHub voit votre adresse IP et sait que la requête vient de Scribby&#xa0;; aucun fichier ni aucun paramètre n’est envoyé.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2780"/>
        <source>Version {version} is available.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result. {version} is the newer version, digits and dots like 0.2.0.</extracomment>
        <translation>La version {version} est disponible.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2783"/>
        <source>You have the latest version.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: nothing newer exists.</extracomment>
        <translation>Vous avez la dernière version.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2787"/>
        <source>No releases have been published yet.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: the project has not published any release on GitHub yet.</extracomment>
        <translation>Aucune version n’a encore été publiée.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2790"/>
        <source>Couldn&apos;t check for updates. Try again later.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: no network, GitHub did not answer, or the answer could not be read.</extracomment>
        <translation>Impossible de rechercher des mises à jour. Réessayez plus tard.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2823"/>
        <source>Checking for updates…</source>
        <extracomment>Settings -&gt; General -&gt; Updates, while a check the user started runs.</extracomment>
        <translation>Recherche de mises à jour…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1859"/>
        <location filename="../settings_tab.py" line="2732"/>
        <location filename="../settings_tab.py" line="2740"/>
        <source>{gb} GB</source>
        <extracomment>Download size of a model, e.g. &quot;1.5 GB&quot;.</extracomment>
        <translation>{gb} Go</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2747"/>
        <location filename="../settings_tab.py" line="3060"/>
        <source>CUDA not detected</source>
        <translation>CUDA non détectée</translation>
    </message>
</context>
<context>
    <name>SpeakerProfiles</name>
    <message>
        <location filename="../speaker_profiles.py" line="168"/>
        <source>Timed out waiting for another Scribby window to finish saving a voice profile. Try again.</source>
        <extracomment>Shown when saving or renaming a voice profile while another Scribby window holds the profile lock for too long.</extracomment>
        <translation>Délai dépassé en attendant qu’une autre fenêtre de Scribby termine l’enregistrement d’un profil vocal. Réessayez.</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="346"/>
        <location filename="../speaker_profiles.py" line="382"/>
        <source>Name can&apos;t be empty.</source>
        <extracomment>Voice profile save/rename: the name field is empty.</extracomment>
        <translation>Le nom ne peut pas être vide.</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="388"/>
        <source>Profile &quot;{profile_id}&quot; no longer exists.</source>
        <extracomment>Renaming a voice profile that was deleted meanwhile (e.g. in another Scribby window). {profile_id} is the profile&apos;s file id.</extracomment>
        <translation>Le profil «&#xa0;{profile_id}&#xa0;» n’existe plus.</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="356"/>
        <location filename="../speaker_profiles.py" line="395"/>
        <source>A profile named &quot;{name}&quot; already exists.</source>
        <extracomment>Renaming a voice profile. {name} is the new name the user typed.</extracomment>
        <translation>Un profil nommé «&#xa0;{name}&#xa0;» existe déjà.</translation>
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
        <translation>Auto</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="820"/>
        <location filename="../task_tab.py" line="881"/>
        <source>Exact</source>
        <translation>Exact</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="820"/>
        <location filename="../task_tab.py" line="881"/>
        <source>Range</source>
        <translation>Plage</translation>
    </message>
</context>
<context>
    <name>Stepper</name>
    <message>
        <location filename="../task_tab.py" line="752"/>
        <source>Decrease</source>
        <extracomment>Screen-reader name of the &quot;−&quot; button of a numeric stepper (e.g. the speaker count).</extracomment>
        <translation>Diminuer</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="754"/>
        <source>Increase</source>
        <extracomment>Screen-reader name of the &quot;+&quot; button of a numeric stepper (e.g. the speaker count).</extracomment>
        <translation>Augmenter</translation>
    </message>
</context>
<context>
    <name>SummarizeErrors</name>
    <message>
        <location filename="../summary_errors.py" line="59"/>
        <source>The built-in default summary template is missing from the installation (expected at &apos;{path}&apos;).</source>
        <extracomment>The bundled summary template file is missing (a broken installation). {path} is the full path where it was expected; keep it as is.</extracomment>
        <translation>Le gabarit de résumé par défaut intégré est absent de l’installation (attendu à l’emplacement «&#xa0;{path}&#xa0;»).</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="67"/>
        <source>Couldn&apos;t read summary template &apos;{template}&apos;: {error}</source>
        <extracomment>A summary template file could not be read while making a summary or exporting the template. {template} is the template&apos;s name as shown in Settings; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>Impossible de lire le gabarit de résumé «&#xa0;{template}&#xa0;»&#xa0;: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="75"/>
        <source>Summary template &apos;{template}&apos; is %n byte(s), over the {limit}-byte limit for a summary template.</source>
        <extracomment>A summary template in the templates folder is too large to use. %n is the file size in bytes; {template} is the template&apos;s name as shown in Settings; {limit} is the maximum size in bytes (a whole number).</extracomment>
        <translation>
            <numerusform>Le gabarit de résumé «&#xa0;{template}&#xa0;» fait %n octet, ce qui dépasse la limite pour un gabarit de résumé (limite en octets&#xa0;: {limit}).</numerusform>
            <numerusform>Le gabarit de résumé «&#xa0;{template}&#xa0;» fait %n octets, ce qui dépasse la limite pour un gabarit de résumé (limite en octets&#xa0;: {limit}).</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="83"/>
        <source>Summary template &apos;{template}&apos; is empty.</source>
        <extracomment>The chosen summary template file has no text. {template} is the template&apos;s name as shown in Settings.</extracomment>
        <translation>Le gabarit de résumé «&#xa0;{template}&#xa0;» est vide.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="89"/>
        <source>Unknown summary template &apos;{key}&apos;.</source>
        <extracomment>Settings -&gt; Export template: the selected template no longer exists. {key} is the template&apos;s file name without &quot;.md&quot;.</extracomment>
        <translation>Gabarit de résumé inconnu «&#xa0;{key}&#xa0;».</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="95"/>
        <source>&apos;{name}&apos; is not a .md (Markdown) file.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked is not a Markdown file. {name} is the file name. Keep &quot;.md&quot; as is.</extracomment>
        <translation>«&#xa0;{name}&#xa0;» n’est pas un fichier Markdown (.md).</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="102"/>
        <source>Couldn&apos;t read &apos;{path}&apos;: {error}</source>
        <extracomment>Settings -&gt; Add template: the file the user picked could not be read. {path} is its full path; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>Impossible de lire «&#xa0;{path}&#xa0;»&#xa0;: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="109"/>
        <source>&apos;{name}&apos; is %n byte(s) -- summary templates are short structural instructions (section headings + brief notes), not full documents. The limit is {limit} bytes.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked is too large to be a summary template. %n is its size in bytes; {name} is the file name; {limit} is the maximum size in bytes (a whole number).</extracomment>
        <translation>
            <numerusform>«&#xa0;{name}&#xa0;» fait %n octet — les gabarits de résumé sont de courtes instructions structurelles (titres de section et brèves notes), et non des documents complets. La limite, en octets, est {limit}.</numerusform>
            <numerusform>«&#xa0;{name}&#xa0;» fait %n octets — les gabarits de résumé sont de courtes instructions structurelles (titres de section et brèves notes), et non des documents complets. La limite, en octets, est {limit}.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="117"/>
        <source>&apos;{name}&apos; is empty.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked has no text. {name} is the file name.</extracomment>
        <translation>«&#xa0;{name}&#xa0;» est vide.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="124"/>
        <source>Couldn&apos;t copy &apos;{name}&apos; into the templates folder: {error}</source>
        <extracomment>Settings -&gt; Add template: the picked file could not be copied into Scribby&apos;s own templates folder. {name} is the file name; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>Impossible de copier «&#xa0;{name}&#xa0;» dans le dossier des gabarits&#xa0;: {error}</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="134"/>
        <source>The downloaded summary model file &apos;{filename}&apos; ({model}) does not match the SHA256 Hugging Face publishes for it.
  expected: {expected}
  actual:   {actual}
This means a corrupted download or a modified file in the Hugging Face cache. Delete the cached copy (for example with `hf cache delete`) and let Scribby download it again.</source>
        <extracomment>A downloaded summary model file failed its integrity check. {filename} is the model file name; {model} is the model&apos;s name as shown in Settings; {expected} and {actual} are SHA256 checksums (keep the two aligned lines and the indentation). Keep `hf cache delete` as is: it is a command.</extracomment>
        <translation>Le fichier téléchargé du modèle de résumé «&#xa0;{filename}&#xa0;» ({model}) ne correspond pas au SHA256 que Hugging Face publie pour lui.
  attendu&#xa0;: {expected}
  obtenu&#xa0;:  {actual}
Cela signifie que le téléchargement est corrompu ou qu’un fichier du cache de Hugging Face a été modifié. Supprimez la copie en cache (par exemple avec `hf cache delete`) et laissez Scribby la télécharger de nouveau.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="151"/>
        <source>Offline mode is on, and the summary model &apos;{model}&apos; ({repo}) is not downloaded yet, so no summary was made. Turn off Offline mode in Settings -&gt; General to download it (~{gb} GB) with the next summary. You can turn Offline mode back on afterwards.</source>
        <extracomment>Offline mode is on and the summary model has never been downloaded. {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {gb} is the download size in gigabytes, already formatted for your language. &quot;Offline mode&quot;, &quot;Settings&quot; and &quot;General&quot; are the names of the switch, the window and its section: use the same words as there.</extracomment>
        <translation>Le mode hors ligne est activé et le modèle de résumé «&#xa0;{model}&#xa0;» ({repo}) n’est pas encore téléchargé, donc aucun résumé n’a été généré. Désactivez le mode hors ligne dans Paramètres → Général pour le télécharger (environ {gb} Go) lors du prochain résumé. Vous pourrez ensuite réactiver le mode hors ligne.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="162"/>
        <source>Couldn&apos;t download the summary model &apos;{model}&apos; from Hugging Face ({repo}): {error}. Check your internet connection and try again.</source>
        <extracomment>Downloading the summary model failed. {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {error} is the download library&apos;s error text (English).</extracomment>
        <translation>Impossible de télécharger le modèle de résumé «&#xa0;{model}&#xa0;» depuis Hugging Face ({repo})&#xa0;: {error}. Vérifiez votre connexion internet et réessayez.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="172"/>
        <source>Couldn&apos;t download the summary model &apos;{model}&apos; from Hugging Face ({repo}) because of an unexpected error: {error}. Try again; if it happens again, please report this message.</source>
        <extracomment>Downloading the summary model failed for a reason that is NOT a connection problem (e.g. a bug). {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {error} is the error&apos;s type and text (English, keep as is).</extracomment>
        <translation>Impossible de télécharger le modèle de résumé «&#xa0;{model}&#xa0;» depuis Hugging Face ({repo}) à cause d’une erreur inattendue&#xa0;: {error}. Réessayez&#xa0;; si le problème se reproduit, merci de signaler ce message.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="182"/>
        <source>Summaries need NVIDIA&apos;s CUDA 13 cuBLAS libraries (cublas64_13.dll and cublasLt64_13.dll), and they were not found. To fix it, run setup.ps1 again, or reinstall them from the Scribby folder with: {command} -- then restart Scribby. Alternatively, install the NVIDIA CUDA Toolkit 13.x and restart Scribby. Transcription doesn&apos;t need them and still works.</source>
        <extracomment>Summaries need NVIDIA libraries that are not installed. Keep the file names (cublas64_13.dll, cublasLt64_13.dll, setup.ps1) as is. {command} is a command line the user can copy and run: keep it as is.</extracomment>
        <translation>La génération de résumés nécessite les bibliothèques cuBLAS de CUDA 13 de NVIDIA (cublas64_13.dll et cublasLt64_13.dll), mais elles sont introuvables. Pour y remédier, relancez setup.ps1 ou réinstallez-les depuis le dossier de Scribby avec&#xa0;: {command} — puis redémarrez Scribby. Vous pouvez aussi installer le NVIDIA CUDA Toolkit 13.x et redémarrer Scribby. La transcription n’en a pas besoin et continue de fonctionner.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="193"/>
        <source>Couldn&apos;t start the summary runtime (llama.cpp): {error}</source>
        <extracomment>The local summary runtime (llama.cpp, keep the name) could not start. {error} is the library&apos;s error text (English).</extracomment>
        <translation>Impossible de démarrer l’environnement d’exécution des résumés (llama.cpp)&#xa0;: {error}</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="200"/>
        <source>Couldn&apos;t load the summary model on GPU or CPU: {error}. The GPU may be out of memory (close other GPU-heavy apps and try again), or the downloaded file may be corrupted (delete it from the Hugging Face cache and let it re-download).</source>
        <extracomment>The summary model could not be loaded, neither on the graphics card (GPU) nor on the processor (CPU). {error} is the library&apos;s error text (English).</extracomment>
        <translation>Impossible de charger le modèle de résumé ni sur le GPU ni sur le CPU&#xa0;: {error}. Le GPU manque peut-être de mémoire (fermez les autres applications gourmandes en GPU et réessayez), ou le fichier téléchargé est peut-être corrompu (supprimez-le du cache de Hugging Face et laissez-le se télécharger de nouveau).</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="208"/>
        <source>Summary generation failed: {error}</source>
        <extracomment>The summary model failed while writing the summary. {error} is the library&apos;s error text (English).</extracomment>
        <translation>Erreur lors de la génération du résumé&#xa0;: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="217"/>
        <source>The transcript can&apos;t be summarized within this model&apos;s %n-token context window: the summary instructions (template and terminology) leave too little room. Try a shorter summary template or terminology preset, or free GPU memory so the model can load with its full context.</source>
        <extracomment>The summary instructions do not leave room for the transcript in the model&apos;s context window. %n is the window size in tokens (for example 4096). &quot;template&quot; and &quot;terminology preset&quot; are the summary template and the terminology preset chosen in Settings.</extracomment>
        <translation>
            <numerusform>Impossible de résumer la transcription dans la fenêtre de contexte de ce modèle (%n jeton)&#xa0;: les instructions du résumé (gabarit et terminologie) laissent trop peu de place. Essayez un gabarit de résumé ou un préréglage de terminologie plus court, ou libérez de la mémoire GPU pour que le modèle puisse se charger avec tout son contexte.</numerusform>
            <numerusform>Impossible de résumer la transcription dans la fenêtre de contexte de ce modèle (%n jetons)&#xa0;: les instructions du résumé (gabarit et terminologie) laissent trop peu de place. Essayez un gabarit de résumé ou un préréglage de terminologie plus court, ou libérez de la mémoire GPU pour que le modèle puisse se charger avec tout son contexte.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="225"/>
        <source>Unknown summary model &apos;{model}&apos;.</source>
        <extracomment>The summary model saved in the settings is not one Scribby knows. {model} is the saved model id (keep as is).</extracomment>
        <translation>Modèle de résumé inconnu «&#xa0;{model}&#xa0;».</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="230"/>
        <source>The transcript is empty -- nothing to summarize.</source>
        <extracomment>Summary requested for a transcript with no text in it.</extracomment>
        <translation>La transcription est vide&#xa0;: il n’y a rien à résumer.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="237"/>
        <source>Summary was generated but couldn&apos;t be saved to &apos;{path}&apos;: {error}</source>
        <extracomment>The summary was made but writing the summary file failed. {path} is the file&apos;s full path; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>Le résumé a été généré, mais n’a pas pu être enregistré dans «&#xa0;{path}&#xa0;»&#xa0;: {error}</translation>
    </message>
</context>
<context>
    <name>SummarizeWorker</name>
    <message>
        <location filename="../workers.py" line="972"/>
        <source>Unexpected error during summarization: {error}</source>
        <extracomment>Shown as the reason in &quot;Summary failed: {error}&quot;. {error} is the underlying (English) Python error text.</extracomment>
        <translation>Erreur inattendue lors de la génération du résumé&#xa0;: {error}</translation>
    </message>
</context>
<context>
    <name>TaskTab</name>
    <message>
        <location filename="../task_tab.py" line="2798"/>
        <location filename="../task_tab.py" line="6351"/>
        <source>Transcription</source>
        <translation>Transcription</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2807"/>
        <location filename="../task_tab.py" line="6352"/>
        <source>Local transcription with speaker labels</source>
        <translation>Transcription locale avec étiquettes d’intervenant</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2821"/>
        <location filename="../task_tab.py" line="6354"/>
        <source>Live</source>
        <translation>En temps réel</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2832"/>
        <location filename="../task_tab.py" line="6353"/>
        <source>Settings</source>
        <translation>Paramètres</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2888"/>
        <location filename="../task_tab.py" line="6361"/>
        <source>Save to</source>
        <translation>Enregistrer dans</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2889"/>
        <location filename="../task_tab.py" line="6362"/>
        <source>Next to the source file by default</source>
        <translation>À côté du fichier source par défaut</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2895"/>
        <location filename="../task_tab.py" line="6363"/>
        <source>Not selected</source>
        <translation>Non sélectionné</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2900"/>
        <location filename="../task_tab.py" line="6364"/>
        <source>Browse…</source>
        <translation>Parcourir…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2912"/>
        <location filename="../task_tab.py" line="6365"/>
        <source>Speakers</source>
        <translation>Intervenants</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2940"/>
        <location filename="../task_tab.py" line="6369"/>
        <source>Profile</source>
        <translation>Profil</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2948"/>
        <location filename="../task_tab.py" line="6370"/>
        <source>Change…</source>
        <translation>Changer…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2963"/>
        <location filename="../task_tab.py" line="6371"/>
        <source>Set up speaker identification…</source>
        <translation>Configurer l’identification des intervenants…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2984"/>
        <location filename="../task_tab.py" line="4596"/>
        <source>▶  Start</source>
        <translation>▶  Démarrer</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3028"/>
        <location filename="../task_tab.py" line="6378"/>
        <source>Overall progress</source>
        <translation>Progression globale</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3065"/>
        <location filename="../task_tab.py" line="6380"/>
        <source>Log</source>
        <translation>Journal</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3041"/>
        <location filename="../task_tab.py" line="6381"/>
        <source>Rename speakers…</source>
        <translation>Renommer les intervenants…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3043"/>
        <location filename="../task_tab.py" line="6382"/>
        <source>Export as DOCX</source>
        <translation>Exporter en DOCX</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3045"/>
        <location filename="../task_tab.py" line="6383"/>
        <source>Export as PDF</source>
        <translation>Exporter en PDF</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3049"/>
        <location filename="../task_tab.py" line="6384"/>
        <source>Export redacted</source>
        <translation>Exporter en masqué</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3181"/>
        <source>Audio and video files ({exts})</source>
        <translation>Fichiers audio et vidéo ({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3182"/>
        <source>Audio files ({exts})</source>
        <translation>Fichiers audio ({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3183"/>
        <source>Video files ({exts})</source>
        <translation>Fichiers vidéo ({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3184"/>
        <source>All files (*.*)</source>
        <translation>Tous les fichiers (*.*)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3187"/>
        <source>Choose audio or video files</source>
        <translation>Choisissez des fichiers audio ou vidéo</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3248"/>
        <source>Discard %n live recording(s)?</source>
        <extracomment>%n is the number of kept live recordings that will be deleted.</extracomment>
        <translation>
            <numerusform>Supprimer l’enregistrement en temps réel&#xa0;?</numerusform>
            <numerusform>Supprimer %n enregistrements en temps réel&#xa0;?</numerusform>
        </translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3251"/>
        <source>%n live recording(s) haven&apos;t been transcribed yet and aren&apos;t saved anywhere else. Discarding deletes them permanently.

Discard?</source>
        <extracomment>%n is the number of kept live recordings that will be deleted.</extracomment>
        <translation>
            <numerusform>Votre enregistrement en temps réel n’a pas encore été transcrit et n’est sauvegardé nulle part ailleurs. Sa suppression est définitive.

Voulez-vous le supprimer&#xa0;?</numerusform>
            <numerusform>%n enregistrements en temps réel n’ont pas encore été transcrits et ne sont sauvegardés nulle part ailleurs. Leur suppression est définitive.

Voulez-vous les supprimer&#xa0;?</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3448"/>
        <source>Stop recording?</source>
        <translation>Arrêter l’enregistrement&#xa0;?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3450"/>
        <source>Scribby is still recording from your microphone. Closing this window stops the recording; what was recorded so far is then transcribed as usual.

Stop recording and close this window?</source>
        <translation>Scribby enregistre toujours depuis votre microphone. La fermeture de cette fenêtre arrête l’enregistrement&#xa0;; ce qui a été enregistré jusqu’ici est ensuite transcrit comme d’habitude.

Arrêter l’enregistrement et fermer cette fenêtre&#xa0;?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3522"/>
        <source>Before you record</source>
        <translation>Avant d’enregistrer</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3554"/>
        <source>Preview clips in the temp folder are deleted when you stop. The recording is saved in {folder}, with its transcript and summaries unless you set a “Save to” folder (Live-window summaries always stay there). Scribby never deletes transcripts or summaries automatically. With “Recognize speakers across recordings” on (off by default), everyone&apos;s voice data is saved too.</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (what is stored where, must match what the app really does). {folder} is the Live recordings temp folder path (keep it). The quoted “Save to” and “Recognize speakers across recordings” are UI labels: use this locale&apos;s translation of those labels. Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>Les extraits d’aperçu du dossier temporaire sont supprimés à l’arrêt de l’enregistrement. L’enregistrement est sauvegardé dans {folder}, avec sa transcription et ses résumés, sauf si vous définissez un dossier «&#xa0;Enregistrer dans&#xa0;» (les résumés de la fenêtre temps réel y restent toujours). Scribby ne supprime jamais automatiquement les transcriptions ni les résumés. Lorsque «&#xa0;Reconnaître les intervenants d’un enregistrement à l’autre&#xa0;» est activé (désactivé par défaut), les données vocales de tous les intervenants sont également sauvegardées.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3567"/>
        <source>The raw recording is deleted once it is transcribed; otherwise it is kept for a retry until you discard it or %n hour(s) after recording ended (checked only while Scribby is open, at start and every {minutes} minutes, so it can stay longer). Audio and transcripts never leave this device; Scribby goes online only for model downloads and their integrity checks (huggingface.co) and for update checks (api.github.com). Shown once (again if it changes).</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (retention and network promise, must match what the app really does). %n is live_capture.LIVE_FAILED_RETENTION_HOURS, {minutes} is how often the running app re-checks it (keep both). Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>
            <numerusform>L’enregistrement brut est supprimé dès qu’il est transcrit&#xa0;; sinon, il est conservé pour une nouvelle tentative jusqu’à ce que vous le supprimiez ou jusqu’à %n heure après la fin de l’enregistrement (vérification effectuée uniquement lorsque Scribby est ouvert, au démarrage puis toutes les {minutes} minutes, de sorte qu’il peut rester plus longtemps). L’audio et les transcriptions ne quittent jamais cet appareil&#xa0;; Scribby ne se connecte à Internet que pour télécharger des modèles et vérifier leur intégrité (huggingface.co) et pour rechercher des mises à jour (api.github.com). Affiché une seule fois (à nouveau en cas de modification).</numerusform>
            <numerusform>L’enregistrement brut est supprimé dès qu’il est transcrit&#xa0;; sinon, il est conservé pour une nouvelle tentative jusqu’à ce que vous le supprimiez ou jusqu’à %n heures après la fin de l’enregistrement (vérification effectuée uniquement lorsque Scribby est ouvert, au démarrage puis toutes les {minutes} minutes, de sorte qu’il peut rester plus longtemps). L’audio et les transcriptions ne quittent jamais cet appareil&#xa0;; Scribby ne se connecte à Internet que pour télécharger des modèles et vérifier leur intégrité (huggingface.co) et pour rechercher des mises à jour (api.github.com). Affiché une seule fois (à nouveau en cas de modification).</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3631"/>
        <source>Can&apos;t start live transcription</source>
        <extracomment>Title of the message shown when Live can&apos;t start (see the next message).</extracomment>
        <translation>Impossible de démarrer la transcription en temps réel</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3636"/>
        <source>The live transcription model ({model}) isn&apos;t downloaded yet, and Offline mode is on. Turn off Offline mode in Settings → General to download it (~{mb} MB).</source>
        <extracomment>{model} is the live speech-recognition model&apos;s name (&quot;small&quot;), {mb} its download size in megabytes. &quot;Offline mode&quot; and &quot;Settings → General&quot; are UI labels: use the same translation as everywhere else.</extracomment>
        <translation>Le modèle de transcription en temps réel ({model}) n’est pas encore téléchargé et le mode hors ligne est activé. Désactivez le mode hors ligne dans Paramètres → Général pour le télécharger (environ {mb} Mo).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3701"/>
        <source>Scribby can&apos;t read audio in this microphone&apos;s format.</source>
        <extracomment>Microphone error, fills {message} in &quot;Microphone error: {message}&quot; and &quot;Recording from the microphone failed: {message}&quot;. The audio driver reports a sample format Scribby&apos;s recording library can&apos;t use.</extracomment>
        <translation>Scribby ne peut pas lire l’audio au format de ce microphone.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3707"/>
        <source>Windows didn&apos;t give a reason</source>
        <extracomment>Microphone error, fills {message} in &quot;Microphone error: {message}&quot; and &quot;Recording from the microphone failed: {message}&quot; when Windows reported the failure without any explanation.</extracomment>
        <translation>Windows n’a donné aucune raison</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3717"/>
        <source>Microphone error: {message}</source>
        <translation>Erreur du microphone&#xa0;: {message}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3721"/>
        <source>Recording from the microphone failed: {message}

Recording has stopped. The audio recorded before the error will be transcribed.</source>
        <translation>L’enregistrement depuis le microphone a échoué&#xa0;: {message}

L’enregistrement est arrêté. L’audio enregistré avant l’erreur sera transcrit.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3726"/>
        <source>Recording from the microphone failed: {message}

Recording has stopped. No audio was recorded, so there is nothing to transcribe.</source>
        <translation>L’enregistrement depuis le microphone a échoué&#xa0;: {message}

L’enregistrement est arrêté. Aucun son n’a été enregistré, il n’y a donc rien à transcrire.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3733"/>
        <source>Try another microphone (Windows Settings → System → Sound → Input), or record with another app and open the file with Browse….</source>
        <extracomment>Advice under a microphone error. The arrows are the path in Windows Settings; &quot;Browse…&quot; is the Task tab&apos;s button for choosing a file.</extracomment>
        <translation>Essayez un autre microphone (Paramètres Windows → Système → Son → Entrée), ou enregistrez avec une autre application et ouvrez le fichier avec Parcourir….</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3736"/>
        <source>Microphone error</source>
        <translation>Erreur du microphone</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3762"/>
        <source>Live transcription stopped</source>
        <extracomment>Title of the warning shown when the live engine ends on its own during a recording (the recording is then stopped too).</extracomment>
        <translation>Transcription en temps réel arrêtée</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3764"/>
        <source>The live transcription engine could not be started, so recording was stopped.</source>
        <translation>Le moteur de transcription en temps réel n’a pas pu être démarré&#xa0;; l’enregistrement a donc été arrêté.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3766"/>
        <source>The live transcription engine stopped unexpectedly, so recording was stopped.</source>
        <translation>Le moteur de transcription en temps réel s’est arrêté de manière inattendue&#xa0;; l’enregistrement a donc été arrêté.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3830"/>
        <source>Nothing was recorded, so there is nothing to transcribe.</source>
        <translation>Rien n’a été enregistré, il n’y a donc rien à transcrire.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3907"/>
        <source>Live recording queued — it will be transcribed after the current run finishes.</source>
        <translation>Enregistrement en temps réel mis en file d’attente — il sera transcrit à la fin de l’exécution en cours.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="4044"/>
        <location filename="../task_tab.py" line="5508"/>
        <source>%n more file(s) queued</source>
        <translation>
            <numerusform>%n fichier de plus en file d’attente</numerusform>
            <numerusform>%n fichiers de plus en file d’attente</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4065"/>
        <source>Remove from queue</source>
        <translation>Retirer de la file d’attente</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3943"/>
        <location filename="../task_tab.py" line="4178"/>
        <source>Stopped. Your live recording is kept in {folder} (deleted automatically after %n hour(s)) — press Start to transcribe it, or ✕ to discard it.</source>
        <translation>
            <numerusform>Arrêté. Votre enregistrement en temps réel est conservé dans {folder} (supprimé automatiquement après %n heure) — appuyez sur Démarrer pour le transcrire, ou sur ✕ pour le supprimer.</numerusform>
            <numerusform>Arrêté. Votre enregistrement en temps réel est conservé dans {folder} (supprimé automatiquement après %n heures) — appuyez sur Démarrer pour le transcrire, ou sur ✕ pour le supprimer.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4196"/>
        <source>Choose a folder to save the result in</source>
        <translation>Choisissez un dossier où enregistrer le résultat</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4360"/>
        <source>no VAD</source>
        <extracomment>Task tab chip: Settings -&gt; VAD filter is off. Keep &quot;VAD&quot; as is and keep it short.</extracomment>
        <translation>sans VAD</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4366"/>
        <source>beam {size}</source>
        <extracomment>Task tab chip: the beam size setting, e.g. &quot;beam 5&quot;. {size} is the number. Keep it short.</extracomment>
        <translation>faisceau {size}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4375"/>
        <source>Translate → EN</source>
        <extracomment>Task tab chip: Settings -&gt; &quot;Translate to English&quot; is on. &quot;EN&quot; is the target language code; keep the chip short.</extracomment>
        <translation>Traduire → EN</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4379"/>
        <source>Offline</source>
        <extracomment>Task tab chip shown while Settings -&gt; General -&gt; Offline mode is on (no downloads, no network). Keep it one short word.</extracomment>
        <translation>Hors ligne</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4425"/>
        <source>⛔ Expected load ~{needed} GB exceeds available VRAM ({vram} GB). Pick a lighter model or a cheaper precision.</source>
        <translation>⛔ La charge attendue d’environ {needed} Go dépasse la VRAM disponible ({vram} Go). Choisissez un modèle plus léger ou une précision moins coûteuse.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4438"/>
        <source>⚠ Expected load ~{needed} GB is close to the VRAM limit ({vram} GB). Keep other heavy apps closed.</source>
        <translation>⚠ La charge attendue d’environ {needed} Go est proche de la limite de VRAM ({vram} Go). Fermez les autres applications gourmandes.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4444"/>
        <source>⛔ float16 isn&apos;t supported on CPU — pick int8 (fast) or float32 (slow and very heavy).</source>
        <translation>⛔ float16 n’est pas pris en charge sur CPU — choisissez int8 (rapide) ou float32 (lent et très lourd).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4449"/>
        <source>⚠ Model {model} runs very slowly on CPU: an hour of audio can take several hours to process.</source>
        <translation>⚠ Le modèle {model} est très lent sur CPU&#xa0;: une heure d’audio peut nécessiter plusieurs heures de traitement.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4455"/>
        <source>⚠ Expected load ~{needed} GB is large for {ram} GB of RAM — the system may start swapping and hang.</source>
        <translation>⚠ La charge attendue d’environ {needed} Go est importante pour {ram} Go de RAM — le système risque de se mettre à swapper et de se bloquer.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4466"/>
        <source>⚠ Beam size {beam} will noticeably slow things down.</source>
        <translation>⚠ Une taille de faisceau (beam size) de {beam} ralentira sensiblement le traitement.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4474"/>
        <source>⛔ Model {model} isn&apos;t downloaded yet, and Offline mode is on — the run will fail. Turn off Offline mode in Settings → General to download it (~{mb} MB).</source>
        <translation>⛔ Le modèle {model} n’est pas encore téléchargé et le mode hors ligne est activé — l’exécution échouera. Désactivez le mode hors ligne dans Paramètres → Général pour le télécharger (environ {mb} Mo).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4479"/>
        <source>ℹ Model {model} isn&apos;t downloaded yet — needs ~{mb} MB and an internet connection.</source>
        <translation>ℹ Le modèle {model} n’est pas encore téléchargé — il faut environ {mb} Mo et une connexion internet.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4502"/>
        <source>⚠ Summary model {model} isn&apos;t downloaded yet, and Offline mode is on — no summary will be made. Turn off Offline mode in Settings → General to download it (~{gb} GB).</source>
        <translation>⚠ Le modèle de résumé {model} n’est pas encore téléchargé et le mode hors ligne est activé — aucun résumé ne sera généré. Désactivez le mode hors ligne dans Paramètres → Général pour le télécharger (environ {gb} Go).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4508"/>
        <source>ℹ Summary model {model} isn&apos;t downloaded yet — the first summary downloads ~{gb} GB and needs an internet connection.</source>
        <translation>ℹ Le modèle de résumé {model} n’est pas encore téléchargé — le premier résumé télécharge environ {gb} Go et nécessite une connexion internet.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4530"/>
        <source>⛔ No Hugging Face token found — diarization won&apos;t be able to download its model. Set the HF_TOKEN environment variable or sign in with “hf auth login”.</source>
        <translation>⛔ Aucun jeton Hugging Face trouvé — la diarisation des intervenants ne pourra pas télécharger son modèle. Définissez la variable d’environnement HF_TOKEN ou connectez-vous avec «&#xa0;hf auth login&#xa0;».</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5727"/>
        <source>Elapsed: {time}</source>
        <extracomment>Progress timer. {time} is the elapsed time, H:MM:SS or M:SS (Latin digits).</extracomment>
        <translation>Écoulé&#xa0;: {time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5731"/>
        <source>Elapsed: {elapsed}   |   Remaining (approx.): {remaining}</source>
        <extracomment>Progress timer with an estimate. {elapsed} and {remaining} are times, H:MM:SS or M:SS (Latin digits); the &quot;|&quot; only separates the two parts.</extracomment>
        <translation>Écoulé&#xa0;: {elapsed}   |   Restant (env.)&#xa0;: {remaining}</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="5931"/>
        <source>Stopped (code {code}). Your live recording is kept in {folder} (deleted automatically after %n hour(s)) — press Start to retry, or ✕ to discard it.</source>
        <translation>
            <numerusform>Arrêté (code {code}). Votre enregistrement en temps réel est conservé dans {folder} (supprimé automatiquement après %n heure) — appuyez sur Démarrer pour réessayer, ou sur ✕ pour le supprimer.</numerusform>
            <numerusform>Arrêté (code {code}). Votre enregistrement en temps réel est conservé dans {folder} (supprimé automatiquement après %n heures) — appuyez sur Démarrer pour réessayer, ou sur ✕ pour le supprimer.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4639"/>
        <location filename="../task_tab.py" line="4654"/>
        <location filename="../task_tab.py" line="4662"/>
        <location filename="../task_tab.py" line="4669"/>
        <location filename="../task_tab.py" line="4676"/>
        <source>No transcript available yet — finish a run first.</source>
        <translation>Aucune transcription disponible pour l’instant — terminez d’abord une exécution.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4652"/>
        <source>This transcript has no speaker labels — there are no speakers to rename.</source>
        <translation>Cette transcription n’a pas d’étiquettes d’intervenant — il n’y a aucun intervenant à renommer.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4758"/>
        <location filename="../task_tab.py" line="4795"/>
        <location filename="../task_tab.py" line="4846"/>
        <source>Nothing to export</source>
        <translation>Rien à exporter</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4760"/>
        <location filename="../task_tab.py" line="4797"/>
        <location filename="../task_tab.py" line="4848"/>
        <source>No transcript result available to export — run a transcription first (or check that its _result.json file still exists).</source>
        <translation>Aucun résultat de transcription disponible pour l&apos;exportation — lancez d&apos;abord une transcription (ou vérifiez que son fichier _result.json existe toujours).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4770"/>
        <source>Couldn&apos;t export DOCX</source>
        <translation>Impossible d&apos;exporter en DOCX</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4772"/>
        <location filename="../task_tab.py" line="4809"/>
        <source>Export failed while writing to disk: {error}

Check that the destination isn&apos;t open in another program and is writable, then try again.</source>
        <translation>Échec de l&apos;écriture de l&apos;export sur le disque&#xa0;: {error}

Vérifiez que la destination n&apos;est pas ouverte dans un autre programme et est accessible en écriture, puis réessayez.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4778"/>
        <location filename="../task_tab.py" line="4814"/>
        <location filename="../task_tab.py" line="4871"/>
        <source>Exported {filename}</source>
        <translation>{filename} exporté</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4807"/>
        <source>Couldn&apos;t export PDF</source>
        <translation>Impossible d&apos;exporter en PDF</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4858"/>
        <source>Redacting…</source>
        <translation>Masquage en cours…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4880"/>
        <source>Redaction timed out — nothing exported</source>
        <translation>Délai de masquage dépassé — rien n’a été exporté</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4887"/>
        <source>Redaction timed out</source>
        <translation>Délai de masquage dépassé</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4899"/>
        <source>Redaction failed — see message</source>
        <translation>Échec du masquage — voir le message</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4901"/>
        <source>Couldn&apos;t export redacted transcript</source>
        <translation>Impossible d&apos;exporter la transcription masquée</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4903"/>
        <source>Export failed: {error}

Check that the destination isn&apos;t open in another program and is writable, then try again.</source>
        <translation>Échec de l&apos;export&#xa0;: {error}

Vérifiez que la destination n&apos;est pas ouverte dans un autre programme et est accessible en écriture, puis réessayez.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5039"/>
        <source>Stopping summary…</source>
        <translation>Arrêt du résumé…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2921"/>
        <location filename="../task_tab.py" line="6366"/>
        <source>Detect automatically or set the count; 1 = no speaker labels</source>
        <translation>Détecter automatiquement ou définir le nombre&#xa0;; 1 = sans étiquettes d’intervenant</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3268"/>
        <source>Couldn&apos;t delete the live recording (it may be in use). Scribby deletes it automatically later.</source>
        <translation>Impossible de supprimer l’enregistrement en temps réel (il est peut-être utilisé). Scribby le supprimera automatiquement plus tard.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3372"/>
        <location filename="../task_tab.py" line="4097"/>
        <source>Live recording discarded</source>
        <translation>Enregistrement en temps réel supprimé</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3506"/>
        <source>Your live recording was deleted: it was kept for %n hour(s) without being transcribed.</source>
        <translation>
            <numerusform>Votre enregistrement en temps réel a été supprimé&#xa0;: il a été conservé pendant %n heure sans être transcrit.</numerusform>
            <numerusform>Votre enregistrement en temps réel a été supprimé&#xa0;: il a été conservé pendant %n heures sans être transcrit.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3538"/>
        <source>Live mode records new audio from your microphone, including the voices of anyone else on the call or in the room -- not just your own. They may not know this is happening, and recording other people without their knowledge or consent may be restricted or illegal where you are (recording-consent laws vary by country and state, and by context -- a casual conversation is often treated differently than a work call). Getting the appropriate consent from everyone being recorded is your responsibility, not something this app verifies for you.</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (recording-consent warning). Translate faithfully and conservatively: do not soften or strengthen any obligation, keep the &quot;may be restricted or illegal&quot; hedge. Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>Le mode temps réel enregistre du nouvel audio depuis votre microphone, y compris les voix de toute autre personne participant à l’appel ou présente dans la pièce, et pas seulement la vôtre. Ces personnes peuvent ne pas savoir que cela se produit, et enregistrer d’autres personnes à leur insu ou sans leur consentement peut être restreint ou illégal là où vous vous trouvez (les lois sur le consentement à l’enregistrement varient selon le pays et l’État, ainsi que selon le contexte&#xa0;: une conversation informelle est souvent traitée différemment d’un appel professionnel). Obtenir le consentement approprié de toutes les personnes enregistrées relève de votre responsabilité&#xa0;; l’application ne le vérifie pas à votre place.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4063"/>
        <source>Discard live recording</source>
        <translation>Supprimer l’enregistrement en temps réel</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4491"/>
        <source>ℹ The summary model {old} is no longer included, for licensing reasons. Summaries now use {new}; you can choose another model in Settings → Summarization.</source>
        <translation>ℹ Le modèle de résumé {old} n’est plus inclus, pour des raisons de licence. Les résumés utilisent désormais {new}&#xa0;; vous pouvez choisir un autre modèle dans Paramètres → Génération de résumé.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="4889"/>
        <source>Redaction took longer than %n second(s) and was stopped before finishing, so nothing was exported. This usually means one of the custom PII patterns in Settings → Privacy → &quot;PII masking&quot; is pathologically slow on this transcript&apos;s text — try removing or simplifying the most recently added one and export again.</source>
        <translation>
            <numerusform>Le masquage a pris plus de %n seconde et a été arrêté avant la fin, donc rien n’a été exporté. Cela signifie généralement que l’un de vos motifs PII personnalisés dans Paramètres → Confidentialité → «&#xa0;Masquage des données personnelles&#xa0;» est extrêmement lent sur le texte de cette transcription — essayez de supprimer ou de simplifier le dernier motif ajouté, puis exportez à nouveau.</numerusform>
            <numerusform>Le masquage a pris plus de %n secondes et a été arrêté avant la fin, donc rien n’a été exporté. Cela signifie généralement que l’un de vos motifs PII personnalisés dans Paramètres → Confidentialité → «&#xa0;Masquage des données personnelles&#xa0;» est extrêmement lent sur le texte de cette transcription — essayez de supprimer ou de simplifier le dernier motif ajouté, puis exportez à nouveau.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5023"/>
        <source>Check cancelled. Nothing was started.</source>
        <translation>Vérification annulée. Rien n’a été lancé.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5055"/>
        <source>Choose an existing audio or video file</source>
        <translation>Choisissez un fichier audio ou vidéo existant</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5076"/>
        <source>Possible problems</source>
        <translation>Problèmes possibles</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5077"/>
        <source>Serious warnings were found:

{warnings}

Run anyway?</source>
        <translation>Des avertissements sérieux ont été détectés&#xa0;:

{warnings}

Lancer quand même&#xa0;?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3022"/>
        <location filename="../task_tab.py" line="5132"/>
        <location filename="../task_tab.py" line="5194"/>
        <source>Checking access to the speaker model…</source>
        <translation>Vérification de l’accès au modèle d’identification des intervenants…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3039"/>
        <location filename="../task_tab.py" line="6386"/>
        <source>Open transcript</source>
        <translation>Ouvrir la transcription</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3051"/>
        <location filename="../task_tab.py" line="6385"/>
        <source>Open folder</source>
        <translation>Ouvrir le dossier</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4409"/>
        <source>⛔ GPU is selected, but no working CUDA was detected — the run will almost certainly fail. Switch Device to CPU in Settings → Recognition.</source>
        <translation>⛔ Le GPU est sélectionné, mais aucune installation CUDA fonctionnelle n’a été détectée — l’exécution échouera presque certainement. Réglez «&#xa0;Périphérique&#xa0;» sur CPU dans Paramètres → Reconnaissance.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4419"/>
        <source>⛔ {engine} needs ~{needed} GB of video memory, and this graphics card has {vram} GB. Switch Device to CPU in Settings → Recognition.</source>
        <extracomment>{engine} is GigaAM or Parakeet, which have no smaller model to pick, or Whisper when even its smallest does not fit.</extracomment>
        <translation>⛔ {engine} a besoin d’environ {needed} Go de mémoire vidéo, et cette carte graphique en a {vram} Go. Réglez «&#xa0;Périphérique&#xa0;» sur CPU dans Paramètres → Reconnaissance.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4433"/>
        <source>If the recording has one speaker, set Speakers to “Exact” and 1: without speaker detection it needs ~{needed} GB.</source>
        <extracomment>Added after a &quot;not enough video memory&quot; warning. &quot;Speakers&quot; and &quot;Exact&quot; are the control&apos;s label and option on the Task tab.</extracomment>
        <translation>Si l’enregistrement ne comporte qu’un seul intervenant, réglez «&#xa0;Intervenants&#xa0;» sur «&#xa0;Exact&#xa0;» = 1&#xa0;: sans la détection des intervenants, il faut environ {needed} Go.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4461"/>
        <source>⚠ Model {model} is weak on Hindi: it makes more mistakes and can skip whole sentences. For Hindi, large-v3 is better.</source>
        <translation>⚠ Le modèle {model} reconnaît mal le hindi&#xa0;: il fait plus d’erreurs et peut sauter des phrases entières. Pour le hindi, large-v3 est préférable.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4596"/>
        <source>■  Stop</source>
        <translation>■  Arrêter</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5201"/>
        <source>Downloading a model…</source>
        <translation>Téléchargement d’un modèle…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5208"/>
        <source>Downloading the speech recognition model (~{gb} GB). This happens only once.</source>
        <translation>Téléchargement du modèle de reconnaissance vocale (environ {gb} Go). Cela n’arrive qu’une seule fois.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5212"/>
        <source>Downloading the speaker identification model. This happens only once.</source>
        <translation>Téléchargement du modèle d’identification des intervenants. Cela n’arrive qu’une seule fois.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5218"/>
        <source>Couldn&apos;t reach the model download server. Check your internet connection and run again.</source>
        <translation>Impossible de joindre le serveur de téléchargement du modèle. Vérifiez votre connexion Internet et relancez l’exécution.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5221"/>
        <source>The model download didn&apos;t finish. See the details below.</source>
        <translation>Le téléchargement du modèle ne s’est pas terminé. Voir les détails ci-dessous.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5229"/>
        <source>Stopped: the GPU ran out of memory. Switch Device to CPU in Settings → Recognition, or close other GPU-heavy programs. Details are in the log below.</source>
        <extracomment>As the next message, for a run with GigaAM or Parakeet: they have no smaller Model or lighter Precision to choose.</extracomment>
        <translation>Arrêté&#xa0;: le GPU a manqué de mémoire. Réglez «&#xa0;Périphérique&#xa0;» sur CPU dans Paramètres → Reconnaissance, ou fermez les autres programmes qui sollicitent fortement le GPU. Les détails figurent dans le journal ci-dessous.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5236"/>
        <source>Stopped: the GPU ran out of memory. Choose a smaller Model or a lighter Precision in Settings → Recognition, or close other GPU-heavy programs. Details are in the log below.</source>
        <extracomment>Status line after a transcription failed because the graphics card (GPU) ran out of memory. &quot;Settings → Recognition&quot;, &quot;Model&quot; and &quot;Precision&quot; are the names of that settings page and its controls.</extracomment>
        <translation>Arrêté&#xa0;: le GPU a manqué de mémoire. Choisissez un «&#xa0;Modèle&#xa0;» plus petit ou une «&#xa0;Précision&#xa0;» plus légère dans Paramètres → Reconnaissance, ou fermez les autres programmes qui sollicitent fortement le GPU. Les détails figurent dans le journal ci-dessous.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5244"/>
        <source>Stopped: the GPU (CUDA) isn&apos;t working on this computer. Switch Device to CPU in Settings → Recognition, or update the NVIDIA driver. Details are in the log below.</source>
        <extracomment>Status line after a transcription failed because CUDA (the NVIDIA GPU runtime, keep the name) doesn&apos;t work: no GPU, a driver or library error. &quot;Settings → Recognition&quot; and &quot;Device&quot; are the names of that settings page and its control.</extracomment>
        <translation>Arrêté&#xa0;: le GPU (CUDA) ne fonctionne pas sur cet ordinateur. Réglez «&#xa0;Périphérique&#xa0;» sur CPU dans Paramètres → Reconnaissance, ou mettez à jour le pilote NVIDIA. Les détails figurent dans le journal ci-dessous.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5314"/>
        <source>Batch paused: speaker identification isn&apos;t set up. Fix it, then press Start.</source>
        <translation>Lot en pause&#xa0;: l’identification des intervenants n’est pas configurée. Corrigez cela, puis cliquez sur «&#xa0;Démarrer&#xa0;».</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5338"/>
        <source>Not started: speaker identification isn&apos;t ready.</source>
        <extracomment>TaskTab status line after Start with speaker labels failed the Hugging Face access check (no token, invalid token, no access, or Hugging Face unreachable) and the user closed the setup dialog without starting. &quot;isn&apos;t ready&quot; covers all of these causes, not only &quot;not configured&quot;; keep it that general.</extracomment>
        <translation>Non lancé&#xa0;: l’identification des intervenants n’est pas prête.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5401"/>
        <source>Check cancelled, but the pasted token stayed in the Hugging Face token file.</source>
        <extracomment>TaskTab status line, shown after the user closed the speaker setup dialog while a pasted token was being saved and putting the token file back failed. &quot;Hugging Face token file&quot; as elsewhere.</extracomment>
        <translation>Vérification annulée, mais le jeton que vous avez collé est resté dans le fichier de jeton Hugging Face.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5469"/>
        <source>Replace edited transcript?</source>
        <translation>Remplacer la transcription modifiée&#xa0;?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5471"/>
        <source>A transcript of &quot;{filename}&quot; with renamed speakers already exists in:
{folder}

Running it again replaces that transcript, and the speaker names you entered will be lost. Replace it?</source>
        <translation>Une transcription de «&#xa0;{filename}&#xa0;» avec des intervenants renommés existe déjà dans&#xa0;:
{folder}

Une nouvelle exécution remplacera cette transcription, et les noms d’intervenants que vous avez saisis seront perdus. La remplacer&#xa0;?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5498"/>
        <source>Starting (loading the model may take a while)…</source>
        <translation>Démarrage (le chargement du modèle peut prendre un moment)…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5508"/>
        <source>last file in this batch</source>
        <translation>dernier fichier de ce lot</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5509"/>
        <source>▶ Batch: {filename} — {more}</source>
        <translation>▶ Lot&#xa0;: {filename} — {more}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5577"/>
        <source>No news from the speech engine for {time}. It may still be downloading or loading the model. If this doesn&apos;t change in a few minutes, press Stop and try again.</source>
        <extracomment>Status line, shown (not a dialog) when the speech engine has printed nothing for a while; the run keeps going. {time} is how long, M:SS or H:MM:SS (Latin digits). &quot;Stop&quot; is the Stop button.</extracomment>
        <translation>Aucune nouvelle du moteur de reconnaissance vocale depuis {time}. Il est peut-être encore en train de télécharger ou de charger le modèle. Si rien ne change d’ici quelques minutes, appuyez sur Arrêter et réessayez.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5649"/>
        <source>Speech recognition</source>
        <translation>Reconnaissance vocale</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5651"/>
        <source>Speaker detection</source>
        <translation>Détection des intervenants</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5653"/>
        <source>Assembling result</source>
        <translation>Assemblage du résultat</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5668"/>
        <source>{title}{sub_suffix}: {percent:.0f}%</source>
        <translation>{title}{sub_suffix}&#xa0;: {percent:.0f}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5851"/>
        <location filename="../task_tab.py" line="6218"/>
        <source>Done</source>
        <translation>Terminé</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5852"/>
        <location filename="../task_tab.py" line="6148"/>
        <source>Took: {time}</source>
        <translation>Durée&#xa0;: {time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5944"/>
        <source>Stopped.</source>
        <extracomment>Status line after the user pressed Stop during a transcription.</extracomment>
        <translation>Arrêté.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5946"/>
        <source>Stopped by you.</source>
        <extracomment>Log line after the user pressed Stop during a transcription.</extracomment>
        <translation>Arrêté par vous.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5957"/>
        <source>Stopped with an error (code {code}) — see the log below</source>
        <translation>Arrêté avec une erreur (code {code}) — voir le journal ci-dessous</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5958"/>
        <source>Stopped after: {time}</source>
        <translation>Arrêté après&#xa0;: {time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5982"/>
        <source>Summarizing — starting…</source>
        <translation>Génération du résumé — démarrage…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6007"/>
        <source>Downloading model</source>
        <translation>Téléchargement du modèle</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6009"/>
        <source>Loading model</source>
        <translation>Chargement du modèle</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6011"/>
        <source>Generating summary</source>
        <translation>Génération du résumé</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6024"/>
        <source>Summarizing — {title}: {percent:.0f}%</source>
        <translation>Génération du résumé — {title}&#xa0;: {percent:.0f}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6033"/>
        <source>one-time download of ~{gb} GB</source>
        <translation>téléchargement unique d’environ {gb} Go</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6043"/>
        <source>the first summary after Scribby starts can take up to a minute while the graphics card gets ready; later ones are much faster.</source>
        <translation>le premier résumé après le démarrage de Scribby peut prendre jusqu’à une minute, le temps que la carte graphique soit prête&#xa0;; les suivants sont beaucoup plus rapides.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6055"/>
        <source>Done — summary ready</source>
        <translation>Terminé — résumé prêt</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6070"/>
        <source>Done (summary failed — see Details)</source>
        <translation>Terminé (échec de la génération du résumé — voir «&#xa0;Détails&#xa0;»)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6087"/>
        <source>Done (summary cancelled)</source>
        <translation>Terminé (génération du résumé annulée)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6154"/>
        <source>Writing the summary… {percent}%</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card while the summary is generated.</extracomment>
        <translation>Génération du résumé… {percent}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6157"/>
        <source>Summary saved</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card: the summary file is on disk.</extracomment>
        <translation>Résumé enregistré</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6161"/>
        <source>No summary — see Details</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card: the summary failed or was stopped. &quot;Details&quot; is the button below that opens the log.</extracomment>
        <translation>Pas de résumé — voir «&#xa0;Détails&#xa0;»</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6224"/>
        <source>Ready to start</source>
        <translation>Prêt à démarrer</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6226"/>
        <source>No file selected</source>
        <translation>Aucun fichier sélectionné</translation>
    </message>
</context>
<context>
    <name>TranscriptWindow</name>
    <message>
        <location filename="../task_tab.py" line="1475"/>
        <source>Transcript</source>
        <translation>Transcription</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1475"/>
        <source>Summary</source>
        <translation>Résumé</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1477"/>
        <source>Search transcript…</source>
        <translation>Rechercher dans la transcription…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1481"/>
        <source>Transcript not available — couldn&apos;t find or read the transcript output files (_result.json or .srt). Check the Log panel for details.</source>
        <extracomment>Shown instead of the transcript when it could not be loaded. &quot;_result.json&quot; and &quot;.srt&quot; are file names/extensions, keep them as is.</extracomment>
        <translation>Transcription indisponible — impossible de trouver ou de lire les fichiers de sortie de la transcription (_result.json ou .srt). Consultez le panneau Journal pour plus de détails.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1483"/>
        <source>No lines match your search.</source>
        <translation>Aucune ligne ne correspond à votre recherche.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1492"/>
        <source>Scribby — Transcript — {title_hint}</source>
        <extracomment>Window title. {title_hint} is the transcript&apos;s output file name (e.g. &quot;meeting_transcript_speakers.txt&quot;); keep it verbatim.</extracomment>
        <translation>Scribby — Transcription — {title_hint}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1494"/>
        <source>Scribby — Transcript</source>
        <translation>Scribby — Transcription</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1500"/>
        <source>All</source>
        <extracomment>Speaker filter chip that shows the lines of every speaker (the other chips are the speaker codes S1, S2, ...).</extracomment>
        <translation>Tous</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1581"/>
        <source>Summary wasn&apos;t enabled for this run. Turn on &quot;{setting}&quot; in Settings, then run the transcription again.</source>
        <extracomment>{setting} is the name of the &quot;Generate summary&quot; switch in Settings, inserted already translated; keep the quotes around it (use your language&apos;s quotation marks).</extracomment>
        <translation>Le résumé n’était pas activé pour cette exécution. Activez «&#xa0;{setting}&#xa0;» dans les paramètres, puis relancez la transcription.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1588"/>
        <source>Generating summary… {percent}%

This can take a while the first time (downloading and loading the model).</source>
        <extracomment>{percent} is a whole number 0-100 (Latin digits). The &quot;%&quot; sign is part of this text: place and space it as your language writes percentages.</extracomment>
        <translation>Génération du résumé… {percent}&#xa0;%

Cela peut prendre un moment la première fois (téléchargement et chargement du modèle).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1595"/>
        <source>(empty summary)</source>
        <translation>(résumé vide)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1599"/>
        <source>Summary failed: {error}</source>
        <extracomment>{error} is the reason, already translated (an error text from the system or a library inside it stays English); keep it as is.</extracomment>
        <translation>Impossible de générer le résumé&#xa0;: {error}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1602"/>
        <source>Summary generation was cancelled.</source>
        <translation>La génération du résumé a été annulée.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1604"/>
        <source>The summary will be generated after transcription finishes.</source>
        <translation>Le résumé sera généré une fois la transcription terminée.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="1741"/>
        <source>Showing {shown} of %n line(s)</source>
        <extracomment>Line counter above the transcript. %n is the TOTAL number of lines and picks the plural form (e.g. ru &quot;из %n строки/строк&quot;); {shown} is how many of them match the current search/speaker filter (0 to %n).</extracomment>
        <translation>
            <numerusform>Affichage de {shown} sur %n ligne</numerusform>
            <numerusform>Affichage de {shown} sur %n lignes</numerusform>
        </translation>
    </message>
</context>
<context>
    <name>UpdateNoticeBar</name>
    <message>
        <location filename="../main.py" line="337"/>
        <source>Scribby {version} is available.</source>
        <extracomment>Notice bar at the top of the main window after the weekly check. {version} is the new version, digits and dots like 0.2.0.</extracomment>
        <translation>Scribby {version} est disponible.</translation>
    </message>
    <message>
        <location filename="../main.py" line="341"/>
        <source>Open release page</source>
        <extracomment>Notice bar button: opens the Scribby releases page on GitHub.</extracomment>
        <translation>Ouvrir la page de la version</translation>
    </message>
    <message>
        <location filename="../main.py" line="344"/>
        <source>Close</source>
        <extracomment>Notice bar button: hides the notice (it returns after the next weekly check).</extracomment>
        <translation>Fermer</translation>
    </message>
    <message>
        <location filename="../main.py" line="346"/>
        <source>Close the update notice</source>
        <extracomment>Screen-reader name of the notice bar&apos;s &quot;Close&quot; button.</extracomment>
        <translation>Fermer la notification de mise à jour</translation>
    </message>
</context>
<context>
    <name>_ScrollableModalDialog</name>
    <message>
        <location filename="../main.py" line="170"/>
        <location filename="../main.py" line="182"/>
        <source>Done</source>
        <translation>Terminé</translation>
    </message>
</context>
</TS>
