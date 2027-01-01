<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="ru_RU" sourcelanguage="en">
<context>
    <name>DoneCard</name>
    <message>
        <location filename="../done_card.py" line="94"/>
        <source>The transcript is empty</source>
        <extracomment>Title of the result card: the run succeeded, but no speech was found, so the transcript has no text.</extracomment>
        <translation>Транскрипт пуст</translation>
    </message>
    <message>
        <location filename="../done_card.py" line="130"/>
        <source>Details</source>
        <translation>Подробности</translation>
    </message>
    <message>
        <location filename="../done_card.py" line="97"/>
        <source>Transcript ready</source>
        <extracomment>Title of the card shown after a transcription finished successfully.</extracomment>
        <translation>Транскрипт готов</translation>
    </message>
</context>
<context>
    <name>DropZone</name>
    <message>
        <location filename="../task_tab.py" line="230"/>
        <source>mono</source>
        <extracomment>Drop zone subtitle: a one-channel audio file.</extracomment>
        <translation>моно</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="233"/>
        <source>stereo</source>
        <extracomment>Drop zone subtitle: a two-channel audio file.</extracomment>
        <translation>стерео</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="237"/>
        <source>{count}ch</source>
        <extracomment>Drop zone subtitle: the channel count of an audio file with neither one nor two channels, abbreviated (&quot;6ch&quot;). {count} is the number.</extracomment>
        <translation>{count} кан.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="243"/>
        <source>{khz} kHz · {channels} · {duration}</source>
        <extracomment>Drop zone subtitle under the file name, e.g. &quot;48 kHz · stereo · 00:09:30&quot;. {khz} is the sample rate in kHz, {channels} is &quot;mono&quot;/&quot;stereo&quot;/&quot;6ch&quot;, {duration} is the length (HH:MM:SS, Latin digits).</extracomment>
        <translation>{khz} кГц · {channels} · {duration}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="943"/>
        <location filename="../task_tab.py" line="1150"/>
        <source>Drag an audio or video file here</source>
        <translation>Перетащите сюда аудио- или видеофайл</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="945"/>
        <location filename="../task_tab.py" line="1151"/>
        <source>wav, mp3, m4a, flac, mp4, mkv — or choose manually</source>
        <translation>wav, mp3, m4a, flac, mp4, mkv — или выберите вручную</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="964"/>
        <location filename="../task_tab.py" line="1085"/>
        <source>Browse…</source>
        <translation>Обзор…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1008"/>
        <source>Discard live recording</source>
        <translation>Удалить запись с микрофона</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1010"/>
        <source>Clear selection</source>
        <translation>Убрать выбранный файл</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1129"/>
        <source>Unsupported format — audio or video only</source>
        <translation>Неподдерживаемый формат — только аудио или видео</translation>
    </message>
</context>
<context>
    <name>Glossaries</name>
    <message>
        <location filename="../glossaries.py" line="152"/>
        <location filename="../glossaries.py" line="169"/>
        <source>Name and terms can&apos;t be empty.</source>
        <extracomment>Shown in the terminology-preset edit dialog when Save is pressed with an empty name or an empty terms box.</extracomment>
        <translation>Название и термины не могут быть пустыми.</translation>
    </message>
    <message>
        <location filename="../glossaries.py" line="156"/>
        <location filename="../glossaries.py" line="178"/>
        <source>A preset named &quot;{name}&quot; already exists.</source>
        <extracomment>Terminology-preset edit dialog. {name} is the preset name the user typed.</extracomment>
        <translation>Пресет с названием «{name}» уже существует.</translation>
    </message>
    <message>
        <location filename="../glossaries.py" line="173"/>
        <source>Preset &quot;{preset_id}&quot; no longer exists.</source>
        <extracomment>Terminology-preset edit dialog: the preset was deleted (e.g. in another Scribby window) while it was being edited. {preset_id} is its file id.</extracomment>
        <translation>Пресет «{preset_id}» больше не существует.</translation>
    </message>
</context>
<context>
    <name>GlossaryEditDialog</name>
    <message>
        <location filename="../settings_tab.py" line="449"/>
        <source>Edit terminology preset</source>
        <translation>Изменить пресет терминологии</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="449"/>
        <source>New terminology preset</source>
        <translation>Новый пресет терминологии</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="459"/>
        <source>Name</source>
        <translation>Название</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="466"/>
        <source>Terms</source>
        <translation>Термины</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="469"/>
        <source>Get prompt</source>
        <translation>Получить промпт</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="474"/>
        <source>Scribby recognizes names, titles and specialized words better when it knows them in advance. Click &quot;Get prompt&quot;, paste it into any chatbot (ChatGPT, Claude, Gemini and so on), copy the list of terms it returns and paste it into the Terms field. Scribby itself sends nothing anywhere. Don&apos;t put personal data in the list.</source>
        <translation>Scribby лучше распознаёт имена, названия и узкоспециальные слова, если знает их заранее. Нажмите «Получить промпт», вставьте промпт в любой чат-бот (ChatGPT, Claude, Gemini и т. д.), скопируйте список терминов из ответа и вставьте его в поле «Термины». Сам Scribby ничего никуда не отправляет. Не добавляйте в список персональные данные.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="478"/>
        <source>Help</source>
        <translation>Справка</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="490"/>
        <source>Prompt copied. Paste it into any chatbot.</source>
        <translation>Промпт скопирован. Вставьте его в любой чат-бот.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="505"/>
        <source>Cancel</source>
        <translation>Отмена</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="509"/>
        <source>Save</source>
        <translation>Сохранить</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="535"/>
        <source>I use a speech-to-text app. Give me a list of terms that are likely to be spoken in recordings on this topic: {name}. Include names, product and company names, abbreviations and specialized words that a speech recognizer could get wrong. Rules: one line, terms separated by commas, no explanations, no numbering; at most 50 terms, most important last; write each term the way it should appear in the transcript (keep English terms in English). If the topic is broader than the title, I will add a few words below.</source>
        <extracomment>Copied to the clipboard by &quot;Get prompt&quot; for the user to paste into a chatbot. {name} is the preset name; keep it as is. Whisper keeps the END of a long term list, so &quot;most important last&quot; must stay last.</extracomment>
        <translation>Я пользуюсь программой для преобразования речи в текст. Дай список терминов, которые, скорее всего, прозвучат в записях на тему: {name}. Включи имена, названия продуктов и компаний, сокращения и узкоспециальные слова, в которых система распознавания речи может ошибиться. Правила: одна строка, термины через запятую, без пояснений и нумерации; не больше 50 терминов, самые важные последними; пиши каждый термин так, как он должен выглядеть в транскрипте (английские термины оставляй на английском). Если тема шире названия, я допишу ниже несколько слов.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="551"/>
        <source>Enter a name first: the chatbot uses it to understand the topic.</source>
        <translation>Сначала введите название: по нему чат-бот поймёт тему.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="561"/>
        <source>Terms: about {n}. Fits.</source>
        <extracomment>Under the Terms box. {n} is the number of terms typed.</extracomment>
        <translation>Терминов: около {n}. Укладывается в лимит.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="565"/>
        <source>Terms: about {n}. Too long: Whisper only uses the last ~224 tokens, the rest will be dropped.</source>
        <extracomment>Under the Terms box; saving still works. {n} is the number of terms typed.</extracomment>
        <translation>Терминов: около {n}. Слишком длинно: Whisper использует только последние ~224 токена, остальное будет отброшено.</translation>
    </message>
</context>
<context>
    <name>HfAccessDialog</name>
    <message>
        <location filename="../hf_access_dialog.py" line="447"/>
        <source>Set up speaker identification</source>
        <translation>Настройка определения говорящих</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="448"/>
        <source>What to do</source>
        <translation>Что сделать</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="449"/>
        <source>About the models</source>
        <translation>О моделях</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="451"/>
        <source>Create a free Hugging Face account</source>
        <translation>Создайте бесплатный аккаунт Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="452"/>
        <source>Accept the model&apos;s conditions</source>
        <translation>Примите условия модели</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="453"/>
        <source>Create a Read token</source>
        <translation>Создайте токен типа Read</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="454"/>
        <source>Make the token available to Scribby</source>
        <translation>Сделайте токен доступным для Scribby</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="457"/>
        <source>Skip this if you already have one.</source>
        <translation>Пропустите этот шаг, если аккаунт уже есть.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="458"/>
        <source>Open the model page while signed in and fill in the form. It asks for some details about you and how you plan to use the model; read it before you submit. Only you can accept it: Scribby can&apos;t do it for you.</source>
        <translation>Откройте страницу модели, войдя в свой аккаунт, и заполните форму. В ней спрашивают некоторые сведения о вас и о том, как вы собираетесь использовать модель; прочитайте её, прежде чем отправлять. Принять условия можете только вы: Scribby не может сделать это за вас.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="462"/>
        <source>On the tokens page choose New token, set its type to Read, give it any name and create it. Copy it when it is shown: Hugging Face shows it only once.</source>
        <extracomment>&quot;New token&quot; and &quot;Read&quot; are the labels on the Hugging Face tokens page. Do not translate &quot;Read&quot;.</extracomment>
        <translation>На странице токенов выберите «New token», укажите тип Read, задайте любое имя и создайте токен. Скопируйте его, когда он появится: Hugging Face показывает его только один раз.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="464"/>
        <source>Pick one of the options below.</source>
        <translation>Выберите один из вариантов ниже.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="467"/>
        <source>Open the sign-up page</source>
        <translation>Открыть страницу регистрации</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="468"/>
        <source>Open the model page</source>
        <translation>Открыть страницу модели</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="469"/>
        <source>Open the tokens page</source>
        <translation>Открыть страницу токенов</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="480"/>
        <source>Option A (recommended): paste it here</source>
        <translation>Вариант A (рекомендуется): вставьте токен сюда</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="483"/>
        <source>Paste the token into the field and press Save and check. Scribby first checks it with Hugging Face, then saves it in the Hugging Face token file, the same file “hf auth login” writes. It isn&apos;t stored anywhere else and is never shown.</source>
        <extracomment>“hf auth login” is a command name. Do not translate it.</extracomment>
        <translation>Вставьте токен в поле и нажмите «Сохранить и проверить». Scribby сначала проверит его в Hugging Face, а затем сохранит в файл токена Hugging Face — тот же файл, в который записывает «hf auth login». Больше нигде он не хранится и никогда не показывается.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="486"/>
        <location filename="../hf_access_dialog.py" line="487"/>
        <source>Hugging Face token</source>
        <translation>Токен Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="488"/>
        <source>Save and check</source>
        <translation>Сохранить и проверить</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="491"/>
        <source>A Hugging Face token file already exists on this PC. Replace the token in it with the one you pasted?</source>
        <translation>На этом компьютере уже есть файл токена Hugging Face. Заменить токен в нём на вставленный?</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="493"/>
        <source>Replace it</source>
        <translation>Заменить</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="495"/>
        <source>Keep the existing token</source>
        <translation>Оставить текущий токен</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="498"/>
        <source>Option B: sign in from PowerShell</source>
        <translation>Вариант B: вход через PowerShell</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="502"/>
        <source>Open PowerShell, paste the command below and press Enter. When it asks for the token, paste it and press Enter; nothing is shown while you paste. If it asks about git credentials, answer n. Never type the token into the command itself.</source>
        <extracomment>“n” is the answer the hf command expects. Do not translate it.</extracomment>
        <translation>Откройте PowerShell, вставьте команду ниже и нажмите Enter. Когда появится запрос токена, вставьте его и нажмите Enter; при вставке ничего не отображается. Если появится вопрос об учётных данных git (git credentials), ответьте n. Никогда не вписывайте токен в саму команду.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="508"/>
        <source>Sign in with the “hf auth login” command of Scribby&apos;s engine environment, as described in the README. Never type the token into the command itself.</source>
        <extracomment>“hf auth login” is a command name. Do not translate it.</extracomment>
        <translation>Войдите командой «hf auth login» из окружения движка Scribby, как описано в README. Никогда не вписывайте токен в саму команду.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="510"/>
        <location filename="../hf_access_dialog.py" line="511"/>
        <source>Copy command</source>
        <translation>Копировать команду</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="513"/>
        <source>Command copied</source>
        <translation>Команда скопирована</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="515"/>
        <source>Option C: an environment variable</source>
        <translation>Вариант C: переменная окружения</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="518"/>
        <source>Press Start, type “Edit environment variables for your account”, open it, choose New under User variables, enter HF_TOKEN as the name and paste the token as the value. Then close and reopen Scribby: a running program doesn&apos;t see new variables.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it. The quoted text is the Windows Start-menu search entry.</extracomment>
        <translation>Нажмите «Пуск», введите «Изменение переменных среды текущего пользователя», откройте этот пункт, в разделе «Переменные среды пользователя» нажмите «Создать», укажите имя HF_TOKEN и вставьте токен в качестве значения. Затем закройте и снова откройте Scribby: запущенная программа не видит новых переменных.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="524"/>
        <source>Speaker identification uses pyannote&apos;s speaker-diarization-community-1 model, released by pyannote under the CC-BY-4.0 licence. Hugging Face lists it as “gated”: you accept its conditions with your own account and Scribby downloads it from Hugging Face to your PC. Scribby doesn&apos;t include or redistribute it.</source>
        <extracomment>Model, licence and format names (pyannote, speaker-diarization-community-1, CC-BY-4.0) stay as they are.</extracomment>
        <translation>Для определения говорящих используется модель speaker-diarization-community-1 от pyannote, выпущенная pyannote под лицензией CC-BY-4.0. На Hugging Face она отмечена как «gated» (с ограниченным доступом): вы принимаете её условия в своём аккаунте, а Scribby скачивает её с Hugging Face на ваш компьютер. Scribby не содержит эту модель и не распространяет её.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="530"/>
        <source>Speech recognition uses Whisper models (MIT licence) in the faster-whisper format, or GigaAM (MIT licence) or Parakeet (CC-BY-4.0 licence) if you choose them in Settings. The optional summaries use Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct or Vikhr-Qwen-2.5-1.5B-Instruct model files (Apache-2.0 licence). These download without any token.</source>
        <extracomment>Model, licence and format names (Whisper, MIT, faster-whisper, GigaAM, Parakeet, CC-BY-4.0, Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct, Vikhr-Qwen-2.5-1.5B-Instruct, Apache-2.0) stay as they are.</extracomment>
        <translation>Для распознавания речи используются модели Whisper (лицензия MIT) в формате faster-whisper либо GigaAM (лицензия MIT) или Parakeet (лицензия CC-BY-4.0), если выбрать их в настройках. Для необязательных саммари используются файлы моделей Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct или Vikhr-Qwen-2.5-1.5B-Instruct (лицензия Apache-2.0). Они скачиваются без какого-либо токена.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="535"/>
        <source>Your audio and transcripts stay on this PC. The only thing Scribby sends to Hugging Face for this setup is your token: when you press Check my setup or Save and check, when you press Start on a run that identifies speakers while the model isn&apos;t downloaded yet, and when a run downloads the gated model.</source>
        <translation>Ваши аудио и транскрипты остаются на этом компьютере. Единственное, что Scribby отправляет в Hugging Face в рамках этой настройки, — ваш токен: когда вы нажимаете «Проверить настройку» или «Сохранить и проверить», когда вы нажимаете «Запустить» для запуска с определением говорящих, пока модель ещё не скачана, и когда при запуске скачивается модель с ограниченным доступом.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="540"/>
        <source>Checking contacts huggingface.co and sends your token to Hugging Face only. No audio and no file names are sent.</source>
        <translation>Проверка обращается к huggingface.co и отправляет ваш токен только в Hugging Face. Ни аудио, ни имена файлов не отправляются.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="542"/>
        <source>Transcribe without speaker labels</source>
        <translation>Транскрибировать без меток говорящих</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="544"/>
        <source>Runs this file once without identifying speakers, the same as setting Speakers to Exact = 1. Your Speakers setting isn&apos;t changed.</source>
        <translation>Обрабатывает этот файл один раз без определения говорящих — так же, как если задать для «Говорящие» значение «Точно» = 1. Ваша настройка «Говорящие» не меняется.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="548"/>
        <source>Try anyway</source>
        <translation>Всё равно попробовать</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="550"/>
        <source>Close</source>
        <translation>Закрыть</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="552"/>
        <source>Checking with Hugging Face</source>
        <translation>Проверка в Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="557"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <location filename="../hf_access_dialog.py" line="769"/>
        <source>Done</source>
        <translation>Выполнено</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="562"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <source>To do</source>
        <translation>Нужно сделать</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="563"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <source>Not checked</source>
        <translation>Не проверено</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="575"/>
        <source>Offline mode is on</source>
        <translation>Офлайн-режим включён</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="576"/>
        <source>Scribby can&apos;t check your access while Offline mode is on. Turn it off in Settings → General to check.</source>
        <translation>Scribby не может проверить ваш доступ, пока включён офлайн-режим. Чтобы выполнить проверку, выключите его в разделе Настройки → Общие.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="579"/>
        <source>Checking with Hugging Face…</source>
        <translation>Проверка в Hugging Face…</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="579"/>
        <source>This takes a few seconds.</source>
        <translation>Это займёт несколько секунд.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="583"/>
        <source>Speaker identification uses a model that Hugging Face gives only to signed-in users who accepted its conditions. Scribby looked for a token in the HF_TOKEN environment variable and in the Hugging Face token file, and found neither. It takes about five minutes and is free.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>Для определения говорящих используется модель, которую Hugging Face выдаёт только вошедшим в аккаунт пользователям, принявшим её условия. Scribby искал токен в переменной окружения HF_TOKEN и в файле токена Hugging Face и не нашёл ни там, ни там. Настройка займёт около пяти минут и ничего не стоит.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="589"/>
        <location filename="../hf_access_dialog.py" line="603"/>
        <source>What you pasted doesn&apos;t look like a Hugging Face token, so nothing was sent or saved. Copy it again from the tokens page.</source>
        <translation>Вставленный текст не похож на токен Hugging Face, поэтому ничего не отправлено и не сохранено. Скопируйте токен ещё раз со страницы токенов.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="592"/>
        <source>Nothing was started and no audio was processed.</source>
        <translation>Ничего не запущено, и никакое аудио не обрабатывалось.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="593"/>
        <source>No Hugging Face token found</source>
        <translation>Токен Hugging Face не найден</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="596"/>
        <source>It is in the HF_TOKEN environment variable. Scribby hasn&apos;t checked it with Hugging Face yet.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>Он задан в переменной окружения HF_TOKEN. Scribby ещё не проверял его в Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="598"/>
        <source>It is in the Hugging Face token file. Scribby hasn&apos;t checked it with Hugging Face yet.</source>
        <translation>Он находится в файле токена Hugging Face. Scribby ещё не проверял его в Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="605"/>
        <source>A token was found</source>
        <translation>Токен найден</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="609"/>
        <source>Hugging Face rejected the token you pasted, so it wasn&apos;t saved. It may be mistyped, expired or deleted, or it may not be a Read token.</source>
        <translation>Hugging Face отклонил вставленный токен, поэтому он не сохранён. Возможно, в нём опечатка, срок его действия истёк или он удалён, либо это не токен типа Read.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="614"/>
        <source>The token in the HF_TOKEN environment variable was rejected. It may be mistyped, expired or deleted, or it may not be a Read token. This variable takes priority over the Hugging Face token file.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>Токен из переменной окружения HF_TOKEN отклонён. Возможно, в нём опечатка, срок его действия истёк или он удалён, либо это не токен типа Read. Эта переменная имеет приоритет над файлом токена Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="619"/>
        <source>The token in the Hugging Face token file was rejected. It may be mistyped, expired or deleted, or it may not be a Read token.</source>
        <translation>Токен из файла токена Hugging Face отклонён. Возможно, в нём опечатка, срок его действия истёк или он удалён, либо это не токен типа Read.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="621"/>
        <source>Hugging Face didn&apos;t accept the token</source>
        <translation>Hugging Face не принял токен</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="624"/>
        <source>Your token works, but its Hugging Face account hasn&apos;t accepted the conditions for the speaker model yet. Accept them on the model page while signed in to that same account, then check again. A fine-grained token must also be allowed to read gated repositories.</source>
        <translation>Ваш токен работает, но его аккаунт Hugging Face ещё не принял условия модели для определения говорящих. Примите их на странице модели, войдя в тот же аккаунт, затем проверьте снова. Токену с детальными правами (fine-grained) также должно быть разрешено чтение репозиториев с ограниченным доступом (gated).</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="628"/>
        <source>One step left: accept the model&apos;s conditions</source>
        <translation>Остался один шаг: примите условия модели</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="630"/>
        <source>Scribby couldn&apos;t check your access, but the speaker model is already on this PC, so a run may still work.</source>
        <translation>Scribby не удалось проверить ваш доступ, но модель для определения говорящих уже есть на этом компьютере, так что запуск всё равно может сработать.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="632"/>
        <source>Scribby couldn&apos;t check your access. Check your internet connection and try again. The first speaker-identification run needs the internet to download the model.</source>
        <translation>Scribby не удалось проверить ваш доступ. Проверьте подключение к интернету и повторите попытку. Первому запуску с определением говорящих нужен интернет, чтобы скачать модель.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="635"/>
        <source>Couldn&apos;t reach Hugging Face</source>
        <translation>Не удалось связаться с Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="639"/>
        <source>Hugging Face answered with an unexpected error (code {code}). Try again in a few minutes.</source>
        <extracomment>{code} is an HTTP status number, e.g. 429 or 503.</extracomment>
        <translation>Hugging Face ответил непредвиденной ошибкой (код {code}). Повторите попытку через несколько минут.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="642"/>
        <source>Hugging Face answered with an unexpected error. Try again in a few minutes.</source>
        <translation>Hugging Face ответил непредвиденной ошибкой. Повторите попытку через несколько минут.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="643"/>
        <source>Hugging Face returned an error</source>
        <translation>Hugging Face вернул ошибку</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="648"/>
        <source>Hugging Face refused the token you pasted (code 403), so it wasn&apos;t saved. A fine-grained token may not be allowed to read gated repositories: allow that in the token&apos;s settings, or use a Read token, then paste it again.</source>
        <translation>Hugging Face отклонил вставленный токен (код 403), поэтому он не сохранён. Возможно, токену с детальными правами (fine-grained) не разрешено чтение репозиториев с ограниченным доступом (gated): разрешите его в настройках токена или используйте токен типа Read, затем вставьте токен снова.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="653"/>
        <source>Hugging Face refused the request (code 403). A fine-grained token may not be allowed to read gated repositories: allow that in the token&apos;s settings, or use a Read token, then check again.</source>
        <translation>Hugging Face отклонил запрос (код 403). Возможно, токену с детальными правами (fine-grained) не разрешено чтение репозиториев с ограниченным доступом (gated): разрешите его в настройках токена или используйте токен типа Read, затем проверьте снова.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="656"/>
        <source>This token can&apos;t read the speaker model</source>
        <translation>У этого токена нет доступа к модели для определения говорящих</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="659"/>
        <source>Your token works and its account can download the speaker model. Checked just now with Hugging Face.</source>
        <translation>Ваш токен работает, и его аккаунт может скачать модель для определения говорящих. Только что проверено в Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="662"/>
        <source>Your token works and its account was able to download the speaker model when Scribby last checked.</source>
        <translation>Ваш токен работает, и при последней проверке Scribby его аккаунт мог скачать модель для определения говорящих.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="667"/>
        <source>The token you pasted works</source>
        <translation>Вставленный токен работает</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="668"/>
        <source>Speaker identification is ready</source>
        <translation>Определение говорящих готово к работе</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="674"/>
        <source>The token was saved in the Hugging Face token file.</source>
        <translation>Токен сохранён в файле токена Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="678"/>
        <source>The HF_TOKEN environment variable is also set and takes priority over the file, so Scribby keeps using the variable&apos;s token.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>Переменная окружения HF_TOKEN тоже задана и имеет приоритет над файлом, поэтому Scribby продолжает использовать токен из переменной.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="682"/>
        <source>Hugging Face accepted the token, but Scribby couldn&apos;t save it. Try again, or use option B or C.</source>
        <translation>Hugging Face принял токен, но Scribby не удалось его сохранить. Повторите попытку или воспользуйтесь вариантом B или C.</translation>
    </message>
    <message numerus="yes">
        <location filename="../hf_access_dialog.py" line="690"/>
        <source>Your recording was saved and is kept for %n hour(s), so you can start the transcription as soon as this is set up.</source>
        <extracomment>%n is live_capture.LIVE_FAILED_RETENTION_HOURS.</extracomment>
        <translation>
            <numerusform>Ваша запись сохранена и будет храниться %n час, так что транскрибацию можно начать сразу после этой настройки.</numerusform>
            <numerusform>Ваша запись сохранена и будет храниться %n часа, так что транскрибацию можно начать сразу после этой настройки.</numerusform>
            <numerusform>Ваша запись сохранена и будет храниться %n часов, так что транскрибацию можно начать сразу после этой настройки.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="756"/>
        <source>Step {n} of {total}, {title}, {state}</source>
        <extracomment>{n} is the step number, {total} the number of steps, {title} the step title, {state} Done/To do/Not checked.</extracomment>
        <translation>Шаг {n} из {total}, {title}, {state}</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="767"/>
        <source>Checking…</source>
        <translation>Проверка…</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="769"/>
        <source>Start transcription</source>
        <translation>Начать транскрибацию</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="771"/>
        <source>Check my setup</source>
        <translation>Проверить настройку</translation>
    </message>
</context>
<context>
    <name>Languages</name>
    <message>
        <location filename="../params.py" line="66"/>
        <source>Auto-detect</source>
        <translation>Автоопределение</translation>
    </message>
    <message>
        <location filename="../params.py" line="67"/>
        <source>Afrikaans</source>
        <translation>Африкаанс</translation>
    </message>
    <message>
        <location filename="../params.py" line="68"/>
        <source>Amharic</source>
        <translation>Амхарский</translation>
    </message>
    <message>
        <location filename="../params.py" line="69"/>
        <source>Arabic</source>
        <translation>Арабский</translation>
    </message>
    <message>
        <location filename="../params.py" line="70"/>
        <source>Assamese</source>
        <translation>Ассамский</translation>
    </message>
    <message>
        <location filename="../params.py" line="71"/>
        <source>Azerbaijani</source>
        <translation>Азербайджанский</translation>
    </message>
    <message>
        <location filename="../params.py" line="72"/>
        <source>Bashkir</source>
        <translation>Башкирский</translation>
    </message>
    <message>
        <location filename="../params.py" line="73"/>
        <source>Belarusian</source>
        <translation>Белорусский</translation>
    </message>
    <message>
        <location filename="../params.py" line="74"/>
        <source>Bulgarian</source>
        <translation>Болгарский</translation>
    </message>
    <message>
        <location filename="../params.py" line="75"/>
        <source>Bengali</source>
        <translation>Бенгальский</translation>
    </message>
    <message>
        <location filename="../params.py" line="76"/>
        <source>Tibetan</source>
        <translation>Тибетский</translation>
    </message>
    <message>
        <location filename="../params.py" line="77"/>
        <source>Breton</source>
        <translation>Бретонский</translation>
    </message>
    <message>
        <location filename="../params.py" line="78"/>
        <source>Bosnian</source>
        <translation>Боснийский</translation>
    </message>
    <message>
        <location filename="../params.py" line="79"/>
        <source>Catalan</source>
        <translation>Каталанский</translation>
    </message>
    <message>
        <location filename="../params.py" line="80"/>
        <source>Czech</source>
        <translation>Чешский</translation>
    </message>
    <message>
        <location filename="../params.py" line="81"/>
        <source>Welsh</source>
        <translation>Валлийский</translation>
    </message>
    <message>
        <location filename="../params.py" line="82"/>
        <source>Danish</source>
        <translation>Датский</translation>
    </message>
    <message>
        <location filename="../params.py" line="83"/>
        <source>German</source>
        <translation>Немецкий</translation>
    </message>
    <message>
        <location filename="../params.py" line="84"/>
        <source>Greek</source>
        <translation>Греческий</translation>
    </message>
    <message>
        <location filename="../params.py" line="85"/>
        <source>English</source>
        <translation>Английский</translation>
    </message>
    <message>
        <location filename="../params.py" line="86"/>
        <source>Spanish</source>
        <translation>Испанский</translation>
    </message>
    <message>
        <location filename="../params.py" line="87"/>
        <source>Estonian</source>
        <translation>Эстонский</translation>
    </message>
    <message>
        <location filename="../params.py" line="88"/>
        <source>Basque</source>
        <translation>Баскский</translation>
    </message>
    <message>
        <location filename="../params.py" line="89"/>
        <source>Persian</source>
        <translation>Персидский</translation>
    </message>
    <message>
        <location filename="../params.py" line="90"/>
        <source>Finnish</source>
        <translation>Финский</translation>
    </message>
    <message>
        <location filename="../params.py" line="91"/>
        <source>Faroese</source>
        <translation>Фарерский</translation>
    </message>
    <message>
        <location filename="../params.py" line="92"/>
        <source>French</source>
        <translation>Французский</translation>
    </message>
    <message>
        <location filename="../params.py" line="93"/>
        <source>Galician</source>
        <translation>Галисийский</translation>
    </message>
    <message>
        <location filename="../params.py" line="94"/>
        <source>Gujarati</source>
        <translation>Гуджарати</translation>
    </message>
    <message>
        <location filename="../params.py" line="95"/>
        <source>Hausa</source>
        <translation>Хауса</translation>
    </message>
    <message>
        <location filename="../params.py" line="96"/>
        <source>Hawaiian</source>
        <translation>Гавайский</translation>
    </message>
    <message>
        <location filename="../params.py" line="97"/>
        <source>Hebrew</source>
        <translation>Иврит</translation>
    </message>
    <message>
        <location filename="../params.py" line="98"/>
        <source>Hindi</source>
        <translation>Хинди</translation>
    </message>
    <message>
        <location filename="../params.py" line="99"/>
        <source>Croatian</source>
        <translation>Хорватский</translation>
    </message>
    <message>
        <location filename="../params.py" line="100"/>
        <source>Haitian Creole</source>
        <translation>Гаитянский креольский</translation>
    </message>
    <message>
        <location filename="../params.py" line="101"/>
        <source>Hungarian</source>
        <translation>Венгерский</translation>
    </message>
    <message>
        <location filename="../params.py" line="102"/>
        <source>Armenian</source>
        <translation>Армянский</translation>
    </message>
    <message>
        <location filename="../params.py" line="103"/>
        <source>Indonesian</source>
        <translation>Индонезийский</translation>
    </message>
    <message>
        <location filename="../params.py" line="104"/>
        <source>Icelandic</source>
        <translation>Исландский</translation>
    </message>
    <message>
        <location filename="../params.py" line="105"/>
        <source>Italian</source>
        <translation>Итальянский</translation>
    </message>
    <message>
        <location filename="../params.py" line="106"/>
        <source>Japanese</source>
        <translation>Японский</translation>
    </message>
    <message>
        <location filename="../params.py" line="107"/>
        <source>Javanese</source>
        <translation>Яванский</translation>
    </message>
    <message>
        <location filename="../params.py" line="108"/>
        <source>Georgian</source>
        <translation>Грузинский</translation>
    </message>
    <message>
        <location filename="../params.py" line="109"/>
        <source>Kazakh</source>
        <translation>Казахский</translation>
    </message>
    <message>
        <location filename="../params.py" line="110"/>
        <source>Khmer</source>
        <translation>Кхмерский</translation>
    </message>
    <message>
        <location filename="../params.py" line="111"/>
        <source>Kannada</source>
        <translation>Каннада</translation>
    </message>
    <message>
        <location filename="../params.py" line="112"/>
        <source>Korean</source>
        <translation>Корейский</translation>
    </message>
    <message>
        <location filename="../params.py" line="113"/>
        <source>Latin</source>
        <translation>Латинский</translation>
    </message>
    <message>
        <location filename="../params.py" line="114"/>
        <source>Luxembourgish</source>
        <translation>Люксембургский</translation>
    </message>
    <message>
        <location filename="../params.py" line="115"/>
        <source>Lingala</source>
        <translation>Лингала</translation>
    </message>
    <message>
        <location filename="../params.py" line="116"/>
        <source>Lao</source>
        <translation>Лаосский</translation>
    </message>
    <message>
        <location filename="../params.py" line="117"/>
        <source>Lithuanian</source>
        <translation>Литовский</translation>
    </message>
    <message>
        <location filename="../params.py" line="118"/>
        <source>Latvian</source>
        <translation>Латышский</translation>
    </message>
    <message>
        <location filename="../params.py" line="119"/>
        <source>Malagasy</source>
        <translation>Малагасийский</translation>
    </message>
    <message>
        <location filename="../params.py" line="120"/>
        <source>Maori</source>
        <translation>Маори</translation>
    </message>
    <message>
        <location filename="../params.py" line="121"/>
        <source>Macedonian</source>
        <translation>Македонский</translation>
    </message>
    <message>
        <location filename="../params.py" line="122"/>
        <source>Malayalam</source>
        <translation>Малаялам</translation>
    </message>
    <message>
        <location filename="../params.py" line="123"/>
        <source>Mongolian</source>
        <translation>Монгольский</translation>
    </message>
    <message>
        <location filename="../params.py" line="124"/>
        <source>Marathi</source>
        <translation>Маратхи</translation>
    </message>
    <message>
        <location filename="../params.py" line="125"/>
        <source>Malay</source>
        <translation>Малайский</translation>
    </message>
    <message>
        <location filename="../params.py" line="126"/>
        <source>Maltese</source>
        <translation>Мальтийский</translation>
    </message>
    <message>
        <location filename="../params.py" line="127"/>
        <source>Myanmar</source>
        <translation>Бирманский</translation>
    </message>
    <message>
        <location filename="../params.py" line="128"/>
        <source>Nepali</source>
        <translation>Непальский</translation>
    </message>
    <message>
        <location filename="../params.py" line="129"/>
        <source>Dutch</source>
        <translation>Нидерландский</translation>
    </message>
    <message>
        <location filename="../params.py" line="130"/>
        <source>Nynorsk</source>
        <translation>Нюнорск</translation>
    </message>
    <message>
        <location filename="../params.py" line="131"/>
        <source>Norwegian</source>
        <translation>Норвежский</translation>
    </message>
    <message>
        <location filename="../params.py" line="132"/>
        <source>Occitan</source>
        <translation>Окситанский</translation>
    </message>
    <message>
        <location filename="../params.py" line="133"/>
        <source>Punjabi</source>
        <translation>Панджаби</translation>
    </message>
    <message>
        <location filename="../params.py" line="134"/>
        <source>Polish</source>
        <translation>Польский</translation>
    </message>
    <message>
        <location filename="../params.py" line="135"/>
        <source>Pashto</source>
        <translation>Пушту</translation>
    </message>
    <message>
        <location filename="../params.py" line="136"/>
        <source>Portuguese</source>
        <translation>Португальский</translation>
    </message>
    <message>
        <location filename="../params.py" line="137"/>
        <source>Romanian</source>
        <translation>Румынский</translation>
    </message>
    <message>
        <location filename="../params.py" line="138"/>
        <source>Russian</source>
        <translation>Русский</translation>
    </message>
    <message>
        <location filename="../params.py" line="139"/>
        <source>Sanskrit</source>
        <translation>Санскрит</translation>
    </message>
    <message>
        <location filename="../params.py" line="140"/>
        <source>Sindhi</source>
        <translation>Синдхи</translation>
    </message>
    <message>
        <location filename="../params.py" line="141"/>
        <source>Sinhala</source>
        <translation>Сингальский</translation>
    </message>
    <message>
        <location filename="../params.py" line="142"/>
        <source>Slovak</source>
        <translation>Словацкий</translation>
    </message>
    <message>
        <location filename="../params.py" line="143"/>
        <source>Slovenian</source>
        <translation>Словенский</translation>
    </message>
    <message>
        <location filename="../params.py" line="144"/>
        <source>Shona</source>
        <translation>Шона</translation>
    </message>
    <message>
        <location filename="../params.py" line="145"/>
        <source>Somali</source>
        <translation>Сомалийский</translation>
    </message>
    <message>
        <location filename="../params.py" line="146"/>
        <source>Albanian</source>
        <translation>Албанский</translation>
    </message>
    <message>
        <location filename="../params.py" line="147"/>
        <source>Serbian</source>
        <translation>Сербский</translation>
    </message>
    <message>
        <location filename="../params.py" line="148"/>
        <source>Sundanese</source>
        <translation>Сунданский</translation>
    </message>
    <message>
        <location filename="../params.py" line="149"/>
        <source>Swedish</source>
        <translation>Шведский</translation>
    </message>
    <message>
        <location filename="../params.py" line="150"/>
        <source>Swahili</source>
        <translation>Суахили</translation>
    </message>
    <message>
        <location filename="../params.py" line="151"/>
        <source>Tamil</source>
        <translation>Тамильский</translation>
    </message>
    <message>
        <location filename="../params.py" line="152"/>
        <source>Telugu</source>
        <translation>Телугу</translation>
    </message>
    <message>
        <location filename="../params.py" line="153"/>
        <source>Tajik</source>
        <translation>Таджикский</translation>
    </message>
    <message>
        <location filename="../params.py" line="154"/>
        <source>Thai</source>
        <translation>Тайский</translation>
    </message>
    <message>
        <location filename="../params.py" line="155"/>
        <source>Turkmen</source>
        <translation>Туркменский</translation>
    </message>
    <message>
        <location filename="../params.py" line="156"/>
        <source>Tagalog</source>
        <translation>Тагальский</translation>
    </message>
    <message>
        <location filename="../params.py" line="157"/>
        <source>Turkish</source>
        <translation>Турецкий</translation>
    </message>
    <message>
        <location filename="../params.py" line="158"/>
        <source>Tatar</source>
        <translation>Татарский</translation>
    </message>
    <message>
        <location filename="../params.py" line="159"/>
        <source>Ukrainian</source>
        <translation>Украинский</translation>
    </message>
    <message>
        <location filename="../params.py" line="160"/>
        <source>Urdu</source>
        <translation>Урду</translation>
    </message>
    <message>
        <location filename="../params.py" line="161"/>
        <source>Uzbek</source>
        <translation>Узбекский</translation>
    </message>
    <message>
        <location filename="../params.py" line="162"/>
        <source>Vietnamese</source>
        <translation>Вьетнамский</translation>
    </message>
    <message>
        <location filename="../params.py" line="163"/>
        <source>Yiddish</source>
        <translation>Идиш</translation>
    </message>
    <message>
        <location filename="../params.py" line="164"/>
        <source>Yoruba</source>
        <translation>Йоруба</translation>
    </message>
    <message>
        <location filename="../params.py" line="165"/>
        <source>Cantonese</source>
        <translation>Кантонский</translation>
    </message>
    <message>
        <location filename="../params.py" line="166"/>
        <source>Chinese</source>
        <translation>Китайский</translation>
    </message>
</context>
<context>
    <name>LivePanel</name>
    <message>
        <location filename="../task_tab.py" line="2491"/>
        <location filename="../task_tab.py" line="2518"/>
        <source>● Start recording</source>
        <translation>● Начать запись</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2499"/>
        <location filename="../task_tab.py" line="2526"/>
        <source>Live transcript will appear here once recording starts…</source>
        <translation>Транскрипт будет появляться здесь в реальном времени после начала записи…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2518"/>
        <source>■ Stop recording</source>
        <translation>■ Остановить запись</translation>
    </message>
</context>
<context>
    <name>LiveTranscriptionWindow</name>
    <message>
        <location filename="../task_tab.py" line="1825"/>
        <location filename="../task_tab.py" line="1939"/>
        <source>Scribby — Live transcription</source>
        <translation>Scribby — Транскрибация в реальном времени</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1834"/>
        <location filename="../task_tab.py" line="1940"/>
        <source>Live</source>
        <translation>В реальном времени</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1834"/>
        <location filename="../task_tab.py" line="1940"/>
        <source>Summary</source>
        <translation>Саммари</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1852"/>
        <location filename="../task_tab.py" line="1943"/>
        <source>Search live transcript…</source>
        <translation>Поиск по транскрипту…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1881"/>
        <location filename="../task_tab.py" line="1944"/>
        <source>Generate summary</source>
        <translation>Сгенерировать саммари</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2034"/>
        <source>Generating summary…</source>
        <translation>Генерация саммари…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2036"/>
        <source>(empty summary)</source>
        <translation>(пустое саммари)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2038"/>
        <source>Summary failed: {error}</source>
        <translation>Не удалось сгенерировать саммари: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="2075"/>
        <source>%n match(es)</source>
        <translation>
            <numerusform>%n совпадение</numerusform>
            <numerusform>%n совпадения</numerusform>
            <numerusform>%n совпадений</numerusform>
        </translation>
    </message>
</context>
<context>
    <name>MainWindow</name>
    <message>
        <location filename="../main.py" line="491"/>
        <source>Stop recording?</source>
        <translation>Остановить запись?</translation>
    </message>
    <message numerus="yes">
        <location filename="../main.py" line="493"/>
        <source>Scribby is still recording from your microphone. Closing Scribby stops the recording. What was recorded so far is not transcribed: it stays in the temp folder and is deleted automatically after %n hour(s).

Stop recording and close Scribby?</source>
        <translation>
            <numerusform>Scribby всё ещё записывает звук с вашего микрофона. При закрытии Scribby запись остановится. Уже записанное не будет транскрибировано: оно останется во временной папке и будет автоматически удалено через %n час.

Остановить запись и закрыть Scribby?</numerusform>
            <numerusform>Scribby всё ещё записывает звук с вашего микрофона. При закрытии Scribby запись остановится. Уже записанное не будет транскрибировано: оно останется во временной папке и будет автоматически удалено через %n часа.

Остановить запись и закрыть Scribby?</numerusform>
            <numerusform>Scribby всё ещё записывает звук с вашего микрофона. При закрытии Scribby запись остановится. Уже записанное не будет транскрибировано: оно останется во временной папке и будет автоматически удалено через %n часов.

Остановить запись и закрыть Scribby?</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../main.py" line="507"/>
        <source>Transcription running</source>
        <translation>Транскрибация выполняется</translation>
    </message>
    <message>
        <location filename="../main.py" line="508"/>
        <source>Transcription is still running. Stop it and close?</source>
        <translation>Транскрибация всё ещё выполняется. Остановить её и закрыть?</translation>
    </message>
    <message>
        <location filename="../main.py" line="518"/>
        <source>Summary running</source>
        <translation>Выполняется саммаризация</translation>
    </message>
    <message>
        <location filename="../main.py" line="520"/>
        <source>Summary generation is still running. Stop it and close?

It may take a few seconds to actually stop -- a single in-progress generation step can&apos;t be interrupted instantly (see SummarizeWorker.stop()).</source>
        <translation>Генерация саммари всё ещё выполняется. Остановить её и закрыть?

Остановка может занять несколько секунд — уже начавшийся шаг генерации нельзя прервать мгновенно (см. SummarizeWorker.stop()).</translation>
    </message>
</context>
<context>
    <name>PIIPatternEditDialog</name>
    <message>
        <location filename="../settings_tab.py" line="617"/>
        <source>Edit PII pattern</source>
        <translation>Изменить PII-паттерн</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="617"/>
        <source>New PII pattern</source>
        <translation>Новый PII-паттерн</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="627"/>
        <source>Label</source>
        <translation>Метка</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="632"/>
        <source>Pattern (regular expression)</source>
        <translation>Паттерн (регулярное выражение)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="646"/>
        <source>Cancel</source>
        <translation>Отмена</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="650"/>
        <source>Save</source>
        <translation>Сохранить</translation>
    </message>
</context>
<context>
    <name>PIIPatterns</name>
    <message>
        <location filename="../pii_patterns.py" line="172"/>
        <location filename="../pii_patterns.py" line="205"/>
        <source>Label and pattern can&apos;t be empty.</source>
        <extracomment>Shown in the custom PII pattern edit dialog when Save is pressed with an empty label or an empty pattern.</extracomment>
        <translation>Метка и паттерн не могут быть пустыми.</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="178"/>
        <location filename="../pii_patterns.py" line="211"/>
        <source>Not a valid regular expression: {error}</source>
        <extracomment>Custom PII pattern edit dialog. {error} is Python&apos;s own (English) regex error, e.g. &quot;missing ), unterminated subpattern at position 3&quot;.</extracomment>
        <translation>Некорректное регулярное выражение: {error}</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="182"/>
        <location filename="../pii_patterns.py" line="215"/>
        <source>This pattern contains a repeated group that is itself repeated internally (e.g. &quot;(x+)+&quot;), a shape known to cause catastrophic slowdown on certain input. Rewrite it without nesting a quantifier inside a repeated group.</source>
        <extracomment>Custom PII pattern edit dialog. &quot;(x+)+&quot; is regex syntax: keep it as is.</extracomment>
        <translation>Этот паттерн содержит повторяющуюся группу, которая сама повторяется внутри (например, «(x+)+») — конструкцию, которая, как известно, вызывает катастрофическое замедление на некоторых входных данных. Перепишите его без вложения квантификатора в повторяющуюся группу.</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="192"/>
        <location filename="../pii_patterns.py" line="230"/>
        <source>A pattern labeled &quot;{label}&quot; already exists.</source>
        <extracomment>Custom PII pattern edit dialog. {label} is the label the user typed.</extracomment>
        <translation>Паттерн с меткой «{label}» уже существует.</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="225"/>
        <source>Pattern &quot;{pattern_id}&quot; no longer exists.</source>
        <extracomment>Custom PII pattern edit dialog: the pattern was deleted (e.g. in another Scribby window) while it was being edited. {pattern_id} is its file id.</extracomment>
        <translation>Паттерн «{pattern_id}» больше не существует.</translation>
    </message>
</context>
<context>
    <name>RedactionWorker</name>
    <message>
        <location filename="../workers.py" line="1183"/>
        <source>Failed to start redaction: {error}</source>
        <extracomment>Quoted in the &quot;Couldn&apos;t export redacted transcript&quot; dialog. {error} is the operating system&apos;s error text.</extracomment>
        <translation>Не удалось запустить маскирование: {error}</translation>
    </message>
    <message>
        <location filename="../workers.py" line="1200"/>
        <source>exit code {code}</source>
        <extracomment>Quoted in the &quot;Couldn&apos;t export redacted transcript&quot; dialog when the redaction helper process failed without saying why. {code} is its numeric exit code.</extracomment>
        <translation>код завершения {code}</translation>
    </message>
</context>
<context>
    <name>RenameSpeakersDialog</name>
    <message>
        <location filename="../task_tab.py" line="2159"/>
        <source>Rename speakers</source>
        <translation>Переименовать говорящих</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2180"/>
        <source>No transcript result available to rename speakers in — run a transcription first (or check that its _result.json file still exists).</source>
        <translation>Нет результата транскрибации для переименования говорящих — сначала запустите транскрибацию (или проверьте, что файл _result.json всё ещё существует).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2198"/>
        <location filename="../task_tab.py" line="2295"/>
        <source>Cancel</source>
        <translation>Отмена</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2202"/>
        <source>Save</source>
        <translation>Сохранить</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2249"/>
        <source>{speaker} →</source>
        <translation>{speaker} →</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2265"/>
        <source>Suggested match: was &quot;{speaker}&quot; — {confidence:.0f}% confidence</source>
        <translation>Предполагаемое совпадение: было «{speaker}» — уверенность {confidence:.0f}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2275"/>
        <source>Save this voice as a profile</source>
        <translation>Сохранить этот голос как профиль</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2286"/>
        <source>Replace voice profile?</source>
        <translation>Заменить голосовой профиль?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2292"/>
        <source>The voice profile &quot;{name}&quot; holds only one voiceprint. Replace it with the voice of {speaker}?</source>
        <extracomment>Asked when a profile with this name exists, or when two speakers in the dialog are being saved under one name.</extracomment>
        <translation>В голосовом профиле «{name}» хранится только один отпечаток голоса. Заменить его голосом говорящего «{speaker}»?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2294"/>
        <source>Replace</source>
        <translation>Заменить</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2341"/>
        <source>Couldn&apos;t save renamed speakers</source>
        <translation>Не удалось сохранить переименованных говорящих</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2343"/>
        <source>Renaming failed while writing to disk: {error}

Check that the output files aren&apos;t open in another program and the destination is writable, then try again.</source>
        <translation>Не удалось записать переименование на диск: {error}

Проверьте, что выходные файлы не открыты в другой программе и что папка назначения доступна для записи, затем попробуйте снова.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2319"/>
        <location filename="../task_tab.py" line="2376"/>
        <location filename="../task_tab.py" line="2389"/>
        <source>Couldn&apos;t save voice profile</source>
        <translation>Не удалось сохранить голосовой профиль</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2391"/>
        <source>Saving this voice profile failed while writing to disk: {error}

This can happen if another Scribby window saved a profile with the same name at the same moment. Try again.</source>
        <translation>Не удалось сохранить голосовой профиль на диск: {error}

Это может произойти, если другое окно Scribby сохранило профиль с тем же именем в тот же момент. Попробуйте снова.</translation>
    </message>
</context>
<context>
    <name>SettingsDialog</name>
    <message>
        <location filename="../main.py" line="209"/>
        <location filename="../main.py" line="212"/>
        <source>Settings</source>
        <translation>Настройки</translation>
    </message>
</context>
<context>
    <name>SettingsTab</name>
    <message>
        <location filename="../settings_tab.py" line="802"/>
        <source>Computation precision, trading quality for speed/memory. int8 = most economical, noticeable quality loss. int8_float16 = economical, minimal quality loss (usual GPU choice). float16 = more accurate, more VRAM. float32 = max accuracy, very memory-hungry. On CPU only int8 makes sense.</source>
        <translation>Точность вычислений — компромисс между качеством и скоростью/памятью. int8 — самый экономный, заметная потеря качества. int8_float16 — экономно, минимальная потеря качества (обычный выбор для GPU). float16 — точнее, больше VRAM. float32 — максимальная точность, очень требователен к памяти. На CPU имеет смысл только int8.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="809"/>
        <source>How many transcription candidates the model considers before picking the best one. 1 = fast but more errors. 5 = default, good balance. 8-10 = slightly more accurate but noticeably slower.</source>
        <translation>Сколько вариантов распознавания модель рассматривает перед выбором лучшего. 1 — быстро, но больше ошибок. 5 — значение по умолчанию, хороший баланс. 8–10 — немного точнее, но заметно медленнее.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="814"/>
        <source>Language spoken in the recording. Specifying it is more accurate than auto. auto = model detects it itself, useful when unknown in advance, but can be less accurate on mixed speech. Type to search the full list (faster-whisper&apos;s ~100 supported languages).</source>
        <translation>Язык речи в записи. Указать его точнее, чем auto. auto — модель определяет язык сама, удобно, если язык заранее неизвестен, но может быть менее точно на смешанной речи. Начните печатать, чтобы искать по полному списку (~100 языков, поддерживаемых faster-whisper).</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="828"/>
        <source>Where to run computation. cuda = NVIDIA GPU, several times faster. cpu = works everywhere but slowly. If cuda is unavailable, no suitable GPU was found or drivers/libraries are misconfigured.</source>
        <translation>Где выполнять вычисления. cuda — GPU NVIDIA, в несколько раз быстрее. cpu — работает везде, но медленно. Если cuda недоступна — не найден подходящий GPU или неверно настроены драйверы/библиотеки.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="834"/>
        <source>Cuts out silent stretches before recognition. Speeds up processing and removes hallucinated text during pauses. Usually best left on.</source>
        <translation>Вырезает тихие участки перед распознаванием. Ускоряет обработку и убирает «галлюцинации» модели во время пауз. Обычно лучше оставить включённым.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="846"/>
        <source>Translates the speech to English text instead of transcribing it in its original language (faster-whisper&apos;s own task=translate, not a separate translation pass). Output filenames get an &apos;_en&apos; suffix, so a translated run never overwrites a plain transcription of the same file.</source>
        <translation>Переводит речь на английский текст вместо транскрибации на исходном языке (встроенный режим faster-whisper task=translate, а не отдельный проход перевода). К именам выходных файлов добавляется суффикс «_en», поэтому прогон с переводом никогда не перезаписывает обычную транскрибацию того же файла.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="853"/>
        <source>After a run, suggests renaming a detected speaker to a name you&apos;ve previously confirmed (e.g. &apos;Speaker 1&apos; -&gt; &apos;Nikolai&apos;), based on voice similarity -- never automatic, always a suggestion you confirm in the Rename speakers dialog. When on, the app computes and can save a voice profile for EVERY speaker in a recording you confirm, not just your own voice -- other participants may not know this is happening. Getting their consent is your responsibility, the same way it already is for recording the conversation at all. Off by default. Saved profiles are listed below and can be deleted at any time, including after turning this off.</source>
        <translation>После прогона предлагает переименовать обнаруженного говорящего в имя, которое вы уже подтверждали ранее (например, «Speaker 1» → «Николай»), на основе схожести голоса — никогда автоматически, только как предложение, которое вы подтверждаете в диалоге «Переименовать говорящих». При включении приложение вычисляет и может сохранить голосовой профиль для КАЖДОГО говорящего в записи, которого вы подтвердите, а не только для вашего собственного голоса — остальные участники могут не знать об этом. Получение их согласия — ваша ответственность, так же как и для самой записи разговора. По умолчанию выключено. Сохранённые профили перечислены ниже и могут быть удалены в любой момент, в том числе после отключения этой функции.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="879"/>
        <source>After transcription finishes, also generate a text summary using a local LLM (llama.cpp). Runs after speech recognition/diarization are done and their GPU memory is freed, so it doesn&apos;t compete with them for VRAM. Needs a one-time model download (see &apos;Summary model&apos; below for sizes).</source>
        <translation>После завершения транскрибации дополнительно сгенерировать текстовое саммари локальной LLM (llama.cpp). Запускается после того, как распознавание речи/разделение по говорящим завершены и освободили память GPU, поэтому не конкурирует с ними за VRAM. Требует однократной загрузки модели (размеры — см. «Модель для саммари» ниже).</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="892"/>
        <source>Which local LLM to use for the summary. Hover an item in the list for what it&apos;s best for.</source>
        <translation>Какую локальную LLM использовать для саммари. Наведите на пункт списка, чтобы узнать, для чего он лучше всего подходит.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="898"/>
        <source>The section structure the summary is written to (Overview, Key topics, Decisions, ...). &apos;Add template...&apos; lets you use your own structure from a .md file; &apos;Export&apos; saves the selected template&apos;s markdown so you can inspect or edit it.</source>
        <translation>Структура разделов, по которой пишется саммари (Overview, Key topics, Decisions, ...). «Добавить шаблон…» позволяет использовать свою структуру из .md-файла; «Экспорт» сохраняет markdown выбранного шаблона, чтобы его можно было посмотреть или изменить.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="907"/>
        <source>Use only models that are already downloaded. Scribby will not contact Hugging Face or GitHub: no downloads, no online integrity checks and no update check. A model that isn&apos;t downloaded yet stops the run with an error until you turn this off.</source>
        <extracomment>Tooltip of Settings -&gt; General -&gt; &quot;Offline mode&quot;. Hugging Face is the model hosting site, GitHub hosts Scribby&apos;s releases (the update check); keep both names as is.</extracomment>
        <translation>Использовать только уже скачанные модели. Scribby не будет обращаться к Hugging Face и GitHub: ни загрузок, ни проверок целостности через интернет, ни проверки обновлений. Если модель ещё не скачана, запуск завершится ошибкой, пока вы не выключите этот режим.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="920"/>
        <location filename="../settings_tab.py" line="3025"/>
        <source>Settings</source>
        <translation>Настройки</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="928"/>
        <location filename="../settings_tab.py" line="963"/>
        <location filename="../settings_tab.py" line="3027"/>
        <location filename="../settings_tab.py" line="3032"/>
        <source>Recognition</source>
        <translation>Распознавание</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="975"/>
        <location filename="../settings_tab.py" line="3033"/>
        <source>Engine</source>
        <extracomment>Settings -&gt; Recognition: the choice between Whisper, GigaAM and Parakeet.</extracomment>
        <translation>Движок</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="990"/>
        <location filename="../settings_tab.py" line="3036"/>
        <source>Model</source>
        <translation>Модель</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="992"/>
        <location filename="../settings_tab.py" line="3038"/>
        <source>Precision</source>
        <translation>Точность</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="999"/>
        <location filename="../settings_tab.py" line="3040"/>
        <source>Beam size</source>
        <translation>Ширина луча (beam size)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1059"/>
        <location filename="../settings_tab.py" line="3044"/>
        <source>Language</source>
        <translation>Язык</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1070"/>
        <location filename="../settings_tab.py" line="3046"/>
        <source>Second language</source>
        <translation>Второй язык</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1085"/>
        <location filename="../settings_tab.py" line="3053"/>
        <source>Translate to English</source>
        <translation>Перевести на английский</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1086"/>
        <location filename="../settings_tab.py" line="3054"/>
        <source>Output text in English instead of the spoken language</source>
        <translation>Вывести текст на английском вместо исходного языка речи</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1093"/>
        <location filename="../settings_tab.py" line="3056"/>
        <source>Terms glossary</source>
        <translation>Глоссарий терминов</translation>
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
        <translation>Устройство</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1106"/>
        <location filename="../settings_tab.py" line="3061"/>
        <source>VAD filter</source>
        <translation>VAD-фильтр</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1106"/>
        <location filename="../settings_tab.py" line="3062"/>
        <source>Skip stretches without speech</source>
        <translation>Пропускать участки без речи</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1414"/>
        <location filename="../settings_tab.py" line="1424"/>
        <location filename="../settings_tab.py" line="3110"/>
        <location filename="../settings_tab.py" line="3111"/>
        <source>Appearance</source>
        <translation>Оформление</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1434"/>
        <location filename="../settings_tab.py" line="3112"/>
        <source>Interface language</source>
        <translation>Язык интерфейса</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1113"/>
        <location filename="../settings_tab.py" line="3064"/>
        <source>Reset to recommended</source>
        <translation>Сбросить к рекомендуемым</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1121"/>
        <location filename="../settings_tab.py" line="1695"/>
        <location filename="../settings_tab.py" line="3066"/>
        <source>Terminology presets</source>
        <translation>Пресеты терминологии</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1137"/>
        <location filename="../settings_tab.py" line="1268"/>
        <location filename="../settings_tab.py" line="3067"/>
        <location filename="../settings_tab.py" line="3094"/>
        <source>New…</source>
        <translation>Новый…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1140"/>
        <location filename="../settings_tab.py" line="1271"/>
        <location filename="../settings_tab.py" line="3068"/>
        <location filename="../settings_tab.py" line="3095"/>
        <source>Edit…</source>
        <translation>Изменить…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1143"/>
        <location filename="../settings_tab.py" line="1211"/>
        <location filename="../settings_tab.py" line="1274"/>
        <location filename="../settings_tab.py" line="3069"/>
        <location filename="../settings_tab.py" line="3084"/>
        <location filename="../settings_tab.py" line="3096"/>
        <source>Delete</source>
        <translation>Удалить</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1165"/>
        <location filename="../settings_tab.py" line="1696"/>
        <location filename="../settings_tab.py" line="3072"/>
        <source>Voice identification</source>
        <translation>Идентификация голоса</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1176"/>
        <location filename="../settings_tab.py" line="3073"/>
        <source>Recognize speakers across recordings</source>
        <translation>Распознавать говорящих между записями</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1177"/>
        <location filename="../settings_tab.py" line="3074"/>
        <source>Saves a voice profile for everyone in the recording, not just you</source>
        <translation>Сохраняет голосовой профиль для всех участников записи, а не только для вас</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1208"/>
        <location filename="../settings_tab.py" line="3083"/>
        <source>Rename…</source>
        <translation>Переименовать…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1233"/>
        <location filename="../settings_tab.py" line="1697"/>
        <location filename="../settings_tab.py" line="3087"/>
        <source>PII masking</source>
        <translation>Маскирование персональных данных</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1244"/>
        <location filename="../settings_tab.py" line="3088"/>
        <source>Mask PII in redacted export</source>
        <translation>Маскировать персональные данные в экспорте с маскированием</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1245"/>
        <location filename="../settings_tab.py" line="3089"/>
        <source>Phone/email/card/ID numbers -- built-in patterns plus your own</source>
        <translation>Телефоны/email/номера карт/документов — встроенные паттерны плюс ваши собственные</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1255"/>
        <location filename="../settings_tab.py" line="3092"/>
        <source>Custom patterns (e.g. case numbers, patient IDs) applied in addition to the built-in detectors above.</source>
        <translation>Пользовательские паттерны (например, номера дел, ID пациентов), применяются в дополнение к встроенным детекторам выше.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="929"/>
        <location filename="../settings_tab.py" line="1290"/>
        <location filename="../settings_tab.py" line="3028"/>
        <location filename="../settings_tab.py" line="3098"/>
        <source>Summarization</source>
        <translation>Саммаризация</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="928"/>
        <location filename="../settings_tab.py" line="3027"/>
        <source>Privacy</source>
        <translation>Приватность</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="929"/>
        <location filename="../settings_tab.py" line="3028"/>
        <source>General</source>
        <translation>Общие</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1301"/>
        <location filename="../settings_tab.py" line="3099"/>
        <location filename="../task_tab.py" line="1576"/>
        <source>Generate summary</source>
        <translation>Генерировать саммари</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1302"/>
        <location filename="../settings_tab.py" line="3100"/>
        <source>Local LLM, runs after transcription</source>
        <translation>Локальная LLM, запускается после транскрибации</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1349"/>
        <location filename="../settings_tab.py" line="3102"/>
        <source>Summary model</source>
        <translation>Модель для саммари</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1392"/>
        <location filename="../settings_tab.py" line="3107"/>
        <source>Add template…</source>
        <translation>Добавить шаблон…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1395"/>
        <location filename="../settings_tab.py" line="3108"/>
        <source>Export</source>
        <translation>Экспорт</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1381"/>
        <location filename="../settings_tab.py" line="3105"/>
        <source>Summary template</source>
        <translation>Шаблон саммари</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="820"/>
        <source>Hints the model about expected terminology, so English terms don&apos;t turn into phonetic mush. none = no hint. In a file, the hint affects only the first 30 seconds of speech, unless &apos;Language&apos; is Chinese or Auto-detect and no &apos;Second language&apos; is set. Also used by summarization (see &apos;Summary model&apos; below) if enabled, so the summary doesn&apos;t mangle the same terms.</source>
        <translation>Подсказывает модели ожидаемую терминологию, чтобы английские термины не превращались в фонетическую кашу. none — без подсказки. В файле подсказка действует только на первые 30 секунд речи, кроме случая, когда в поле «Язык» стоит «Китайский» или «Автоопределение», а «Второй язык» не задан. Также используется при саммаризации (см. «Модель для саммари» ниже), если она включена, чтобы саммари не коверкало те же термины.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="839"/>
        <source>Use when the recording has speech in two languages: Scribby picks one of the two for each speech segment. Set the main language in &apos;Language&apos; (not auto). Needs the VAD filter (kept on automatically) and is slower, about 1.4x on large-v3, more on smaller models. Live mode uses only the main language.</source>
        <translation>Используйте, если в записи звучат два языка: Scribby выбирает один из двух для каждого фрагмента речи. Основной язык задайте в поле «Язык» (не «Автоопределение»). Требуется VAD-фильтр (включается автоматически), а распознавание идёт медленнее: примерно в 1,4 раза на large-v3, на меньших моделях — ещё больше. В режиме «В реальном времени» используется только основной язык.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="866"/>
        <source>Regex-only first pass over common, well-structured PII shapes -- phone numbers, email addresses, credit/debit card numbers, and SSN/passport-shaped national IDs -- plus any custom patterns you add below. This is a best-effort detector, not a guarantee: it can both miss real PII in an unusual format and flag ordinary numbers (a date, a case number) that happen to look like one of these shapes -- always review a redacted export before sharing it. When on, a new &apos;Export redacted&apos; button appears next to the other export buttons; it never changes the existing TXT/SRT/VTT/DOCX/PDF exports, which always stay the full, unredacted transcript.</source>
        <translation>Первый проход только по регулярным выражениям — для распространённых, чётко структурированных форм персональных данных: телефонных номеров, адресов электронной почты, номеров банковских карт и национальных идентификаторов в формате SSN или паспорта, — плюс любые ваши собственные паттерны, добавленные ниже. Это детектор «по мере возможности», а не гарантия: он может как пропустить реальные персональные данные в нестандартном формате, так и пометить обычные числа (дату, номер дела), которые случайно похожи на один из этих форматов — всегда проверяйте экспорт с маскированием, прежде чем им поделиться. При включении рядом с другими кнопками экспорта появляется кнопка «Экспорт с маскированием»; она никогда не меняет существующие экспорты в TXT/SRT/VTT/DOCX/PDF — они всегда остаются полным, немаскированным транскриптом.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1191"/>
        <location filename="../settings_tab.py" line="3077"/>
        <source>Saved voice profiles. These identify real people. Deleting a profile also removes that voice from the _speakers.json file it was saved from (if Scribby recorded that file). Other _speakers.json files next to your transcripts keep every speaker&apos;s voice until you delete them -- turning this feature off doesn&apos;t delete them.</source>
        <translation>Сохранённые голосовые профили. По ним можно опознать реальных людей. При удалении профиля его голос стирается и из файла _speakers.json, из которого профиль был сохранён (если Scribby запомнил путь к этому файлу). Другие файлы _speakers.json рядом с вашими транскриптами хранят голоса всех говорящих, пока вы не удалите эти файлы, — отключение этой функции их не удаляет.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1350"/>
        <location filename="../settings_tab.py" line="2261"/>
        <source>Picked automatically for this PC</source>
        <translation>Выбрано автоматически для этого компьютера</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1448"/>
        <location filename="../settings_tab.py" line="3114"/>
        <source>Network</source>
        <extracomment>Settings -&gt; General section header (the Offline mode switch).</extracomment>
        <translation>Сеть</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1458"/>
        <location filename="../settings_tab.py" line="3115"/>
        <source>Offline mode</source>
        <translation>Офлайн-режим</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1460"/>
        <location filename="../settings_tab.py" line="3116"/>
        <source>Use only downloaded models, never go online</source>
        <extracomment>Caption under the &quot;Offline mode&quot; switch.</extracomment>
        <translation>Только скачанные модели, без выхода в интернет</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1479"/>
        <location filename="../settings_tab.py" line="3119"/>
        <source>Updates</source>
        <extracomment>Settings -&gt; General section header: the installed version and the check for a newer Scribby release.</extracomment>
        <translation>Обновления</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1489"/>
        <location filename="../settings_tab.py" line="3121"/>
        <source>Check for updates</source>
        <extracomment>Settings -&gt; General -&gt; Updates button: asks GitHub whether a newer Scribby release exists.</extracomment>
        <translation>Проверить обновления</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1512"/>
        <location filename="../settings_tab.py" line="3122"/>
        <source>Open release page</source>
        <extracomment>Settings -&gt; General -&gt; Updates link shown with a newer version: opens the Scribby releases page on GitHub in the browser.</extracomment>
        <translation>Открыть страницу релиза</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1523"/>
        <location filename="../settings_tab.py" line="3123"/>
        <source>Check every week</source>
        <extracomment>Settings -&gt; General -&gt; Updates switch: the automatic check.</extracomment>
        <translation>Проверять каждую неделю</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1525"/>
        <location filename="../settings_tab.py" line="3124"/>
        <source>When Scribby starts, at most once a week. Never in Offline mode.</source>
        <extracomment>Caption under &quot;Check every week&quot;.</extracomment>
        <translation>При запуске Scribby, не чаще раза в неделю. В офлайн-режиме — никогда.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1535"/>
        <location filename="../settings_tab.py" line="3127"/>
        <source>System</source>
        <translation>Система</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1535"/>
        <location filename="../settings_tab.py" line="3128"/>
        <source>Rescan</source>
        <translation>Пересканировать</translation>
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
        <translation>Тёмная тема</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1680"/>
        <source>Help</source>
        <extracomment>Screen-reader name of the &quot;?&quot; help buttons next to setting labels; the button&apos;s description is the help text itself.</extracomment>
        <translation>Справка</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1971"/>
        <source>{engine} doesn&apos;t recognize {language}, so this run uses Whisper.</source>
        <extracomment>Shown before a run, on the Task tab and in Settings. {engine} is GigaAM or Parakeet, {language} a name from the &quot;Languages&quot; context.</extracomment>
        <translation>{engine} не распознаёт выбранный язык ({language}), поэтому в этом запуске используется Whisper.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1990"/>
        <source>With {engine}, Language and Precision affect only Live mode. If {engine} doesn&apos;t recognize the chosen language, Whisper is used instead.</source>
        <extracomment>Shown while GigaAM or Parakeet is selected; {engine} is its name. &quot;Language&quot; and &quot;Precision&quot; are the names of two settings on the same page; &quot;Live mode&quot; is the live microphone transcription.</extracomment>
        <translation>С {engine} «Язык» и «Точность» влияют только на режим «В реальном времени». Если {engine} не распознаёт выбранный язык, вместо него используется Whisper.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2105"/>
        <source>{engine} can&apos;t translate. Set Engine to Whisper.</source>
        <extracomment>Tooltip. &quot;Engine&quot; is the name of the choice above.</extracomment>
        <translation>{engine} не умеет переводить. Выберите Whisper в поле «Движок».</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2333"/>
        <source>None</source>
        <translation>Нет</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2150"/>
        <source>Pick a specific Language first: two languages can&apos;t be combined with Auto-detect.</source>
        <translation>Сначала выберите конкретный язык: второй язык нельзя сочетать с автоопределением языка.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="794"/>
        <source>Speech recognition model size. Bigger = more accurate but slower and more memory-hungry. tiny/base = rough draft, small/medium = good balance, large-v2/large-v3 = max accuracy, needs a powerful GPU. large-v3-turbo = much faster than large-v3, but it can&apos;t translate to English and is weak on Hindi. With Language on Auto-detect, Scribby can&apos;t warn you about Hindi in advance.</source>
        <translation>Размер модели распознавания речи. Больше = точнее, но медленнее и требовательнее к памяти. tiny/base — черновой вариант, small/medium — хороший баланс, large-v2/large-v3 — максимальная точность, нужен мощный GPU. large-v3-turbo — намного быстрее large-v3, но не переводит на английский и плохо распознаёт хинди. Если в поле «Язык» стоит «Автоопределение», Scribby не сможет заранее предупредить о хинди.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1071"/>
        <location filename="../settings_tab.py" line="3047"/>
        <source>The recording has speech in two languages</source>
        <translation>В записи звучат два языка</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1075"/>
        <location filename="../settings_tab.py" line="3049"/>
        <source>Other language</source>
        <translation>Другой язык</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1979"/>
        <source>Russian and English. No terms glossary or translation.</source>
        <extracomment>Under the choice of recognition model in Settings -&gt; Recognition.</extracomment>
        <translation>Русский и английский. Без глоссария терминов и перевода.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1981"/>
        <source>25 European languages; no Chinese, Hindi or Arabic. No terms glossary or translation.</source>
        <translation>25 европейских языков; китайского, хинди и арабского нет. Без глоссария терминов и перевода.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1977"/>
        <source>About 100 languages.</source>
        <translation>Около 100 языков.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1834"/>
        <source>Can&apos;t translate to English; on Hindi it can skip sentences.</source>
        <extracomment>Settings -&gt; Recognition, under &quot;Model&quot; while large-v3-turbo is selected.</extracomment>
        <translation>Не переводит на английский; на хинди может пропускать предложения.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1839"/>
        <source>rough draft</source>
        <extracomment>Follows a model name in the &quot;Model&quot; list: &quot;tiny — rough draft · 75 MB&quot;.</extracomment>
        <translation>черновик</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1842"/>
        <source>balanced</source>
        <extracomment>Follows a model name in the &quot;Model&quot; list: &quot;small — balanced · 484 MB&quot; (between speed and accuracy).</extracomment>
        <translation>баланс</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1846"/>
        <source>previous large version</source>
        <extracomment>Follows the model name &quot;large-v2&quot; in the &quot;Model&quot; list.</extracomment>
        <translation>прошлая версия large</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1848"/>
        <source>most accurate</source>
        <extracomment>Follows the model name &quot;large-v3&quot; in the &quot;Model&quot; list.</extracomment>
        <translation>самая точная</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1850"/>
        <source>fast, no translation, weak on Hindi</source>
        <extracomment>Follows the model name &quot;large-v3-turbo&quot; in the &quot;Model&quot; list. Keep it short.</extracomment>
        <translation>быстрая, без перевода, слабый хинди</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1856"/>
        <source>{mb} MB</source>
        <extracomment>Download size of a model, e.g. &quot;484 MB&quot;.</extracomment>
        <translation>{mb} МБ</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1864"/>
        <source>downloaded</source>
        <extracomment>Last part of an item in the &quot;Model&quot; list: this model is already on this computer.</extracomment>
        <translation>скачана</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1872"/>
        <source>Economy (int8)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>Экономная (int8)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1874"/>
        <source>Balanced (int8_float16)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>Сбалансированная (int8_float16)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1876"/>
        <source>High (float16)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>Высокая (float16)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1878"/>
        <source>Maximum (float32)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>Максимальная (float32)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1888"/>
        <source>won&apos;t fit (~{gb} GB)</source>
        <extracomment>Settings -&gt; Recognition: why a model or a precision can&apos;t be picked, e.g. &quot;won&apos;t fit (~4.1 GB)&quot;. {gb} is the video memory it needs, or the RAM on the CPU.</extracomment>
        <translation>не поместится (~{gb} ГБ)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1937"/>
        <source>Not supported on CPU.</source>
        <translation>Не поддерживается на CPU.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2006"/>
        <location filename="../settings_tab.py" line="2142"/>
        <source>{engine} doesn&apos;t use this setting.</source>
        <extracomment>Tooltip of a turned-off setting. {engine} is GigaAM or Parakeet.</extracomment>
        <translation>{engine} не использует эту настройку.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2019"/>
        <source>{engine} doesn&apos;t use the glossary. Summaries still do.</source>
        <translation>{engine} не использует глоссарий. Для саммари он по-прежнему применяется.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2108"/>
        <source>The large-v3-turbo model can&apos;t translate. Pick another model, for example large-v3.</source>
        <translation>Модель large-v3-turbo не умеет переводить. Выберите другую модель, например large-v3.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2146"/>
        <source>Always on with {engine}.</source>
        <extracomment>Tooltip of the VAD filter switch. {engine} is GigaAM or Parakeet.</extracomment>
        <translation>С {engine} всегда включён.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2152"/>
        <source>A second language spoken in the recording. VAD filter stays on.</source>
        <translation>Второй язык, на котором говорят в записи. VAD-фильтр остаётся включённым.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2156"/>
        <source>Always on while a second language is set.</source>
        <translation>Всегда включён, пока задан второй язык.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2265"/>
        <source>Recommended for this PC: {model}</source>
        <translation>Рекомендуется для этого компьютера: {model}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2394"/>
        <source>Delete terminology preset</source>
        <translation>Удалить пресет терминологии</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2395"/>
        <location filename="../settings_tab.py" line="2544"/>
        <source>Delete &quot;{name}&quot;? This can&apos;t be undone.</source>
        <translation>Удалить «{name}»? Это действие нельзя отменить.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2419"/>
        <source>{name}  ·  saved {date}</source>
        <translation>{name}  ·  сохранён {date}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2453"/>
        <source>Rename voice profile</source>
        <translation>Переименовать голосовой профиль</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2453"/>
        <source>Name</source>
        <translation>Название</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2459"/>
        <source>Couldn&apos;t rename profile</source>
        <translation>Не удалось переименовать профиль</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2470"/>
        <source>Delete voice profile</source>
        <translation>Удалить голосовой профиль</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2472"/>
        <source>Delete the saved voice profile &quot;{name}&quot;? This can&apos;t be undone -- the app will no longer suggest this name for that voice in future recordings.</source>
        <translation>Удалить сохранённый голосовой профиль «{name}»? Это действие нельзя отменить — приложение больше не будет предлагать это имя для этого голоса в будущих записях.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2543"/>
        <source>Delete PII pattern</source>
        <translation>Удалить PII-паттерн</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2602"/>
        <source>Add summary template</source>
        <translation>Добавить шаблон саммари</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2602"/>
        <location filename="../settings_tab.py" line="2628"/>
        <source>Markdown files (*.md)</source>
        <translation>Файлы Markdown (*.md)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2609"/>
        <source>Add template</source>
        <translation>Добавить шаблон</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2621"/>
        <location filename="../settings_tab.py" line="2639"/>
        <source>Export template</source>
        <translation>Экспорт шаблона</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2626"/>
        <source>Export summary template</source>
        <translation>Экспорт шаблона саммари</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2639"/>
        <source>Couldn&apos;t save &apos;{path}&apos;: {error}</source>
        <translation>Не удалось сохранить «{path}»: {error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2672"/>
        <source>Scanning (first run, ~10s)…</source>
        <translation>Сканирование (первый запуск, ~10с)…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2672"/>
        <source>Scanning…</source>
        <translation>Сканирование…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2718"/>
        <source>Failed to run: {error}</source>
        <extracomment>Settings -&gt; System, the GPU row after the hardware scan could not be started. {error} is the operating system&apos;s error text.</extracomment>
        <translation>Не удалось запустить: {error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2722"/>
        <source>empty output</source>
        <extracomment>Settings -&gt; System, the GPU row after the hardware scan ended without printing a result. Shown after &quot;Error: &quot;.</extracomment>
        <translation>пустой вывод</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2725"/>
        <source>Error: {error}</source>
        <translation>Ошибка: {error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2735"/>
        <source>{gpu} · CUDA not working</source>
        <translation>{gpu} · CUDA не работает</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2737"/>
        <source>No CUDA detected</source>
        <translation>CUDA не обнаружена</translation>
    </message>
    <message numerus="yes">
        <location filename="../settings_tab.py" line="2742"/>
        <source>%n thread(s)</source>
        <extracomment>Settings -&gt; System, the CPU row: the number of logical processor threads.</extracomment>
        <translation>
            <numerusform>%n поток</numerusform>
            <numerusform>%n потока</numerusform>
            <numerusform>%n потоков</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2761"/>
        <source>Installed version: {version}</source>
        <extracomment>Settings -&gt; General -&gt; Updates, first row. {version} is the installed Scribby version, digits and dots like 0.1.0.</extracomment>
        <translation>Установленная версия: {version}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2767"/>
        <source>Turn off Offline mode to check for updates.</source>
        <extracomment>Caption under the installed version while Offline mode is on (the &quot;Check for updates&quot; button is disabled then).</extracomment>
        <translation>Выключите офлайн-режим, чтобы проверить обновления.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2772"/>
        <source>Asks GitHub for the latest version number. GitHub sees your IP address and that the request is from Scribby; no files or settings are sent.</source>
        <extracomment>Caption under the installed version: what the check sends. GitHub is the site that hosts Scribby, keep the name as is. Must stay literally true: the request carries the IP address (as every connection does) and a fixed &quot;Scribby&quot; User-Agent, nothing else.</extracomment>
        <translation>Запрашивает у GitHub номер последней версии. GitHub видит ваш IP-адрес и то, что запрос отправлен из Scribby; файлы и настройки не отправляются.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2780"/>
        <source>Version {version} is available.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result. {version} is the newer version, digits and dots like 0.2.0.</extracomment>
        <translation>Доступна версия {version}.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2783"/>
        <source>You have the latest version.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: nothing newer exists.</extracomment>
        <translation>У вас последняя версия.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2787"/>
        <source>No releases have been published yet.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: the project has not published any release on GitHub yet.</extracomment>
        <translation>Релизы ещё не опубликованы.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2790"/>
        <source>Couldn&apos;t check for updates. Try again later.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: no network, GitHub did not answer, or the answer could not be read.</extracomment>
        <translation>Не удалось проверить обновления. Повторите попытку позже.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2823"/>
        <source>Checking for updates…</source>
        <extracomment>Settings -&gt; General -&gt; Updates, while a check the user started runs.</extracomment>
        <translation>Проверка обновлений…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1859"/>
        <location filename="../settings_tab.py" line="2732"/>
        <location filename="../settings_tab.py" line="2740"/>
        <source>{gb} GB</source>
        <extracomment>Download size of a model, e.g. &quot;1.5 GB&quot;.</extracomment>
        <translation>{gb} ГБ</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2747"/>
        <location filename="../settings_tab.py" line="3060"/>
        <source>CUDA not detected</source>
        <translation>CUDA не обнаружена</translation>
    </message>
</context>
<context>
    <name>SpeakerProfiles</name>
    <message>
        <location filename="../speaker_profiles.py" line="168"/>
        <source>Timed out waiting for another Scribby window to finish saving a voice profile. Try again.</source>
        <extracomment>Shown when saving or renaming a voice profile while another Scribby window holds the profile lock for too long.</extracomment>
        <translation>Истекло время ожидания: другое окно Scribby не завершило сохранение голосового профиля. Попробуйте снова.</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="346"/>
        <location filename="../speaker_profiles.py" line="382"/>
        <source>Name can&apos;t be empty.</source>
        <extracomment>Voice profile save/rename: the name field is empty.</extracomment>
        <translation>Название не может быть пустым.</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="388"/>
        <source>Profile &quot;{profile_id}&quot; no longer exists.</source>
        <extracomment>Renaming a voice profile that was deleted meanwhile (e.g. in another Scribby window). {profile_id} is the profile&apos;s file id.</extracomment>
        <translation>Профиль «{profile_id}» больше не существует.</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="356"/>
        <location filename="../speaker_profiles.py" line="395"/>
        <source>A profile named &quot;{name}&quot; already exists.</source>
        <extracomment>Renaming a voice profile. {name} is the new name the user typed.</extracomment>
        <translation>Профиль с названием «{name}» уже существует.</translation>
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
        <translation>Авто</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="820"/>
        <location filename="../task_tab.py" line="881"/>
        <source>Exact</source>
        <translation>Точно</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="820"/>
        <location filename="../task_tab.py" line="881"/>
        <source>Range</source>
        <translation>Диапазон</translation>
    </message>
</context>
<context>
    <name>Stepper</name>
    <message>
        <location filename="../task_tab.py" line="752"/>
        <source>Decrease</source>
        <extracomment>Screen-reader name of the &quot;−&quot; button of a numeric stepper (e.g. the speaker count).</extracomment>
        <translation>Уменьшить</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="754"/>
        <source>Increase</source>
        <extracomment>Screen-reader name of the &quot;+&quot; button of a numeric stepper (e.g. the speaker count).</extracomment>
        <translation>Увеличить</translation>
    </message>
</context>
<context>
    <name>SummarizeErrors</name>
    <message>
        <location filename="../summary_errors.py" line="59"/>
        <source>The built-in default summary template is missing from the installation (expected at &apos;{path}&apos;).</source>
        <extracomment>The bundled summary template file is missing (a broken installation). {path} is the full path where it was expected; keep it as is.</extracomment>
        <translation>Встроенный шаблон саммари по умолчанию отсутствует в установленной программе (ожидался по пути «{path}»).</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="67"/>
        <source>Couldn&apos;t read summary template &apos;{template}&apos;: {error}</source>
        <extracomment>A summary template file could not be read while making a summary or exporting the template. {template} is the template&apos;s name as shown in Settings; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>Не удалось прочитать шаблон саммари «{template}»: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="75"/>
        <source>Summary template &apos;{template}&apos; is %n byte(s), over the {limit}-byte limit for a summary template.</source>
        <extracomment>A summary template in the templates folder is too large to use. %n is the file size in bytes; {template} is the template&apos;s name as shown in Settings; {limit} is the maximum size in bytes (a whole number).</extracomment>
        <translation>
            <numerusform>Шаблон саммари «{template}» занимает %n байт — это больше допустимого предела (в байтах: {limit}).</numerusform>
            <numerusform>Шаблон саммари «{template}» занимает %n байта — это больше допустимого предела (в байтах: {limit}).</numerusform>
            <numerusform>Шаблон саммари «{template}» занимает %n байт — это больше допустимого предела (в байтах: {limit}).</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="83"/>
        <source>Summary template &apos;{template}&apos; is empty.</source>
        <extracomment>The chosen summary template file has no text. {template} is the template&apos;s name as shown in Settings.</extracomment>
        <translation>Шаблон саммари «{template}» пуст.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="89"/>
        <source>Unknown summary template &apos;{key}&apos;.</source>
        <extracomment>Settings -&gt; Export template: the selected template no longer exists. {key} is the template&apos;s file name without &quot;.md&quot;.</extracomment>
        <translation>Неизвестный шаблон саммари «{key}».</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="95"/>
        <source>&apos;{name}&apos; is not a .md (Markdown) file.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked is not a Markdown file. {name} is the file name. Keep &quot;.md&quot; as is.</extracomment>
        <translation>«{name}» — не файл Markdown (.md).</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="102"/>
        <source>Couldn&apos;t read &apos;{path}&apos;: {error}</source>
        <extracomment>Settings -&gt; Add template: the file the user picked could not be read. {path} is its full path; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>Не удалось прочитать «{path}»: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="109"/>
        <source>&apos;{name}&apos; is %n byte(s) -- summary templates are short structural instructions (section headings + brief notes), not full documents. The limit is {limit} bytes.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked is too large to be a summary template. %n is its size in bytes; {name} is the file name; {limit} is the maximum size in bytes (a whole number).</extracomment>
        <translation>
            <numerusform>«{name}» занимает %n байт — шаблоны саммари представляют собой короткие структурные инструкции (заголовки разделов и краткие пояснения), а не полноценные документы. Предел (в байтах): {limit}.</numerusform>
            <numerusform>«{name}» занимает %n байта — шаблоны саммари представляют собой короткие структурные инструкции (заголовки разделов и краткие пояснения), а не полноценные документы. Предел (в байтах): {limit}.</numerusform>
            <numerusform>«{name}» занимает %n байт — шаблоны саммари представляют собой короткие структурные инструкции (заголовки разделов и краткие пояснения), а не полноценные документы. Предел (в байтах): {limit}.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="117"/>
        <source>&apos;{name}&apos; is empty.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked has no text. {name} is the file name.</extracomment>
        <translation>Файл «{name}» пуст.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="124"/>
        <source>Couldn&apos;t copy &apos;{name}&apos; into the templates folder: {error}</source>
        <extracomment>Settings -&gt; Add template: the picked file could not be copied into Scribby&apos;s own templates folder. {name} is the file name; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>Не удалось скопировать «{name}» в папку шаблонов: {error}</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="134"/>
        <source>The downloaded summary model file &apos;{filename}&apos; ({model}) does not match the SHA256 Hugging Face publishes for it.
  expected: {expected}
  actual:   {actual}
This means a corrupted download or a modified file in the Hugging Face cache. Delete the cached copy (for example with `hf cache delete`) and let Scribby download it again.</source>
        <extracomment>A downloaded summary model file failed its integrity check. {filename} is the model file name; {model} is the model&apos;s name as shown in Settings; {expected} and {actual} are SHA256 checksums (keep the two aligned lines and the indentation). Keep `hf cache delete` as is: it is a command.</extracomment>
        <translation>Скачанный файл модели для саммари «{filename}» ({model}) не совпадает с контрольной суммой SHA256, опубликованной на Hugging Face для этого файла.
  ожидалось: {expected}
  получено:  {actual}
Это значит, что загрузка повреждена либо файл в кэше Hugging Face был изменён. Удалите копию из кэша (например, командой `hf cache delete`) и дайте Scribby скачать файл заново.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="151"/>
        <source>Offline mode is on, and the summary model &apos;{model}&apos; ({repo}) is not downloaded yet, so no summary was made. Turn off Offline mode in Settings -&gt; General to download it (~{gb} GB) with the next summary. You can turn Offline mode back on afterwards.</source>
        <extracomment>Offline mode is on and the summary model has never been downloaded. {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {gb} is the download size in gigabytes, already formatted for your language. &quot;Offline mode&quot;, &quot;Settings&quot; and &quot;General&quot; are the names of the switch, the window and its section: use the same words as there.</extracomment>
        <translation>Включён офлайн-режим, а модель для саммари «{model}» ({repo}) ещё не скачана, поэтому саммари не создано. Чтобы скачать её (~{gb} ГБ) при создании следующего саммари, выключите офлайн-режим в разделе Настройки → Общие. После этого офлайн-режим можно снова включить.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="162"/>
        <source>Couldn&apos;t download the summary model &apos;{model}&apos; from Hugging Face ({repo}): {error}. Check your internet connection and try again.</source>
        <extracomment>Downloading the summary model failed. {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {error} is the download library&apos;s error text (English).</extracomment>
        <translation>Не удалось скачать модель для саммари «{model}» с Hugging Face ({repo}): {error}. Проверьте подключение к интернету и повторите попытку.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="172"/>
        <source>Couldn&apos;t download the summary model &apos;{model}&apos; from Hugging Face ({repo}) because of an unexpected error: {error}. Try again; if it happens again, please report this message.</source>
        <extracomment>Downloading the summary model failed for a reason that is NOT a connection problem (e.g. a bug). {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {error} is the error&apos;s type and text (English, keep as is).</extracomment>
        <translation>Не удалось скачать модель для саммари «{model}» с Hugging Face ({repo}) из-за непредвиденной ошибки: {error}. Повторите попытку; если ошибка повторится, сообщите о ней, приложив текст этого сообщения.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="182"/>
        <source>Summaries need NVIDIA&apos;s CUDA 13 cuBLAS libraries (cublas64_13.dll and cublasLt64_13.dll), and they were not found. To fix it, run setup.ps1 again, or reinstall them from the Scribby folder with: {command} -- then restart Scribby. Alternatively, install the NVIDIA CUDA Toolkit 13.x and restart Scribby. Transcription doesn&apos;t need them and still works.</source>
        <extracomment>Summaries need NVIDIA libraries that are not installed. Keep the file names (cublas64_13.dll, cublasLt64_13.dll, setup.ps1) as is. {command} is a command line the user can copy and run: keep it as is.</extracomment>
        <translation>Для саммари нужны библиотеки NVIDIA CUDA 13 cuBLAS (cublas64_13.dll и cublasLt64_13.dll), но они не найдены. Чтобы это исправить, запустите setup.ps1 ещё раз или переустановите их из папки Scribby командой: {command} — затем перезапустите Scribby. Либо установите NVIDIA CUDA Toolkit 13.x и перезапустите Scribby. Транскрибация в них не нуждается и продолжает работать.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="193"/>
        <source>Couldn&apos;t start the summary runtime (llama.cpp): {error}</source>
        <extracomment>The local summary runtime (llama.cpp, keep the name) could not start. {error} is the library&apos;s error text (English).</extracomment>
        <translation>Не удалось запустить среду выполнения саммари (llama.cpp): {error}</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="200"/>
        <source>Couldn&apos;t load the summary model on GPU or CPU: {error}. The GPU may be out of memory (close other GPU-heavy apps and try again), or the downloaded file may be corrupted (delete it from the Hugging Face cache and let it re-download).</source>
        <extracomment>The summary model could not be loaded, neither on the graphics card (GPU) nor on the processor (CPU). {error} is the library&apos;s error text (English).</extracomment>
        <translation>Не удалось загрузить модель для саммари ни на GPU, ни на CPU: {error}. Возможно, не хватает памяти GPU (закройте другие приложения, активно использующие GPU, и повторите попытку), либо скачанный файл повреждён (удалите его из кэша Hugging Face и дайте скачаться заново).</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="208"/>
        <source>Summary generation failed: {error}</source>
        <extracomment>The summary model failed while writing the summary. {error} is the library&apos;s error text (English).</extracomment>
        <translation>Ошибка при генерации саммари: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="217"/>
        <source>The transcript can&apos;t be summarized within this model&apos;s %n-token context window: the summary instructions (template and terminology) leave too little room. Try a shorter summary template or terminology preset, or free GPU memory so the model can load with its full context.</source>
        <extracomment>The summary instructions do not leave room for the transcript in the model&apos;s context window. %n is the window size in tokens (for example 4096). &quot;template&quot; and &quot;terminology preset&quot; are the summary template and the terminology preset chosen in Settings.</extracomment>
        <translation>
            <numerusform>Не удаётся создать саммари транскрипта в контекстном окне этой модели размером в %n токен: инструкции для саммари (шаблон и терминология) оставляют слишком мало места. Попробуйте более короткий шаблон саммари или пресет терминологии либо освободите память GPU, чтобы модель могла загрузиться с полным контекстом.</numerusform>
            <numerusform>Не удаётся создать саммари транскрипта в контекстном окне этой модели размером в %n токена: инструкции для саммари (шаблон и терминология) оставляют слишком мало места. Попробуйте более короткий шаблон саммари или пресет терминологии либо освободите память GPU, чтобы модель могла загрузиться с полным контекстом.</numerusform>
            <numerusform>Не удаётся создать саммари транскрипта в контекстном окне этой модели размером в %n токенов: инструкции для саммари (шаблон и терминология) оставляют слишком мало места. Попробуйте более короткий шаблон саммари или пресет терминологии либо освободите память GPU, чтобы модель могла загрузиться с полным контекстом.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="225"/>
        <source>Unknown summary model &apos;{model}&apos;.</source>
        <extracomment>The summary model saved in the settings is not one Scribby knows. {model} is the saved model id (keep as is).</extracomment>
        <translation>Неизвестная модель для саммари «{model}».</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="230"/>
        <source>The transcript is empty -- nothing to summarize.</source>
        <extracomment>Summary requested for a transcript with no text in it.</extracomment>
        <translation>Транскрипт пуст — саммари не из чего составлять.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="237"/>
        <source>Summary was generated but couldn&apos;t be saved to &apos;{path}&apos;: {error}</source>
        <extracomment>The summary was made but writing the summary file failed. {path} is the file&apos;s full path; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>Саммари создано, но его не удалось сохранить в «{path}»: {error}</translation>
    </message>
</context>
<context>
    <name>SummarizeWorker</name>
    <message>
        <location filename="../workers.py" line="972"/>
        <source>Unexpected error during summarization: {error}</source>
        <extracomment>Shown as the reason in &quot;Summary failed: {error}&quot;. {error} is the underlying (English) Python error text.</extracomment>
        <translation>Непредвиденная ошибка при создании саммари: {error}</translation>
    </message>
</context>
<context>
    <name>TaskTab</name>
    <message>
        <location filename="../task_tab.py" line="2798"/>
        <location filename="../task_tab.py" line="6351"/>
        <source>Transcription</source>
        <translation>Транскрибация</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2807"/>
        <location filename="../task_tab.py" line="6352"/>
        <source>Local transcription with speaker labels</source>
        <translation>Локальная расшифровка с разделением по говорящим</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2821"/>
        <location filename="../task_tab.py" line="6354"/>
        <source>Live</source>
        <translation>В реальном времени</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2832"/>
        <location filename="../task_tab.py" line="6353"/>
        <source>Settings</source>
        <translation>Настройки</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2888"/>
        <location filename="../task_tab.py" line="6361"/>
        <source>Save to</source>
        <translation>Сохранить в</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2889"/>
        <location filename="../task_tab.py" line="6362"/>
        <source>Next to the source file by default</source>
        <translation>По умолчанию рядом с исходным файлом</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2895"/>
        <location filename="../task_tab.py" line="6363"/>
        <source>Not selected</source>
        <translation>Не выбрано</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2900"/>
        <location filename="../task_tab.py" line="6364"/>
        <source>Browse…</source>
        <translation>Обзор…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2912"/>
        <location filename="../task_tab.py" line="6365"/>
        <source>Speakers</source>
        <translation>Говорящие</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2940"/>
        <location filename="../task_tab.py" line="6369"/>
        <source>Profile</source>
        <translation>Профиль</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2948"/>
        <location filename="../task_tab.py" line="6370"/>
        <source>Change…</source>
        <translation>Изменить…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2963"/>
        <location filename="../task_tab.py" line="6371"/>
        <source>Set up speaker identification…</source>
        <translation>Настроить определение говорящих…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2984"/>
        <location filename="../task_tab.py" line="4596"/>
        <source>▶  Start</source>
        <translation>▶  Запустить</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3028"/>
        <location filename="../task_tab.py" line="6378"/>
        <source>Overall progress</source>
        <translation>Общий прогресс</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3065"/>
        <location filename="../task_tab.py" line="6380"/>
        <source>Log</source>
        <translation>Журнал</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3041"/>
        <location filename="../task_tab.py" line="6381"/>
        <source>Rename speakers…</source>
        <translation>Переименовать говорящих…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3043"/>
        <location filename="../task_tab.py" line="6382"/>
        <source>Export as DOCX</source>
        <translation>Экспорт в DOCX</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3045"/>
        <location filename="../task_tab.py" line="6383"/>
        <source>Export as PDF</source>
        <translation>Экспорт в PDF</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3049"/>
        <location filename="../task_tab.py" line="6384"/>
        <source>Export redacted</source>
        <translation>Экспорт с маскированием</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3181"/>
        <source>Audio and video files ({exts})</source>
        <translation>Аудио- и видеофайлы ({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3182"/>
        <source>Audio files ({exts})</source>
        <translation>Аудиофайлы ({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3183"/>
        <source>Video files ({exts})</source>
        <translation>Видеофайлы ({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3184"/>
        <source>All files (*.*)</source>
        <translation>Все файлы (*.*)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3187"/>
        <source>Choose audio or video files</source>
        <translation>Выберите аудио- или видеофайлы</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3248"/>
        <source>Discard %n live recording(s)?</source>
        <extracomment>%n is the number of kept live recordings that will be deleted.</extracomment>
        <translation>
            <numerusform>Удалить %n запись с микрофона?</numerusform>
            <numerusform>Удалить %n записи с микрофона?</numerusform>
            <numerusform>Удалить %n записей с микрофона?</numerusform>
        </translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3251"/>
        <source>%n live recording(s) haven&apos;t been transcribed yet and aren&apos;t saved anywhere else. Discarding deletes them permanently.

Discard?</source>
        <extracomment>%n is the number of kept live recordings that will be deleted.</extracomment>
        <translation>
            <numerusform>%n запись с микрофона ещё не транскрибирована и больше нигде не сохранена. Она будет удалена безвозвратно.

Удалить?</numerusform>
            <numerusform>%n записи с микрофона ещё не транскрибированы и больше нигде не сохранены. Они будут удалены безвозвратно.

Удалить?</numerusform>
            <numerusform>%n записей с микрофона ещё не транскрибированы и больше нигде не сохранены. Они будут удалены безвозвратно.

Удалить?</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3448"/>
        <source>Stop recording?</source>
        <translation>Остановить запись?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3450"/>
        <source>Scribby is still recording from your microphone. Closing this window stops the recording; what was recorded so far is then transcribed as usual.

Stop recording and close this window?</source>
        <translation>Scribby всё ещё записывает звук с вашего микрофона. При закрытии этого окна запись остановится; уже записанное будет затем транскрибировано как обычно.

Остановить запись и закрыть это окно?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3522"/>
        <source>Before you record</source>
        <translation>Перед записью</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3554"/>
        <source>Preview clips in the temp folder are deleted when you stop. The recording is saved in {folder}, with its transcript and summaries unless you set a “Save to” folder (Live-window summaries always stay there). Scribby never deletes transcripts or summaries automatically. With “Recognize speakers across recordings” on (off by default), everyone&apos;s voice data is saved too.</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (what is stored where, must match what the app really does). {folder} is the Live recordings temp folder path (keep it). The quoted “Save to” and “Recognize speakers across recordings” are UI labels: use this locale&apos;s translation of those labels. Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>Фрагменты предпросмотра во временной папке удаляются при остановке записи. Запись сохраняется в {folder} вместе с её транскриптом и саммари, если только вы не задали папку «Сохранить в» (саммари из окна «В реальном времени» всегда остаются там). Scribby никогда не удаляет транскрипты и саммари автоматически. Если включён параметр «Распознавать говорящих между записями» (по умолчанию он выключен), сохраняются также голосовые данные всех говорящих.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3567"/>
        <source>The raw recording is deleted once it is transcribed; otherwise it is kept for a retry until you discard it or %n hour(s) after recording ended (checked only while Scribby is open, at start and every {minutes} minutes, so it can stay longer). Audio and transcripts never leave this device; Scribby goes online only for model downloads and their integrity checks (huggingface.co) and for update checks (api.github.com). Shown once (again if it changes).</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (retention and network promise, must match what the app really does). %n is live_capture.LIVE_FAILED_RETENTION_HOURS, {minutes} is how often the running app re-checks it (keep both). Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>
            <numerusform>Исходная запись удаляется, как только будет транскрибирована; в противном случае она хранится для повторной попытки, пока вы её не удалите или пока не пройдёт %n час после окончания записи (проверка выполняется, только пока Scribby открыт: при запуске и каждые {minutes} мин., поэтому запись может храниться дольше). Аудио и транскрипты никогда не покидают это устройство; Scribby выходит в интернет только для загрузки моделей и проверки их целостности (huggingface.co) и для проверки обновлений (api.github.com). Показывается один раз (повторно — если текст изменится).</numerusform>
            <numerusform>Исходная запись удаляется, как только будет транскрибирована; в противном случае она хранится для повторной попытки, пока вы её не удалите или пока не пройдёт %n часа после окончания записи (проверка выполняется, только пока Scribby открыт: при запуске и каждые {minutes} мин., поэтому запись может храниться дольше). Аудио и транскрипты никогда не покидают это устройство; Scribby выходит в интернет только для загрузки моделей и проверки их целостности (huggingface.co) и для проверки обновлений (api.github.com). Показывается один раз (повторно — если текст изменится).</numerusform>
            <numerusform>Исходная запись удаляется, как только будет транскрибирована; в противном случае она хранится для повторной попытки, пока вы её не удалите или пока не пройдёт %n часов после окончания записи (проверка выполняется, только пока Scribby открыт: при запуске и каждые {minutes} мин., поэтому запись может храниться дольше). Аудио и транскрипты никогда не покидают это устройство; Scribby выходит в интернет только для загрузки моделей и проверки их целостности (huggingface.co) и для проверки обновлений (api.github.com). Показывается один раз (повторно — если текст изменится).</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3631"/>
        <source>Can&apos;t start live transcription</source>
        <extracomment>Title of the message shown when Live can&apos;t start (see the next message).</extracomment>
        <translation>Не удаётся запустить транскрибацию в реальном времени</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3636"/>
        <source>The live transcription model ({model}) isn&apos;t downloaded yet, and Offline mode is on. Turn off Offline mode in Settings → General to download it (~{mb} MB).</source>
        <extracomment>{model} is the live speech-recognition model&apos;s name (&quot;small&quot;), {mb} its download size in megabytes. &quot;Offline mode&quot; and &quot;Settings → General&quot; are UI labels: use the same translation as everywhere else.</extracomment>
        <translation>Модель для транскрибации в реальном времени ({model}) ещё не скачана, а офлайн-режим включён. Чтобы скачать её (~{mb} МБ), выключите офлайн-режим в разделе Настройки → Общие.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3701"/>
        <source>Scribby can&apos;t read audio in this microphone&apos;s format.</source>
        <extracomment>Microphone error, fills {message} in &quot;Microphone error: {message}&quot; and &quot;Recording from the microphone failed: {message}&quot;. The audio driver reports a sample format Scribby&apos;s recording library can&apos;t use.</extracomment>
        <translation>Scribby не может прочитать звук в формате этого микрофона.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3707"/>
        <source>Windows didn&apos;t give a reason</source>
        <extracomment>Microphone error, fills {message} in &quot;Microphone error: {message}&quot; and &quot;Recording from the microphone failed: {message}&quot; when Windows reported the failure without any explanation.</extracomment>
        <translation>Windows не сообщила причину</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3717"/>
        <source>Microphone error: {message}</source>
        <translation>Ошибка микрофона: {message}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3721"/>
        <source>Recording from the microphone failed: {message}

Recording has stopped. The audio recorded before the error will be transcribed.</source>
        <translation>Сбой записи с микрофона: {message}

Запись остановлена. Звук, записанный до ошибки, будет транскрибирован.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3726"/>
        <source>Recording from the microphone failed: {message}

Recording has stopped. No audio was recorded, so there is nothing to transcribe.</source>
        <translation>Сбой записи с микрофона: {message}

Запись остановлена. Звук не был записан, поэтому транскрибировать нечего.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3733"/>
        <source>Try another microphone (Windows Settings → System → Sound → Input), or record with another app and open the file with Browse….</source>
        <extracomment>Advice under a microphone error. The arrows are the path in Windows Settings; &quot;Browse…&quot; is the Task tab&apos;s button for choosing a file.</extracomment>
        <translation>Попробуйте другой микрофон (Параметры Windows → Система → Звук → Ввод) или запишите звук в другом приложении и откройте файл кнопкой «Обзор…».</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3736"/>
        <source>Microphone error</source>
        <translation>Ошибка микрофона</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3762"/>
        <source>Live transcription stopped</source>
        <extracomment>Title of the warning shown when the live engine ends on its own during a recording (the recording is then stopped too).</extracomment>
        <translation>Транскрибация в реальном времени остановлена</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3764"/>
        <source>The live transcription engine could not be started, so recording was stopped.</source>
        <translation>Не удалось запустить движок транскрибации в реальном времени, поэтому запись остановлена.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3766"/>
        <source>The live transcription engine stopped unexpectedly, so recording was stopped.</source>
        <translation>Движок транскрибации в реальном времени неожиданно остановился, поэтому запись остановлена.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3830"/>
        <source>Nothing was recorded, so there is nothing to transcribe.</source>
        <translation>Ничего не записано, поэтому транскрибировать нечего.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3907"/>
        <source>Live recording queued — it will be transcribed after the current run finishes.</source>
        <translation>Запись с микрофона поставлена в очередь — она будет транскрибирована после завершения текущего запуска.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="4044"/>
        <location filename="../task_tab.py" line="5508"/>
        <source>%n more file(s) queued</source>
        <translation>
            <numerusform>%n файл в очереди</numerusform>
            <numerusform>%n файла в очереди</numerusform>
            <numerusform>%n файлов в очереди</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4065"/>
        <source>Remove from queue</source>
        <translation>Убрать из очереди</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3943"/>
        <location filename="../task_tab.py" line="4178"/>
        <source>Stopped. Your live recording is kept in {folder} (deleted automatically after %n hour(s)) — press Start to transcribe it, or ✕ to discard it.</source>
        <translation>
            <numerusform>Остановлено. Запись с микрофона хранится в {folder} (будет автоматически удалена через %n час) — нажмите «Запустить», чтобы транскрибировать её, или ✕, чтобы удалить.</numerusform>
            <numerusform>Остановлено. Запись с микрофона хранится в {folder} (будет автоматически удалена через %n часа) — нажмите «Запустить», чтобы транскрибировать её, или ✕, чтобы удалить.</numerusform>
            <numerusform>Остановлено. Запись с микрофона хранится в {folder} (будет автоматически удалена через %n часов) — нажмите «Запустить», чтобы транскрибировать её, или ✕, чтобы удалить.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4196"/>
        <source>Choose a folder to save the result in</source>
        <translation>Выберите папку для сохранения результата</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4360"/>
        <source>no VAD</source>
        <extracomment>Task tab chip: Settings -&gt; VAD filter is off. Keep &quot;VAD&quot; as is and keep it short.</extracomment>
        <translation>без VAD</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4366"/>
        <source>beam {size}</source>
        <extracomment>Task tab chip: the beam size setting, e.g. &quot;beam 5&quot;. {size} is the number. Keep it short.</extracomment>
        <translation>луч {size}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4375"/>
        <source>Translate → EN</source>
        <extracomment>Task tab chip: Settings -&gt; &quot;Translate to English&quot; is on. &quot;EN&quot; is the target language code; keep the chip short.</extracomment>
        <translation>Перевод → EN</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4379"/>
        <source>Offline</source>
        <extracomment>Task tab chip shown while Settings -&gt; General -&gt; Offline mode is on (no downloads, no network). Keep it one short word.</extracomment>
        <translation>Офлайн</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4425"/>
        <source>⛔ Expected load ~{needed} GB exceeds available VRAM ({vram} GB). Pick a lighter model or a cheaper precision.</source>
        <translation>⛔ Ожидаемая нагрузка ~{needed} ГБ превышает доступную VRAM ({vram} ГБ). Выберите модель полегче или более дешёвую точность.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4438"/>
        <source>⚠ Expected load ~{needed} GB is close to the VRAM limit ({vram} GB). Keep other heavy apps closed.</source>
        <translation>⚠ Ожидаемая нагрузка ~{needed} ГБ близка к пределу VRAM ({vram} ГБ). Закройте другие тяжёлые приложения.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4444"/>
        <source>⛔ float16 isn&apos;t supported on CPU — pick int8 (fast) or float32 (slow and very heavy).</source>
        <translation>⛔ float16 не поддерживается на CPU — выберите int8 (быстро) или float32 (медленно и очень тяжело).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4449"/>
        <source>⚠ Model {model} runs very slowly on CPU: an hour of audio can take several hours to process.</source>
        <translation>⚠ Модель {model} работает на CPU очень медленно: час аудио может обрабатываться несколько часов.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4455"/>
        <source>⚠ Expected load ~{needed} GB is large for {ram} GB of RAM — the system may start swapping and hang.</source>
        <translation>⚠ Ожидаемая нагрузка ~{needed} ГБ велика для {ram} ГБ ОЗУ — система может начать использовать подкачку и зависнуть.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4466"/>
        <source>⚠ Beam size {beam} will noticeably slow things down.</source>
        <translation>⚠ Ширина луча (beam size) {beam} заметно замедлит работу.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4474"/>
        <source>⛔ Model {model} isn&apos;t downloaded yet, and Offline mode is on — the run will fail. Turn off Offline mode in Settings → General to download it (~{mb} MB).</source>
        <translation>⛔ Модель {model} ещё не скачана, а офлайн-режим включён — запуск завершится ошибкой. Чтобы скачать её (~{mb} МБ), выключите офлайн-режим в разделе Настройки → Общие.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4479"/>
        <source>ℹ Model {model} isn&apos;t downloaded yet — needs ~{mb} MB and an internet connection.</source>
        <translation>ℹ Модель {model} ещё не скачана — потребуется ~{mb} МБ и подключение к интернету.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4502"/>
        <source>⚠ Summary model {model} isn&apos;t downloaded yet, and Offline mode is on — no summary will be made. Turn off Offline mode in Settings → General to download it (~{gb} GB).</source>
        <translation>⚠ Модель для саммари {model} ещё не скачана, а офлайн-режим включён — саммари не будет создано. Чтобы скачать её (~{gb} ГБ), выключите офлайн-режим в разделе Настройки → Общие.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4508"/>
        <source>ℹ Summary model {model} isn&apos;t downloaded yet — the first summary downloads ~{gb} GB and needs an internet connection.</source>
        <translation>ℹ Модель для саммари {model} ещё не скачана — при создании первого саммари будет скачано ~{gb} ГБ, потребуется подключение к интернету.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4530"/>
        <source>⛔ No Hugging Face token found — diarization won&apos;t be able to download its model. Set the HF_TOKEN environment variable or sign in with “hf auth login”.</source>
        <translation>⛔ Токен Hugging Face не найден — разделение по говорящим не сможет скачать свою модель. Задайте переменную окружения HF_TOKEN или войдите командой «hf auth login».</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5727"/>
        <source>Elapsed: {time}</source>
        <extracomment>Progress timer. {time} is the elapsed time, H:MM:SS or M:SS (Latin digits).</extracomment>
        <translation>Прошло: {time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5731"/>
        <source>Elapsed: {elapsed}   |   Remaining (approx.): {remaining}</source>
        <extracomment>Progress timer with an estimate. {elapsed} and {remaining} are times, H:MM:SS or M:SS (Latin digits); the &quot;|&quot; only separates the two parts.</extracomment>
        <translation>Прошло: {elapsed}   |   Осталось (прибл.): {remaining}</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="5931"/>
        <source>Stopped (code {code}). Your live recording is kept in {folder} (deleted automatically after %n hour(s)) — press Start to retry, or ✕ to discard it.</source>
        <translation>
            <numerusform>Остановлено (код {code}). Запись с микрофона хранится в {folder} (будет автоматически удалена через %n час) — нажмите «Запустить», чтобы повторить попытку, или ✕, чтобы удалить её.</numerusform>
            <numerusform>Остановлено (код {code}). Запись с микрофона хранится в {folder} (будет автоматически удалена через %n часа) — нажмите «Запустить», чтобы повторить попытку, или ✕, чтобы удалить её.</numerusform>
            <numerusform>Остановлено (код {code}). Запись с микрофона хранится в {folder} (будет автоматически удалена через %n часов) — нажмите «Запустить», чтобы повторить попытку, или ✕, чтобы удалить её.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4639"/>
        <location filename="../task_tab.py" line="4654"/>
        <location filename="../task_tab.py" line="4662"/>
        <location filename="../task_tab.py" line="4669"/>
        <location filename="../task_tab.py" line="4676"/>
        <source>No transcript available yet — finish a run first.</source>
        <translation>Транскрипта пока нет — сначала доведите запуск до конца.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4652"/>
        <source>This transcript has no speaker labels — there are no speakers to rename.</source>
        <translation>В этом транскрипте нет меток говорящих — переименовывать некого.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4758"/>
        <location filename="../task_tab.py" line="4795"/>
        <location filename="../task_tab.py" line="4846"/>
        <source>Nothing to export</source>
        <translation>Нечего экспортировать</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4760"/>
        <location filename="../task_tab.py" line="4797"/>
        <location filename="../task_tab.py" line="4848"/>
        <source>No transcript result available to export — run a transcription first (or check that its _result.json file still exists).</source>
        <translation>Нет результата транскрибации для экспорта — сначала запустите транскрибацию (или проверьте, что файл _result.json всё ещё существует).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4770"/>
        <source>Couldn&apos;t export DOCX</source>
        <translation>Не удалось экспортировать DOCX</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4772"/>
        <location filename="../task_tab.py" line="4809"/>
        <source>Export failed while writing to disk: {error}

Check that the destination isn&apos;t open in another program and is writable, then try again.</source>
        <translation>Не удалось записать экспорт на диск: {error}

Проверьте, что файл назначения не открыт в другой программе и доступен для записи, затем попробуйте снова.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4778"/>
        <location filename="../task_tab.py" line="4814"/>
        <location filename="../task_tab.py" line="4871"/>
        <source>Exported {filename}</source>
        <translation>Экспортировано: {filename}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4807"/>
        <source>Couldn&apos;t export PDF</source>
        <translation>Не удалось экспортировать PDF</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4858"/>
        <source>Redacting…</source>
        <translation>Маскирование…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4880"/>
        <source>Redaction timed out — nothing exported</source>
        <translation>Превышено время маскирования — ничего не экспортировано</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4887"/>
        <source>Redaction timed out</source>
        <translation>Превышено время маскирования</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4899"/>
        <source>Redaction failed — see message</source>
        <translation>Сбой маскирования — см. сообщение</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4901"/>
        <source>Couldn&apos;t export redacted transcript</source>
        <translation>Не удалось экспортировать транскрипт с маскированием</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4903"/>
        <source>Export failed: {error}

Check that the destination isn&apos;t open in another program and is writable, then try again.</source>
        <translation>Не удалось выполнить экспорт: {error}

Проверьте, что файл назначения не открыт в другой программе и доступен для записи, затем попробуйте снова.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5039"/>
        <source>Stopping summary…</source>
        <translation>Остановка саммаризации…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2921"/>
        <location filename="../task_tab.py" line="6366"/>
        <source>Detect automatically or set the count; 1 = no speaker labels</source>
        <translation>Определить автоматически или задать число; 1 = без меток говорящих</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3268"/>
        <source>Couldn&apos;t delete the live recording (it may be in use). Scribby deletes it automatically later.</source>
        <translation>Не удалось удалить запись с микрофона (возможно, она используется). Scribby автоматически удалит её позже.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3372"/>
        <location filename="../task_tab.py" line="4097"/>
        <source>Live recording discarded</source>
        <translation>Запись с микрофона удалена</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3506"/>
        <source>Your live recording was deleted: it was kept for %n hour(s) without being transcribed.</source>
        <translation>
            <numerusform>Запись с микрофона удалена: она хранилась %n час, но так и не была транскрибирована.</numerusform>
            <numerusform>Запись с микрофона удалена: она хранилась %n часа, но так и не была транскрибирована.</numerusform>
            <numerusform>Запись с микрофона удалена: она хранилась %n часов, но так и не была транскрибирована.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3538"/>
        <source>Live mode records new audio from your microphone, including the voices of anyone else on the call or in the room -- not just your own. They may not know this is happening, and recording other people without their knowledge or consent may be restricted or illegal where you are (recording-consent laws vary by country and state, and by context -- a casual conversation is often treated differently than a work call). Getting the appropriate consent from everyone being recorded is your responsibility, not something this app verifies for you.</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (recording-consent warning). Translate faithfully and conservatively: do not soften or strengthen any obligation, keep the &quot;may be restricted or illegal&quot; hedge. Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>Режим «В реальном времени» записывает новое аудио с вашего микрофона, включая голоса всех остальных участников звонка или находящихся в помещении — не только ваш собственный. Они могут не знать, что идёт запись, а запись других людей без их ведома или согласия может быть ограничена или незаконна там, где вы находитесь (законы о согласии на запись различаются в зависимости от страны и штата, а также от контекста — на обычный разговор нередко смотрят иначе, чем на рабочий звонок). Получение надлежащего согласия от всех, кого записывают, — ваша ответственность; приложение этого за вас не проверяет.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4063"/>
        <source>Discard live recording</source>
        <translation>Удалить запись с микрофона</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4491"/>
        <source>ℹ The summary model {old} is no longer included, for licensing reasons. Summaries now use {new}; you can choose another model in Settings → Summarization.</source>
        <translation>ℹ Модель для саммари {old} больше не входит в комплект поставки по лицензионным причинам. Теперь саммари создаются с помощью {new}; другую модель можно выбрать в разделе Настройки → Саммаризация.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="4889"/>
        <source>Redaction took longer than %n second(s) and was stopped before finishing, so nothing was exported. This usually means one of the custom PII patterns in Settings → Privacy → &quot;PII masking&quot; is pathologically slow on this transcript&apos;s text — try removing or simplifying the most recently added one and export again.</source>
        <translation>
            <numerusform>Маскирование заняло больше %n секунды и было остановлено до завершения, поэтому ничего не экспортировано. Обычно это означает, что один из ваших собственных PII-паттернов в разделе Настройки → Приватность → «Маскирование персональных данных» работает на тексте этого транскрипта аномально медленно — попробуйте удалить или упростить последний добавленный паттерн и экспортируйте снова.</numerusform>
            <numerusform>Маскирование заняло больше %n секунд и было остановлено до завершения, поэтому ничего не экспортировано. Обычно это означает, что один из ваших собственных PII-паттернов в разделе Настройки → Приватность → «Маскирование персональных данных» работает на тексте этого транскрипта аномально медленно — попробуйте удалить или упростить последний добавленный паттерн и экспортируйте снова.</numerusform>
            <numerusform>Маскирование заняло больше %n секунд и было остановлено до завершения, поэтому ничего не экспортировано. Обычно это означает, что один из ваших собственных PII-паттернов в разделе Настройки → Приватность → «Маскирование персональных данных» работает на тексте этого транскрипта аномально медленно — попробуйте удалить или упростить последний добавленный паттерн и экспортируйте снова.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5023"/>
        <source>Check cancelled. Nothing was started.</source>
        <translation>Проверка отменена. Ничего не запущено.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5055"/>
        <source>Choose an existing audio or video file</source>
        <translation>Выберите существующий аудио- или видеофайл</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5076"/>
        <source>Possible problems</source>
        <translation>Возможные проблемы</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5077"/>
        <source>Serious warnings were found:

{warnings}

Run anyway?</source>
        <translation>Обнаружены серьёзные предупреждения:

{warnings}

Всё равно запустить?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3022"/>
        <location filename="../task_tab.py" line="5132"/>
        <location filename="../task_tab.py" line="5194"/>
        <source>Checking access to the speaker model…</source>
        <translation>Проверка доступа к модели для определения говорящих…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3039"/>
        <location filename="../task_tab.py" line="6386"/>
        <source>Open transcript</source>
        <translation>Открыть транскрипт</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3051"/>
        <location filename="../task_tab.py" line="6385"/>
        <source>Open folder</source>
        <translation>Открыть папку</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4409"/>
        <source>⛔ GPU is selected, but no working CUDA was detected — the run will almost certainly fail. Switch Device to CPU in Settings → Recognition.</source>
        <translation>⛔ Выбран GPU, но рабочая CUDA не обнаружена — запуск почти наверняка завершится ошибкой. Переключите «Устройство» на CPU в разделе Настройки → Распознавание.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4419"/>
        <source>⛔ {engine} needs ~{needed} GB of video memory, and this graphics card has {vram} GB. Switch Device to CPU in Settings → Recognition.</source>
        <extracomment>{engine} is GigaAM or Parakeet, which have no smaller model to pick, or Whisper when even its smallest does not fit.</extracomment>
        <translation>⛔ {engine} требует ~{needed} ГБ видеопамяти, а у этой видеокарты {vram} ГБ. Переключите «Устройство» на CPU в разделе Настройки → Распознавание.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4433"/>
        <source>If the recording has one speaker, set Speakers to “Exact” and 1: without speaker detection it needs ~{needed} GB.</source>
        <extracomment>Added after a &quot;not enough video memory&quot; warning. &quot;Speakers&quot; and &quot;Exact&quot; are the control&apos;s label and option on the Task tab.</extracomment>
        <translation>Если в записи один говорящий, задайте для «Говорящие» значение «Точно» = 1: без определения говорящих нужно ~{needed} ГБ.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4461"/>
        <source>⚠ Model {model} is weak on Hindi: it makes more mistakes and can skip whole sentences. For Hindi, large-v3 is better.</source>
        <translation>⚠ Модель {model} плохо распознаёт хинди: делает больше ошибок и может пропускать целые предложения. Для хинди лучше подходит large-v3.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4596"/>
        <source>■  Stop</source>
        <translation>■  Стоп</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5201"/>
        <source>Downloading a model…</source>
        <translation>Скачивание модели…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5208"/>
        <source>Downloading the speech recognition model (~{gb} GB). This happens only once.</source>
        <translation>Скачивание модели распознавания речи (~{gb} ГБ). Это происходит только один раз.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5212"/>
        <source>Downloading the speaker identification model. This happens only once.</source>
        <translation>Скачивание модели для определения говорящих. Это происходит только один раз.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5218"/>
        <source>Couldn&apos;t reach the model download server. Check your internet connection and run again.</source>
        <translation>Не удалось связаться с сервером загрузки модели. Проверьте подключение к интернету и запустите снова.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5221"/>
        <source>The model download didn&apos;t finish. See the details below.</source>
        <translation>Скачивание модели не завершилось. Подробности см. ниже.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5229"/>
        <source>Stopped: the GPU ran out of memory. Switch Device to CPU in Settings → Recognition, or close other GPU-heavy programs. Details are in the log below.</source>
        <extracomment>As the next message, for a run with GigaAM or Parakeet: they have no smaller Model or lighter Precision to choose.</extracomment>
        <translation>Остановлено: на GPU не хватило памяти. В разделе Настройки → Распознавание переключите «Устройство» на CPU либо закройте другие программы, активно использующие GPU. Подробности — в журнале ниже.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5236"/>
        <source>Stopped: the GPU ran out of memory. Choose a smaller Model or a lighter Precision in Settings → Recognition, or close other GPU-heavy programs. Details are in the log below.</source>
        <extracomment>Status line after a transcription failed because the graphics card (GPU) ran out of memory. &quot;Settings → Recognition&quot;, &quot;Model&quot; and &quot;Precision&quot; are the names of that settings page and its controls.</extracomment>
        <translation>Остановлено: на GPU не хватило памяти. В разделе Настройки → Распознавание выберите меньшую «Модель» или более лёгкую «Точность» либо закройте другие программы, активно использующие GPU. Подробности — в журнале ниже.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5244"/>
        <source>Stopped: the GPU (CUDA) isn&apos;t working on this computer. Switch Device to CPU in Settings → Recognition, or update the NVIDIA driver. Details are in the log below.</source>
        <extracomment>Status line after a transcription failed because CUDA (the NVIDIA GPU runtime, keep the name) doesn&apos;t work: no GPU, a driver or library error. &quot;Settings → Recognition&quot; and &quot;Device&quot; are the names of that settings page and its control.</extracomment>
        <translation>Остановлено: GPU (CUDA) не работает на этом компьютере. Переключите «Устройство» на CPU в разделе Настройки → Распознавание или обновите драйвер NVIDIA. Подробности — в журнале ниже.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5314"/>
        <source>Batch paused: speaker identification isn&apos;t set up. Fix it, then press Start.</source>
        <translation>Обработка пачки приостановлена: определение говорящих не настроено. Исправьте это и нажмите «Запустить».</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5338"/>
        <source>Not started: speaker identification isn&apos;t ready.</source>
        <extracomment>TaskTab status line after Start with speaker labels failed the Hugging Face access check (no token, invalid token, no access, or Hugging Face unreachable) and the user closed the setup dialog without starting. &quot;isn&apos;t ready&quot; covers all of these causes, not only &quot;not configured&quot;; keep it that general.</extracomment>
        <translation>Не запущено: определение говорящих не готово.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5401"/>
        <source>Check cancelled, but the pasted token stayed in the Hugging Face token file.</source>
        <extracomment>TaskTab status line, shown after the user closed the speaker setup dialog while a pasted token was being saved and putting the token file back failed. &quot;Hugging Face token file&quot; as elsewhere.</extracomment>
        <translation>Проверка отменена, но вставленный токен остался в файле токена Hugging Face.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5469"/>
        <source>Replace edited transcript?</source>
        <translation>Заменить отредактированный транскрипт?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5471"/>
        <source>A transcript of &quot;{filename}&quot; with renamed speakers already exists in:
{folder}

Running it again replaces that transcript, and the speaker names you entered will be lost. Replace it?</source>
        <translation>Транскрипт «{filename}» с переименованными говорящими уже есть в папке:
{folder}

Повторный запуск заменит этот транскрипт, и введённые вами имена говорящих будут потеряны. Заменить его?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5498"/>
        <source>Starting (loading the model may take a while)…</source>
        <translation>Запуск (загрузка модели может занять время)…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5508"/>
        <source>last file in this batch</source>
        <translation>последний файл в этой пачке</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5509"/>
        <source>▶ Batch: {filename} — {more}</source>
        <translation>▶ Пачка: {filename} — {more}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5577"/>
        <source>No news from the speech engine for {time}. It may still be downloading or loading the model. If this doesn&apos;t change in a few minutes, press Stop and try again.</source>
        <extracomment>Status line, shown (not a dialog) when the speech engine has printed nothing for a while; the run keeps going. {time} is how long, M:SS or H:MM:SS (Latin digits). &quot;Stop&quot; is the Stop button.</extracomment>
        <translation>Движок распознавания речи молчит уже {time}. Возможно, он ещё скачивает или загружает модель. Если через несколько минут ничего не изменится, нажмите «Стоп» и попробуйте снова.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5649"/>
        <source>Speech recognition</source>
        <translation>Распознавание речи</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5651"/>
        <source>Speaker detection</source>
        <translation>Определение говорящих</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5653"/>
        <source>Assembling result</source>
        <translation>Сборка результата</translation>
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
        <translation>Готово</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5852"/>
        <location filename="../task_tab.py" line="6148"/>
        <source>Took: {time}</source>
        <translation>Заняло: {time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5944"/>
        <source>Stopped.</source>
        <extracomment>Status line after the user pressed Stop during a transcription.</extracomment>
        <translation>Остановлено.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5946"/>
        <source>Stopped by you.</source>
        <extracomment>Log line after the user pressed Stop during a transcription.</extracomment>
        <translation>Остановлено вами.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5957"/>
        <source>Stopped with an error (code {code}) — see the log below</source>
        <translation>Остановлено с ошибкой (код {code}) — см. журнал ниже</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5958"/>
        <source>Stopped after: {time}</source>
        <translation>Остановлено через: {time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5982"/>
        <source>Summarizing — starting…</source>
        <translation>Саммаризация — запуск…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6007"/>
        <source>Downloading model</source>
        <translation>Загрузка модели</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6009"/>
        <source>Loading model</source>
        <translation>Загрузка в память</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6011"/>
        <source>Generating summary</source>
        <translation>Генерация саммари</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6024"/>
        <source>Summarizing — {title}: {percent:.0f}%</source>
        <translation>Саммаризация — {title}: {percent:.0f}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6033"/>
        <source>one-time download of ~{gb} GB</source>
        <translation>однократная загрузка ~{gb} ГБ</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6043"/>
        <source>the first summary after Scribby starts can take up to a minute while the graphics card gets ready; later ones are much faster.</source>
        <translation>первое саммари после запуска Scribby может занять до минуты, пока видеокарта подготавливается к работе; последующие создаются гораздо быстрее.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6055"/>
        <source>Done — summary ready</source>
        <translation>Готово — саммари готово</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6070"/>
        <source>Done (summary failed — see Details)</source>
        <translation>Готово (саммаризация не удалась — см. «Подробности»)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6087"/>
        <source>Done (summary cancelled)</source>
        <translation>Готово (саммаризация отменена)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6154"/>
        <source>Writing the summary… {percent}%</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card while the summary is generated.</extracomment>
        <translation>Генерация саммари… {percent}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6157"/>
        <source>Summary saved</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card: the summary file is on disk.</extracomment>
        <translation>Саммари сохранено</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6161"/>
        <source>No summary — see Details</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card: the summary failed or was stopped. &quot;Details&quot; is the button below that opens the log.</extracomment>
        <translation>Саммари нет — см. «Подробности»</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6224"/>
        <source>Ready to start</source>
        <translation>Готово к запуску</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6226"/>
        <source>No file selected</source>
        <translation>Файл не выбран</translation>
    </message>
</context>
<context>
    <name>TranscriptWindow</name>
    <message>
        <location filename="../task_tab.py" line="1475"/>
        <source>Transcript</source>
        <translation>Транскрипт</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1475"/>
        <source>Summary</source>
        <translation>Саммари</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1477"/>
        <source>Search transcript…</source>
        <translation>Поиск по транскрипту…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1481"/>
        <source>Transcript not available — couldn&apos;t find or read the transcript output files (_result.json or .srt). Check the Log panel for details.</source>
        <extracomment>Shown instead of the transcript when it could not be loaded. &quot;_result.json&quot; and &quot;.srt&quot; are file names/extensions, keep them as is.</extracomment>
        <translation>Транскрипт недоступен — не удалось найти или прочитать файлы транскрипта (_result.json или .srt). Подробности — на панели «Журнал».</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1483"/>
        <source>No lines match your search.</source>
        <translation>Нет строк, соответствующих поиску.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1492"/>
        <source>Scribby — Transcript — {title_hint}</source>
        <extracomment>Window title. {title_hint} is the transcript&apos;s output file name (e.g. &quot;meeting_transcript_speakers.txt&quot;); keep it verbatim.</extracomment>
        <translation>Scribby — Транскрипт — {title_hint}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1494"/>
        <source>Scribby — Transcript</source>
        <translation>Scribby — Транскрипт</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1500"/>
        <source>All</source>
        <extracomment>Speaker filter chip that shows the lines of every speaker (the other chips are the speaker codes S1, S2, ...).</extracomment>
        <translation>Все</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1581"/>
        <source>Summary wasn&apos;t enabled for this run. Turn on &quot;{setting}&quot; in Settings, then run the transcription again.</source>
        <extracomment>{setting} is the name of the &quot;Generate summary&quot; switch in Settings, inserted already translated; keep the quotes around it (use your language&apos;s quotation marks).</extracomment>
        <translation>Саммари не было включено для этого запуска. Включите «{setting}» в настройках и запустите транскрибацию заново.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1588"/>
        <source>Generating summary… {percent}%

This can take a while the first time (downloading and loading the model).</source>
        <extracomment>{percent} is a whole number 0-100 (Latin digits). The &quot;%&quot; sign is part of this text: place and space it as your language writes percentages.</extracomment>
        <translation>Генерация саммари… {percent}%

В первый раз это может занять некоторое время (скачивание и загрузка модели).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1595"/>
        <source>(empty summary)</source>
        <translation>(пустое саммари)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1599"/>
        <source>Summary failed: {error}</source>
        <extracomment>{error} is the reason, already translated (an error text from the system or a library inside it stays English); keep it as is.</extracomment>
        <translation>Не удалось сгенерировать саммари: {error}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1602"/>
        <source>Summary generation was cancelled.</source>
        <translation>Генерация саммари отменена.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1604"/>
        <source>The summary will be generated after transcription finishes.</source>
        <translation>Саммари будет сгенерировано после завершения транскрибации.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="1741"/>
        <source>Showing {shown} of %n line(s)</source>
        <extracomment>Line counter above the transcript. %n is the TOTAL number of lines and picks the plural form (e.g. ru &quot;из %n строки/строк&quot;); {shown} is how many of them match the current search/speaker filter (0 to %n).</extracomment>
        <translation>
            <numerusform>Показано {shown} из %n строки</numerusform>
            <numerusform>Показано {shown} из %n строк</numerusform>
            <numerusform>Показано {shown} из %n строк</numerusform>
        </translation>
    </message>
</context>
<context>
    <name>UpdateNoticeBar</name>
    <message>
        <location filename="../main.py" line="337"/>
        <source>Scribby {version} is available.</source>
        <extracomment>Notice bar at the top of the main window after the weekly check. {version} is the new version, digits and dots like 0.2.0.</extracomment>
        <translation>Доступна версия Scribby {version}.</translation>
    </message>
    <message>
        <location filename="../main.py" line="341"/>
        <source>Open release page</source>
        <extracomment>Notice bar button: opens the Scribby releases page on GitHub.</extracomment>
        <translation>Открыть страницу релиза</translation>
    </message>
    <message>
        <location filename="../main.py" line="344"/>
        <source>Close</source>
        <extracomment>Notice bar button: hides the notice (it returns after the next weekly check).</extracomment>
        <translation>Закрыть</translation>
    </message>
    <message>
        <location filename="../main.py" line="346"/>
        <source>Close the update notice</source>
        <extracomment>Screen-reader name of the notice bar&apos;s &quot;Close&quot; button.</extracomment>
        <translation>Закрыть уведомление об обновлении</translation>
    </message>
</context>
<context>
    <name>_ScrollableModalDialog</name>
    <message>
        <location filename="../main.py" line="170"/>
        <location filename="../main.py" line="182"/>
        <source>Done</source>
        <translation>Готово</translation>
    </message>
</context>
</TS>
