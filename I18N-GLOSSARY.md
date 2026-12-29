# I18N-GLOSSARY.md

Terminology and translation rules for the Scribby interface. Read it before you
translate a string or change a translation, and update it when you make a new
terminology decision.

The source language is English. The catalogs are
`gui_pyside\translations\scribby_<locale>.ts` for `ru`, `de`, `es`, `fr`,
`pt_BR`, `zh_CN`, `hi` and `ar`; `scribby_en.ts` holds only the English plural
forms. How to extract, translate and compile the catalogs, including the
`lupdate` file list (it includes `params.py`), is in
[CONTRIBUTING.md](CONTRIBUTING.md#localization).

A term from this file rendered differently in a catalog is a bug. No translation
has been reviewed by a native speaker; open questions are listed at the end.

## Kept verbatim (not translated) in every locale

These names and identifiers also appear in logs, file names, documentation and
on English-only websites. Translated, they would be harder to look up.

- Hardware and runtime: `GPU`, `CPU`, `CUDA`, `VRAM`, `RAM`, and the device
  labels `GPU (cuda)` and `CPU`.
- File formats and file names: `DOCX`, `PDF`, `TXT`, `SRT`, `VTT`, `.md`,
  `.srt`, `_result.json`, `_speakers.json`, `setup.ps1`, `cublas64_13.dll`,
  `cublasLt64_13.dll`.
- Setting values: model sizes (`tiny` … `large-v3`), precisions (`int8`,
  `int8_float16`, `float16`, `float32`), `cuda`, `cpu`, `auto`, the language
  codes on the Task tab chips (`fr`, `en + ru`), and `VAD`.
- Names: `Scribby`, `Hugging Face`, `GitHub`, `pyannote`, `llama.cpp`,
  `faster-whisper`, `Whisper`, `GigaAM`, `Parakeet`, `NVIDIA CUDA Toolkit 13.x`, `CUDA 13`, `SHA256`, and model
  labels such as `Qwen3.5-9B (best quality)`.
- Host names, variables and commands: `huggingface.co`, `api.github.com`,
  `HF_TOKEN`, `hf auth login`, `hf cache delete`.
- Labels on the English-only Hugging Face website: `New token`, `Read`,
  `gated`, `fine-grained`. `New token` and `gated` take the locale's quote
  marks, `Read` takes none. The first `gated` is followed by a gloss in
  parentheses (see "Settings, network and updates").
- The acronym `PII` inside "PII pattern". The section name "PII masking" is
  translated as "masking of personal data" everywhere except `hi`.
- The regular expression `(x+)+`, in the locale's quote marks.

## Domain terms

Cells show the base form or the on-screen label; inside sentences the word takes
whatever case or form the grammar needs.

### Transcription and speakers

| English | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| Speakers (label) | Говорящие | Sprecher | Hablantes | Intervenants | Falantes | 说话人 | बोलने वाले | المتحدثون |
| speaker diarization | разделение по говорящим | Sprechertrennung | separación de hablantes | diarisation des intervenants | separação de falantes | 说话人分离 | स्पीकर डायराइज़ेशन | فصل المتحدثين |
| speaker identification | определение говорящих | Sprecherzuordnung | identificación de hablantes | identification des intervenants | identificação de falantes | 说话人识别 | बोलने वालों की पहचान | تحديد المتحدثين |
| Speaker detection (progress stage) | Определение говорящих | Sprechererkennung | Detección de hablantes | Détection des intervenants | Detecção de falantes | 说话人检测 | बोलने वालों की पहचान | اكتشاف المتحدثين |
| speaker model (pyannote) | модель для определения говорящих | Sprechermodell | modelo de hablantes | modèle d’identification des intervenants | modelo de falantes | 说话人模型 | बोलने वालों की पहचान का मॉडल | نموذج المتحدثين |
| speaker labels | метки говорящих | Sprecherbezeichnungen | etiquetas de hablante | étiquettes d’intervenant | rótulos de falante | 说话人标签 | बोलने वालों के लेबल | تسميات المتحدثين |
| Voice identification | Идентификация голоса | Stimmerkennung | Identificación de voz | Identification vocale | Identificação de voz | 声纹识别 | आवाज़ की पहचान | التعرّف على الصوت |
| voice profile | голосовой профиль | Sprachprofil | perfil de voz | profil vocal | perfil de voz | 声纹档案 | आवाज़ प्रोफ़ाइल | ملف تعريف صوتي |
| Recognize speakers across recordings | Распознавать говорящих между записями | Sprecher über Aufnahmen hinweg erkennen | Reconocer hablantes entre grabaciones | Reconnaître les intervenants d’un enregistrement à l’autre | Reconhecer falantes entre gravações | 跨录音识别说话人 | रिकॉर्डिंग्स में बोलने वालों को पहचानें | التعرّف على المتحدثين عبر التسجيلات |
| Speech recognition | Распознавание речи | Spracherkennung | Reconocimiento de voz | Reconnaissance vocale | Reconhecimento de voz | 语音识别 | स्पीच रिकग्निशन | التعرّف على الكلام |
| speech engine | движок распознавания речи | Engine für die Spracherkennung | motor de reconocimiento de voz | moteur de reconnaissance vocale | mecanismo de reconhecimento de voz | 语音识别引擎 | स्पीच इंजन | محرّك التعرّف على الكلام |
| engine (live transcription) | движок | Engine | motor | moteur | mecanismo | 引擎 | इंजन | محرّك |
| transcript | транскрипт | Transkript | transcripción | transcription | transcrição | 转录文本 | ट्रांसक्रिप्ट | التفريغ النصي |
| line (of a transcript) | строка | Zeile | línea | ligne | linha | 行 | पंक्ति | سطر |
| run (one pipeline run) | запуск | Lauf | ejecución | exécution | execução | 运行 | रन | التشغيل |
| Remove from queue | Убрать из очереди | Aus der Warteschlange entfernen | Quitar de la cola | Retirer de la file d’attente | Remover da fila | 从队列中移除 | कतार से हटाएं | إزالة من قائمة الانتظار |
| Log (panel) | Журнал | Protokoll | Registro | Journal | Registro | 日志 | लॉग | السجلّ |
| audio file / video file | аудиофайл / видеофайл | Audiodatei / Videodatei | archivo de audio / video | fichier audio / vidéo | arquivo de áudio / vídeo | 音频文件 / 视频文件 | ऑडियो फ़ाइल / वीडियो फ़ाइल | ملف صوتي / ملف فيديو |
| Beam size | Ширина луча (beam size) | Beam-Größe | Tamaño del haz (beam size) | Taille du faisceau (beam size) | Tamanho do feixe (beam size) | 束宽（beam size） | बीम साइज़ | حجم الحزمة (beam size) |
| terminology preset | пресет терминологии | Terminologie-Preset | preset de terminología | préréglage de terminologie | predefinição de terminologia | 术语预设 | शब्दावली प्रीसेट | قالب المصطلحات |
| Get prompt (button) / prompt (text for a chatbot) | Получить промпт | Prompt holen | Obtener prompt | Obtenir le prompt | Obter prompt | 获取提示词 | प्रॉम्प्ट पाएं | جلب الموجّه [VERIFY: جلب] |
| exit code | код завершения | Exitcode | código de salida | code de sortie | código de saída | 退出代码 | एग्ज़िट कोड | رمز الخروج |

"Speaker identification" is the diarization feature that the first-run dialog
sets up. It must not share a word with "Voice identification", which matches a
voice to a saved profile: `ru` and `ar` use a different stem for each on purpose.

### Live recording

| English | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| Live (badge, view switch) | В реальном времени | Live | En tiempo real | En temps réel | Em tempo real | 实时 | लाइव | التفريغ الفوري |
| live transcription | транскрибация в реальном времени | Live-Transkription | transcripción en tiempo real | transcription en temps réel | transcrição em tempo real | 实时转录 | लाइव ट्रांसक्रिप्शन | التفريغ النصي الفوري |
| live recording (the saved audio) | запись с микрофона | Live-Aufnahme | grabación en tiempo real | enregistrement en temps réel | gravação em tempo real | 实时录音 | लाइव रिकॉर्डिंग | تسجيل الميكروفون |
| recording | запись | Aufnahme | grabación | enregistrement | gravação | 录音 | रिकॉर्डिंग | التسجيل |
| microphone | микрофон | Mikrofon | micrófono | microphone | microfone | 麦克风 | माइक्रोफ़ोन | الميكروفون |
| Discard live recording | Удалить запись с микрофона | Live-Aufnahme verwerfen | Descartar grabación en tiempo real | Supprimer l’enregistrement en temps réel | Descartar gravação em tempo real | 删除实时录音 | लाइव रिकॉर्डिंग हटाएं | حذف تسجيل الميكروفون |
| Stop recording? | Остановить запись? | Aufnahme beenden? | ¿Detener la grabación? | Arrêter l’enregistrement ? | Parar a gravação? | 停止录音？ | रिकॉर्डिंग रोकें? | إيقاف التسجيل؟ |
| match (search result) | совпадение | Treffer | coincidencia | correspondance | correspondência | 匹配项 | मिलान | تطابق |

- "Live" is never the broadcast word («Трансляция», 直播, بث مباشر, "en vivo",
  "en direct", "ao vivo"): nothing is streamed anywhere. In `ar` a bare
  adjective cannot stand alone as a badge, hence the noun phrase.
- `ru` and `ar` call the saved audio "recording from the microphone": "a live
  recording queued for later" contradicts itself in those languages. `ru` writes
  the mode as «Режим «В реальном времени»», matching the badge.
- `ru` drops "live" from "Search live transcript…" («Поиск по транскрипту…»):
  in the live window it is redundant and reads as "search in real time".
- "Discard" deletes the file. `ru`, `fr`, `zh_CN`, `hi` and `ar` use their
  "delete" verb; `de`, `es` and `pt_BR` keep "verwerfen"/"descartar", and the
  dialog body says that the deletion is permanent.

### Summaries

| English | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| Summary (view switch) | Саммари | Zusammenfassung | Resumen | Résumé | Resumo | 摘要 | सारांश | الملخص |
| Summarization (Settings tab) | Саммаризация | Zusammenfassung | Generación de resúmenes | Génération de résumé | Geração de resumo | 摘要生成 | सारांश तैयार करना | توليد الملخص |
| Summary model | Модель для саммари | Zusammenfassungsmodell | Modelo de resumen | Modèle de résumé | Modelo de resumo | 摘要模型 | सारांश मॉडल | نموذج الملخص |
| Summary template | Шаблон саммари | Zusammenfassungsvorlage | Plantilla de resumen | Gabarit de résumé | Template de resumo | 摘要模板 | सारांश टेम्पलेट | قالب الملخص |
| Generate summary (setting) | Генерировать саммари | Zusammenfassung erstellen | Generar resumen | Générer un résumé | Gerar resumo | 生成摘要 | सारांश तैयार करें | توليد ملخص |
| Generate summary (Live window button) | Сгенерировать саммари | Zusammenfassung erstellen | Generar resumen | Générer un résumé | Gerar resumo | 生成摘要 | सारांश तैयार करें | توليد ملخص |
| graphics card | видеокарта | Grafikkarte | tarjeta gráfica | carte graphique | placa de vídeo | 显卡 | ग्राफ़िक्स कार्ड | بطاقة الرسوميات |
| context window | контекстное окно | Kontextfenster | ventana de contexto | fenêtre de contexte | janela de contexto | 上下文窗口 | संदर्भ विंडो | نافذة السياق |
| token (LLM) | токен | Token | token | jeton | token | token | टोकन | رمز |
| byte | байт | Byte | byte | octet | byte | 字节 | बाइट | بايت |
| summary runtime (llama.cpp) | среда выполнения саммари | Laufzeitumgebung für Zusammenfassungen | entorno de ejecución de resúmenes | environnement d’exécution des résumés | runtime de resumo | 摘要运行时 | सारांश रनटाइम | بيئة تشغيل الملخص |
| SHA256 checksum | контрольная сумма SHA256 | SHA256-Prüfsumme | suma de comprobación SHA256 | SHA256 | SHA256 | SHA256 | SHA256 | قيمة SHA256 |
| expected / actual (hash lines) | ожидалось / получено | erwartet / tatsächlich | esperado / obtenido | attendu / obtenu | esperado / obtido | 预期 / 实际 | अपेक्षित / वास्तविक | المتوقع / الفعلي |

- Summary model and summary template sit next to each other in Settings and
  never share a word. `pt_BR` borrows "template" because "modelo" already means
  the model.
- `ru` uses two verb aspects on purpose: the setting is ongoing (imperfective
  «Генерировать»), the button is a one-off action (perfective «Сгенерировать»,
  like «Пересканировать»). `lupdate` suggests unifying them; do not.
- The error for a failed generation («Ошибка при генерации саммари») is worded
  differently from the window's prefix `Summary failed:` («Не удалось
  сгенерировать саммари:»), so the two never echo each other.

### Privacy and redaction

| English | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| PII masking (section) | Маскирование персональных данных | Maskierung personenbezogener Daten | Ocultado de datos personales | Masquage des données personnelles | Mascaramento de dados pessoais | 个人信息脱敏 | PII मास्किंग | إخفاء البيانات الشخصية |
| Export redacted (button) | Экспорт с маскированием | Geschwärzt exportieren | Exportar con datos ocultos | Exporter en masqué | Exportar com dados mascarados | 导出脱敏版本 | रिडैक्टेड एक्सपोर्ट करें | تصدير منقَّح |
| redacted export | экспорт с маскированием | geschwärzter Export | exportación con datos ocultos | export masqué | exportação com dados mascarados | 脱敏导出 | रिडैक्टेड एक्सपोर्ट | التصدير المنقَّح |
| redaction (the process) | маскирование | Schwärzen | ocultación de datos | masquage | mascaramento | 脱敏 | रिडैक्शन | التنقيح |
| PII pattern | PII-паттерн | PII-Muster | patrón PII | motif PII | padrão de PII | PII 模式 | PII पैटर्न | نمط PII |
| Privacy (Settings tab) | Приватность | Datenschutz | Privacidad | Confidentialité | Privacidade | 隐私 | निजता | الخصوصية |

`es` uses the noun «ocultación de datos» for the process; the section header
keeps «Ocultado de datos personales».

### Settings, network and updates

| English | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| Settings | Настройки | Einstellungen | Configuración | Paramètres | Configurações | 设置 | सेटिंग्स | الإعدادات |
| General | Общие | Allgemein | General | Général | Geral | 常规 | सामान्य | عام |
| Network | Сеть | Netzwerk | Red | Réseau | Rede | 网络 | नेटवर्क | الشبكة |
| Offline mode | Офлайн-режим | Offline-Modus | Modo sin conexión | Mode hors ligne | Modo off-line | 离线模式 | ऑफ़लाइन मोड | وضع عدم الاتصال |
| Offline (chip) | Офлайн | Offline | Sin conexión | Hors ligne | Off-line | 离线 | ऑफ़लाइन | غير متصل |
| Updates | Обновления | Updates | Actualizaciones | Mises à jour | Atualizações | 更新 | अपडेट | التحديثات |
| Check for updates | Проверить обновления | Nach Updates suchen | Buscar actualizaciones | Rechercher des mises à jour | Verificar atualizações | 检查更新 | अपडेट जांचें | التحقق من وجود تحديثات |
| Open release page | Открыть страницу релиза | Release-Seite öffnen | Abrir la página de la versión | Ouvrir la page de la version | Abrir página da versão | 打开发布页面 | रिलीज़ पेज खोलें | فتح صفحة الإصدار |
| version | версия | Version | versión | version | versão | 版本 | वर्शन | الإصدار |
| this PC | этот компьютер | dieser PC | este equipo | ce PC | este computador | 此电脑 | इस पीसी | هذا الكمبيوتر |
| token (Hugging Face access) | токен | Token | token | jeton | token | 令牌 | टोकन | رمز |
| Hugging Face token file | файл токена Hugging Face | Hugging-Face-Tokendatei | archivo de token de Hugging Face | fichier de jeton Hugging Face | arquivo de token do Hugging Face | Hugging Face 令牌文件 | Hugging Face टोकन फ़ाइल | ملف رمز Hugging Face |
| gloss after "gated" | с ограниченным доступом | zugangsbeschränkt | de acceso restringido | à accès restreint | de acesso restrito | 受限访问 | सीमित पहुंच वाला | مقيَّد الوصول |
| integrity checks | проверки их целостности | Integritätsprüfungen | comprobar su integridad | vérifier leur intégrité | verificar a integridade | 校验其完整性 | अखंडता जांच | التحقق من سلامتها |

- "this PC" follows the locale's Windows name for the "This PC" folder; `ru`
  writes «компьютер», not «ПК».
- A GitHub "release" has its own loanword in `ru`, `de` and `hi`; `es`, `fr`,
  `pt_BR` and `ar` use their "version" word for both.
- `ar` رمز means "token". An error code is always رمز الخطأ, never a bare رمز.

### Step states and buttons that look alike

| English | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| Done (step state) | Выполнено | Erledigt | Hecho | Fait | Concluído | 已完成 | हो गया | تم |
| To do (step state) | Нужно сделать | Offen | Pendiente | À faire | A fazer | 待完成 | करना बाकी | مطلوب |
| Not checked (step state) | Не проверено | Nicht geprüft | Sin comprobar | Non vérifié | Não verificado | 未检查 | जांचा नहीं गया | لم يُتحقَّق منه |
| Done (button, status) | Готово | Fertig | Listo | Terminé | Concluído | 完成 | हो गया | اكتمل |
| Clear selection (drop zone ✕) | Убрать выбранный файл | Auswahl aufheben | Quitar la selección | Effacer la sélection | Limpar seleção | 清除选择 | चयन हटाएं | مسح التحديد |
| Details (button that opens the log) | Подробности | Details | Detalles | Détails | Detalhes | 详细信息 | विवरण | التفاصيل |

Step states are read aloud as `Step {n} of {total}, {title}, {state}`, so they
are states, while the button is an action; keep the two apart where a language
can. `ru` writes «Убрать», not «Удалить», for the ✕ and for "Remove from queue":
the file leaves the list but stays on disk.

### Accessibility names

A screen reader reads these; they are never drawn on screen.

| English | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| Help (every "?" button) | Справка | Hilfe | Ayuda | Aide | Ajuda | 帮助 | सहायता | مساعدة |
| Dark theme (day/night switch) | Тёмная тема | Dunkles Design | Tema oscuro | Thème sombre | Tema escuro | 深色主题 | डार्क थीम | السمة الداكنة |
| Decrease (stepper −) | Уменьшить | Verringern | Disminuir | Diminuer | Diminuir | 减少 | घटाएं | تقليل |
| Increase (stepper +) | Увеличить | Erhöhen | Aumentar | Augmenter | Aumentar | 增加 | बढ़ाएं | زيادة |

`Help` is a noun: the button's description is the help text itself. `Dark
theme` names the checked state of the switch. Reuse `Decrease`/`Increase` for
any other −/+ control.

### Chips and the drop-zone subtitle

| English | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| no VAD | без VAD | ohne VAD | sin VAD | sans VAD | sem VAD | 无 VAD | बिना VAD | بدون VAD |
| beam {size} | луч {size} | Beam {size} | haz {size} | faisceau {size} | feixe {size} | 束宽 {size} | बीम {size} | حزمة {size} |
| Translate → EN | Перевод → EN | Übersetzen → EN | Traducir → EN | Traduire → EN | Traduzir → EN | 翻译 → EN | अनुवाद → EN | ترجمة ← EN |
| mono / stereo | моно / стерео | Mono / Stereo | mono / estéreo | mono / stéréo | mono / estéreo | 单声道 / 立体声 | मोनो / स्टीरियो | أحادي / ستيريو |
| {count}ch | {count} кан. | {count} Kanäle | {count} canales | {count} canaux | {count} canais | {count}声道 | {count} चैनल | {count}ch |
| kHz | кГц | kHz | kHz | kHz | kHz | kHz | kHz | كيلوهرتز |

Chips must stay short. `{count}` is always 3 or more, so a plural noun is
always right; `ar` keeps `{count}ch`, because its noun would change with the
number.

## Register and typography per locale

| Locale | Address | Quote marks | Other |
|---|---|---|---|
| ru | вы; buttons in the infinitive («Запустить») | «…» | units ГБ, МБ, кГц |
| de | Sie; buttons in the infinitive | „…“ | |
| es | tú («Desactívalo») | «…» in newer strings, "…" in older ones | "video" without an accent |
| fr | vous | « … » | no-break space before `: ; ? !` and inside « »; unit Go |
| pt_BR | você, neutral imperative | "…" | "off-line" with a hyphen |
| zh_CN | 你 | “…” | full-width punctuation |
| hi | आप; polite imperative in -एं (हटाएं) | “…” | |
| ar | masculine singular imperative; buttons as verbal nouns (بدء) | "…" | right to left, see below |

- `fr` uses U+00A0 (not U+202F), which `lupdate` stores as `&#xa0;`. It never
  goes into a time (`0:00`), a URL, a Windows path, a format spec such as
  `{percent:.0f}` or a `%n` placeholder. Only `Generating summary… {percent}%`
  writes `42 %`; every other progress string keeps `42%`.
- The source's ` -- ` becomes an em dash with spaces (` — `); `zh_CN` writes `——`.
- `fr` writes "environ {mb} Mo" where the source has `~`; `ar` writes غيغابايت
  and ميغابايت. Decimal numbers come from `i18n.format_decimal()`, so a
  translation never hard-codes a decimal separator.
- Spoken-language names (the `Languages` context) are the names used in the UI
  language. In `ru`, `es`, `fr` and `pt_BR` they start with a capital as list
  items, first word only («Гаитянский креольский»). `Myanmar` means the Burmese
  language, `Nynorsk` Norwegian Nynorsk; `Tagalog` stays Tagalog, not Filipino.

## Plural forms

Every count goes through Qt's numerus form, `self.tr("%n hour(s)", "", n)`. A
plain `{n}` before a noun cannot take the right form in `ru` or `ar`.

| Locale | Forms in Qt order |
|---|---|
| en | one, other |
| ru | one (1, 21, 31 …), few (2–4, 22–24 …), many (0, 5–20, 25–30 …) |
| de, es, pt_BR, hi | one, other |
| fr | one (0 and 1), other |
| zh_CN | one form |
| ar | zero, one, two, few (3–10), many (11–99), other |

- `scribby_en.ts` holds the English one/other forms of every `%n` message.
  Without it the English interface would show "3 match(es)". Its other messages
  stay `unfinished` on purpose.
- The noun agrees with `%n` only. Any second number in the message (`{shown}`,
  `{limit}`, `{minutes}`) is a plain placeholder, so it gets an invariable noun
  (`de` "{limit} Byte") or a label form (`ru` "в байтах: {limit}", "каждые
  {minutes} мин."). `hi` writes the line counter as the label "दिखाई गई
  पंक्तियां: {shown} / %n" for the same reason.
- `ar` uses a plural noun for 3–10, the singular accusative for 11–99 and the
  dual for 2. The one and two forms drop the digit ("ساعة واحدة", "ساعتين"). The
  `Discard` messages for 3 or more put the count in parentheses ("تسجيلات
  الميكروفون (%n)") to avoid number agreement after 11.
- `ru` takes the genitive after «больше» («больше %n секунды» for 1 and 21);
  `hi` uses the oblique «%n घंटे» in both forms before a postposition.

## Placeholders

Every `{name}`, `%n` and `%1` of the source appears in the translation.
`test_i18n.py` checks this, and a message whose placeholders do not fit falls
back to English silently. `{model}`, `{new}` and `{old}` are untranslated model
labels; `{error}` is English text from Python or the OS. `{setting}` is the
translated `Generate summary` setting, in the locale's quote marks.

## Right to left (ar)

`ar` is the only right-to-left locale; `i18n.RTL_LOCALES` flips the layout.

- Technical Latin text is wrapped in LRI … PDI (U+2066 … U+2069): `{folder}`,
  `{path}`, `{command}`, `{model}`, `{repo}`, `{filename}`, `{expected}`,
  `{actual}`, `{gb}`, `{mb}`, `{version}`, `{error}`, `llama.cpp`, `.md`,
  `HF_TOKEN` and the CUDA file names.
- Names a user chooses (`{template}`, `{name}`, `{key}`) use FSI … PDI
  (U+2068 … U+2069), because they may be Arabic.
- Not wrapped: numbers (`%n`, `{limit}`), the host names `huggingface.co` and
  `api.github.com`, and `{title_hint}` in window titles, where a title bar may
  draw the control character as a box.
- An LRM (U+200E) stands before `_speakers.json`, `_result.json` and `.srt`, and
  an RLM (U+200F) before `({exts})` and `(*.*)` in file filters, so the leading
  `_`, `.` or `(` stays with its word.
- Arrows meaning "next in reading order" are written `←`, because `→` is not
  mirrored automatically: paths (`الإعدادات ← عام`), `ترجمة ← EN`, `{speaker} ←`.
- The drop-zone subtitle writes the unit in Arabic (كيلوهرتز). Going back to
  `kHz` needs LRI … PDI around `{khz} kHz`, otherwise it shows as "kHz 48".

## Quoted labels and paths

A message that names something on screen uses that locale's own translation of
the label, character for character. When a label changes, change every message
that quotes it in the same edit.

- `Settings → General` (Offline-mode banners, live-engine and summary errors),
  `Settings → Privacy → "PII masking"` (redaction timeout) and `Settings →
  Summarization` (summary-model notice) are built from the rows above.
- The consent storage paragraph quotes `Save to` and `Recognize speakers across
  recordings`; `test_consent_storage_paragraph_quotes_the_locales_own_ui_labels`
  checks it.
- "press Start", "press Stop" and "with Browse…" quote the `▶  Start`,
  `■  Stop` and `Browse…` buttons. "Offline mode" in a sentence is the switch
  label. `ru` writes «панели «Журнал»» for "the Log panel", because the bare
  noun does not read as a name.
- "see Details", in the status line and on the result card, quotes the `Details`
  button.
- Windows labels ("Edit environment variables for your account", `Settings →
  System → Sound → Input` and others) are a best guess of the Windows interface
  in that language. `hi` keeps the English Windows labels in the first-run dialog.
- The `Unsupported format — audio or video only` title must fit the 700 px
  minimum window width. `fr` is the longest with about 40 px to spare: do not
  lengthen the `fr`, `ru` or `de` title.

## Live consent text

The consent dialog (`TaskTab._live_consent_title()` and `_live_consent_text()`)
is draft legal wording that no lawyer has reviewed. Translate it faithfully and
conservatively.

- Changing any English consent string requires a higher `LIVE_CONSENT_VERSION`
  in `task_tab.py` and a new hash in `tests/test_live_consent_version.py`; the
  test fails until both are done. Then re-translate the changed messages in all
  8 catalogs and give `scribby_en.ts` the hour/hours forms again.
- Keep every hedge and qualifier: "may be restricted or illegal where you are",
  "your responsibility, not something this app verifies", "(checked only while
  Scribby is open … so it can stay longer)". Add no claim and drop none.
- The network sentence names only the source's purposes: model downloads and
  their integrity checks (huggingface.co), and update checks (api.github.com).
  "update checks" follows the locale's `Check for updates` button. No locale
  mentions downloading or installing updates.
- Where the English is ambiguous, keep its structure instead of resolving the
  ambiguity in one language (see the open questions).
- "state" is the US sense (Bundesstaat, estado, État, 州, राज्य, الولاية, штат);
  "work call" is a business phone call.
- Length: on a 1366×768 screen at 125 % the dialog must not scroll in `en`,
  `zh_CN`, `ar`, `pt_BR`, `es` and `de`
  (`test_consent_dialog.py::test_a_locale_that_fits_a_1366x768_laptop_at_125_percent_does_not_scroll`).
  `es` writes «usa internet», not «se conecta a internet», to stay inside it.
  `ru` and `fr` are within a few pixels of the limit; `hi` scrolls.

## Long text

Status lines cut the middle and keep the full text in the tooltip, so the start
and the end of a translation (for example the "press Start" instruction) must
carry the meaning. A suffix appended after ` — ` (the download size, the
first-summary note) starts lowercase and has no final period.

## Deliberate choices that look like mistakes

- `hi` keeps "स्पीकर डायराइज़ेशन" and similar ML terms as transliterations.
- `de` "Sprecherzuordnung" for speaker identification keeps it apart from
  "Stimmerkennung" (voice identification).
- `ru` «если Scribby запомнил путь к этому файлу» in the voice-profile hint:
  "recorded" there means "kept track of", not audio recording.
- `empty output` is lowercase in every locale (it follows "Error: "), while
  `Failed to run` keeps its capital.
- The hash-mismatch message pads `expected:` and `actual:` with spaces so the
  two values start in the same column.
- `zh_CN` keeps "token" in Latin for an LLM token (`%n 个 token`) and uses 令牌
  for an access token.
- The glossary length hint keeps "~224" in `ru`, `de`, `es`, `fr` and `pt_BR`
  and writes "about 224" (`zh_CN` 约 224, `hi` लगभग 224, `ar` 224 تقريبًا) in
  the other three.
- `{name}` in the clipboard prompt ("Get prompt") is not wrapped in isolates in
  `ar`, unlike other user-chosen names: hidden characters must not go into a
  chatbot prompt.

## Open questions

- Native-speaker review is pending for all 8 catalogs, `hi` and `ar` first.
- Legal review of the consent wording is pending; after it, all 8 translations
  are redone.
- Consent: does "unless you set a 'Save to' folder" also cover the recording, or
  only its transcript and summaries? The translations keep the ambiguity.
- Consent: does "everyone's voice data" mean every speaker? The translations
  say "all speakers".
- `ar` plural agreement in every `%n` message, and `ar`/`hi` rendering of
  isolates and marks in the running app.
- Word choices to confirm: `ar` جلب (Get prompt), `hi` अखंडता and `ar` سلامة
  (integrity), `ru` движок,
  `de` Engine and Dunkles Design, `ar` السمة الداكنة vs المظهر الداكن, `zh_CN`
  预计剩余 (Remaining, approx.).
- Windows labels in `de`, `hi` and `ar` against a real Windows install in that
  language.
- Whether `ru`, `de` and `es` should write `42 %` with a space in every
  progress string.
