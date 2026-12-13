# I18N-GLOSSARY.md

Living terminology glossary for `gui_pyside`'s UI catalog
(`gui_pyside\translations\scribby_<locale>.ts`/`.qm`, mechanism documented in
`gui_pyside\i18n.py`). Source language is English (every literal actually
written in `gui_pyside`'s source, see `i18n.py`'s docstring). Update this file
whenever a new domain term needs a translation decision, or an existing
decision changes — an inconsistent rendering of a term listed here in any
locale's `.ts` file is a finding in its own right, not just background
bookkeeping.

Locales covered so far: `ru` (pre-existing), `zh_CN`, `hi`, `es`, `fr`, `ar`,
`pt_BR`, `de` (added 2026-09-16). All translations were written without a native
reviewer; every `[VERIFY]` below marks a call a native speaker should confirm.

## Kept verbatim (not translated) in every locale

These are technical/brand identifiers, not prose — translating them would
make the UI harder to cross-reference against docs, logs, and file formats
that stay in English regardless of UI language. Confirmed this is already
`scribby_ru.ts`'s own convention (e.g. `"GPU (cuda)"` stays `"GPU (cuda)"`,
`"CPU"` stays `"CPU"`) before extending it to the 7 new locales.

- Hardware/runtime: `GPU`, `CPU`, `CUDA`, `VRAM`, `RAM`
- File formats: `DOCX`, `PDF`, `TXT`, `SRT`, `VTT`, `.md`
- Engine/precision identifiers: `tiny`/`base`/`small`/`medium`/`large-v2`/
  `large-v3`, `int8`/`int8_float16`/`float16`/`float32`, `cuda`/`cpu` (as
  the literal Settings-field values, distinct from the prose word "GPU"),
  `auto`, `android`/`java` (terminology-preset ids), `VAD`
- Product/library names: `Scribby`, `llama.cpp`, `faster-whisper`
- Acronym `PII` (kept as an acronym rather than translated per-locale, same
  as `GPU`/`CPU` — a `PII pattern`/`PII masking` reads as a recognizable
  technical acronym in all 7 new locales' software-localization register)

## Translated domain terms — canonical rendering per locale

| English term | ru (existing) | es | fr | de | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| speaker (person talking, transcription context) | говорящий | hablante | intervenant | Sprecher | falante | 说话人 | बोलने वाला | متحدث |
| speaker diarization (rendered descriptively, not transliterated as a loanword — matches `ru`'s own choice of "разделение по говорящим" over "диаризация") | разделение по говорящим | separación de hablantes | diarisation des intervenants / séparation des intervenants | Sprechertrennung | separação de falantes | 说话人分离 | स्पीकर डायराइज़ेशन (kept close to source; flagged below) | فصل المتحدثين |
| voice profile | голосовой профиль | perfil de voz | profil vocal | Sprachprofil | perfil de voz | 声纹档案 | आवाज़ प्रोफ़ाइल | ملف تعريف الصوت |
| terminology preset | пресет терминологии | preset de terminología | préréglage de terminologie | Terminologie-Preset | predefinição de terminologia | 术语预设 | शब्दावली प्रीसेट | قالب المصطلحات |
| summary **model** (which local LLM) vs summary **template** (document section structure) — these are two distinct Settings fields sitting next to each other; giving them the same translated word is a real usability bug, not a stylistic nuance | модель для саммари / шаблон саммари | modelo / plantilla | modèle / gabarit | Modell / Vorlage | modelo / template (English loanword, deliberately — see note below) | 模型 / 模板 | मॉडल / टेम्पलेट | نموذج / قالب |
| redacted export (PII masking feature) | экспорт с маскированием | exportación con datos ocultos | export masqué | geschwärzter Export | exportação com dados mascarados | 脱敏导出 | रिडैक्टेड एक्सपोर्ट | تصدير منقَّح |
| beam size (decoding parameter) | ширина луча (beam size) | tamaño del haz (beam size) | taille du faisceau (beam size) | Beam-Größe | tamanho do feixe (beam size) | 束宽（beam size） | बीम साइज़ | حجم الحزمة (beam size) |

### Audio/video file terms (added 2026-09-20, video input support)

| English term | ru | es | fr | de | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| audio file / video file | аудиофайл / видеофайл (coordinated: аудио- или видеофайл) | archivo de audio / de video | fichier audio / vidéo | Audiodatei / Videodatei | arquivo de áudio / de vídeo | 音频文件 / 视频文件 | ऑडियो फ़ाइल / वीडियो फ़ाइल | ملف صوتي / ملف فيديو |

`es` uses "video" (no accent, the LatAm-neutral spelling), `pt_BR` "vídeo".
`[VERIFY]` — native-speaker check for the 7 non-ru locales' 8 C5 strings (this
pass wrote them directly, matching each locale's existing wording for
"audio file"/"Markdown files (*.md)"/"not supported"; not reviewed by a native
speaker). `ar` keeps the RLM (U+200F) before `({exts})`/`(*.*)`, matching the
existing `Markdown files (*.md)` entry.

### DropZone error title and "audio or video" wording (added 2026-09-20)

Three strings changed source text: the DropZone error title (now the short
`Unsupported format — audio or video only`; the accepted-format list moved to
an untranslated sub line) and two TaskTab strings that gained "or video"
(`Pick an audio or video file and press Start…`, `Choose an existing audio or
video file`). They reuse the "audio file / video file" terms above; the
coordinated form is kept in each locale (`ru` "аудио- или видеофайл", `de`
"Audio- oder Videodatei", `es`/`pt_BR` "archivo/arquivo de audio/áudio o/ou
video/vídeo", `fr` "fichier audio ou vidéo", `zh_CN` "音频或视频文件", `hi`
"ऑडियो या वीडियो फ़ाइल", `ar` "ملفًا صوتيًا أو ملف فيديو").

| Rendering of "Unsupported format — audio or video only" | title text |
|---|---|
| ru | Неподдерживаемый формат — только аудио или видео |
| de | Nicht unterstütztes Format — nur Audio oder Video |
| es | Formato no compatible — solo audio o video |
| fr | Format non pris en charge — audio ou vidéo uniquement |
| pt_BR | Formato não suportado — apenas áudio ou vídeo |
| zh_CN | 不支持的格式 — 仅限音频或视频 |
| hi | फ़ॉर्मेट समर्थित नहीं है — केवल ऑडियो या वीडियो |
| ar | تنسيق غير مدعوم — ملفات صوتية أو فيديو فقط |

Length budget: this title must not elide at the 700 px minimum window width
(measured label width ~414–472 px at 11 pt semibold, Segoe UI). Longest
current rendering is `fr` (53 chars, ~394 px advance, ~41 px slack) — do not
lengthen `fr`/`ru`/`de` without re-measuring. `ru` uses "или" (not "и") to keep
the source's "or"; `ar` adds "ملفات" ("files") because a bare "الصوت أو
الفيديو" reads as "sound or video". `[VERIFY]` — native-speaker check (same
status as the other C5 strings).

### Offline mode (Security tab, added 2026-09-20; removed 2026-11-22)

*History only: the Security tab and all of its strings were removed on
2026-11-22 (see "Security & Updates removal" at the end of this file).*

Four new strings in `security_tab.py`: the toggle title `Offline mode`, its
subtitle `Don't contact any server during the security check`, the help/tooltip
text, and the result headline `Offline — network checks skipped` (shown instead
of `All clear` when the run was offline; the long dash is kept in every locale).
Product/service names in the help text (`osv.dev`, `PyPI`, `NVD`, `FFmpeg`,
`Hugging Face`, `CVE`) stay verbatim in every locale.

| Term | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| Offline mode | Офлайн-режим | Offline-Modus | Modo sin conexión | Mode hors ligne | Modo off-line | 离线模式 | ऑफ़लाइन मोड | وضع عدم الاتصال |
| "skipped" (status word quoted in the help text) | «пропущено» | „übersprungen“ | «omitido» | « ignoré » | "ignorado" | “已跳过” | “छोड़ा गया” | "تم التخطي" |
| Headline `Offline — network checks skipped` | Офлайн — сетевые проверки пропущены | Offline — Netzwerkprüfungen übersprungen | Sin conexión — comprobaciones de red omitidas | Hors ligne — vérifications réseau ignorées | Off-line — verificações de rede ignoradas | 离线 — 网络检查已跳过 | ऑफ़लाइन — नेटवर्क जांचें छोड़ी गईं | غير متصل — تم تخطي عمليات التحقق عبر الشبكة |

Decisions and reuse:

- "Offline" reuses each locale's existing rendering from `Fully offline, with
  speaker diarization` (`ru` офлайн, `de` offline, `es` sin conexión, `fr` hors
  ligne, `pt_BR` off-line with the hyphen, `zh_CN` 离线, `hi` ऑफ़लाइन, `ar` غير
  متصل); `ar` "Offline mode" is the noun phrase وضع عدم الاتصال rather than
  "وضع غير متصل". `[VERIFY]` — `ar` and `pt_BR` (hyphenated "off-line" follows
  the existing catalog, not necessarily current Brazilian usage).
- "check" follows each locale's existing "Check now"/"Check failed" wording:
  `ru` проверка, `de` Prüfung, `es` comprobación, `fr` vérification, `pt_BR`
  verificação, `zh_CN` 检查, `hi` जांच, `ar` التحقق. Pre-existing outlier, not
  changed here: `ar` ` (checked %n hour(s) ago)` uses "الفحص" while every other
  `ar` "check" string uses "التحقق" — flagged as Inconsistent, fix separately.
- "skipped": no matching term existed in any catalog (the only skip-like entry
  is `Skip stretches without speech`), so the status word was translated
  naturally per the table above. **Mismatch to be aware of:** the finding cards
  themselves come from `security_check.py` and are English-only, so the user
  sees e.g. `Vulnerability check skipped — offline mode (venv312)`, not the
  translated quoted word. The help text says the checks are "shown as
  «skipped»" — accurate in meaning, but not a literal on-screen string in
  non-English locales.
- Register follows each locale's existing help texts: `ru` вы/impersonal
  ("выключите этот режим"), `de` Sie, `es` tú ("Desactívalo"), `fr` vous,
  `pt_BR` você/neutral imperative, `zh_CN` neutral, `hi` आप-form "बंद करें",
  `ar` masculine-singular imperative "عطِّل". Quote style per locale is the
  same as the locale's existing help texts (`ru`/`es`/`fr` guillemets, `de`
  „…“, `zh_CN`/`hi` curly “…”, `pt_BR`/`ar` straight).
- "NOT a full security check": the capital-letter emphasis is kept in `ru`,
  `de`, `es`, `fr`, `pt_BR` (НЕ / KEINE / NO / PAS / NÃO); `zh_CN`
  ("绝不等于"), `hi` ("बिल्कुल नहीं") and `ar` ("بأي حال") carry the emphasis
  lexically because those scripts have no capitals. The meaning is not softened
  in any locale.

Length notes (measured offscreen, Segoe UI 9 pt with Nirmala UI / Microsoft
YaHei UI fallbacks, `SecurityDialog` at its 560 px minimum width and at 700 px,
headline measured with a 20-hour " (checked N hours ago)" suffix — the
realistic worst case, since a run with warnings never shows this headline):

- Toggle title and subtitle: no wrap, no clipping in any locale (title 52–112
  px wide; subtitle 154–357 px in a 424 px label, longest `ru` 357 px). Do not
  lengthen `ru`/`es` subtitles by more than ~60 px without re-measuring. The
  switch stays inside the card, no horizontal scrollbar (content minimum
  width 198–440 px against a 560 px dialog).
- Result headline: never elided or clipped (label word-wraps by design in
  `SectionHeader.extra`), but it takes 2 lines in en/de/fr/pt_BR/hi/ar and 3
  lines in ru/es/zh_CN at 560 px. This is NOT new to the offline headline:
  the existing `All clear (checked 20 hours ago)` already wraps to 2 lines in
  en/de/fr and 3 in ru. Root cause is layout, not wording: the extra label
  gets only its own word-wrap sizeHint width (≈108–236 px) and does not grow
  when the dialog is widened (560 → 700 px changes it by 0–36 px). `zh_CN` wraps
  mid-word (`已跳|过`) because CJK breaks per character. Handed to
  an open layout follow-up (e.g. give the extra label the stretch instead of
  the spacer); shortening the text would not fix it (24-char `zh_CN` still needs
  3 lines at the 114 px it is given).
- `[VERIFY]` — native-speaker review of all 32 new entries (written directly,
  same status as the C5 strings).

### Live transcription window (C6 Phase 1, added 2026-09-23)

14 strings in `LivePanel`/`LiveTranscriptionWindow`/`TaskTab` (the standalone
live-microphone-transcription window that replaced the earlier inline
File/Live mode switch, 2026-09-23). First translated into `ru`
only; the other 7 locales were filled in on 2026-11-03 (see the next section),
so all 8 translated catalogs now cover them.

**"Live" — revised 2026-11-03.** The first `ru` pass rendered the one-word
badge as «Трансляция» and the transcript as «живой транскрипт». Reviewers
rejected «Трансляция»: it means broadcasting/streaming to an audience (OBS,
Twitch, a TV feed), but this feature transcribes the user's own microphone in
real time, and nothing is sent anywhere — in a privacy-first offline app the
broadcast reading is actively misleading. «живой транскрипт» was a calque too
(«живой» describes a chat or a performance, not text). **Canonical `ru` term
for "Live" is now «в реальном времени»** — the same phrase the window title
already used (`Транскрибация в реальном времени`), so the badge, the window
title and the placeholder now agree with each other.

| Context | English | ru (current) | Note |
|---|---|---|---|
| One-word badge: `TaskTab` header button (next to 🎙) and the `LiveTranscriptionWindow` view switch (`Live` / `Summary`) | `Live` | В реальном времени | 18 chars vs 10 for «Трансляция», so the header button is wider. Open layout follow-up: check the header button's width. Rejected: «Онлайн» (clashes with this catalog's «Офлайн-режим», reads as "uses the internet"), «Эфир» (same broadcast problem), «Диктовка» (narrows the meaning to dictation), «Запись» (already used for the recording itself and the audio file). |
| Window title | `Scribby — Live transcription` | Scribby — Транскрибация в реальном времени | Unchanged. |
| Placeholder | `Live transcript will appear here once recording starts…` | Транскрипт будет появляться здесь в реальном времени после начала записи… | "Live" is expressed as «будет появляться … в реальном времени» (it keeps appearing as you speak), not as an adjective on the noun. |
| Search field | `Search live transcript…` | Поиск по транскрипту… | «Поиск по транскрипту в реальном времени» would read as "search in real time". Inside the window titled «Транскрибация в реальном времени» the only transcript is the live one, so the qualifier is redundant and was dropped. Deliberate: do not add it back. |
| Status line | `Live recording queued — …` | Запись с микрофона поставлена в очередь — … | Here "Live recording" means the WAV file the live session produced, now waiting in the batch queue. «Запись в реальном времени … в очереди» contradicts itself (it will be processed later, not in real time). «с микрофона» names the same object without that clash. |

"Live" in the other locales (2026-11-03), chosen so that none of them repeats
the broadcast reading («Трансляция» / 直播 / بث مباشر):

| | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|
| `Live` (badge) | Live | En tiempo real | En temps réel | Em tempo real | 实时 | लाइव | التفريغ الفوري |
| `Live transcription` | Live-Transkription | Transcripción en tiempo real | Transcription en temps réel | Transcrição em tempo real | 实时转录 | लाइव ट्रांसक्रिप्शन | التفريغ النصي الفوري |
| `Live recording` (queued status) | Live-Aufnahme | Grabación en tiempo real | Enregistrement en temps réel | Gravação em tempo real | 实时录音 | लाइव रिकॉर्डिंग | تسجيل الميكروفون (same reasoning as `ru`) |

- `de`/`hi` keep the loanword "Live"/"लाइव". In both it carries the same
  meaning as the English word (as in German "Live-Transkription"), not the
  narrower broadcast-only meaning of «Трансляция».
- `es`/`fr`/`pt_BR` use "tiempo real"/"temps réel"/"tempo real", not "en
  vivo"/"en direct"/"ao vivo". Those are correct too, but lean towards "live
  broadcast", which is the reading the `ru` review rejected.
- `zh_CN` 实时 ("real-time"). The broadcast word would be 直播, not used.
- `ar` فوري ("instant", as in الترجمة الفورية = simultaneous interpretation),
  not مباشر, which on a tab label reads as "live stream". A bare adjective
  cannot stand alone as a badge in Arabic (the same problem as «Живой» in
  `ru`), so the badge is the noun phrase التفريغ الفوري.
- `[VERIFY]` — native-speaker check for all 7 non-ru locales, especially
  `ar` فوري and `hi` लाइव.

**"Generate summary" — two different `ru` renderings in two different
contexts, both correct, not an inconsistency:** `SettingsTab`'s existing
checkbox-feature-name context (toggling an ongoing setting) keeps its
pre-existing imperfective infinitive "Генерировать саммари". The NEW
`LiveTranscriptionWindow` button (a one-shot click that triggers a single
summary generation) got the perfective infinitive "**Сгенерировать саммари**"
instead — matching this catalog's own established pattern for one-shot action
buttons (`Rescan` → `Пересканировать`, itself perfective/one-time). `lupdate`'s
same-text heuristic suggested reusing the imperfective "Генерировать саммари"
across both contexts; that suggestion was deliberately overridden for the
button, not accepted as-is — flagging here so it isn't "corrected" back to
match by a future pass that doesn't check why they differ. The matching
failure message reuses the same perfective verb: `Summary failed: {error}` →
`Не удалось сгенерировать саммари: {error}` (this catalog's existing "Couldn't
export DOCX" → "Не удалось экспортировать DOCX" pattern).

**Match counter — resolved 2026-11-04.** The live-window search counter was a
plain `.format()` string (`{n} matches`), translated with a "label: count"
workaround (`Совпадений: {n}` etc.). The source now uses Qt's numerus form
`self.tr("%n match(es)", "", n)` (`LiveTranscriptionWindow`), so the old
`{n} matches` entry was dropped (`-no-obsolete`) and every locale has real
plural forms. `scribby_en.ts` has its own finished entry too ("%n match" /
"%n matches"). Without it the English UI would show "3 match(es)".

| Locale | Forms (in Qt's numerus order) | Runtime check |
|---|---|---|
| en | %n match / %n matches | 0 matches, 1 match, 2 matches, 21 matches |
| ru | %n совпадение / %n совпадения / %n совпадений | 0 совпадений, 1 совпадение, 2 совпадения, 5 совпадений, 21 совпадение |
| de | %n Treffer / %n Treffer | same word in singular and plural |
| es | %n coincidencia / %n coincidencias | |
| fr | %n correspondance / %n correspondances | Qt treats 0 as singular in fr ("0 correspondance"), which is correct French |
| pt_BR | %n correspondência / %n correspondências | Qt's pt_BR rule also puts 0 in the singular |
| zh_CN | %n 个匹配项 | one form, no grammatical number |
| hi | %n मिलान / %n मिलान | the noun doesn't change in this position |
| ar | %n تطابق / %n تطابق / %n تطابقين / %n تطابقات / %n تطابق / %n تطابق | zero/one/two/few(3–10)/many(11–99)/other. Same pattern as the other six `ar` numerus entries (dual -ين, plural for 3–10, singular otherwise). `[VERIFY]` native speaker, as for the other `ar` plurals |

"match" uses each locale's existing word from the old workaround entry
(`ru` совпадение, `de` Treffer, `es` coincidencia, `fr` correspondance,
`pt_BR` correspondência, `zh_CN` 匹配项, `hi` मिलान, `ar` تطابق).

"Generate summary" (button) in the other 7 locales reuses each locale's existing
`SettingsTab` rendering (`lupdate`'s same-text suggestion, accepted on purpose).
None of these languages separates a one-shot action from an ongoing setting by
verb aspect the way `ru` does, so the same wording fits both places.

### Live mode, other locales + microphone error + Security & Updates entry point (added 2026-11-03)

*The two Security & Updates strings and the breadcrumb rule below were
removed on 2026-11-22 (see "Security & Updates removal" at the end of this
file); the Live and microphone strings are still current.*

Translated in this pass: the 14 Live strings above for `de`/`es`/`fr`/`pt_BR`/
`zh_CN`/`hi`/`ar` (they were missing from those catalogs), plus 6 new strings
for all 8 locales: `[SettingsTab] Security & Updates…` (the button that now
opens the Security & Updates dialog), `[TaskTab] Settings → General → Security
& Updates…` (the path quoted inside the HF_TOKEN warning), `Microphone error`
(QMessageBox title), the two `Recording from the microphone failed: {message}…`
dialog texts, and `Live recording queued — …`.

**Rule for the breadcrumb path `Settings → General → Security & Updates…`:**
it must be built from the exact strings shown on screen, so the user can follow
it. It is `[SettingsTab] Settings` + ` → ` + `[SettingsTab] General` + ` → ` +
`[SettingsTab] Security & Updates…` in each locale, and the button text equals
the existing dialog title `Security & Updates` + "…". Checked by a script for
all 8 locales. If any of those three labels changes in a locale, change the
path string in the same edit. In `ar` the arrows are `←` (RTL reading
direction, the same convention as `How to fix ←`).

| Term | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| microphone | микрофон | Mikrofon | micrófono | microphone | microfone | 麦克风 | माइक्रोफ़ोन | الميكروفون |
| Microphone error | Ошибка микрофона | Mikrofonfehler | Error del micrófono | Erreur du microphone | Erro no microfone | 麦克风错误 | माइक्रोफ़ोन त्रुटि | خطأ في الميكروفون |
| recording (the act / the captured audio) | запись | Aufnahme | grabación | enregistrement | gravação | 录音 | रिकॉर्डिंग | التسجيل |
| Start / Stop recording | Начать / Остановить запись | Aufnahme starten / beenden | Iniciar / Detener grabación | Démarrer / Arrêter l’enregistrement | Iniciar / Parar gravação | 开始 / 停止录音 | रिकॉर्डिंग शुरू करें / रोकें | بدء / إيقاف التسجيل |
| Summary (view-switch segment) | Саммари | Zusammenfassung | Resumen | Résumé | Resumo | 摘要 | सारांश | الملخص |
| run (one pipeline run, "current run") | запуск | Lauf | ejecución | exécution | execução | 运行 | रन | التشغيل |
| "will be transcribed" | будет транскрибирован(а) | wird transkribiert | se transcribirá | sera transcrit | será transcrito/a | 将被转录 | ट्रांसक्राइब किया जाएगा | سيتم تفريغه نصيًا |

- "Recording from the microphone failed: {message}" is shortened in `ru` to
  «Сбой записи с микрофона: {message}» (a calque of "Запись с микрофона не
  удалась" is stiff). The meaning is the same. The second paragraph keeps
  both facts in every locale: recording has stopped, and what happens to the
  audio (it will be transcribed / nothing to transcribe).
- "run" uses each locale's existing word from `the run will almost certainly
  fail` / `the run's log`.
- `[VERIFY]` — native-speaker review of the 7 non-ru locales.

**Fixed in the same pass (pre-existing `hi` catalog bug):** three Devanagari
words in `scribby_hi.ts` had Cyrillic letters mixed in (`उपлब्ध`, `करнा`,
`डाउनлोड` → `उपलब्ध`, `करना`, `डाउनलोड`; Cyrillic л/н had replaced ल/न) in
the VRAM, RAM and HF_TOKEN warnings. A scan of all non-ru catalogs for
Cyrillic now finds nothing.

### Redaction status/errors, queue, re-run warning (added 2026-11-04)

16 new `TaskTab` strings (plus the match counter above): the redaction
progress/timeout/failure messages, `Remove from queue` (tooltip on the ✕ of a
queued file), `No transcript available yet — finish a run first.` (tooltip on
the disabled result buttons), the `Replace edited transcript?` confirmation,
two live-recording status lines, the output-folder picker title and the
`Unknown issue` fallback title in the "Serious warnings" list.

| Term | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| redaction (the process, PII masking) | маскирование | Schwärzen | ocultación de datos | masquage | mascaramento | 脱敏 | रिडैक्शन | التنقيح |
| redacted transcript | транскрипт с маскированием | geschwärztes Transkript | transcripción con datos ocultos | transcription masquée | transcrição com dados mascarados | 脱敏转录文本 | रिडैक्टेड ट्रांसक्रिप्ट | التفريغ النصي المنقَّح |
| timed out (redaction) | Превышено время … | Zeitüberschreitung beim … | Se agotó el tiempo de … | Délai de … dépassé | Tempo esgotado no … | …超时 | … का समय समाप्त | انتهت مهلة … |
| transcript | транскрипт | Transkript | transcripción | transcription | transcrição | 转录文本 | ट्रांसक्रिप्ट | التفريغ النصي |
| queue / remove from queue | очередь / Убрать из очереди | Warteschlange / Aus der Warteschlange entfernen | cola / Quitar de la cola | file d’attente / Retirer de la file d’attente | fila / Remover da fila | 队列 / 从队列中移除 | कतार / कतार से हटाएं | قائمة الانتظار / إزالة من قائمة الانتظار |
| Unknown issue | Неизвестная проблема | Unbekanntes Problem | Problema desconocido | Problème inconnu | Problema desconhecido | 未知问题 | अज्ञात समस्या | مشكلة غير معروفة |

Decisions and reuse:

- The redaction words come from each locale's existing `Export redacted` /
  `PII masking` strings (`ru` «Экспорт с маскированием», `de` „Geschwärzt
  exportieren“, `zh_CN` 脱敏, `ar` منقَّح …), so the status line, the
  error dialog and the button all use the same word. `es` needs a noun for the
  process. The existing section header uses «Ocultado de datos personales»,
  but «ocultación» is the standard noun, so the new strings use «ocultación de
  datos». The header was not changed (Cosmetic, `[VERIFY]`).
- `ru` «Убрать из очереди», not «Удалить»: the ✕ only takes the file out of
  the batch. «Удалить» could be read as deleting the file from disk.
- "press Start" uses each locale's actual `▶  Start` button label and the
  same quoting as the existing `Pick an audio or video file and press Start…`
  (`ru` «Запустить», `zh_CN` “开始”, the other locales unquoted).
- "live recording" follows the 2026-11-03 rule: `ru` «запись с микрофона»,
  `ar` تسجيل الميكروفون, the other locales use their "Live recording" term.
- `Export failed: {error}\n\n…` reuses the second paragraph of the existing
  `Export failed while writing to disk: {error}…` word for word.
- **Timeout message `Redaction took longer than %n second(s)…`.**
  *Resolved 2026-11-04.* The English source used to point at
  `Settings → "Custom PII patterns"`, a section that does not exist, while
  the translations already pointed at the real `PII masking` section. The
  source now reads `Settings → Privacy → "PII masking"`, built from the
  on-screen labels: the `Settings` dialog title/button, the `Privacy`
  segmented tab and the `PII masking` section header (`SettingsTab`; the
  header is drawn in upper case, but its label text is `PII masking`).
  All 8 translations now include the Privacy step too, each using that
  locale's own catalog strings for the three labels: `ru` Настройки →
  Приватность → «Маскирование персональных данных», `de` Einstellungen →
  Datenschutz → „Maskierung personenbezogener Daten“, `es` Configuración →
  Privacidad → "Ocultado de datos personales", `fr` Paramètres →
  Confidentialité → « Masquage des données personnelles », `pt_BR`
  Configurações → Privacidade → "Mascaramento de dados pessoais", `zh_CN`
  “设置 → 隐私 → 个人信息脱敏”, `hi` सेटिंग्स → निजता → “PII मास्किंग”, `ar`
  الإعدادات ← الخصوصية ← "إخفاء البيانات الشخصية" (RTL arrow, as in the
  other `ar` breadcrumbs). If any of those three labels changes, this
  message has to change with it.
- The seconds count is now a `%n` numerus message (with
  `workers.REDACTION_TIMEOUT_SECONDS`, currently 15) instead of a
  `{seconds}` `str.format()` placeholder, so every locale gets the correct
  plural form if the constant ever changes. Output for 15 is unchanged in
  every locale. Forms used: `en` second/seconds; `ru` after «больше» the
  number takes the genitive, so one «секунды» (1, 21), few and many
  «секунд» (2, 5, 22); `de` Sekunde/Sekunden; `es`/`pt_BR` segundo/segundos;
  `fr` seconde/secondes; `hi` सेकंड (same in both forms); `zh_CN` 秒 (one
  form); `ar` zero ثانية, one ثانية, two ثانيتين, few (3–10) ثوانٍ,
  many/other ثانية. `[VERIFY]` the `ar` dual and few forms after «أكثر من»
  with a native speaker.
- "pathologically slow" is rendered as "abnormally/extremely slow" (`ru`
  «аномально медленно», `de` „extrem langsam“, …). A literal «патологически»
  is a calque. The meaning (the pattern is the cause, the run was stopped) is
  kept.
- `[VERIFY]` native-speaker review of the 7 non-ru locales (same status as
  the earlier passes).

### Voice-profiles hint rewrite (2026-11-05)

The `SettingsTab` hint "Saved voice profiles. These identify real people.
Deleting a profile also removes that voice from the _speakers.json file…"
replaced the old "…delete a profile at any time to forget that voice"
(the old text overpromised: deleting a profile does not touch the `_speakers.json`
files already written next to transcripts, which keep every speaker's voice). All 8 locales
retranslated; `en` stays `unfinished` per convention.

- `_speakers.json` is kept verbatim in every locale (a file name, like
  `_result.json`).
- "(if Scribby recorded that file)" means "if Scribby kept track of which
  file the profile came from" (legacy profiles have no source list), not
  audio recording. Every locale renders it as "recorded/remembered the
  file's path", never with the audio-recording verb: `ru` «если Scribby
  запомнил путь к этому файлу» (not «записал»), `de` „den Pfad … gespeichert
  hat“, `es`/`pt_BR` «registró/registrou la/o ruta/caminho», `fr` « a
  mémorisé le chemin », `zh_CN` 记录了该文件的路径, `hi` पथ दर्ज किया था,
  `ar` سجّل مسار ذلك الملف.
- "until you delete them" names the files explicitly («пока вы не удалите
  эти файлы», `de` „diese Dateien“, …). A bare pronoun would be ambiguous
  between the voices and the files.
- `ru` "These identify real people" became «По ним можно опознать реальных
  людей» instead of the old «Они идентифицируют…» calque.
- `ar`: an LRM (U+200E) sits before each `_speakers.json`. Without it the
  leading `_` (a bidi-neutral character between Arabic and Latin text)
  resolves RTL and renders at the wrong end (`speakers.json_`).
  `[VERIFY]` visually in the running app.
- `[VERIFY]` native-speaker review of the 7 non-ru locales.

### Clear selection, single-speaker transcripts (added 2026-11-05)

**Superseded 2026-11-07:** the `Clear live recording?` confirmation (title and body) and
the status line `Stopped. Your live recording was kept — press Start to transcribe it.`
are gone from the code and the catalogs; see "Live recording retention, Discard"
below for their replacements. The rest of this section still applies.

Five strings: `[DropZone] Clear selection` (tooltip and accessible name of
the drop zone's ✕), the `Clear live recording?` confirmation (title and
body), the disabled Rename speakers tooltip `This transcript has no speaker
labels — …`, and the changed Speakers hint `Detect automatically or set the
count; 1 = no speaker labels`.

| Term | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| speaker labels (the `Speaker 1:` prefixes) | метки говорящих | Sprecherbezeichnungen | etiquetas de hablante | étiquettes d’intervenant | rótulos de falante | 说话人标签 | बोलने वालों के लेबल | تسميات المتحدثين |
| Clear selection (✕) | Убрать выбранный файл | Auswahl aufheben | Quitar la selección | Effacer la sélection | Limpar seleção | 清除选择 | चयन हटाएं | مسح التحديد |
| "clear" in the dialog (drop the file from the UI) | убрать | entfernen | quitar | retirer | remover | 移除 | हटाएं | إزالة |

- The dialog never uses the deletion verb for "clear". The file is not
  deleted at that point, and the body names deletion separately (Scribby
  deletes it on a later start): `ru` убрать vs удалит, `de` entfernen vs
  löscht, `es` quitar vs eliminará, `fr` retirer vs supprimera, `pt_BR`
  remover vs excluirá, `zh_CN` 移除 vs 删除, `ar` إزالة vs يحذف. `hi`
  uses हटाएं for both Delete and Remove elsewhere in the catalog, so the
  deletion here is मिटा देगा ("will erase"). `[VERIFY]` native speaker.
- `ru` ✕ is «Убрать выбранный файл», not «Сбросить выбор»: it uses the same
  verb as the dialog and as «Убрать из очереди». It is also the screen-reader
  name, so it names the object.
- "live recording" (the WAV, not the live mode) follows the 2026-11-03 rule:
  `ru` «запись с микрофона», `ar` تسجيل الميكروفون, the other locales use
  their "Live recording" term.
- "on a later start" means starting the app, not a pipeline run (`запуск`/
  `التشغيل` = run in this catalog). So `ru` says «при одном из следующих
  запусков программы» and `ar` «عند بدء تشغيله لاحقًا» ("when it starts
  later"). It is "a later start", not "the next start". *(Corrected
  2026-11-07, pass 2: this used to say "the startup sweep skips files touched
  in the last 15 min". That is no longer true for recordings: the sweep keeps
  a kept live recording until `live_capture.LIVE_FAILED_RETENTION_HOURS` (24 h)
  after it was last written. The 15-minute rule, `LIVE_LEFTOVER_MIN_AGE_SECONDS`,
  now applies to preview chunk folders only. The "later start" wording is still
  right, because deletion happens at some later app start or at one of the
  running app's periodic checks, not necessarily the next one. Superseded
  anyway: the `Clear live recording?` dialog this wording belonged to is gone.)*
- `ru` "there are no speakers to rename" became «переименовывать некого»
  (idiomatic, same meaning).
- The hint is an `ElidingLabel` that elides on the right (full text in the
  tooltip). So `1 = …` is the part cut first at narrow widths in every
  locale, `en` included. Advance at Segoe UI 11–12 px: `en` ~308 px, `ru`
  ~390, `de` ~417, `es` ~389, `fr` ~430, `pt_BR` ~406, `zh_CN` ~199, `hi`
  ~269, `ar` ~280. Placement is an open layout follow-up.
- `[VERIFY]` native-speaker review of the 7 non-ru locales.

### Notes / flagged decisions

- **`pt_BR` "template" is a deliberate English loanword**, not translated —
  Brazilian Portuguese tech/software register commonly borrows "template"
  directly (e.g. "template de e-mail", "template do documento" are
  everyday usage), and it's the only word available that stays cleanly
  distinct from `modelo` (= LLM model) in this UI's `Summary model` /
  `Summary template` pair. `[VERIFY]` — a native Brazilian Portuguese
  speaker should confirm this reads as intended rather than as an
  unnecessary anglicism, since register judgment calls like this are
  exactly the kind of call to flag rather than assert with full
  confidence.
- **`hi` "डायराइज़ेशन"/"डायराइज़ेशन के साथ"** (in "Fully offline, with
  speaker diarization") keeps the English technical term close to its
  source pronunciation (transliterated) rather than inventing a fully
  Sanskritized compound — common practice in Hindi software localization
  for ML-adjacent jargon that doesn't have an established Hindi
  equivalent yet. `[VERIFY]` — flagged as a register judgment call, not
  asserted as the definitively correct choice.
- **`ar` numeral-noun agreement for the six `%n`-plural messages** (see
  `i18n.py`'s docstring / CLDR: Arabic has 6 plural categories —
  zero/one/two/few/many/other) follows the standard rule of plural noun
  for 3–10 ("few"), singular noun for 11–99 and other counts ("many"/
  "other"/"zero"), dual noun for exactly 2 — verified against the actual
  numerus-form counts Qt's own `lupdate`/`lrelease` require per locale
  (empirically probed, not assumed), but the specific grammatical
  agreement choices have not been checked by a native Arabic speaker.
  `[VERIFY]` — recommend a native-speaker pass before treating the `ar`
  catalog's plural forms as final
  (a wrong plural form is at most a Cosmetic/register issue here, not a
  crash — Qt just picks whichever `<numerusform>` its rule selects).
- **Arabic directional arrow glyphs** (`→`/`←` used as a "continue in
  reading direction" cue, e.g. `"How to fix →"` / `"{speaker} →"`) are
  manually flipped to `←` in the `ar` catalog rather than left as the
  source `→` — confirmed via `unicodedata.mirrored()` that `→` (U+2192)
  is *not* a Unicode bidi-mirrored character, so Qt/HarfBuzz will not
  auto-flip it for RTL text; the flip has to be done in the translated
  string itself. The diagonal "opens externally" arrow (`↗`, used in
  `"Open transcript ↗"`) was left unflipped, on the reasoning that it
  denotes "opens in an external view" rather than "reading direction" —
  a genuine visual-RTL judgment call, not empirically confirmed against a
  live rendered RTL layout. Flagged for the same follow-up visual QA pass
  noted in `i18n.py`'s `RTL_LOCALES` comment.
- **Quotation-mark style**: all 7 new locales use plain straight double
  quotes (`"…"`) rather than each locale's own typographic convention
  (e.g. German `„…“`, French/Arabic `«…»`) — a deliberate simplification
  made across ~1,300 translated strings to avoid asserting a typographic
  convention the author was not fully confident about applying correctly
  and consistently at that scale. `[VERIFY]` / Cosmetic-severity —
  worth a follow-up pass per locale if/when a native-speaker reviewer is
  available, not a blocker for shipping the catalogs as-is.
  **Correction found 2026-09-17**: the blanket "all straight quotes" claim
  above does not actually hold for the shipped corpus — `de` already used
  `„…“`, `fr` already used `« … »` (with spaces inside; no-break since 2026-11-24), and `zh_CN`/`hi`
  already used curly `"…"` for an embedded quoted reference (`"Suggested
  match: was \"{speaker}\""`'s translation), while only `es`/`pt_BR`/`ar`
  actually used straight quotes there. The new HF_TOKEN-missing warning's
  embedded `"{security_updates}"` reference (task_tab.py, hardware-warning
  banner externalization) was translated matching each locale's *actual*
  existing per-locale quote choice for this pattern, not the note above —
  flagging the note itself as stale/inaccurate rather than re-litigating
  the underlying quote-style decision.

### Second language (Settings → Parameters, added 2026-11-05)

Four `SettingsTab` strings: the row label `Second language` (directly under
`Language`) and three tooltips (needs a specific Language, what the field does,
VAD forced on). Reuse rules: "language" = each locale's existing `Language`
word; "Auto-detect" in the tooltip is described, NOT quoted (corrected: the on-screen
`Auto` option (not a new term); "VAD filter" = the existing `VAD filter`
rendering.

| Term | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| Second language | Второй язык | Zweite Sprache | Segundo idioma | Seconde langue | Segundo idioma | 第二语言 | दूसरी भाषा | اللغة الثانية |
| Auto-detect (not quoted) | автоопределение языка | automatische Spracherkennung | detección automática del idioma | détection automatique de la langue | detecção automática do idioma | 自动检测语言 | भाषा की स्वतः पहचान | الكشف التلقائي عن اللغة |

- `Language` stays `Язык`/`Sprache`/`Idioma`/`Langue`/`语言`/`भाषा`/`اللغة` in
  the tooltip; `fr` uses "Seconde langue" (two-language context), the label is
  short enough for 700 px.
- `[VERIFY]` native-speaker review of the 7 non-ru locales.
- Correction (2026-11-05): the Language combo's auto option read "Auto-detect"
  on screen in every locale (`params.LANGUAGE_NAMES` was not translated yet), so
  the tooltip describes the feature instead of quoting an `Auto` label. Rows
  above show the descriptive wording. Superseded in part on 2026-11-06 (next
  section): the option is now translated ("Автоопределение" etc.), but the
  tooltip keeps the descriptive wording, which is still accurate.

### Spoken-language names (Settings -> Parameters, added 2026-11-06)

The ~100 Whisper language names + the `Auto-detect` item of the Language /
Second language combos are now translated: 101 messages in the Qt context
`Languages` (`params.py`: `QT_TRANSLATE_NOOP("Languages", "Russian")`, shown via
`params.language_display_name(code)`). `params.py` is in the lupdate file list.
`en` keeps them `unfinished` on purpose (source text = English).

Rules (apply to every locale, and to any language added later):

- **Source of the wording:** the CLDR-style exonym each language uses for the
  other language ("Russian" -> ru «Русский», de "Russisch", es "Ruso", fr
  "Russe", pt_BR "Russo", zh_CN 俄语, hi रूसी, ar الروسية). Written by hand from
  knowledge of CLDR, NOT generated from CLDR data: `[VERIFY]` every non-ru
  locale with a native speaker.
- **Capitalisation:** a name is a standalone list item, so it starts with a
  capital in `ru`/`es`/`fr`/`pt_BR` («Английский», "Inglés", "Anglais",
  "Inglês"), although CLDR's running-text form is lowercase there. `de` is
  capitalised anyway (adjective-nouns, "Englisch"). `zh_CN`/`hi`/`ar` have no
  case. Multi-word names capitalise only the first word ("Criollo haitiano",
  «Гаитянский креольский», "Norueguês nynorsk").
- **`Auto-detect` item:** ru Автоопределение, de Automatisch erkennen, es
  Detección automática, fr Détection automatique, pt_BR Detecção automática,
  zh_CN 自动检测, hi स्वतः पहचान, ar الكشف التلقائي. Always first in the Language
  combo; the Second language combo's first item is `None` (existing string).
- **Own-language names keep the local form of the UI language:** hi `हिन्दी`
  (as in `ru`/`de` etc. for their own language), ar `العربية`, de `Deutsch`.
  (The Interface-language picker is separate and always shows endonyms.)
- **Ordering** is by the translated name with a `QCollator` for the UI locale
  (case-insensitive), not by ISO code or English name. Arabic names all start
  with the article «ال», which the collator orders through, so the effective
  order is by the following letters.
- **Source-name quirks translated by meaning:** `Myanmar` = the Burmese language
  (ru Бирманский, de Birmanisch, es Birmano, fr Birman, pt_BR Birmanês, zh_CN
  缅甸语, hi बर्मी, ar البورمية); `Nynorsk` = Norwegian Nynorsk (ru Нюнорск, the
  rest "<Norwegian> nynorsk" form, zh_CN 挪威尼诺斯克语); `Dutch` = Netherlandic
  (ru Нидерландский, es Neerlandés, fr Néerlandais; pt_BR keeps the everyday
  Holandês); `Tagalog` is not renamed to Filipino.
- **Completer:** it matches the translated names, and also the English source
  names (typing "English" in a Russian UI still finds «Английский»; English
  names appear in the popup only when they differ from the translated one).
- Mixed-script check done: ru entries are Cyrillic only, zh_CN Han only, hi
  Devanagari only, ar Arabic only.

### Live recording retention, Discard, consent dialog, summary-model notice (added 2026-11-07)

> **Pass 2 (same day, below) replaced most of this section's consent/retention wording:**
> the consent title is now `Before you record` (not `Recording in progress`), the consent
> body is three messages with a new storage paragraph, the `Discard live recording?`
> confirmation is now the numerus `Discard %n live recording(s)?` pair, and the three
> status lines say "(deleted automatically after %n hour(s))" instead of "for up to %n
> hour(s)". Read this section for the rationale of the term choices (they still apply);
> read "Pass 2" for the current wording.

Fourteen new/changed messages in all 8 translated catalogs (and four `%n` plural
messages in `scribby_en.ts`): the drop zone / queue ✕ tooltip `Discard live recording`
(two contexts, `DropZone` and `TaskTab`), the `Discard live recording?` confirmation
(title + body), the failed-delete status, `Live recording discarded`, three
retention status lines that carry `{folder}` and an hours count, the Live consent
dialog (title + two paragraphs), the summary-model-removed notice, and the PII
masking tooltip (reworded: the internal roadmap pointer was removed).

**"Discard" = delete in most locales.** The ✕ on a kept live recording now deletes the
file (after a confirmation), so locales that have a natural "discard" verb use it and
every locale's confirmation body says the deletion is permanent:

| | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| Discard live recording | Удалить запись с микрофона | Live-Aufnahme verwerfen | Descartar grabación en tiempo real | Supprimer l’enregistrement en temps réel | Descartar gravação em tempo real | 删除实时录音 | लाइव रिकॉर्डिंग हटाएं | حذف تسجيل الميكروفون |
| Recording in progress (consent title) | Идёт запись | Aufnahme läuft | Grabación en curso | Enregistrement en cours | Gravação em andamento | 正在录音 | रिकॉर्डिंग जारी है | التسجيل جارٍ |
| Settings → Summarization (breadcrumb, built from the on-screen labels) | Настройки → Саммаризация | Einstellungen → Zusammenfassung | Configuración → Generación de resúmenes | Paramètres → Génération de résumé | Configurações → Geração de resumo | 设置 → 摘要生成 | सेटिंग्स → सारांश तैयार करना | الإعدادات ← توليد الملخص |

- `ru`/`fr`/`zh_CN`/`ar`/`hi` say "delete" (удалить / supprimer / 删除 / حذف / हटाएं) rather
  than a literal "discard" (отбросить, abandonner, 丢弃, تجاهل are weaker or misleading
  for a file that is erased). `de`/`es`/`pt_BR` keep "verwerfen"/"descartar", the usual
  UI word, and their body text says "gelöscht"/"eliminará"/"excluída permanentemente".
  `hi` uses हटाएं for the action (as elsewhere in the catalog) and मिटा/मिट ("erase") in
  the body and the failure message so the permanence is explicit. `[VERIFY]` native
  speaker, especially `hi` and `zh_CN`.
- `ru` keeps «запись с микрофона» for "live recording" (2026-11-03 rule); `ar`
  تسجيل الميكروفون; the other locales their "Live recording" term.
- `ru` "Live mode" is written «Режим «В реальном времени»», matching the header badge
  (the glossary's canonical `ru` rendering of "Live"); `ar` وضع التفريغ الفوري, `de`
  Live-Modus, `hi` लाइव मोड, `es`/`pt_BR`/`fr` "modo en tiempo real"/"modo em tempo
  real"/"mode temps réel".
- The breadcrumb `Settings → Summarization` follows the rule in the 2026-11-03 section:
  each part is that locale's own catalog string for the `Settings` dialog title and the
  `Summarization` segmented tab (note the tab is not the same word as "Summary model").
  If either label changes, change this message in the same edit.

**Hours are a `%n` plural, never `str.format`.** The retention limit
(`live_capture.LIVE_FAILED_RETENTION_HOURS`, 24 today) goes through `self.tr(..., "", n)`
in four messages, so every locale gets its own plural forms: `ru` "до %n часа / часов /
часов" (one/few/many after «до», genitive), "хранилась %n час / часа / часов" in the
"was deleted" line; `ar` zero "%n ساعة", one "ساعة واحدة", two "ساعتين", few "%n ساعات",
many/other "%n ساعة" (the one/two forms drop the digit on purpose: "2 ساعتين" is
redundant); `zh_CN` one form; `hi` "%n घंटे" in both forms (the postposition तक needs
the oblique form even for 1). `[VERIFY]` the `ar` forms with a native speaker. The
folder path is a `{folder}` placeholder; in `ar` it is wrapped in bidi isolates
(U+2066 … U+2069) so the Latin path keeps its order inside RTL text. `fr` uses
no-break spaces before `:` `;` `?` and inside « » (the whole `fr` catalog follows this rule since 2026-11-24).

**Consent dialog (DRAFT LEGAL WORDING).** The English text is a draft awaiting legal review;
the translations are faithful, conservative renderings of that draft, not legal advice
and not reviewed by a lawyer or native speaker:

- "may be restricted or illegal where you are" keeps its hedge in every locale
  (`ru` ограничена или незаконна, `de` eingeschränkt oder rechtswidrig, `fr` restreint
  ou illégal, `es` restringido o ser ilegal, `pt_BR` restrito ou ilegal, `zh_CN`
  受到限制或属于违法行为, `hi` प्रतिबंधित या गैरकानूनी, `ar` مقيَّدًا أو غير قانوني).
- "is your responsibility, not something this app verifies for you" is rendered as a
  statement of the user's responsibility plus "the app does not check this" in every locale.
- The wording is split into two catalog messages (warning paragraph; retention paragraph
  with `{folder}` and `%n`), each with a translator comment saying "draft legal wording".
  Any English change after legal review means re-translating all 8 locales.
- Open points for the reviewer: "state" (US sense) is rendered "Bundesstaat"/"estado"/
  "État"/"州"/"राज्य"/"الولاية"/«штат» in each locale; "work call" is a business or
  work phone call (`de` geschäftlicher Anruf), not a work conversation.

**PII masking tooltip.** The source lost its parenthetical pointer to an internal planning document. The old translations
were reused minus the parenthetical, then re-checked: `ru` was reworded (the old text lost
"SSN/passport-shaped", and «лучшее усилие» was a calque of "best-effort"; now «по мере
возможности»), `fr` replaced "détecteur à effort raisonnable" (a calque) with "détecteur
fait de son mieux", `es` "primer filtro" became "primera pasada" and "con forma de" became
"con formato de". The button name quoted inside the tooltip still matches the on-screen
`Export redacted` label in every locale.

**Summary-model-removed notice.** `{old}` (the removed model's name) and `{new}` (the
current model's English catalog label, e.g. "Qwen2.5-3B-Instruct (balanced, default)")
are untranslated Latin strings (`{new}` is the current default's catalog label today,
"Vikhr-Qwen-2.5-1.5B-Instruct (fastest, RU-tuned)", from `summarize.MODEL_CATALOG`;
`{old}` is the retired key's name, e.g. "Qwen2.5-3B-Instruct". *Corrected 2026-11-07:
the earlier example "Qwen2.5-3B-Instruct (balanced, default)" named a model that is
gone, and it is not the default any more.*); in `ar` both are isolated (U+2066 … U+2069) so the
parentheses inside the label do not flip. "for licensing reasons" = «по лицензионным
причинам» / „aus Lizenzgründen“ / "por motivos de licencia" / "pour des raisons de
licence" / "por motivos de licenciamento" / 因许可原因 / लाइसेंस संबंधी कारणों से /
لأسباب تتعلق بالترخيص.

**Layout notes (measured offscreen with Segoe UI 9 pt + Nirmala UI / Microsoft YaHei UI
fallbacks, real `.qm`, window at its per-locale minimum width):**

- The three status lines with `{folder}` are far longer than the other status text (full
  text 925–1468 px with a ~60-character `%TEMP%` path; the status label gets only
  ~340–550 px at the minimum width). `status_label` is an `ElidingLabel` (middle), so
  in every locale the head ("Stopped.") and the tail (the "press Start … or ✕ to
  discard it" instruction) stay visible, and "kept in {folder} for up to N hours" in the
  middle is what gets cut; the full text is in the tooltip. Nothing is clipped
  mid-glyph. Whether the hours/location should be reachable without hovering is an open
  layout decision.
- *Superseded 2026-11-07 (pass 2, see below): the consent text was reworded and is now
  three paragraphs; the sizes below no longer apply.* ~~The consent dialog (`QMessageBox`)
  is 400 px wide and 282–442 px tall (`zh_CN` shortest, `ru` tallest; `fr`/`de` 426); it
  fits a 1366×768 screen at 125 % scaling.~~ **Correction of the width:** the real width cap
  is **500 px** (Qt's `QMessageBox` soft limit is `min(screen width / 2, 500)`; on a
  screen at least 1000 px wide logical it is 500). The earlier "400 px" came from measuring
  on the offscreen platform's default 800 px screen (800 / 2 = 400), so those heights were
  measured at the wrong width. In `ar` the dialog mirrors (icon on the right, text
  right-aligned) and the path keeps its LTR order.

### Pass 2 (2026-11-07): consent rewrite, close confirmations, numerus Discard, HF-token line, first-summary note

Thirteen messages are new or changed in all 8 translated catalogs; seven old ones were dropped
by `lupdate -no-obsolete` (`Recording in progress`, the old `This warning is shown once…`
paragraph, `Discard live recording?` and its body, the two `…for up to %n hour(s)…` status
lines, and `⛔ The HF_TOKEN environment variable isn't set…`). Each `.ts` went from 377 to 383
messages. `scribby_en.ts` now has 15 finished `%n` messages (it had 12; 3 old ones went away and
6 came in) and 368 `unfinished` plain ones, as before. The first consent paragraph (the
recording-consent warning) is unchanged and keeps its translations. The `DropZone` /
`TaskTab` `Discard live recording` tooltip is unchanged.

**English numerus forms (`scribby_en.ts`).** The source literal keeps its "(s)" spelling
(convention in `i18n.py`: `scribby_en.qm` is a real translator that resolves `%n`). The en
catalog supplies proper one/other forms: `Discard live recording?` / `Discard %n live
recordings?`; the body is singular ("Your live recording hasn't been transcribed yet and isn't
saved anywhere else. Discarding deletes it permanently.") or plural ("%n live recordings
haven't been transcribed yet and aren't saved anywhere else. Discarding deletes them
permanently."); every hours message reads "%n hour" / "%n hours". n = 1 reads naturally
("after 1 hour", "Discard live recording?"). Pinned by
`test_english_numerus_forms_read_naturally_for_one_and_many`.

**Terms (current wording).**

| | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| `Stop recording?` (both contexts; same verb as the `■ Stop recording` button) | Остановить запись? | Aufnahme beenden? | ¿Detener la grabación? | Arrêter l’enregistrement ? | Parar a gravação? | 停止录音？ | रिकॉर्डिंग रोकें? | إيقاف التسجيل؟ |
| `Before you record` (consent title) | Перед записью | Vor der Aufnahme | Antes de grabar | Avant d’enregistrer | Antes de gravar | 开始录音前 | रिकॉर्डिंग से पहले | قبل التسجيل |
| `Save to` (existing label, quoted in the storage paragraph) | Сохранить в | Speichern unter | Guardar en | Enregistrer dans | Salvar em | 保存到 | यहां सहेजें | الحفظ في |
| `Recognize speakers across recordings` (existing label, quoted) | Распознавать говорящих между записями | Sprecher über Aufnahmen hinweg erkennen | Reconocer hablantes entre grabaciones | Reconnaître les intervenants d’un enregistrement à l’autre | Reconhecer falantes entre gravações | 跨录音识别说话人 | रिकॉर्डिंग्स में बोलने वालों को पहचानें | التعرّف على المتحدثين عبر التسجيلات |
| `Live-window summaries` | саммари из окна «В реальном времени» | Zusammenfassungen des Live-Fensters | los resúmenes de la ventana en tiempo real | les résumés de la fenêtre temps réel | os resumos da janela em tempo real | 实时窗口中的摘要 | लाइव विंडो के सारांश | ملخصات نافذة التفريغ الفوري |
| `everyone's voice data` (everyone = every speaker) | голосовые данные всех говорящих | Stimmdaten aller Sprecher | los datos de voz de todos los hablantes | les données vocales de tous les intervenants | os dados de voz de todos os falantes | 所有说话人的声音数据 | सभी बोलने वालों की आवाज़ का डेटा | بيانات أصوات جميع المتحدثين |
| `Preview clips` | Фрагменты предпросмотра | Vorschau-Clips | fragmentos de vista previa | extraits d’aperçu | trechos de pré-visualização | 预览片段 | प्रीव्यू क्लिप | مقاطع المعاينة |
| `deleted automatically after N hours` | будет автоматически удалена через N | wird nach N automatisch gelöscht / automatische Löschung nach N | se elimina automáticamente después de N | supprimé automatiquement après N | excluída automaticamente após N | N 小时后自动删除 | N घंटे बाद अपने-आप हटा दी जाएगी | يُحذف تلقائيًا بعد N |

**Rule (checked by `test_consent_storage_paragraph_quotes_the_locales_own_ui_labels`):**
the storage paragraph quotes two on-screen labels, so each locale must use that locale's own
translation of them, character for character. If either label changes in a locale, change the
paragraph in the same edit. Quote style per locale: `ru` «…», `de` „…“, `fr` « … » with
no-break spaces, `zh_CN` “…”, `hi` “…”, `es`/`pt_BR`/`ar` straight "…" (same as the existing
HF-token lines).

**Hours (`%n`).** All six numerus messages carry the hours count. Forms used:

- `ru` (one/few/many): «через %n час / часа / часов» in the status lines and the close dialog;
  «пока не пройдёт %n час / часа / часов после окончания записи» in the retention paragraph
  (checked for 1, 2, 5, 21, 24). The `Discard` messages decline the noun too: «%n запись /
  записи / записей с микрофона».
- `ar` (zero/one/two/few/many/other): «بعد %n ساعة / ساعة واحدة / ساعتين / %n ساعات / %n ساعة /
  %n ساعة»; in the retention paragraph the noun follows «إلى حين مرور» (genitive), so the dual
  stays «ساعتين». The `Discard` title uses «حذف تسجيل الميكروفون؟» (1), «حذف تسجيلَي الميكروفون؟»
  (2) and «حذف تسجيلات الميكروفون (%n)؟» otherwise, and the body for 3+ is phrased «تسجيلات
  الميكروفون هذه (%n) …» on purpose: it avoids the numeral-noun gender/number agreement of
  11+ ("11 تسجيلًا"), which is easy to get wrong. `{folder}` is wrapped in U+2066 … U+2069
  everywhere in `ar`.
- `hi` uses «%n घंटे» in both forms and puts the postposition on the oblique («के %n घंटे बाद
  तक», «%n घंटे बाद»), so 1 reads correctly too. `zh_CN` has one form. `de`/`es`/`fr`/`pt_BR`
  have one/other; for 1, `es` says «transcurra 1 hora» vs «transcurran 24 horas».
- `{minutes}` (the check interval, 10 today) is a plain placeholder in the source, not a `%n`.
  `ru` therefore writes the unit as the abbreviation «мин.» (valid for any number), `ar` as
  «دقائق» (correct for 3–10 only: if `LIVE_RETENTION_CHECK_INTERVAL_MS` ever leaves that
  range, the `ar` noun form needs a check), the other locales use the plural noun.

**Paragraphs 2 (storage) and 3 (retention and network): ambiguities flagged, not resolved.**
These are DRAFT LEGAL WORDING; the translator comments in `task_tab.py` already say so, and
every translation keeps the English structure instead of "improving" it:

- "The recording is saved in {folder}, with its transcript and summaries unless you set a
  “Save to” folder": the English "unless" can scope over the whole clause or only over "with
  its transcript and summaries". Every locale keeps the same comma structure and thus the
  same ambiguity. The reviewer should decide what the app really does (and have the English
  reworded) before the 8 translations are redone.
- "everyone's voice data" is rendered as the voice data of all speakers (not "of every person
  recorded"); a reviewer should confirm that this is the intended scope.
- "or %n hour(s) after recording ended" (retention) is a deadline measured from the end of
  the recording; `de`/`fr`/`pt_BR` say "bis/jusqu’à/até N Stunden/heures/horas nach/après/após
  dem Ende/la fin/o fim", `ru` «пока не пройдёт N часов после окончания записи», `hi` «रिकॉर्डिंग
  खत्म होने के N घंटे बाद तक», `zh_CN` 直到录音结束 N 小时后. A reader could take "up to N hours"
  for "at most N hours"; the English has the same softness (the paragraph itself says "so it
  can stay longer").
- "(checked only while Scribby is open, at start and every {minutes} minutes, so it can stay
  longer)" is kept in full in every locale: it is the promise's own qualifier.
- "goes online only for model downloads (huggingface.co) and its security check": `ru`
  «выходит в интернет только для загрузки моделей … и собственной проверки безопасности»;
  "its security check" uses each locale's existing `Security check` term («проверка
  безопасности», Sicherheitsprüfung, comprobación de seguridad, vérification de sécurité,
  verificação de segurança, 安全检查, सुरक्षा जांच, التحقق من الأمان).
- "Shown once (again if it changes)": "it" is the notice; `de` says "wenn sich der Text
  ändert", `ru` «если текст изменится», which makes it the text. Same meaning.
- "raw recording" reuses the existing term of the older consent text («Исходная запись»,
  Rohaufnahme, grabación sin procesar, enregistrement brut, gravação bruta, 原始录音, मूल
  रिकॉर्डिंग, التسجيل الخام).

**Close confirmations (`Stop recording?`, MainWindow and TaskTab).** Faithful, with the
distinction the English makes: closing Scribby leaves the recording UNtranscribed (kept in the
temp folder, deleted after N hours), closing the Live window transcribes it as usual.

**HF-token warning.** The source changed from "The HF_TOKEN environment variable isn't set" to
"No Hugging Face token found … Set the HF_TOKEN environment variable or sign in with “hf auth
login”". `HF_TOKEN` and `hf auth login` stay verbatim; "token" follows the existing catalog
(`ru` токен, `de` Token, `es`/`pt_BR` token, `fr` jeton, `zh_CN` 令牌, `hi` टोकन, `ar` رمز).
Quote style is each locale's existing one for `{security_updates}`.

**First-summary note.** The string is appended after " — " to the model-loading status, so it
starts lowercase in `ru`/`es`/`fr`/`pt_BR`/`de` ("первое саммари…", "die erste Zusammenfassung…").
"graphics card" is «видеокарта», Grafikkarte, tarjeta gráfica, carte graphique, placa de vídeo,
显卡, ग्राफ़िक्स कार्ड, بطاقة الرسوميات `[VERIFY]` (the `hi`/`ar` terms are not used elsewhere in
the catalog).

**Layout, measured 2026-11-07** (offscreen, Segoe UI 9 pt + Nirmala UI / Microsoft YaHei UI
loaded from `C:\Windows\Fonts`, real `.qm`, dialogs parented to the Task tab as in the app;
logical screen forced to 1092 px wide with `QT_SCALE_FACTOR=0.7326` over the 800 px offscreen
screen so that Qt's width cap is the same as on 1366×768 at 125 %; the font metrics themselves
do not depend on the factor). Usable height on that screen is about 570 px minus the title bar
(~32 px), so a `QMessageBox` client height up to ~538 px fits.

| Consent dialog, 500 px wide | en | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|---|
| height, real temp path on this machine (56 chars) | 410 | 521 | 521 | 490 | 538 | 474 | 345 | **610** | 394 |
| height, short path `C:\Temp\Scribby` | 394 | 506 | 506 | 474 | 521 | 459 | 345 | **610** | 378 |

`hi` does not fit: 610 + 32 = 642 px, which is more than the whole 614 px logical screen height
(about 72 px over the usable area). Devanagari lines are ~21 px high against 16 px for Latin
text, so wording alone cannot fix it: a what-if that also cut the Live-window clause, the "Shown
once" sentence and the "{minutes}" qualifier from the `hi` text only reached 584 px. `fr` fits
with 0 px of slack (538 + 32 = 570); `ru`/`de` with ~17 px. The height changes by one line (16 px;
`hi` ~21 px) with the length of the temp path, so a longer user name can push `fr` (and
`ru`/`de`) over as well. Handed to `local-ai-app-ux-designer` (a scrollable consent dialog, or
the text in a `QDialog` with a scroll area) and `local-ai-app-tech-lead` (text length). The two
close-confirmation dialogs are 121–177 px high (`hi` 177), nowhere near the limit; the discard
dialog is 121–152 px. Widths are 500 px everywhere.

Status lines at the 700 px minimum window width (`ElidingLabel`, middle elision, 343–450 px
available): the "Stopped (code N)…" and "Stopped. …" lines are 944–1451 px of text; in all 9
locales the head (first 10 characters) and the tail (the "press Start … or ✕ to discard it" part,
last 12 characters) survive, with "…" in the middle, and the full text is in the tooltip. The
first-summary suffix also keeps both ends. The HF-token banner (word-wrapped, 618 px wide)
shows its whole text in every locale (51 px high in `en`/`zh_CN`/`hi`/`ar`, 85 px in
`ru`/`es`/`fr`/`pt_BR`/`de`; label height equals `heightForWidth`, so nothing is clipped).

`[VERIFY]` native-speaker review of all 13 messages in the 7 non-ru locales, and a legal review
of the consent paragraphs 2 and 3 in all 8; neither has happened for any of the 8 translations.
Notes for a reviewer: `ar` plural agreement (above), `hi` register, `zh_CN` 你 form (matches the
catalog), `de` Sie form.

### Pass 3 (2026-11-10): summary-model-by-VRAM captions, download banner, download status suffix

Four new `tr()` messages in all 8 translated catalogs (each `.ts` went from 383 to 387 messages;
`scribby_en.ts` has the same 387, with the same 15 finished `%n` ones and the 4 new plain ones
`unfinished` on purpose, so 372 `unfinished` there). Nothing was dropped.

| Message (context) | Where it shows |
|---|---|
| `Picked automatically for this PC` (`SettingsTab`) | caption under the `Summary model` row while the model is chosen automatically (set at build time and by `_update_summary_model_hint()`, which `retranslate_ui()` re-runs) |
| `Recommended for this PC: {model}` (`SettingsTab`) | the same caption once the user picked a model by hand; `{model}` is the untranslated catalog label, e.g. "Qwen2.5-7B-Instruct (best quality)" |
| `ℹ Summary model {model} isn't downloaded yet — the first summary downloads ~{gb} GB and needs an internet connection.` (`TaskTab`) | Task tab warning banner, same pattern as the Whisper `Model {model} isn't downloaded yet` banner |
| `one-time download of ~{gb} GB` (`TaskTab`) | appended after " — " to `Summarizing — Downloading model: 0%` while the summary model downloads |

| Term | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| this PC | этого компьютера | diesen PC | este equipo | ce PC | este computador | 此电脑 | इस पीसी | هذا الكمبيوتر |
| `Picked automatically for this PC` | Выбрано автоматически для этого компьютера | Automatisch für diesen PC ausgewählt | Elegido automáticamente para este equipo | Choisi automatiquement pour ce PC | Escolhido automaticamente para este computador | 已为此电脑自动选择 | इस पीसी के लिए स्वतः चुना गया | تم اختياره تلقائيًا لهذا الكمبيوتر |
| `Recommended for this PC:` | Рекомендуется для этого компьютера: | Empfohlen für diesen PC: | Recomendado para este equipo: | Recommandé pour ce PC : | Recomendado para este computador: | 此电脑推荐使用： | इस पीसी के लिए अनुशंसित: | الموصى به لهذا الكمبيوتر: |
| `one-time download of ~{gb} GB` | однократная загрузка ~{gb} ГБ | einmaliger Download von ~{gb} GB | descarga única de ~{gb} GB | téléchargement unique d’environ {gb} Go | download único de ~{gb} GB | 一次性下载约 {gb} GB | एक बार का डाउनलोड ~{gb} GB | تنزيل لمرة واحدة بحجم ~{gb} غيغابايت |
| "summary model" inside the banner (same word as the `Summary model` row label) | Модель для саммари | Zusammenfassungsmodell | El modelo de resumen | Le modèle de résumé | O modelo de resumo | 摘要模型 | सारांश मॉडल | نموذج الملخص |

Decisions:

- **"this PC" follows each locale's own Windows wording** for the "This PC" folder (ru «Этот
  компьютер», de „Dieser PC“, es „Este equipo“, fr „Ce PC“, pt_BR „Este Computador“, zh_CN 此电脑,
  hi यह पीसी, ar هذا الكمبيوتر), because the catalog had no earlier word for the user's machine and
  these are the terms the user already sees in Explorer. `ru` uses the full word «компьютер», not the
  abbreviation «ПК».
- "Summary model" in the banner and the caption reuses the existing `SettingsTab` row label, so the
  banner names the same thing the user can find in Settings (`ru` «модель для саммари», `de`
  Zusammenfassungsmodell, …). The model/template split from the table at the top still holds.
- **The download suffix is appended after " — " and has no final period**, so it starts lowercase in
  `ru`/`de`/`es`/`fr`/`pt_BR` and carries no sentence ending in any locale. Composed text, e.g. `ru`:
  «Саммаризация — Загрузка модели: 0% — однократная загрузка ~4.7 ГБ», `de`: «Zusammenfassung wird
  erstellt — Modell wird heruntergeladen: 0% — einmaliger Download von ~4.7 GB».
- Units follow the existing `{mb}` banner in each locale: `ГБ`, `Go` (fr), `GB` (de/es/pt_BR/zh_CN/hi),
  `غيغابايت` (ar; the existing ar string says `ميغابايت`). The `~` is kept as the source's own glyph
  (the existing ar banner keeps it too); `fr` writes «d’environ» in the suffix and `zh_CN` 约.
- `fr` has a no-break space (stored by lupdate as `&#xa0;`) before the colon in `Recommandé pour ce PC :`.
- `ar`: `{model}` and `{gb}` are wrapped in U+2066 … U+2069 (same convention as `{folder}`, `{old}`,
  `{new}`), so the Latin label with its parentheses and the number keep their order inside RTL text.
  Checked by rendering the banner, the status line and the caption offscreen.
- Banner grammar differs by locale on purpose, same meaning: `es` «al generar el primer resumen se
  descargarán», `hi` «पहला सारांश तैयार करते समय … डाउनलोड होगा», `ar` «عند إنشاء أول ملخص»,
  `ru` «при создании первого саммари будет скачано» (the English "the first summary downloads" is a
  metonym that does not carry over word for word); `fr`/`de`/`pt_BR`/`zh_CN` keep the English structure.

Caveats for a native reviewer `[VERIFY]` (written directly, same status as all earlier passes):

- **Decimal separator is not localized.** `{gb}` is filled by the code as `f"{gb:.1f}"`, so every
  locale shows `4.7`, including `ru`/`de`/`es`/`fr`/`pt_BR`, whose users expect `4,7`. Not fixable in
  the catalog; a code change (locale-aware number formatting) is for `local-ai-app-tech-lead`.
- `ru` «однократная загрузка» vs «разовая загрузка», `hi` «एक बार का डाउनलोड», `ar` «تنزيل لمرة واحدة
  بحجم»: natural-sounding choices, not confirmed by a native speaker.
- `ru` mixes «скачана/скачано» (banner, matching the existing Whisper banner) and «Загрузка»
  (stage title and suffix, matching the existing status text); both are already in the catalog.
- `hi` «इस पीसी» and `ar` «هذا الكمبيوتر» transliterate/borrow "PC"/"computer" the way the Windows UI
  does; a reviewer may prefer a different word.

Layout, measured 2026-11-10 (offscreen, Segoe UI 9 pt + Nirmala UI / Microsoft YaHei UI loaded from
`C:\Windows\Fonts`, real `.qm`, all 9 locales, `MainWindow` at its per-locale minimum width (700 px
in every locale), `SettingsDialog` at its 680 px minimum, both catalog labels: `qwen7b` and
`vikhr1_5b`):

- Task-tab banner: wraps, never clipped (label height equals `heightForWidth` in all 9 locales; 2 lines
  everywhere, 3 lines only in `de` with the long Vikhr label).
- Download status suffix: `status_label` is an `ElidingLabel` (middle). `zh_CN` and `ar` fit whole;
  `en`/`ru`/`hi`/`es`/`pt_BR` lose a few characters of the stage name ("Downloading mode…— one-time
  download of ~4.7 GB"); `fr`/`de` lose more (full text 593 / 616 px in a ~362 / 385 px label, so the
  "0%" stage part is the middle that is cut). Head and tail always survive, the full text is in the
  tooltip, and the elision can land mid-word (`de` "…nmaliger Download"), which is accepted for status lines.
- Summary-model caption (Settings → Summarization): never clipped; the caption column does not
  use the row's free width (a pre-existing property of `_param_row`: the wrapped caption gets only
  its own word-wrap `sizeHint`), so it takes 2 lines in nearly every locale already for
  `Picked automatically for this PC` (100–196 px wide in a 620 px row) and 2–3 lines for
  `Recommended for this PC: {model}` (181–239 px; 3 lines only for `ru` with the Vikhr label).
  Row height 54–86 px. Layout is `local-ai-app-ux-designer`'s call; no widget was changed.

### Security & Updates removal (2026-11-22)

The in-app security check was removed (it is planned as a separate program).
`security_tab.py` left the lupdate file list, which was then
`main.py settings_tab.py task_tab.py params.py` (since 2026-11-23 the list is
`main.py settings_tab.py task_tab.py params.py workers.py glossaries.py
pii_patterns.py speaker_profiles.py`, and since 2026-11-24 also `summary_errors.py`
(9 files), the same as `test_i18n.SOURCE_FILES`; see the last section). `lupdate -no-obsolete`
dropped 41 messages from every catalog (387 -> 348): the whole `SecurityTab`
(31), `FindingCard` (2) and `SecurityDialog` (1) contexts,
`[SettingsTab] Security & Updates…`, and five `TaskTab` messages
(`No warnings`, `%n warning(s)`, `Unknown issue`, the breadcrumb
`Settings → General → Security & Updates…`, and the old forms of the two
messages below). The sections above that describe those strings
(Offline mode, the breadcrumb rule, `Unknown issue`, the
`{security_updates}` quote style) are history.

Two English source strings changed and are `unfinished` in all 9 catalogs
until they are translated (`en` needs its two numerus forms for the first):

- `[TaskTab]` consent retention paragraph (numerus): the network sentence is
  now "Scribby goes online only for model downloads and their integrity checks
  (huggingface.co)." (was "... for model downloads (huggingface.co) and its
  security check."). The rest of the paragraph is unchanged; reuse the
  existing renderings. Draft legal wording, consent version 3.
- `[TaskTab]` HF-token warning: the trailing `See “{security_updates}”.`
  sentence is gone; the warning now ends after `“hf auth login”.` and has no
  placeholder.


**Translated 2026-11-22.** Both strings are now finished in all 8 non-en catalogs; `en`
got its two numerus forms (hour/hours) for the consent paragraph. The HF-token warning is the
previous translation minus the `See “{security_updates}”.` sentence. The consent paragraph is
the previous translation word for word except the network sentence. "integrity checks" is
rendered as: `ru` проверки их целостности, `de` deren Integritätsprüfungen, `es` comprobar su
integridad, `fr` vérifier leur intégrité, `pt_BR` verificar a integridade deles, `zh_CN`
校验其完整性, `hi` उनकी अखंडता जांच, `ar` عمليات التحقق من سلامتها. `[VERIFY]` — native check
of the new network sentence, mainly `hi` (अखंडता) and `ar` (سلامة), and the legal wording as a whole.

### Offline mode, Settings -> General + Task tab (translated 2026-11-22)

Seven strings (commit a373d83 extracted them as `unfinished`): `[SettingsTab]`
`Network` (section header), `Offline mode` (switch label), its caption and its
tooltip; `[TaskTab]` the `Offline` chip and two warning banners (`⛔ Model … the
run will fail`, `⚠ Summary model … no summary will be made`). `en` keeps them
`unfinished` (source text). This section supersedes the history-only "Offline
mode (Security tab)" section for the label wording; it is the same label in
each locale, now on the Settings -> General page.

| Term | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| Network (header) | Сеть | Netzwerk | Red | Réseau | Rede | 网络 | नेटवर्क | الشبكة |
| Offline mode (label) | Офлайн-режим | Offline-Modus | Modo sin conexión | Mode hors ligne | Modo off-line | 离线模式 | ऑफ़लाइन मोड | وضع عدم الاتصال |
| Offline (chip, keep short) | Офлайн | Offline | Sin conexión | Hors ligne | Off-line | 离线 | ऑफ़लाइन | غير متصل |

- The label and the chip reuse the existing "Offline" words (see the history
  section above). The banners say "Offline mode" with the same label as the switch,
  and the path `Settings → General` is built from each locale's on-screen
  `Settings` and `General` strings (`ru` Настройки → Общие, `de` Einstellungen →
  Allgemein, `es` Configuración → General, `fr` Paramètres → Général, `pt_BR`
  Configurações → Geral, `zh_CN` “设置 → 常规”, `hi` सेटिंग्स → सामान्य, `ar` الإعدادات ←
  عام). If any of the three labels changes, change both banners in the same edit.
- "the run will fail" / "no summary will be made" keep their difference in every
  locale: the Whisper banner is an error (⛔), the summary banner only says that no
  summary is made (⚠). "run" uses the catalog word (`запуск`, `Lauf`, `ejecución`,
  `exécution`, `execução`, `运行`, `रन`, `التشغيل`).
- `Hugging Face` stays verbatim. "integrity checks" reuses the renderings from the
  consent paragraph (de Integritätsprüfungen, es comprobaciones de integridad,
  fr vérifications d’intégrité, zh_CN 完整性校验, hi अखंडता जांच, ar التحقق من السلامة).
- `fr` has a no-break space before `:` in the tooltip and writes "environ {mb} Mo"
  where the source has "~". `ar` wraps `{model}`/`{mb}`/`{gb}` in bidi isolates
  (U+2066 … U+2069), as in the existing summary-model banner.
- Register: tooltips follow each locale's existing help texts (`ru` вы, `de` Sie,
  `es` tú, `fr` vous, `ar` masculine imperative); the switch caption is a short
  infinitive/imperative label.
- `[VERIFY]` native-speaker review of all 7 non-`ru` locales, mainly `hi` "ऑनलाइन
  न जाएं", `ar` "وضع عدم الاتصال" / chip "غير متصل", `pt_BR` "off-line" (follows the
  catalog, may differ from current Brazilian usage), `fr` caption "jamais en ligne".

### Live engine failure, Task tab (translated 2026-11-23)

Five `[TaskTab]` strings (commit a2d435b extracted them as `unfinished`): the
dialog title `Can't start live transcription` and its Offline-mode body (the
live model is not downloaded and Offline mode is on), the dialog title/status
line `Live transcription stopped`, and the two bodies `... engine could not be
started ...` / `... engine stopped unexpectedly ...`, each ending "so recording
was stopped". `en` keeps them `unfinished` (source text).

"live transcription" reuses the existing renderings from the Live window section
above (`ru` транскрибация в реальном времени, `de` Live-Transkription, `es`
transcripción en tiempo real, `fr` transcription en temps réel, `pt_BR`
transcrição em tempo real, `zh_CN` 实时转录, `hi` लाइव ट्रांसक्रिप्शन, `ar`
التفريغ النصي الفوري). The offline body mirrors the existing `⛔ Model {model}
isn't downloaded yet, and Offline mode is on` banner in each locale (same
"Offline mode" label, same `Settings → General` path, `fr` "environ {mb} Mo", `ar`
bidi isolates around `{model}`/`{mb}`); it differs only in being a dialog body
(no ⛔, no "the run will fail"). "recording was stopped" reuses the catalog's
verb from "Recording has stopped" (`ru` остановлена, `de` beendet, `es` se
detuvo, `fr` arrêté, `pt_BR` interrompida, `zh_CN` 已停止, `hi` रोक दी गई, `ar`
تم إيقاف).

New term, "engine" (the live-transcription subprocess; no earlier string used
it): `ru` движок, `de` Engine, `es` motor, `fr` moteur, `pt_BR` mecanismo,
`zh_CN` 引擎, `hi` इंजन, `ar` محرّك. Reuse these if another string says "engine".

- `[VERIFY]` native review of the new term "engine", mainly `de` Engine (loanword
  vs. Modul), `pt_BR` mecanismo (vs. motor), `ru` движок (colloquial), `hi` इंजन,
  `ar` محرّك; and the title `Live transcription stopped` as a past-state label
  (`hi` रुक गया, `ar` توقّف, `pt_BR` interrompida).

### Accessibility names: Help, Dark theme (added 2026-11-23)

Two `SettingsTab` strings that are never drawn on screen; a screen reader reads
them. `Help` is the accessible name of every "?" help button (the button's
description is the help text itself), so it is a short noun, not a verb.
`Dark theme` is the accessible name of the Appearance day/night switch; "checked"
means dark, so the name says what the checked state is.

| Term | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| Help | Справка | Hilfe | Ayuda | Aide | Ajuda | 帮助 | सहायता | مساعدة |
| Dark theme | Тёмная тема | Dunkles Design | Tema oscuro | Thème sombre | Tema escuro | 深色主题 | डार्क थीम | السمة الداكنة |

- No earlier string used "help", "dark" or "theme". Only the row label
  `Appearance` existed (`ru` Оформление, `de` Erscheinungsbild, `es` Aspecto, `fr`
  Apparence, `pt_BR` Aparência, `zh_CN` 外观, `hi` दिखावट, `ar` المظهر); the
  switch name does not reuse it, because the screen reader reads the row label
  separately as the switch's description.
- "Help" is the usual software noun in each locale (`ru` Справка, not the verb
  Помощь/Помогите; `de` Hilfe; `zh_CN` 帮助; `hi` सहायता). If a menu or button
  that means "Help" is added later, reuse these.
- `de` "Design" (the Windows/macOS German word for a visual theme), not the
  loanword "Theme". `hi` "डार्क थीम" is the loanword form used by Hindi OS
  settings; `zh_CN` 深色 is the Windows wording (not 暗色/黑暗). `ar` uses
  السمة (theme) to match the source; المظهر الداكن ("dark appearance", the Apple
  wording, closer to the existing row label المظهر) would also be right.
- `[VERIFY]` native-speaker check, mainly `ar` السمة الداكنة vs المظهر الداكن,
  `hi` डार्क थीम vs गहरी थीम, `de` Dunkles Design vs Dunkles Theme.

### Accessibility names: Decrease, Increase (added 2026-11-23)

Two `Stepper` strings (`task_tab.py`) that are never drawn on screen: the
screen-reader names of the "−" and "+" buttons of the speaker-count stepper
(the button's description is the current value). They name the action, so
they are short imperatives/verbs, in the register each catalog already uses for
buttons ("Start", "Change…", "Clear selection"); not nouns like "Decrease"
as a state.

| Term | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| Decrease | Уменьшить | Verringern | Disminuir | Diminuer | Diminuir | 减少 | घटाएं | تقليل |
| Increase | Увеличить | Erhöhen | Aumentar | Augmenter | Aumentar | 增加 | बढ़ाएं | زيادة |

- Register follows the existing button verbs: `ru` infinitive (Запустить), `de`
  infinitive (Starten), `es`/`pt_BR`/`fr` infinitive (Iniciar, Démarrer), `hi`
  polite imperative in -एं (हटाएं, बदलें), `ar` verbal noun (بدء, تغيير, مسح),
  `zh_CN` bare verb. Reuse these pairs for any other "−"/"+" or "less/more"
  control.
- `de` Verringern/Erhöhen and `zh_CN` 减少/增加 are the wording Windows uses for
  spin-button Increase/Decrease; `ar` تقليل/زيادة likewise (verbal nouns, matching
  بدء/تغيير).
- `[VERIFY]` native-speaker check, mainly `hi` घटाएं/बढ़ाएं (vs घटाएँ/बढ़ाएँ
  spelling, the catalog uses the ं form), `ar` تقليل vs إنقاص, `zh_CN` 减少/增加
  vs 减小/增大.

### Transcript window and elapsed/remaining timer (translated 2026-11-23)

Seventeen strings (commit cdb78b9 extracted them as `unfinished`): `[TaskTab]` the
two progress-timer strings, and the `[TranscriptWindow]` context (the window that
opens a finished run's transcript and summary): the view-switch labels
`Transcript` / `Summary`, the search placeholder, the "not available" and "no
lines match" texts, the two window titles, the speaker-filter chip `All`, the
five summary-state texts, and the numerus line counter. `en` keeps the plain
ones `unfinished` (source text) and has its own one/other forms for the counter.
Three of them (`Summary`, `(empty summary)`, `Summary failed: {error}`) are the
same source text as in the `LiveTranscriptionWindow` context and use the same
rendering there, so the two windows never disagree.

| Term | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| Transcript (view label, window title) | Транскрипт | Transkript | Transcripción | Transcription | Transcrição | 转录文本 | ट्रांसक्रिप्ट | التفريغ النصي |
| line (one row of the transcript) | строка | Zeile | línea | ligne | linha | 行 | पंक्ति | سطر |
| All (speaker chip: every speaker) | Все | Alle | Todos | Tous | Todos | 全部 | सभी | الكل |
| Elapsed | Прошло | Verstrichen | Transcurrido | Écoulé | Decorrido | 已用时间 | बीता हुआ समय | الوقت المنقضي |
| Remaining (approx.) | Осталось (прибл.) | Verbleibend (ca.) | Restante (aprox.) | Restant (env.) | Restante (aprox.) | 预计剩余 | शेष (लगभग) | المتبقي (تقريبًا) |
| Log (panel name, as on screen) | Журнал | Protokoll | Registro | Journal | Registro | 日志 | लॉग | السجلّ |

Decisions and reuse:

- "Transcript" reuses each locale's existing noun (see "Redaction status/errors,
  queue, re-run warning"). `es`/`fr`/`pt_BR`/`ar` use one word for both
  "transcript" and "transcription", as the rest of those catalogs already do.
  The `Transcript`/`Summary` pair is the same view switch as `Live`'s, so
  `Summary` is the Live window's word (`ru` Саммари, `de` Zusammenfassung, `es`
  Resumen, `fr` Résumé, `pt_BR` Resumo, `zh_CN` 摘要, `hi` सारांश, `ar` الملخص).
- "line" is new (no earlier string counted transcript lines). It is a row of the
  transcript, not a text line in a file, in every locale.
- **Timer.** The old plain string was `Elapsed: 0:00`; each locale keeps its
  earlier word (`Прошло`, `Verstrichen`, ...) and the new "with an estimate"
  string joins the two halves with the source's `   |   ` (three spaces each
  side, unchanged in every locale; for `ar` the logical order is kept and the
  display mirrors by itself). "approx." is the locale's usual abbreviation
  (`прибл.`, `ca.`, `aprox.`, `env.`) or, where the language has no common
  abbreviation (`zh_CN` 预计剩余 "estimated remaining", `hi` लगभग, `ar` تقريبًا),
  the word itself. `fr` has a no-break space before each colon.
- **`{setting}` is the translated `Generate summary` of Settings** (`ru`
  Генерировать саммари, `de` Zusammenfassung erstellen, `es` Generar resumen, `fr`
  Générer un résumé, `pt_BR` Gerar resumo, `zh_CN` 生成摘要, `hi` सारांश तैयार करें,
  `ar` توليد ملخص), so the sentence names the switch exactly as the user sees it.
  The quote marks around it follow each locale's existing convention: `ru` «…»,
  `de` „…“, `fr` « … » (no-break spaces), `zh_CN`/`hi` “…”, `es`/`pt_BR`/`ar`
  straight "…". "Settings" inside the sentence is the locale's `Settings` word
  (lowercase in `ru`/`fr`: "в настройках", "dans les paramètres").
- **Percent sign.** The text carries `{percent}%`. Every other progress string in
  the catalog writes `42%` with no space in every locale, and this one follows
  that, except `fr`, which has a no-break space (`42 %`, correct French).
  `de` (DIN 5008), `es` and `ru` formally prefer a space too; they were kept
  unspaced for consistency with the neighbouring strings. `[VERIFY]` — change
  all progress strings together if a native reviewer wants the space.
- **Line counter, `Showing {shown} of %n line(s)`.** `%n` is the TOTAL, so the
  noun agrees with the total, not with `{shown}`:

| Locale | Forms (Qt numerus order) |
|---|---|
| en | Showing {shown} of %n line / %n lines |
| ru | Показано {shown} из %n строки / %n строк / %n строк (one 1, 21...; few 2-4; many 5-20, 0) |
| de | {shown} von %n Zeile angezeigt / {shown} von %n Zeilen angezeigt |
| es | Mostrando {shown} de %n línea / %n líneas |
| fr | Affichage de {shown} sur %n ligne / %n lignes (Qt treats 0 as singular) |
| pt_BR | Mostrando {shown} de %n linha / %n linhas (Qt treats 0 as singular) |
| zh_CN | 显示 {shown} 行，共 %n 行 (one form) |
| hi | दिखाई गई पंक्तियां: {shown} / %n (same text in both forms) |
| ar | zero عرض {shown} من أصل %n سطر / one سطر واحد / two سطرين / few %n أسطر / many %n سطرًا / other %n سطر |

  `hi` is a verbless "label: shown / total" on purpose: a Hindi sentence needs the
  noun and the verb to agree with `{shown}` (1 vs more), which the catalog cannot
  do, because `%n` selects the form by the total. This is the same workaround
  the old match counter used. `ar` omits the digit in the one/two forms (as the
  hours messages do) and uses the accusative singular after 11-99.
  `[VERIFY]` native review of the `ar` agreement and of `hi`.
- **File names stay verbatim:** `_result.json` and `.srt` in the "not available"
  text. `ar` puts an LRM (U+200E) before each so the leading `_` and `.` stay
  attached to the Latin name (same fix as for `_speakers.json`). The window
  titles keep `{title_hint}` (the output file name) verbatim; `ar` has no bidi
  isolates around it, since a title bar is not a label and an isolate character
  may show as a box there. `[VERIFY]` in the running app.
- "Log panel" is the name of the Task tab's Log card (`Журнал` etc.). `ru` writes
  «панели «Журнал»» with quotes because the bare noun does not read as a name;
  the other locales write the word unquoted ("panel Registro", "panneau
  Journal"), and `de` quotes it („Protokoll“).
- Register: `ru` impersonal/infinitive-style, `de` Sie, `es` tú ("Consulta",
  "Activa"), `fr` vous, `pt_BR` neutral imperative ("Consulte", "Ative"), `ar`
  masculine imperative, `hi` आप-form.
- `[VERIFY]` native-speaker review of all 7 non-`ru` locales (written directly).
  Points to check: `hi` "(मॉडल को डाउनलोड और लोड करना होता है)", `ar` "تنزيل النموذج
  ثم تحميله في الذاكرة", `zh_CN` 预计剩余 (estimate vs. "approx."), `de` "Lauf"
  for "run" (existing catalog word), and `ru` "(скачивание и загрузка модели)".

### Remaining hard-coded strings: chips, drop-zone subtitle, dialog errors (translated 2026-11-23)

Twenty-four strings (commit 94925fa extracted them as `unfinished`; `en` keeps them
`unfinished`, source text): `[TaskTab]` three settings chips, `[DropZone]` the audio
subtitle pieces, `[Glossaries]` / `[PIIPatterns]` / `[SpeakerProfiles]` validation and
"no longer exists" errors, `[SettingsTab]` the two scan-error pieces, and the
`[SummarizeWorker]` / `[RedactionWorker]` error texts. The **lupdate file list** is now
the 9 files of `test_i18n.SOURCE_FILES`: `main.py settings_tab.py task_tab.py
params.py workers.py glossaries.py pii_patterns.py speaker_profiles.py
summary_errors.py` (the earlier 4-file list does not cover the new `tr()` calls in the
last four files; `summary_errors.py` joined on 2026-11-24, see the last section; this
section was written when the list had 8 files).

| Term | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| no VAD (chip; `VAD` itself stays verbatim) | без VAD | ohne VAD | sin VAD | sans VAD | sem VAD | 无 VAD | बिना VAD | بدون VAD |
| beam {size} (chip) | луч {size} | Beam {size} | haz {size} | faisceau {size} | feixe {size} | 束宽 {size} | बीम {size} | حزمة {size} |
| Translate → EN (chip) | Перевод → EN | Übersetzen → EN | Traducir → EN | Traduire → EN | Traduzir → EN | 翻译 → EN | अनुवाद → EN | ترجمة ← EN |
| mono | моно | Mono | mono | mono | mono | 单声道 | मोनो | أحادي |
| stereo | стерео | Stereo | estéreo | stéréo | estéreo | 立体声 | स्टीरियो | ستيريو |
| {count}ch (3+ channels, compact) | {count} кан. | {count} Kanäle | {count} canales | {count} canaux | {count} canais | {count}声道 | {count} चैनल | {count}ch |
| kHz (inside the subtitle) | кГц | kHz | kHz | kHz | kHz | kHz | kHz | كيلوهرتز |
| exit code | код завершения | Exitcode | código de salida | code de sortie | código de saída | 退出代码 | एग्ज़िट कोड | رمز الخروج |
| empty output (after "Error: ") | пустой вывод | leere Ausgabe | salida vacía | sortie vide | saída vazia | 输出为空 | खाली आउटपुट | لا يوجد ناتج |

Decisions and reuse:

- **Chips.** `beam` reuses each locale's catalog noun for "beam size" (`ru` луч from
  "ширина луча", `es` haz, `fr` faisceau, `pt_BR` feixe, `zh_CN` 束宽, `ar` الحزمة;
  `de`/`hi` keep the loanword as in "Beam-Größe"/"बीम साइज़"). `Translate → EN`
  follows the Settings switch "Translate to English" (`de`/`es`/`fr`/`pt_BR`
  infinitive, `ru`/`hi`/`ar` noun, as those switches' own labels read).
  **`ar` uses `←` instead of `→`**, the same convention as the existing
  `الإعدادات ← عام` paths: in an RTL line the glyph must point from the first item
  (right) toward `EN` (left); `→` would point backwards.
- **Drop-zone subtitle** `{khz} kHz · {channels} · {duration}`. The " · " separators
  are kept in every locale. `ru` writes `кГц` (the catalog already writes ГБ/МБ), `ar`
  writes `كيلوهرتز` (like `غيغابايت`); the other locales keep `kHz`. Because the unit
  is Arabic in `ar`, the digits and the unit need no bidi isolate; the logical
  order (sample rate, channels, duration) displays right to left, first item on the
  right, which is the natural reading order. A Latin unit after a number in an RTL
  line would flip to "kHz 48", so do NOT change the `ar` unit back to `kHz` without
  adding `U+2066 ... U+2069` around `{khz} kHz`. Channel count: `ru` abbreviates
  (`кан.`, no case agreement needed); `de`/`es`/`fr`/`pt_BR` use the plural noun,
  which is always right for 3+; `ar` keeps `{count}ch`, because Arabic number
  agreement (3-10 plural, 11-99 singular) cannot be expressed without a numerus form.
- **Validation errors** reuse the labels on the dialog the user is looking at:
  `Name and terms` = the preset dialog's `Name`/`Terms`, `Label and pattern` = the
  PII dialog's `Label`/`Pattern`, `Name` = the voice-profile rename dialog's `Name`
  (`ru` `Название` in all three, even for a person's name, so the message matches the
  field). The three "can't be empty" messages share one wording per locale
  (`ru` "не могут быть пустыми / не может быть пустым", `de` "dürfen / darf nicht
  leer sein", `es` "no pueden / puede estar vacíos / vacío", `fr` "ne peuvent / peut
  pas être vides / vide", `pt_BR` "não podem / pode estar vazios / vazio", `zh_CN`
  "不能为空", `hi` "खाली नहीं हो सकते / सकता", `ar` "يجب ملء حقل(ي) ...", an Arabic "must
  fill in the field(s)", because "X and Y cannot be empty" needs mixed-gender dual
  agreement).
- **"already exists" / "no longer exists"** use one pattern per noun: `ru` "X с
  названием/меткой «...» уже существует" / "X «...» больше не существует", `de`
  "Ein X mit dem Namen/der Bezeichnung „...“ existiert bereits" / "Das X „...“ existiert
  nicht mehr", `es` "Ya existe un X llamado/con la etiqueta «...»" / "El X «...» ya no
  existe", `fr` "Un X nommé/libellé « ... » existe déjà" / "Le X « ... » n’existe plus",
  `pt_BR` "Já existe um X chamado/com o rótulo "..."" / "O X "..." não existe mais".
  The noun is the catalog's: preset (`ru` пресет, `de` Preset, `es` preset, `fr`
  préréglage, `pt_BR` predefinição, `zh_CN` 预设, `hi` प्रीसेट, `ar` قالب), pattern
  (`ru` паттерн, `de` Muster, `es` patrón, `fr` motif, `pt_BR` padrão, `zh_CN` 模式, `hi`
  पैटर्न, `ar` نمط), profile (`ru` профиль, `de` Profil, `es` perfil, `fr` profil,
  `pt_BR` perfil, `zh_CN` 档案, `hi` प्रोफ़ाइल, `ar` ملف تعريف). The source says
  "preset"/"pattern"/"profile" without "terminology"/"PII"/"voice", so the
  translations do too.
- **Quotes** follow each locale's established style (`ru`/`es` «...», `de` „...“, `fr`
  « ... » with no-break spaces U+00A0 inside the quotes, `zh_CN`/`hi` “...”, `pt_BR`/`ar`
  "..."). **French typography rule (whole `scribby_fr.ts`, 2026-11-24):** every
  translation uses a no-break space U+00A0 (not U+202F) before `:` `;` `?` `!` and inside
  « … », stored by lupdate as `&#xa0;`. The older entries were normalised in one scripted,
  whitespace-only pass (56 ordinary spaces replaced). A new or edited `fr` string must
  follow the same rule; no-break space is NOT applied to a time (`0:00`), a URL, a Windows
  path, a `{name:.0f}` format spec or a `%n`/`%1` placeholder. The `%` sign is the one
  exception that is not catalog-wide: only the `Generating summary… {percent}%` string has
  `42 %` (no-break space), while the three other fr strings ending in `{…:.0f}%` keep `42%`
  like every other locale. Decide that separately if a catalog-wide `%` rule is wanted.
- **Error text with a placeholder** (`{error}`, Python or OS English text). `ar` wraps
  `{error}` in `U+2066 ... U+2069` so trailing punctuation of the English text stays
  attached to it in an RTL line. `fr` has a no-break space before `:`.
- **`Error: {error}` + `empty output` / `Failed to run: {error}`** read, in each
  locale, as: `ru` "Ошибка: пустой вывод" / "Ошибка: Не удалось запустить: ...",
  `de` "Fehler: leere Ausgabe" / "Fehler: Ausführung fehlgeschlagen: ...", `es` "Error:
  salida vacía" / "Error: No se pudo ejecutar: ...", `fr` "Erreur : sortie vide" /
  "Erreur : Échec de l’exécution : ...", `pt_BR` "Erro: saída vazia" / "Erro: Falha ao
  executar: ...", `zh_CN` "错误：输出为空" / "错误：运行失败：...", `hi` "त्रुटि: खाली
  आउटपुट" / "त्रुटि: चलाना विफल रहा: ...", `ar` "خطأ: لا يوجد ناتج" / "خطأ: تعذّر
  التشغيل: ...". `empty output` is lower case on purpose (it is a fragment after the
  colon); `Failed to run` keeps the source's capital letter.
- **Redaction/summary/exit code.** "redaction" = the catalog word (`ru` маскирование, `de`
  Schwärzen, `es` ocultación de datos, `fr` masquage, `pt_BR` mascaramento, `zh_CN`
  脱敏, `hi` रिडैक्शन, `ar` التنقيح); "summarization" reuses the summary words
  (`саммари`, `Zusammenfassung`, `resumen`, `résumé`, `resumo`, `摘要`, `सारांश`,
  `ملخص`). "exit code" is a new term (table above); it is lower case because it
  appears after `Export failed: `.
- **`(x+)+`** is kept verbatim in every locale, in the locale's quote marks; `ar` wraps
  it in `U+2066 ... U+2069` so the parentheses and plus signs stay in order. "Quantifier"
  is `ru` квантификатор, `de` Quantifizierer, `es` cuantificador, `fr` quantificateur,
  `pt_BR` quantificador, `zh_CN` 量词, `hi` क्वांटिफ़ायर, `ar` مُكمِّم; "group" is
  `ru`/`es`/`fr`/`pt_BR` the plain noun, `de` Gruppe, `zh_CN` 分组, `hi` ग्रुप, `ar`
  مجموعة. Reuse these if another regex message appears.
- `[VERIFY]` native-speaker review of all 7 non-`ru` locales (written directly), and of
  `ru` where noted. Points to check: `ar` mono/stereo (`أحادي`/`ستيريو`), the `{count}ch`
  kept Latin in `ar`, `كيلوهرتز`, `مُكمِّم`, the "must fill in the field" wording, and
  `بدون VAD` / `حزمة {size}` (short chips next to Latin names); `hi` chip wording
  (`बिना VAD`, `बीम {size}`), `क्वांटिफ़ायर`/`ग्रुप` and `एग्ज़िट कोड`; `ru` `луч {size}` (a
  bare noun chip; keeping `beam {size}` may read better to Whisper users),
  `Перевод → EN` and `{count} кан.`; `de` `Beam {size}` and `Exitcode`; `zh_CN` `档案`
  reuse and `量词`; `fr`/`es`/`pt_BR` `faisceau`/`haz`/`feixe` as bare chip nouns;
  `pt_BR` `predefinição` vs `preset` for the new messages.

### Summarization error messages (translated 2026-11-24)

Twenty-one messages in the new `[SummarizeErrors]` context (`gui_pyside\summary_errors.py`,
commit 5de9a43 extracted them as `unfinished`; `summarize.py`'s `SummarizationError`/`TemplateError`
carry a `code` plus `params`, and the GUI turns them into text at display time, so the reason
follows a language switch). **The lupdate file list is now the 9 files of
`test_i18n.SOURCE_FILES`** (`summary_errors.py` is the ninth); `en` finished only the three `%n`
messages, the other 18 stay `unfinished` (source text). Three are numerus: the two byte-size
messages and the context-window message. The count is the SIZE (`%n`), `{limit}` is a separate
placeholder, so the plural agrees with the size only.

| Term | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| byte | байт | Byte | byte | octet | byte | 字节 | बाइट | بايت |
| (LLM) token | токен | Token | token | jeton | token | token (Latin) | टोकन | رمز |
| context window | контекстное окно | Kontextfenster | ventana de contexto | fenêtre de contexte | janela de contexto | 上下文窗口 | संदर्भ विंडो | نافذة السياق |
| Hugging Face cache | кэш Hugging Face | Hugging-Face-Cache | caché de Hugging Face | cache de Hugging Face | cache do Hugging Face | Hugging Face 缓存 | Hugging Face कैश | ذاكرة التخزين المؤقت لـ Hugging Face |
| SHA256 checksum | контрольная сумма SHA256 | SHA256-Prüfsumme | suma de comprobación SHA256 | SHA256 | SHA256 | SHA256 | SHA256 | قيمة SHA256 |
| expected / actual (hash lines) | ожидалось / получено | erwartet / tatsächlich | esperado / obtenido | attendu / obtenu | esperado / obtido | 预期 / 实际 | अपेक्षित / वास्तविक | المتوقع / الفعلي |
| summary runtime (llama.cpp) | среда выполнения саммари | Laufzeitumgebung für Zusammenfassungen | entorno de ejecución de resúmenes | environnement d’exécution des résumés | runtime de resumo | 摘要运行时 | सारांश रनटाइम | بيئة تشغيل الملخص |
| limit (size limit) | предел | Obergrenze | límite | limite | limite | 上限 | सीमा | الحد |

Reuse and decisions:

- **Existing terms reused, not re-decided:** summary template / summary model / terminology preset
  / transcript / GPU memory / Offline mode / `Settings → General` come straight from the
  catalog (see the sections above): `ru` шаблон саммари / модель для саммари / пресет терминологии
  / транскрипт / память GPU / офлайн-режим; `de` Zusammenfassungsvorlage / Zusammenfassungsmodell
  / Terminologie-Preset / Transkript / GPU-Speicher / Offline-Modus; `es` plantilla de resumen /
  modelo de resumen / preset de terminología / transcripción / memoria de GPU / modo sin conexión;
  `fr` gabarit de résumé / modèle de résumé / préréglage de terminologie / transcription / mémoire
  GPU / mode hors ligne; `pt_BR` template de resumo / modelo de resumo / predefinição de terminologia
  / transcrição / memória de GPU / modo off-line; `zh_CN` 摘要模板 / 摘要模型 / 术语预设 / 转录文本 /
  GPU 显存 / 离线模式; `hi` सारांश टेम्पलेट / सारांश मॉडल / शब्दावली प्रीसेट / ट्रांसक्रिप्ट /
  GPU मेमोरी / ऑफ़लाइन मोड; `ar` قالب الملخص / نموذج الملخص / قالب المصطلحات / التفريغ النصي /
  ذاكرة وحدة معالجة الرسومات / وضع عدم الاتصال.
- **`Settings -> General` in the source is `Settings → General` in the translations** (the arrow
  `→`, `ar` `←`), built from each locale's on-screen words, exactly as in the other Offline-mode
  banners. The Offline-mode sentence is the existing banner wording plus "so no summary was made"
  and "you can turn Offline mode back on afterwards". `{gb}` goes through `i18n.format_decimal`
  (`4,7` in `ru`/`es`/`fr`/`pt_BR`/`de`, `4.7` elsewhere); the unit follows the banners (`ГБ`, `Go`
  with "environ", `约 … GB`, `غيغابايت`, `GB`).
- **Plural forms.** Source `%n byte(s)` / `%n-token`:

| Locale | Byte messages (Qt numerus order) | Token message |
|---|---|---|
| en | %n byte / %n bytes | %n-token in both forms ("1-token", "4096-token") |
| ru | "занимает %n байт / %n байта / %n байт" (one 1, 21, ...; few 2-4, 22-24; many 0, 5-20) | "размером в %n токен / %n токена / %n токенов" |
| ar | zero %n بايت / one بايتًا واحدًا / two بايتين / few (3-10) %n بايتات / many (11-99) %n بايتًا / other %n بايت, after "يبلغ حجم ... " | after "التي تبلغ": %n رمز / رمزًا واحدًا / رمزين / %n رموز / %n رمزًا / %n رمز |
| hi | "%n बाइट" in both forms (the noun does not change) | "%n टोकन" in both forms |
| zh_CN | one form: "%n 字节" | one form: "%n 个 token" |
| de | "%n Byte" in both forms (Byte is invariable) | "%n Token" in both forms |
| es, pt_BR | byte / bytes | token / tokens |
| fr | octet / octets (Qt puts 0 in the singular, correct French) | jeton / jetons |

- **`{limit}` is a plain whole number and never agrees with a noun.** To avoid a fixed noun form
  that is wrong for other values, the limit is written either with an invariable noun (`de` "{limit}
  Byte", `hi` "{limit} बाइट", `zh_CN` "{limit} 字节") or as a label (`ru` "в байтах: {limit}", `es`
  "límite en bytes: {limit}", `fr` "limite en octets : {limit}", `pt_BR` "limite em bytes: {limit}",
  `ar` "الحد بالبايت: {limit}").
- **The four-line hash message** keeps its layout: sentence, `  expected: ...`, `  actual:   ...`,
  explanation. The labels are translated and padded with spaces to the same number of characters so
  the two values start in the same column (`ru` "ожидалось:" / "получено: ", `de` "erwartet:" padded to the width of "tatsächlich:",
  `fr` "attendu :" / "obtenu : " with a no-break space, `zh_CN` "预期：" / "实际："). `ar` wraps each hash in
  bidi isolates and the labels are Arabic; with a proportional font the alignment is only
  approximate, as it already is in English. The command `hf cache delete` (in backticks) stays
  verbatim in every locale (`ar` isolates it).
- **`cuda_runtime_missing`:** `cublas64_13.dll`, `cublasLt64_13.dll`, `setup.ps1`, `CUDA 13`,
  `NVIDIA CUDA Toolkit 13.x` and `{command}` are verbatim. `ar` puts each of these Latin tokens in
  its own `U+2066 ... U+2069` pair, so the dots, digits and underscores keep their order.
- **`model_load_failed`:** the source means "neither on the GPU nor on the CPU"; `ru`/`de`/`es`/`fr`/
  `pt_BR`/`hi`/`ar` say so (`ни ... ни`, `weder ... noch`, `ni ... ni`, `nem ... nem`, `न तो ... और न ही`,
  `لا ... ولا`); `zh_CN` "无法在 GPU 或 CPU 上加载" reads the same way in Chinese.
- **`generation_failed`** is not rendered like `Summary failed:` (the window's own prefix, `Не удалось
  сгенерировать саммари: ...`), so the two never echo each other: `ru` "Ошибка при генерации
  саммари", `de` "Fehler beim Erstellen der Zusammenfassung", `es` "Error al generar el resumen", `fr`
  "Erreur lors de la génération du résumé", `pt_BR` "Erro ao gerar o resumo", `zh_CN` 生成摘要时出错,
  `hi` सारांश तैयार करने में त्रुटि, `ar` حدث خطأ أثناء توليد الملخص.
- **Dashes:** the ASCII ` -- ` of the source is an em dash with spaces in `ru`/`de`/`es`/`fr`/`pt_BR`/
  `hi`/`ar` (as the catalog already writes it) and `——` in `zh_CN`. "(section headings + brief
  notes)" is "and": `ru` заголовки разделов и краткие пояснения, `de` Abschnittsüberschriften und
  kurze Hinweise, `es` títulos de sección y notas cortas, `fr` titres de section et brèves notes,
  `pt_BR` títulos de seção e breves anotações, `zh_CN` 章节标题和简要备注, `hi` अनुभागों के शीर्षक और
  संक्षिप्त टिप्पणियां, `ar` عناوين الأقسام وملاحظات موجزة.
- **Quotes** around `{template}`/`{name}`/`{path}`/`{model}`/`{key}`/`{filename}` follow the rule in
  "Remaining hard-coded strings" (`ru`/`es` «…», `de` „…“, `fr` « … » with U+00A0, `zh_CN`/`hi` “…”,
  `pt_BR`/`ar` "…"). `ru` `template_file_empty` ("Файл «x» пуст") and `ar` `template_file_empty` /
  `template_file_too_large` ("الملف") name the noun, because a bare quoted name at the start of the
  sentence reads oddly; the meaning is the same.
- **`fr`** follows the whole-catalog typography rule (U+00A0, stored as `&#xa0;`, before `:` and
  inside « »); the two-space gap after `obtenu :` is ordinary spaces for alignment.
- **`ar` bidi policy for this context.** `{error}` (English OS/library text) is wrapped in
  `U+2066 ... U+2069` (LRI/PDI), as in the newest `ar` strings (`Failed to run: {error}`,
  `Unexpected error during summarization: {error}`), so trailing punctuation stays attached to it.
  The same pair wraps the technical placeholders `{path}`, `{command}`, `{model}`, `{repo}`,
  `{filename}`, `{expected}`, `{actual}`, `{gb}`, `llama.cpp` and `.md`. **New in this pass:**
  the user-chosen names `{template}`, `{name}` and `{key}` use FSI `U+2068 ... U+2069` instead, since
  a template or file name may be Arabic as well as Latin (LRI would force an Arabic name into
  left-to-right order). Numbers (`{limit}`, `%n`) are not wrapped.
- **How it was checked.** `summary_errors.summary_error_text()` falls back to the English text
  silently when a translation's placeholders do not fit, so a typo would hide. Every one of the 21
  codes was rendered with realistic params in each of the 8 locales and compared with the
  English `str(exc)`: none fell back, none kept a `{...}` or `%n`, and the three plural messages
  were probed for n = 0, 1, 2, 3, 5, 11, 21, 24, 100, 4096, 8192 in every locale.

`[VERIFY]` native-speaker review, all 8 locales (written directly, same status as the earlier
passes). Points to check:

- **Byte-size plurals in `ru`/`ar`/`hi`:** `ru` "занимает 2 байта / 5 байт / 21 байт" after the verb
  (nominative = accusative for this noun; read as correct, not native-reviewed); `ar` the whole
  agreement chain "يبلغ حجم ... X" (accusative singular after 11-99, genitive plural بايتات for
  3-10, dual بايتين, "بايتًا واحدًا"), and whether بايتات is preferred over an invariable بايت;
  `hi` an invariable "बाइट" in both forms.
- **Token plurals:** `ru` "размером в %n токен/токена/токенов"; `ar` "التي تبلغ ... رمزًا" and the
  word رمز for "token" (the catalog also uses رمز for an access token and for a code, e.g.
  "رمز Hugging Face", "الرمز {code}"); `fr` jeton vs. token; `zh_CN` keeping "token" Latin vs. 词元;
  `hi` टोकन, "संदर्भ विंडो" for "context window".
- **`ar` `cuda_runtime_missing`:** the whole sentence (word order around the isolates, "الملفان
  ... و...", the em dash before "ثم أعد تشغيل Scribby") and how it renders in the real label; the
  isolates may show as boxes with a font that lacks them; check in the running app.
- **`ar` hash lines** (Arabic labels, LRI around each 64-character value) and FSI around names
  (see the bidi policy above).
- `ru` "саммари не из чего составлять" (`transcript_empty`), "среда выполнения саммари";
  `de` "Obergrenze" (limit); `pt_BR` "runtime de resumo" and "template" (follows the catalog);
  `hi` "अंतर्निहित" for built-in, "दूषित" for corrupted, "रनटाइम"; `es` «…» here but straight
  "…" in the older `TranscriptWindow` message (both exist in the catalog; this context follows
  the quote rule above); `fr` "gabarit de résumé" / "préréglage" reuse.

### First-run / Hugging Face access dialog terms (recorded 2026-11-25)

Terms coined while translating the first-run / Hugging Face access dialog (context
`HfAccessDialog`, plus the `TaskTab` strings that point to it). This section documents what the
catalogs already contain; it changes no translation. Each rendering below was copied from
`scribby_<locale>.ts`.

**Kept verbatim (Latin, in every locale).** The Hugging Face site is English-only, so the labels a
user has to find there stay as written on the site:

- `New token` and `Read` (the token role). `New token` is quoted in the locale's own quote marks,
  `Read` is not (`ru` «New token», `de` „New token“, `es`/`pt_BR`/`ar` "New token", `fr` « New token »,
  `zh_CN` “New token”, `hi` “New token”). The source comment tells translators not to translate
  `Read`.
- `gated` is kept verbatim in quotes the first time it is explained, followed by a gloss in
  parentheses. Later mentions (fine-grained token sentence) use the bare word `gated` after the
  localized phrase. `fine-grained` is also kept as written; where the catalog adds a gloss it is
  `ru` с детальными правами, `fr` à granularité fine, `zh_CN` 细粒度令牌, `ar` الرمز الدقيق الصلاحيات
  (`de`, `es`, `pt_BR`, `hi` keep it unglossed).

| English term | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| speaker identification (the feature that tells who spoke; distinct from `Voice identification` = voice profiles and `Recognize speakers across recordings`) | определение говорящих | Sprecherzuordnung | identificación de hablantes | identification des intervenants | identificação de falantes | 说话人识别 | बोलने वालों की पहचान | تحديد المتحدثين |
| speaker model (the pyannote model it downloads) | модель для определения говорящих | Sprechermodell | modelo de hablantes | modèle d’identification des intervenants | modelo de falantes | 说话人模型 | बोलने वालों की पहचान के मॉडल | نموذج المتحدثين |
| Hugging Face token file (the file `hf auth login` writes) | файл токена Hugging Face | Hugging-Face-Tokendatei | archivo de token de Hugging Face | fichier de jeton Hugging Face | arquivo de token do Hugging Face | Hugging Face 令牌文件 | Hugging Face टोकन फ़ाइल | ملف رمز Hugging Face |
| gloss after "gated" | с ограниченным доступом | zugangsbeschränkt | de acceso restringido | à accès restreint | de acesso restrito | 受限访问 | सीमित पहुंच वाला | مقيَّد الوصول |
| step state: Done | Выполнено | Erledigt | Hecho | Fait | Concluído | 已完成 | हो गया | تم |
| step state: To do | Нужно сделать | Offen | Pendiente | À faire | A fazer | 待完成 | करना बाकी | مطلوب |
| step state: Not checked | Не проверено | Nicht geprüft | Sin comprobar | Non vérifié | Não verificado | 未检查 | जांचा नहीं गया | لم يُتحقَّق منه |
| button/label `Done` (for comparison, not the step state) | Готово | Fertig | Listo | Terminé | Concluído | 完成 | हो गया | اكتمل |

Notes:

- **Why "speaker identification" is its own row.** The three nearby features are different things
  and must not share a word by accident: `Voice identification` (matching a voice to a saved
  profile, `ru` Идентификация голоса, `de` Stimmerkennung), `Recognize speakers across recordings`
  (existing label), and "speaker identification" (the diarization feature set up by this dialog).
  `ru` "определение говорящих" and `ar` "تحديد المتحدثين" deliberately avoid the stem used for voice
  identification.
- **`de` Sprecherzuordnung** ("assignment") is the weakest rendering; it reads as "attributing
  speech to speakers" but is not a standard term. `[VERIFY]` native review.
- **Status words are statuses, not the `Done` button.** The step list shows a state per step
  (`Done` / `To do` / `Not checked`), read aloud by screen readers in
  `Step {n} of {total}, {title}, {state}`. They are translated as states ("completed / pending /
  not verified"), so `ru` uses Выполнено (state) but Готово (button), `de` Erledigt vs. Fertig, `ar` تم
  vs. اكتمل, `zh_CN` 已完成 vs. 完成, `es` Hecho vs. Listo, `fr` Fait vs. Terminé, `pt_BR` and `hi`
  reuse one word for both. Do not unify the two groups.
- **`ar` token vs. code.** `رمز` means "token" in the catalog (`رمز Hugging Face`, `ملف رمز Hugging
  Face`). The HTTP status code in `Hugging Face answered with an unexpected error (code {code})` is
  `رمز الخطأ`, never a bare `رمز`, so it cannot be read as the token. Existing older strings
  (`Stopped (code {code})`, `Stopped with an error (code {code})`) still use `الرمز {code}`; they
  sit next to "تم الإيقاف"/"توقّف مع خطأ", which gives enough context, but a native reviewer may
  prefer `رمز الخطأ` there too (see the `[VERIFY]` note on the token/code overlap in the
  summarization-errors section).
  Update 2026-11-25: both strings now use `رمز الخطأ {code}` (aligned with the rule above; the "still use" sentence is historical).
- **`fr` jeton** (not "token") for an access token, consistent with the rest of the catalog.
- **Step 4C (environment variable).** The step tells the user which Windows UI labels to click:
  "Start", "Edit environment variables for your account", "User variables", "New". Those labels are
  rendered per locale as a best guess of the Windows UI language (`ru` «Пуск» / «Изменение переменных
  среды текущего пользователя» / «Переменные среды пользователя» / «Создать»; `de` „Start“ / „Umgebungsvariablen
  für dieses Konto bearbeiten“ / „Benutzervariablen“ / „Neu“; `es` Inicio / "Editar las
  variables de entorno de esta cuenta" / "Variables de usuario" / "Nueva"; `fr` Démarrer / « Modifier les
  variables d’environnement pour votre compte » / « Variables utilisateur » / « Nouvelle »; `pt_BR`
  Iniciar / "Editar as variáveis de ambiente para sua conta" / "Variáveis de usuário" / "Novo";
  `zh_CN` 开始 / 编辑账户的环境变量 / 用户变量 / 新建; `ar` ابدأ / تحرير متغيرات البيئة لحسابك / متغيرات
  المستخدم / جديد). `hi` keeps the English Windows labels (Start, Edit environment variables for your
  account, User variables, New), on the assumption that the Windows UI is in English for these users. These labels
  are exact only when the user's Windows display language matches the locale; with another Windows
  language the user will see different words. `[VERIFY]` each against a real Windows install in that
  language.

`[VERIFY]` native-speaker review is pending for all 8 locales (written without a native reviewer);
`hi` and `ar` need it most (टोकन/رمز, the gloss phrases for "gated", the Windows labels in step 4C,
and bidi rendering of the Latin terms in `ar`).

### Update check: Settings -> General -> Updates + notice bar (translated 2026-12-12)

17 new strings (`[SettingsTab]` Updates block, `[UpdateNoticeBar]`) plus the changed Offline-mode
tooltip (now names GitHub and the update check). `en` keeps them `unfinished` (source text).

| Term | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| Updates (header) | Обновления | Updates | Actualizaciones | Mises à jour | Atualizações | 更新 | अपडेट | التحديثات |
| Check for updates (button) | Проверить обновления | Nach Updates suchen | Buscar actualizaciones | Rechercher des mises à jour | Verificar atualizações | 检查更新 | अपडेट जांचें | التحقق من وجود تحديثات |
| release (GitHub release) | релиз | Release | versión | version | versão | 发布 | रिलीज़ | إصدار |
| version | версия | Version | versión | version | versão | 版本 | वर्शन | إصدار |
| Open release page | Открыть страницу релиза | Release-Seite öffnen | Abrir la página de la versión | Ouvrir la page de la version | Abrir página da versão | 打开发布页面 | रिलीज़ पेज खोलें | فتح صفحة الإصدار |

- `Open release page` is identical in `SettingsTab` and `UpdateNoticeBar`; change both together.
- "release" vs "version": `ru`/`de`/`hi` keep a separate loanword for a GitHub release (релиз,
  Release, रिलीज़); `es`/`fr`/`pt_BR`/`ar` use their "version" word for both, as GitHub's own
  localized docs mostly do. `zh_CN` 发布 (verb/noun "publish"), 版本 for "version".
- "Offline mode" mid-sentence reuses the label of the switch (`ru` офлайн-режим, `de` Offline-Modus,
  `es` modo sin conexión, `fr` mode hors ligne, `pt_BR` modo off-line, `zh_CN` 离线模式, `hi` ऑफ़लाइन
  मोड, `ar` وضع عدم الاتصال).
- The privacy caption must stay literally true: GitHub sees the IP address and that the request
  comes from Scribby; no files or settings are sent. No locale adds or drops a claim.
- `{version}` stays in every locale; `ar` wraps it in LRI/PDI (U+2066 … U+2069). `fr` has U+00A0
  before `:` (`Version installée : {version}`) and `;` in the privacy caption.
- `hi` वर्शन is the first "version" term in the `hi` catalog (loanword, like मॉडल/टोकन; the formal
  संस्करण was not used). `[VERIFY]` native review, as for the rest of the catalog.

### Live consent network sentence names update checks (translated 2026-12-13, consent version 4)

`[TaskTab]` retention paragraph (numerus, DRAFT LEGAL WORDING): the network sentence now adds
"and for update checks (api.github.com)" (shortened 2026-12-13, still version 4: the longer
draft "and to check for new releases (api.github.com; you can turn the weekly check off in
Settings)" made es/de scroll on a 1366x768 laptop at 125 % and was never committed).
Every locale keeps its HEAD paragraph word for word and only extends the network sentence,
except `es` (below); `en` got its hour/hours forms again. No locale mentions downloading or
installing updates.

| Term | ru | de | es | fr | pt_BR | zh_CN | hi | ar |
|---|---|---|---|---|---|---|---|---|
| for update checks | для проверки обновлений | für die Suche nach Updates | para buscar actualizaciones | pour rechercher des mises à jour | para verificar se há atualizações | 检查更新 | अपडेट की जांच | للتحقق من وجود تحديثات |

- Each rendering follows that locale's `Check for updates` button in the Update-check table above,
  so the consent text names the same action the user sees in Settings.
- `es` only: the network sentence's `se conecta a internet` became `usa internet` ("uses the
  internet", same "only" claim) so the paragraph fits 457 px (456 measured; 472 with the longer
  verb). `de` fits as is (456 px). Do not lengthen either sentence without re-running
  `test_consent_dialog.py::test_a_locale_that_fits_a_1366x768_laptop_at_125_percent_does_not_scroll`.
- `zh_CN` restructures to keep 仅……才会联网 ("only ... goes online") around both purposes.
- `ar`: neither host name is wrapped in LRI/PDI (as before for huggingface.co). Logical order is
  `(huggingface.co)، وللتحقق ... (api.github.com).`: each `(` sits between Arabic and Latin, each
  `)` between Latin and punctuation, so in the RTL paragraph they resolve to the embedding
  direction and mirror correctly; the dotted host names are pure L runs. `[VERIFY]` on screen with
  the native review.
- `[VERIFY]` native review of the new sentence in all 8 locales (mainly `hi`, `ar`), and legal
  review of the wording as a whole.
