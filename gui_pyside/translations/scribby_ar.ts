<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="ar" sourcelanguage="en">
<context>
    <name>DoneCard</name>
    <message>
        <location filename="../done_card.py" line="94"/>
        <source>The transcript is empty</source>
        <extracomment>Title of the result card: the run succeeded, but no speech was found, so the transcript has no text.</extracomment>
        <translation>التفريغ النصي فارغ</translation>
    </message>
    <message>
        <location filename="../done_card.py" line="130"/>
        <source>Details</source>
        <translation>التفاصيل</translation>
    </message>
    <message>
        <location filename="../done_card.py" line="97"/>
        <source>Transcript ready</source>
        <extracomment>Title of the card shown after a transcription finished successfully.</extracomment>
        <translation>التفريغ النصي جاهز</translation>
    </message>
</context>
<context>
    <name>DropZone</name>
    <message>
        <location filename="../task_tab.py" line="230"/>
        <source>mono</source>
        <extracomment>Drop zone subtitle: a one-channel audio file.</extracomment>
        <translation>أحادي</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="233"/>
        <source>stereo</source>
        <extracomment>Drop zone subtitle: a two-channel audio file.</extracomment>
        <translation>ستيريو</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="237"/>
        <source>{count}ch</source>
        <extracomment>Drop zone subtitle: the channel count of an audio file with neither one nor two channels, abbreviated (&quot;6ch&quot;). {count} is the number.</extracomment>
        <translation>{count}ch</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="243"/>
        <source>{khz} kHz · {channels} · {duration}</source>
        <extracomment>Drop zone subtitle under the file name, e.g. &quot;48 kHz · stereo · 00:09:30&quot;. {khz} is the sample rate in kHz, {channels} is &quot;mono&quot;/&quot;stereo&quot;/&quot;6ch&quot;, {duration} is the length (HH:MM:SS, Latin digits).</extracomment>
        <translation>{khz} كيلوهرتز · {channels} · {duration}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="943"/>
        <location filename="../task_tab.py" line="1150"/>
        <source>Drag an audio or video file here</source>
        <translation>اسحب ملفًا صوتيًا أو ملف فيديو إلى هنا</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="945"/>
        <location filename="../task_tab.py" line="1151"/>
        <source>wav, mp3, m4a, flac, mp4, mkv — or choose manually</source>
        <translation>wav، mp3، m4a، flac، mp4، mkv — أو اخترْه يدويًا</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="964"/>
        <location filename="../task_tab.py" line="1085"/>
        <source>Browse…</source>
        <translation>استعراض…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1008"/>
        <source>Discard live recording</source>
        <translation>حذف تسجيل الميكروفون</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1010"/>
        <source>Clear selection</source>
        <translation>مسح التحديد</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1129"/>
        <source>Unsupported format — audio or video only</source>
        <translation>تنسيق غير مدعوم — ملفات صوتية أو فيديو فقط</translation>
    </message>
</context>
<context>
    <name>Glossaries</name>
    <message>
        <location filename="../glossaries.py" line="152"/>
        <location filename="../glossaries.py" line="169"/>
        <source>Name and terms can&apos;t be empty.</source>
        <extracomment>Shown in the terminology-preset edit dialog when Save is pressed with an empty name or an empty terms box.</extracomment>
        <translation>يجب ملء حقلي الاسم والمصطلحات.</translation>
    </message>
    <message>
        <location filename="../glossaries.py" line="156"/>
        <location filename="../glossaries.py" line="178"/>
        <source>A preset named &quot;{name}&quot; already exists.</source>
        <extracomment>Terminology-preset edit dialog. {name} is the preset name the user typed.</extracomment>
        <translation>يوجد بالفعل قالب باسم &quot;{name}&quot;.</translation>
    </message>
    <message>
        <location filename="../glossaries.py" line="173"/>
        <source>Preset &quot;{preset_id}&quot; no longer exists.</source>
        <extracomment>Terminology-preset edit dialog: the preset was deleted (e.g. in another Scribby window) while it was being edited. {preset_id} is its file id.</extracomment>
        <translation>القالب &quot;{preset_id}&quot; لم يعد موجودًا.</translation>
    </message>
</context>
<context>
    <name>GlossaryEditDialog</name>
    <message>
        <location filename="../settings_tab.py" line="449"/>
        <source>Edit terminology preset</source>
        <translation>تعديل قالب المصطلحات</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="449"/>
        <source>New terminology preset</source>
        <translation>قالب مصطلحات جديد</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="459"/>
        <source>Name</source>
        <translation>الاسم</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="466"/>
        <source>Terms</source>
        <translation>المصطلحات</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="469"/>
        <source>Get prompt</source>
        <translation>جلب الموجّه</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="474"/>
        <source>Scribby recognizes names, titles and specialized words better when it knows them in advance. Click &quot;Get prompt&quot;, paste it into any chatbot (ChatGPT, Claude, Gemini and so on), copy the list of terms it returns and paste it into the Terms field. Scribby itself sends nothing anywhere. Don&apos;t put personal data in the list.</source>
        <translation>يتعرّف Scribby على الأسماء والعناوين والكلمات المتخصصة بشكل أفضل عندما يعرفها مسبقًا. انقر على &quot;جلب الموجّه&quot;، والصق الموجّه في أي روبوت محادثة (ChatGPT وClaude وGemini وغيرها)، ثم انسخ قائمة المصطلحات التي يعيدها والصقها في حقل &quot;المصطلحات&quot;. لا يرسل Scribby نفسه أي شيء إلى أي مكان. لا تضع بيانات شخصية في القائمة.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="478"/>
        <source>Help</source>
        <translation>مساعدة</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="490"/>
        <source>Prompt copied. Paste it into any chatbot.</source>
        <translation>تم نسخ الموجّه. الصقه في أي روبوت محادثة.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="505"/>
        <source>Cancel</source>
        <translation>إلغاء</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="509"/>
        <source>Save</source>
        <translation>حفظ</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="535"/>
        <source>I use a speech-to-text app. Give me a list of terms that are likely to be spoken in recordings on this topic: {name}. Include names, product and company names, abbreviations and specialized words that a speech recognizer could get wrong. Rules: one line, terms separated by commas, no explanations, no numbering; at most 50 terms, most important last; write each term the way it should appear in the transcript (keep English terms in English). If the topic is broader than the title, I will add a few words below.</source>
        <extracomment>Copied to the clipboard by &quot;Get prompt&quot; for the user to paste into a chatbot. {name} is the preset name; keep it as is. Whisper keeps the END of a long term list, so &quot;most important last&quot; must stay last.</extracomment>
        <translation>أستخدم تطبيقًا لتحويل الكلام إلى نص. أعطني قائمة بالمصطلحات التي يُرجَّح أن تُذكر في تسجيلات عن هذا الموضوع: {name}. ضمِّنها الأسماء وأسماء المنتجات والشركات والاختصارات والكلمات المتخصصة التي قد يخطئ نظام التعرّف على الكلام في فهمها. القواعد: سطر واحد، والمصطلحات مفصولة بفواصل إنجليزية (,)، دون شروح ودون ترقيم؛ 50 مصطلحًا على الأكثر، والأهم أخيرًا؛ اكتب كل مصطلح كما ينبغي أن يظهر في التفريغ النصي (أبقِ المصطلحات الإنجليزية بالإنجليزية). إذا كان الموضوع أوسع من العنوان، فسأضيف بضع كلمات أدناه.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="551"/>
        <source>Enter a name first: the chatbot uses it to understand the topic.</source>
        <translation>أدخل اسمًا أولًا: يستخدمه روبوت المحادثة لفهم الموضوع.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="561"/>
        <source>Terms: about {n}. Fits.</source>
        <extracomment>Under the Terms box. {n} is the number of terms typed.</extracomment>
        <translation>المصطلحات: نحو {n}. ضمن الحد.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="565"/>
        <source>Terms: about {n}. Too long: Whisper only uses the last ~224 tokens, the rest will be dropped.</source>
        <extracomment>Under the Terms box; saving still works. {n} is the number of terms typed.</extracomment>
        <translation>المصطلحات: نحو {n}. القائمة طويلة جدًا: لا يستخدم Whisper إلا آخر 224 رمزًا تقريبًا، وسيُحذف الباقي.</translation>
    </message>
</context>
<context>
    <name>HfAccessDialog</name>
    <message>
        <location filename="../hf_access_dialog.py" line="447"/>
        <source>Set up speaker identification</source>
        <translation>إعداد تحديد المتحدثين</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="448"/>
        <source>What to do</source>
        <translation>ما يجب فعله</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="449"/>
        <source>About the models</source>
        <translation>حول النماذج</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="451"/>
        <source>Create a free Hugging Face account</source>
        <translation>أنشئ حسابًا مجانيًا على Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="452"/>
        <source>Accept the model&apos;s conditions</source>
        <translation>اقبل شروط النموذج</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="453"/>
        <source>Create a Read token</source>
        <translation>أنشئ رمزًا من النوع Read</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="454"/>
        <source>Make the token available to Scribby</source>
        <translation>اجعل الرمز متاحًا لـ Scribby</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="457"/>
        <source>Skip this if you already have one.</source>
        <translation>تخطَّ هذه الخطوة إذا كان لديك حساب بالفعل.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="458"/>
        <source>Open the model page while signed in and fill in the form. It asks for some details about you and how you plan to use the model; read it before you submit. Only you can accept it: Scribby can&apos;t do it for you.</source>
        <translation>افتح صفحة النموذج وأنت مسجّل الدخول واملأ الاستمارة. تطلب الاستمارة بعض المعلومات عنك وعن الطريقة التي تنوي بها استخدام النموذج؛ اقرأها قبل إرسالها. أنت وحدك من يمكنه القبول: لا يستطيع Scribby فعل ذلك نيابةً عنك.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="462"/>
        <source>On the tokens page choose New token, set its type to Read, give it any name and create it. Copy it when it is shown: Hugging Face shows it only once.</source>
        <extracomment>&quot;New token&quot; and &quot;Read&quot; are the labels on the Hugging Face tokens page. Do not translate &quot;Read&quot;.</extracomment>
        <translation>في صفحة الرموز اختر &quot;⁦New token⁩&quot;، واضبط نوعه على Read، وأعطه أي اسم ثم أنشئه. انسخه عند ظهوره: يعرضه Hugging Face مرة واحدة فقط.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="464"/>
        <source>Pick one of the options below.</source>
        <translation>اختر أحد الخيارات أدناه.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="467"/>
        <source>Open the sign-up page</source>
        <translation>فتح صفحة التسجيل</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="468"/>
        <source>Open the model page</source>
        <translation>فتح صفحة النموذج</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="469"/>
        <source>Open the tokens page</source>
        <translation>فتح صفحة الرموز</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="480"/>
        <source>Option A (recommended): paste it here</source>
        <translation>الخيار A (موصى به): الصقه هنا</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="483"/>
        <source>Paste the token into the field and press Save and check. Scribby first checks it with Hugging Face, then saves it in the Hugging Face token file, the same file “hf auth login” writes. It isn&apos;t stored anywhere else and is never shown.</source>
        <extracomment>“hf auth login” is a command name. Do not translate it.</extracomment>
        <translation>الصق الرمز في الحقل واضغط &quot;حفظ وتحقق&quot;. يتحقق Scribby منه أولًا لدى Hugging Face، ثم يحفظه في ملف رمز Hugging Face، وهو الملف نفسه الذي يكتب فيه &quot;⁦hf auth login⁩&quot;. لا يُخزَّن في أي مكان آخر ولا يُعرض أبدًا.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="486"/>
        <location filename="../hf_access_dialog.py" line="487"/>
        <source>Hugging Face token</source>
        <translation>رمز Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="488"/>
        <source>Save and check</source>
        <translation>حفظ وتحقق</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="491"/>
        <source>A Hugging Face token file already exists on this PC. Replace the token in it with the one you pasted?</source>
        <translation>يوجد بالفعل ملف رمز Hugging Face على هذا الكمبيوتر. هل تريد استبدال الرمز الموجود فيه بالرمز الذي لصقته؟</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="493"/>
        <source>Replace it</source>
        <translation>استبداله</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="495"/>
        <source>Keep the existing token</source>
        <translation>الاحتفاظ بالرمز الحالي</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="498"/>
        <source>Option B: sign in from PowerShell</source>
        <translation>الخيار B: تسجيل الدخول من PowerShell</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="502"/>
        <source>Open PowerShell, paste the command below and press Enter. When it asks for the token, paste it and press Enter; nothing is shown while you paste. If it asks about git credentials, answer n. Never type the token into the command itself.</source>
        <extracomment>“n” is the answer the hf command expects. Do not translate it.</extracomment>
        <translation>افتح PowerShell، والصق الأمر أدناه واضغط Enter. عندما يطلب الرمز، الصقه واضغط Enter؛ لا يظهر أي شيء أثناء اللصق. إذا سأل عن بيانات اعتماد git، فأجب بـ ⁦n⁩. لا تكتب الرمز أبدًا داخل الأمر نفسه.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="508"/>
        <source>Sign in with the “hf auth login” command of Scribby&apos;s engine environment, as described in the README. Never type the token into the command itself.</source>
        <extracomment>“hf auth login” is a command name. Do not translate it.</extracomment>
        <translation>سجّل الدخول باستخدام الأمر &quot;⁦hf auth login⁩&quot; من بيئة محرّك Scribby، كما هو موضح في README. لا تكتب الرمز أبدًا داخل الأمر نفسه.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="510"/>
        <location filename="../hf_access_dialog.py" line="511"/>
        <source>Copy command</source>
        <translation>نسخ الأمر</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="513"/>
        <source>Command copied</source>
        <translation>تم نسخ الأمر</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="515"/>
        <source>Option C: an environment variable</source>
        <translation>الخيار C: متغيّر بيئة</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="518"/>
        <source>Press Start, type “Edit environment variables for your account”, open it, choose New under User variables, enter HF_TOKEN as the name and paste the token as the value. Then close and reopen Scribby: a running program doesn&apos;t see new variables.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it. The quoted text is the Windows Start-menu search entry.</extracomment>
        <translation>اضغط &quot;ابدأ&quot;، واكتب &quot;تحرير متغيرات البيئة لحسابك&quot;، وافتحه، ثم اختر &quot;جديد&quot; ضمن &quot;متغيرات المستخدم&quot;، وأدخل ⁦HF_TOKEN⁩ اسمًا والصق الرمز قيمةً. ثم أغلق Scribby وأعد فتحه: البرنامج قيد التشغيل لا يرى المتغيرات الجديدة.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="524"/>
        <source>Speaker identification uses pyannote&apos;s speaker-diarization-community-1 model, released by pyannote under the CC-BY-4.0 licence. Hugging Face lists it as “gated”: you accept its conditions with your own account and Scribby downloads it from Hugging Face to your PC. Scribby doesn&apos;t include or redistribute it.</source>
        <extracomment>Model, licence and format names (pyannote, speaker-diarization-community-1, CC-BY-4.0) stay as they are.</extracomment>
        <translation>يستخدم تحديد المتحدثين نموذج ⁦speaker-diarization-community-1⁩ من pyannote، الذي أصدرته pyannote بموجب ترخيص ⁦CC-BY-4.0⁩. يصنّفه Hugging Face على أنه &quot;gated&quot; (مقيَّد الوصول): تقبل شروطه بحسابك الخاص، ويقوم Scribby بتنزيله من Hugging Face إلى الكمبيوتر الخاص بك. لا يتضمّن Scribby هذا النموذج ولا يعيد توزيعه.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="530"/>
        <source>Speech recognition uses Whisper models (MIT licence) in the faster-whisper format, or GigaAM (MIT licence) or Parakeet (CC-BY-4.0 licence) if you choose them in Settings. The optional summaries use Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct or Vikhr-Qwen-2.5-1.5B-Instruct model files (Apache-2.0 licence). These download without any token.</source>
        <extracomment>Model, licence and format names (Whisper, MIT, faster-whisper, GigaAM, Parakeet, CC-BY-4.0, Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct, Vikhr-Qwen-2.5-1.5B-Instruct, Apache-2.0) stay as they are.</extracomment>
        <translation>يستخدم التعرّف على الكلام نماذج Whisper (ترخيص MIT) بتنسيق ⁦faster-whisper⁩، أو ⁦GigaAM⁩ (ترخيص MIT) أو ⁦Parakeet⁩ (ترخيص ⁦CC-BY-4.0⁩) إذا اخترتهما في الإعدادات. وتستخدم الملخصات الاختيارية ملفات النموذج ⁦Qwen3.5-9B⁩ أو ⁦Qwen3.5-4B⁩ أو ⁦Qwen2.5-7B-Instruct⁩ أو ⁦Vikhr-Qwen-2.5-1.5B-Instruct⁩ (ترخيص ⁦Apache-2.0⁩). تُنزَّل هذه النماذج دون أي رمز.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="535"/>
        <source>Your audio and transcripts stay on this PC. The only thing Scribby sends to Hugging Face for this setup is your token: when you press Check my setup or Save and check, when you press Start on a run that identifies speakers while the model isn&apos;t downloaded yet, and when a run downloads the gated model.</source>
        <translation>يبقى صوتك وتفريغاتك النصية على هذا الكمبيوتر. الشيء الوحيد الذي يرسله Scribby إلى Hugging Face في هذا الإعداد هو رمزك: عند الضغط على &quot;التحقق من إعدادي&quot; أو &quot;حفظ وتحقق&quot;، وعند الضغط على &quot;بدء&quot; لتشغيل يحدد المتحدثين بينما لم يُنزَّل النموذج بعد، وعندما يقوم تشغيل ما بتنزيل النموذج المقيَّد الوصول.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="540"/>
        <source>Checking contacts huggingface.co and sends your token to Hugging Face only. No audio and no file names are sent.</source>
        <translation>يتصل التحقق بـ ⁦huggingface.co⁩ ويرسل رمزك إلى Hugging Face فقط. لا يُرسَل أي صوت ولا أي أسماء ملفات.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="542"/>
        <source>Transcribe without speaker labels</source>
        <translation>تفريغ نصي دون تسميات المتحدثين</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="544"/>
        <source>Runs this file once without identifying speakers, the same as setting Speakers to Exact = 1. Your Speakers setting isn&apos;t changed.</source>
        <translation>يعالج هذا الملف مرة واحدة دون تحديد المتحدثين، تمامًا مثل ضبط &quot;المتحدثون&quot; على &quot;دقيق&quot; = 1. لا يتغيّر إعداد &quot;المتحدثون&quot; لديك.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="548"/>
        <source>Try anyway</source>
        <translation>المحاولة على أي حال</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="550"/>
        <source>Close</source>
        <translation>إغلاق</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="552"/>
        <source>Checking with Hugging Face</source>
        <translation>جارٍ التحقق لدى Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="557"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <location filename="../hf_access_dialog.py" line="769"/>
        <source>Done</source>
        <translation>تم</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="562"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <source>To do</source>
        <translation>مطلوب</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="563"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <source>Not checked</source>
        <translation>لم يُتحقَّق منه</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="575"/>
        <source>Offline mode is on</source>
        <translation>وضع عدم الاتصال مفعَّل</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="576"/>
        <source>Scribby can&apos;t check your access while Offline mode is on. Turn it off in Settings → General to check.</source>
        <translation>لا يستطيع Scribby التحقق من صلاحية وصولك ما دام وضع عدم الاتصال مفعَّلًا. عطِّله من الإعدادات ← عام لإجراء التحقق.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="579"/>
        <source>Checking with Hugging Face…</source>
        <translation>جارٍ التحقق لدى Hugging Face…</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="579"/>
        <source>This takes a few seconds.</source>
        <translation>يستغرق هذا بضع ثوانٍ.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="583"/>
        <source>Speaker identification uses a model that Hugging Face gives only to signed-in users who accepted its conditions. Scribby looked for a token in the HF_TOKEN environment variable and in the Hugging Face token file, and found neither. It takes about five minutes and is free.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>يستخدم تحديد المتحدثين نموذجًا لا يتيحه Hugging Face إلا للمستخدمين المسجّلين الدخول الذين قبلوا شروطه. بحث Scribby عن رمز في متغيّر البيئة ⁦HF_TOKEN⁩ وفي ملف رمز Hugging Face، ولم يجده في أيٍّ منهما. يستغرق ذلك نحو خمس دقائق وهو مجاني.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="589"/>
        <location filename="../hf_access_dialog.py" line="603"/>
        <source>What you pasted doesn&apos;t look like a Hugging Face token, so nothing was sent or saved. Copy it again from the tokens page.</source>
        <translation>ما لصقته لا يبدو رمز Hugging Face، لذا لم يُرسَل أو يُحفَظ أي شيء. انسخه مرة أخرى من صفحة الرموز.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="592"/>
        <source>Nothing was started and no audio was processed.</source>
        <translation>لم يبدأ أي شيء ولم تتم معالجة أي صوت.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="593"/>
        <source>No Hugging Face token found</source>
        <translation>لم يُعثر على رمز Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="596"/>
        <source>It is in the HF_TOKEN environment variable. Scribby hasn&apos;t checked it with Hugging Face yet.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>الرمز موجود في متغيّر البيئة ⁦HF_TOKEN⁩. لم يتحقق Scribby منه لدى Hugging Face بعد.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="598"/>
        <source>It is in the Hugging Face token file. Scribby hasn&apos;t checked it with Hugging Face yet.</source>
        <translation>الرمز موجود في ملف رمز Hugging Face. لم يتحقق Scribby منه لدى Hugging Face بعد.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="605"/>
        <source>A token was found</source>
        <translation>تم العثور على رمز</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="609"/>
        <source>Hugging Face rejected the token you pasted, so it wasn&apos;t saved. It may be mistyped, expired or deleted, or it may not be a Read token.</source>
        <translation>رفض Hugging Face الرمز الذي لصقته، لذا لم يُحفظ. ربما كُتب بشكل خاطئ أو انتهت صلاحيته أو حُذف، أو ربما ليس رمزًا من النوع Read.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="614"/>
        <source>The token in the HF_TOKEN environment variable was rejected. It may be mistyped, expired or deleted, or it may not be a Read token. This variable takes priority over the Hugging Face token file.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>رُفض الرمز الموجود في متغيّر البيئة ⁦HF_TOKEN⁩. ربما كُتب بشكل خاطئ أو انتهت صلاحيته أو حُذف، أو ربما ليس رمزًا من النوع Read. لهذا المتغيّر الأولوية على ملف رمز Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="619"/>
        <source>The token in the Hugging Face token file was rejected. It may be mistyped, expired or deleted, or it may not be a Read token.</source>
        <translation>رُفض الرمز الموجود في ملف رمز Hugging Face. ربما كُتب بشكل خاطئ أو انتهت صلاحيته أو حُذف، أو ربما ليس رمزًا من النوع Read.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="621"/>
        <source>Hugging Face didn&apos;t accept the token</source>
        <translation>لم يقبل Hugging Face الرمز</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="624"/>
        <source>Your token works, but its Hugging Face account hasn&apos;t accepted the conditions for the speaker model yet. Accept them on the model page while signed in to that same account, then check again. A fine-grained token must also be allowed to read gated repositories.</source>
        <translation>رمزك يعمل، لكن حساب Hugging Face التابع له لم يقبل شروط نموذج المتحدثين بعد. اقبلها في صفحة النموذج وأنت مسجّل الدخول بالحساب نفسه، ثم تحقّق مرة أخرى. ويجب أيضًا أن يُسمح للرمز الدقيق الصلاحيات (⁦fine-grained⁩) بقراءة المستودعات المقيَّدة الوصول (gated).</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="628"/>
        <source>One step left: accept the model&apos;s conditions</source>
        <translation>بقيت خطوة واحدة: اقبل شروط النموذج</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="630"/>
        <source>Scribby couldn&apos;t check your access, but the speaker model is already on this PC, so a run may still work.</source>
        <translation>تعذّر على Scribby التحقق من صلاحية وصولك، لكن نموذج المتحدثين موجود بالفعل على هذا الكمبيوتر، لذا قد ينجح التشغيل رغم ذلك.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="632"/>
        <source>Scribby couldn&apos;t check your access. Check your internet connection and try again. The first speaker-identification run needs the internet to download the model.</source>
        <translation>تعذّر على Scribby التحقق من صلاحية وصولك. تحقّق من اتصالك بالإنترنت وحاول مرة أخرى. يحتاج أول تشغيل لتحديد المتحدثين إلى الإنترنت لتنزيل النموذج.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="635"/>
        <source>Couldn&apos;t reach Hugging Face</source>
        <translation>تعذّر الوصول إلى Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="639"/>
        <source>Hugging Face answered with an unexpected error (code {code}). Try again in a few minutes.</source>
        <extracomment>{code} is an HTTP status number, e.g. 429 or 503.</extracomment>
        <translation>ردّ Hugging Face بخطأ غير متوقع (رمز الخطأ ⁦{code}⁩). حاول مرة أخرى بعد بضع دقائق.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="642"/>
        <source>Hugging Face answered with an unexpected error. Try again in a few minutes.</source>
        <translation>ردّ Hugging Face بخطأ غير متوقع. حاول مرة أخرى بعد بضع دقائق.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="643"/>
        <source>Hugging Face returned an error</source>
        <translation>أعاد Hugging Face خطأً</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="648"/>
        <source>Hugging Face refused the token you pasted (code 403), so it wasn&apos;t saved. A fine-grained token may not be allowed to read gated repositories: allow that in the token&apos;s settings, or use a Read token, then paste it again.</source>
        <translation>رفض Hugging Face الرمز الذي لصقته (رمز الخطأ ⁦403⁩)، لذا لم يُحفظ. ربما لا يُسمح للرمز الدقيق الصلاحيات (⁦fine-grained⁩) بقراءة المستودعات المقيَّدة الوصول (gated): اسمح بذلك في إعدادات الرمز، أو استخدم رمزًا من النوع Read، ثم الصقه مرة أخرى.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="653"/>
        <source>Hugging Face refused the request (code 403). A fine-grained token may not be allowed to read gated repositories: allow that in the token&apos;s settings, or use a Read token, then check again.</source>
        <translation>رفض Hugging Face الطلب (رمز الخطأ ⁦403⁩). ربما لا يُسمح للرمز الدقيق الصلاحيات (⁦fine-grained⁩) بقراءة المستودعات المقيَّدة الوصول (gated): اسمح بذلك في إعدادات الرمز، أو استخدم رمزًا من النوع Read، ثم تحقّق مرة أخرى.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="656"/>
        <source>This token can&apos;t read the speaker model</source>
        <translation>لا يستطيع هذا الرمز قراءة نموذج المتحدثين</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="659"/>
        <source>Your token works and its account can download the speaker model. Checked just now with Hugging Face.</source>
        <translation>رمزك يعمل ويمكن لحسابه تنزيل نموذج المتحدثين. تم التحقق للتو لدى Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="662"/>
        <source>Your token works and its account was able to download the speaker model when Scribby last checked.</source>
        <translation>رمزك يعمل، وكان حسابه قادرًا على تنزيل نموذج المتحدثين عند آخر تحقق أجراه Scribby.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="667"/>
        <source>The token you pasted works</source>
        <translation>الرمز الذي لصقته يعمل</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="668"/>
        <source>Speaker identification is ready</source>
        <translation>تحديد المتحدثين جاهز</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="674"/>
        <source>The token was saved in the Hugging Face token file.</source>
        <translation>حُفظ الرمز في ملف رمز Hugging Face.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="678"/>
        <source>The HF_TOKEN environment variable is also set and takes priority over the file, so Scribby keeps using the variable&apos;s token.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>متغيّر البيئة ⁦HF_TOKEN⁩ مضبوط أيضًا وله الأولوية على الملف، لذا يواصل Scribby استخدام رمز المتغيّر.</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="682"/>
        <source>Hugging Face accepted the token, but Scribby couldn&apos;t save it. Try again, or use option B or C.</source>
        <translation>قبِل Hugging Face الرمز، لكن تعذّر على Scribby حفظه. حاول مرة أخرى، أو استخدم الخيار B أو C.</translation>
    </message>
    <message numerus="yes">
        <location filename="../hf_access_dialog.py" line="690"/>
        <source>Your recording was saved and is kept for %n hour(s), so you can start the transcription as soon as this is set up.</source>
        <extracomment>%n is live_capture.LIVE_FAILED_RETENTION_HOURS.</extracomment>
        <translation>
            <numerusform>تم حفظ تسجيلك وسيُحتفظ به لمدة %n ساعة، لذا يمكنك بدء التفريغ النصي فور إتمام هذا الإعداد.</numerusform>
            <numerusform>تم حفظ تسجيلك وسيُحتفظ به لمدة ساعة واحدة، لذا يمكنك بدء التفريغ النصي فور إتمام هذا الإعداد.</numerusform>
            <numerusform>تم حفظ تسجيلك وسيُحتفظ به لمدة ساعتين، لذا يمكنك بدء التفريغ النصي فور إتمام هذا الإعداد.</numerusform>
            <numerusform>تم حفظ تسجيلك وسيُحتفظ به لمدة %n ساعات، لذا يمكنك بدء التفريغ النصي فور إتمام هذا الإعداد.</numerusform>
            <numerusform>تم حفظ تسجيلك وسيُحتفظ به لمدة %n ساعة، لذا يمكنك بدء التفريغ النصي فور إتمام هذا الإعداد.</numerusform>
            <numerusform>تم حفظ تسجيلك وسيُحتفظ به لمدة %n ساعة، لذا يمكنك بدء التفريغ النصي فور إتمام هذا الإعداد.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="756"/>
        <source>Step {n} of {total}, {title}, {state}</source>
        <extracomment>{n} is the step number, {total} the number of steps, {title} the step title, {state} Done/To do/Not checked.</extracomment>
        <translation>الخطوة {n} من {total}، {title}، {state}</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="767"/>
        <source>Checking…</source>
        <translation>جارٍ التحقق…</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="769"/>
        <source>Start transcription</source>
        <translation>بدء التفريغ النصي</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="771"/>
        <source>Check my setup</source>
        <translation>التحقق من إعدادي</translation>
    </message>
</context>
<context>
    <name>Languages</name>
    <message>
        <location filename="../params.py" line="66"/>
        <source>Auto-detect</source>
        <translation>الكشف التلقائي</translation>
    </message>
    <message>
        <location filename="../params.py" line="67"/>
        <source>Afrikaans</source>
        <translation>الأفريقانية</translation>
    </message>
    <message>
        <location filename="../params.py" line="68"/>
        <source>Amharic</source>
        <translation>الأمهرية</translation>
    </message>
    <message>
        <location filename="../params.py" line="69"/>
        <source>Arabic</source>
        <translation>العربية</translation>
    </message>
    <message>
        <location filename="../params.py" line="70"/>
        <source>Assamese</source>
        <translation>الأسامية</translation>
    </message>
    <message>
        <location filename="../params.py" line="71"/>
        <source>Azerbaijani</source>
        <translation>الأذرية</translation>
    </message>
    <message>
        <location filename="../params.py" line="72"/>
        <source>Bashkir</source>
        <translation>الباشكيرية</translation>
    </message>
    <message>
        <location filename="../params.py" line="73"/>
        <source>Belarusian</source>
        <translation>البيلاروسية</translation>
    </message>
    <message>
        <location filename="../params.py" line="74"/>
        <source>Bulgarian</source>
        <translation>البلغارية</translation>
    </message>
    <message>
        <location filename="../params.py" line="75"/>
        <source>Bengali</source>
        <translation>البنغالية</translation>
    </message>
    <message>
        <location filename="../params.py" line="76"/>
        <source>Tibetan</source>
        <translation>التبتية</translation>
    </message>
    <message>
        <location filename="../params.py" line="77"/>
        <source>Breton</source>
        <translation>البريتونية</translation>
    </message>
    <message>
        <location filename="../params.py" line="78"/>
        <source>Bosnian</source>
        <translation>البوسنية</translation>
    </message>
    <message>
        <location filename="../params.py" line="79"/>
        <source>Catalan</source>
        <translation>الكتالانية</translation>
    </message>
    <message>
        <location filename="../params.py" line="80"/>
        <source>Czech</source>
        <translation>التشيكية</translation>
    </message>
    <message>
        <location filename="../params.py" line="81"/>
        <source>Welsh</source>
        <translation>الويلزية</translation>
    </message>
    <message>
        <location filename="../params.py" line="82"/>
        <source>Danish</source>
        <translation>الدنماركية</translation>
    </message>
    <message>
        <location filename="../params.py" line="83"/>
        <source>German</source>
        <translation>الألمانية</translation>
    </message>
    <message>
        <location filename="../params.py" line="84"/>
        <source>Greek</source>
        <translation>اليونانية</translation>
    </message>
    <message>
        <location filename="../params.py" line="85"/>
        <source>English</source>
        <translation>الإنجليزية</translation>
    </message>
    <message>
        <location filename="../params.py" line="86"/>
        <source>Spanish</source>
        <translation>الإسبانية</translation>
    </message>
    <message>
        <location filename="../params.py" line="87"/>
        <source>Estonian</source>
        <translation>الإستونية</translation>
    </message>
    <message>
        <location filename="../params.py" line="88"/>
        <source>Basque</source>
        <translation>الباسكية</translation>
    </message>
    <message>
        <location filename="../params.py" line="89"/>
        <source>Persian</source>
        <translation>الفارسية</translation>
    </message>
    <message>
        <location filename="../params.py" line="90"/>
        <source>Finnish</source>
        <translation>الفنلندية</translation>
    </message>
    <message>
        <location filename="../params.py" line="91"/>
        <source>Faroese</source>
        <translation>الفاروية</translation>
    </message>
    <message>
        <location filename="../params.py" line="92"/>
        <source>French</source>
        <translation>الفرنسية</translation>
    </message>
    <message>
        <location filename="../params.py" line="93"/>
        <source>Galician</source>
        <translation>الجاليكية</translation>
    </message>
    <message>
        <location filename="../params.py" line="94"/>
        <source>Gujarati</source>
        <translation>الغوجاراتية</translation>
    </message>
    <message>
        <location filename="../params.py" line="95"/>
        <source>Hausa</source>
        <translation>الهوسا</translation>
    </message>
    <message>
        <location filename="../params.py" line="96"/>
        <source>Hawaiian</source>
        <translation>الهاوايية</translation>
    </message>
    <message>
        <location filename="../params.py" line="97"/>
        <source>Hebrew</source>
        <translation>العبرية</translation>
    </message>
    <message>
        <location filename="../params.py" line="98"/>
        <source>Hindi</source>
        <translation>الهندية</translation>
    </message>
    <message>
        <location filename="../params.py" line="99"/>
        <source>Croatian</source>
        <translation>الكرواتية</translation>
    </message>
    <message>
        <location filename="../params.py" line="100"/>
        <source>Haitian Creole</source>
        <translation>الكريولية الهايتية</translation>
    </message>
    <message>
        <location filename="../params.py" line="101"/>
        <source>Hungarian</source>
        <translation>المجرية</translation>
    </message>
    <message>
        <location filename="../params.py" line="102"/>
        <source>Armenian</source>
        <translation>الأرمنية</translation>
    </message>
    <message>
        <location filename="../params.py" line="103"/>
        <source>Indonesian</source>
        <translation>الإندونيسية</translation>
    </message>
    <message>
        <location filename="../params.py" line="104"/>
        <source>Icelandic</source>
        <translation>الأيسلندية</translation>
    </message>
    <message>
        <location filename="../params.py" line="105"/>
        <source>Italian</source>
        <translation>الإيطالية</translation>
    </message>
    <message>
        <location filename="../params.py" line="106"/>
        <source>Japanese</source>
        <translation>اليابانية</translation>
    </message>
    <message>
        <location filename="../params.py" line="107"/>
        <source>Javanese</source>
        <translation>الجاوية</translation>
    </message>
    <message>
        <location filename="../params.py" line="108"/>
        <source>Georgian</source>
        <translation>الجورجية</translation>
    </message>
    <message>
        <location filename="../params.py" line="109"/>
        <source>Kazakh</source>
        <translation>الكازاخستانية</translation>
    </message>
    <message>
        <location filename="../params.py" line="110"/>
        <source>Khmer</source>
        <translation>الخميرية</translation>
    </message>
    <message>
        <location filename="../params.py" line="111"/>
        <source>Kannada</source>
        <translation>الكانادا</translation>
    </message>
    <message>
        <location filename="../params.py" line="112"/>
        <source>Korean</source>
        <translation>الكورية</translation>
    </message>
    <message>
        <location filename="../params.py" line="113"/>
        <source>Latin</source>
        <translation>اللاتينية</translation>
    </message>
    <message>
        <location filename="../params.py" line="114"/>
        <source>Luxembourgish</source>
        <translation>اللكسمبورغية</translation>
    </message>
    <message>
        <location filename="../params.py" line="115"/>
        <source>Lingala</source>
        <translation>اللينغالا</translation>
    </message>
    <message>
        <location filename="../params.py" line="116"/>
        <source>Lao</source>
        <translation>اللاوية</translation>
    </message>
    <message>
        <location filename="../params.py" line="117"/>
        <source>Lithuanian</source>
        <translation>الليتوانية</translation>
    </message>
    <message>
        <location filename="../params.py" line="118"/>
        <source>Latvian</source>
        <translation>اللاتفية</translation>
    </message>
    <message>
        <location filename="../params.py" line="119"/>
        <source>Malagasy</source>
        <translation>المالاجاشية</translation>
    </message>
    <message>
        <location filename="../params.py" line="120"/>
        <source>Maori</source>
        <translation>الماورية</translation>
    </message>
    <message>
        <location filename="../params.py" line="121"/>
        <source>Macedonian</source>
        <translation>المقدونية</translation>
    </message>
    <message>
        <location filename="../params.py" line="122"/>
        <source>Malayalam</source>
        <translation>المالايالامية</translation>
    </message>
    <message>
        <location filename="../params.py" line="123"/>
        <source>Mongolian</source>
        <translation>المنغولية</translation>
    </message>
    <message>
        <location filename="../params.py" line="124"/>
        <source>Marathi</source>
        <translation>الماراثية</translation>
    </message>
    <message>
        <location filename="../params.py" line="125"/>
        <source>Malay</source>
        <translation>الملايو</translation>
    </message>
    <message>
        <location filename="../params.py" line="126"/>
        <source>Maltese</source>
        <translation>المالطية</translation>
    </message>
    <message>
        <location filename="../params.py" line="127"/>
        <source>Myanmar</source>
        <translation>البورمية</translation>
    </message>
    <message>
        <location filename="../params.py" line="128"/>
        <source>Nepali</source>
        <translation>النيبالية</translation>
    </message>
    <message>
        <location filename="../params.py" line="129"/>
        <source>Dutch</source>
        <translation>الهولندية</translation>
    </message>
    <message>
        <location filename="../params.py" line="130"/>
        <source>Nynorsk</source>
        <translation>النرويجية نينورسك</translation>
    </message>
    <message>
        <location filename="../params.py" line="131"/>
        <source>Norwegian</source>
        <translation>النرويجية</translation>
    </message>
    <message>
        <location filename="../params.py" line="132"/>
        <source>Occitan</source>
        <translation>الأوكسيتانية</translation>
    </message>
    <message>
        <location filename="../params.py" line="133"/>
        <source>Punjabi</source>
        <translation>البنجابية</translation>
    </message>
    <message>
        <location filename="../params.py" line="134"/>
        <source>Polish</source>
        <translation>البولندية</translation>
    </message>
    <message>
        <location filename="../params.py" line="135"/>
        <source>Pashto</source>
        <translation>البشتو</translation>
    </message>
    <message>
        <location filename="../params.py" line="136"/>
        <source>Portuguese</source>
        <translation>البرتغالية</translation>
    </message>
    <message>
        <location filename="../params.py" line="137"/>
        <source>Romanian</source>
        <translation>الرومانية</translation>
    </message>
    <message>
        <location filename="../params.py" line="138"/>
        <source>Russian</source>
        <translation>الروسية</translation>
    </message>
    <message>
        <location filename="../params.py" line="139"/>
        <source>Sanskrit</source>
        <translation>السنسكريتية</translation>
    </message>
    <message>
        <location filename="../params.py" line="140"/>
        <source>Sindhi</source>
        <translation>السندية</translation>
    </message>
    <message>
        <location filename="../params.py" line="141"/>
        <source>Sinhala</source>
        <translation>السنهالية</translation>
    </message>
    <message>
        <location filename="../params.py" line="142"/>
        <source>Slovak</source>
        <translation>السلوفاكية</translation>
    </message>
    <message>
        <location filename="../params.py" line="143"/>
        <source>Slovenian</source>
        <translation>السلوفينية</translation>
    </message>
    <message>
        <location filename="../params.py" line="144"/>
        <source>Shona</source>
        <translation>الشونا</translation>
    </message>
    <message>
        <location filename="../params.py" line="145"/>
        <source>Somali</source>
        <translation>الصومالية</translation>
    </message>
    <message>
        <location filename="../params.py" line="146"/>
        <source>Albanian</source>
        <translation>الألبانية</translation>
    </message>
    <message>
        <location filename="../params.py" line="147"/>
        <source>Serbian</source>
        <translation>الصربية</translation>
    </message>
    <message>
        <location filename="../params.py" line="148"/>
        <source>Sundanese</source>
        <translation>السوندانية</translation>
    </message>
    <message>
        <location filename="../params.py" line="149"/>
        <source>Swedish</source>
        <translation>السويدية</translation>
    </message>
    <message>
        <location filename="../params.py" line="150"/>
        <source>Swahili</source>
        <translation>السواحيلية</translation>
    </message>
    <message>
        <location filename="../params.py" line="151"/>
        <source>Tamil</source>
        <translation>التاميلية</translation>
    </message>
    <message>
        <location filename="../params.py" line="152"/>
        <source>Telugu</source>
        <translation>التيلوغوية</translation>
    </message>
    <message>
        <location filename="../params.py" line="153"/>
        <source>Tajik</source>
        <translation>الطاجيكية</translation>
    </message>
    <message>
        <location filename="../params.py" line="154"/>
        <source>Thai</source>
        <translation>التايلاندية</translation>
    </message>
    <message>
        <location filename="../params.py" line="155"/>
        <source>Turkmen</source>
        <translation>التركمانية</translation>
    </message>
    <message>
        <location filename="../params.py" line="156"/>
        <source>Tagalog</source>
        <translation>التاغالوغية</translation>
    </message>
    <message>
        <location filename="../params.py" line="157"/>
        <source>Turkish</source>
        <translation>التركية</translation>
    </message>
    <message>
        <location filename="../params.py" line="158"/>
        <source>Tatar</source>
        <translation>التترية</translation>
    </message>
    <message>
        <location filename="../params.py" line="159"/>
        <source>Ukrainian</source>
        <translation>الأوكرانية</translation>
    </message>
    <message>
        <location filename="../params.py" line="160"/>
        <source>Urdu</source>
        <translation>الأردية</translation>
    </message>
    <message>
        <location filename="../params.py" line="161"/>
        <source>Uzbek</source>
        <translation>الأوزبكية</translation>
    </message>
    <message>
        <location filename="../params.py" line="162"/>
        <source>Vietnamese</source>
        <translation>الفيتنامية</translation>
    </message>
    <message>
        <location filename="../params.py" line="163"/>
        <source>Yiddish</source>
        <translation>اليديشية</translation>
    </message>
    <message>
        <location filename="../params.py" line="164"/>
        <source>Yoruba</source>
        <translation>اليوروبا</translation>
    </message>
    <message>
        <location filename="../params.py" line="165"/>
        <source>Cantonese</source>
        <translation>الكانتونية</translation>
    </message>
    <message>
        <location filename="../params.py" line="166"/>
        <source>Chinese</source>
        <translation>الصينية</translation>
    </message>
</context>
<context>
    <name>LivePanel</name>
    <message>
        <location filename="../task_tab.py" line="2491"/>
        <location filename="../task_tab.py" line="2518"/>
        <source>● Start recording</source>
        <translation>● بدء التسجيل</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2499"/>
        <location filename="../task_tab.py" line="2526"/>
        <source>Live transcript will appear here once recording starts…</source>
        <translation>سيظهر التفريغ النصي الفوري هنا بمجرد بدء التسجيل…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2518"/>
        <source>■ Stop recording</source>
        <translation>■ إيقاف التسجيل</translation>
    </message>
</context>
<context>
    <name>LiveTranscriptionWindow</name>
    <message>
        <location filename="../task_tab.py" line="1825"/>
        <location filename="../task_tab.py" line="1939"/>
        <source>Scribby — Live transcription</source>
        <translation>Scribby — التفريغ النصي الفوري</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1834"/>
        <location filename="../task_tab.py" line="1940"/>
        <source>Live</source>
        <translation>التفريغ الفوري</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1834"/>
        <location filename="../task_tab.py" line="1940"/>
        <source>Summary</source>
        <translation>الملخص</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1852"/>
        <location filename="../task_tab.py" line="1943"/>
        <source>Search live transcript…</source>
        <translation>ابحث في التفريغ الفوري…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1881"/>
        <location filename="../task_tab.py" line="1944"/>
        <source>Generate summary</source>
        <translation>توليد ملخص</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2034"/>
        <source>Generating summary…</source>
        <translation>جارٍ توليد الملخص…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2036"/>
        <source>(empty summary)</source>
        <translation>(ملخص فارغ)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2038"/>
        <source>Summary failed: {error}</source>
        <translation>تعذّر توليد الملخص: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="2075"/>
        <source>%n match(es)</source>
        <translation>
            <numerusform>%n تطابق</numerusform>
            <numerusform>%n تطابق</numerusform>
            <numerusform>%n تطابقين</numerusform>
            <numerusform>%n تطابقات</numerusform>
            <numerusform>%n تطابق</numerusform>
            <numerusform>%n تطابق</numerusform>
        </translation>
    </message>
</context>
<context>
    <name>MainWindow</name>
    <message>
        <location filename="../main.py" line="491"/>
        <source>Stop recording?</source>
        <translation>إيقاف التسجيل؟</translation>
    </message>
    <message numerus="yes">
        <location filename="../main.py" line="493"/>
        <source>Scribby is still recording from your microphone. Closing Scribby stops the recording. What was recorded so far is not transcribed: it stays in the temp folder and is deleted automatically after %n hour(s).

Stop recording and close Scribby?</source>
        <translation>
            <numerusform>لا يزال Scribby يسجّل من الميكروفون. إغلاق Scribby يوقف التسجيل. ما سُجّل حتى الآن لا يُفرَّغ نصيًا: يبقى في المجلد المؤقت ويُحذف تلقائيًا بعد %n ساعة.

هل تريد إيقاف التسجيل وإغلاق Scribby؟</numerusform>
            <numerusform>لا يزال Scribby يسجّل من الميكروفون. إغلاق Scribby يوقف التسجيل. ما سُجّل حتى الآن لا يُفرَّغ نصيًا: يبقى في المجلد المؤقت ويُحذف تلقائيًا بعد ساعة واحدة.

هل تريد إيقاف التسجيل وإغلاق Scribby؟</numerusform>
            <numerusform>لا يزال Scribby يسجّل من الميكروفون. إغلاق Scribby يوقف التسجيل. ما سُجّل حتى الآن لا يُفرَّغ نصيًا: يبقى في المجلد المؤقت ويُحذف تلقائيًا بعد ساعتين.

هل تريد إيقاف التسجيل وإغلاق Scribby؟</numerusform>
            <numerusform>لا يزال Scribby يسجّل من الميكروفون. إغلاق Scribby يوقف التسجيل. ما سُجّل حتى الآن لا يُفرَّغ نصيًا: يبقى في المجلد المؤقت ويُحذف تلقائيًا بعد %n ساعات.

هل تريد إيقاف التسجيل وإغلاق Scribby؟</numerusform>
            <numerusform>لا يزال Scribby يسجّل من الميكروفون. إغلاق Scribby يوقف التسجيل. ما سُجّل حتى الآن لا يُفرَّغ نصيًا: يبقى في المجلد المؤقت ويُحذف تلقائيًا بعد %n ساعة.

هل تريد إيقاف التسجيل وإغلاق Scribby؟</numerusform>
            <numerusform>لا يزال Scribby يسجّل من الميكروفون. إغلاق Scribby يوقف التسجيل. ما سُجّل حتى الآن لا يُفرَّغ نصيًا: يبقى في المجلد المؤقت ويُحذف تلقائيًا بعد %n ساعة.

هل تريد إيقاف التسجيل وإغلاق Scribby؟</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../main.py" line="507"/>
        <source>Transcription running</source>
        <translation>التفريغ النصي قيد التشغيل</translation>
    </message>
    <message>
        <location filename="../main.py" line="508"/>
        <source>Transcription is still running. Stop it and close?</source>
        <translation>التفريغ النصي ما زال قيد التشغيل. هل تريد إيقافه والإغلاق؟</translation>
    </message>
    <message>
        <location filename="../main.py" line="518"/>
        <source>Summary running</source>
        <translation>توليد الملخص قيد التشغيل</translation>
    </message>
    <message>
        <location filename="../main.py" line="520"/>
        <source>Summary generation is still running. Stop it and close?

It may take a few seconds to actually stop -- a single in-progress generation step can&apos;t be interrupted instantly (see SummarizeWorker.stop()).</source>
        <translation>توليد الملخص ما زال قيد التشغيل. هل تريد إيقافه والإغلاق؟

قد يستغرق الإيقاف الفعلي بضع ثوانٍ — لا يمكن مقاطعة خطوة توليد جارية بالفعل فورًا (راجع SummarizeWorker.stop()).</translation>
    </message>
</context>
<context>
    <name>PIIPatternEditDialog</name>
    <message>
        <location filename="../settings_tab.py" line="617"/>
        <source>Edit PII pattern</source>
        <translation>تعديل نمط PII</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="617"/>
        <source>New PII pattern</source>
        <translation>نمط PII جديد</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="627"/>
        <source>Label</source>
        <translation>التسمية</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="632"/>
        <source>Pattern (regular expression)</source>
        <translation>النمط (تعبير نمطي)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="646"/>
        <source>Cancel</source>
        <translation>إلغاء</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="650"/>
        <source>Save</source>
        <translation>حفظ</translation>
    </message>
</context>
<context>
    <name>PIIPatterns</name>
    <message>
        <location filename="../pii_patterns.py" line="172"/>
        <location filename="../pii_patterns.py" line="205"/>
        <source>Label and pattern can&apos;t be empty.</source>
        <extracomment>Shown in the custom PII pattern edit dialog when Save is pressed with an empty label or an empty pattern.</extracomment>
        <translation>يجب ملء حقلي التسمية والنمط.</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="178"/>
        <location filename="../pii_patterns.py" line="211"/>
        <source>Not a valid regular expression: {error}</source>
        <extracomment>Custom PII pattern edit dialog. {error} is Python&apos;s own (English) regex error, e.g. &quot;missing ), unterminated subpattern at position 3&quot;.</extracomment>
        <translation>تعبير نمطي غير صالح: ⁦{error}⁩</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="182"/>
        <location filename="../pii_patterns.py" line="215"/>
        <source>This pattern contains a repeated group that is itself repeated internally (e.g. &quot;(x+)+&quot;), a shape known to cause catastrophic slowdown on certain input. Rewrite it without nesting a quantifier inside a repeated group.</source>
        <extracomment>Custom PII pattern edit dialog. &quot;(x+)+&quot; is regex syntax: keep it as is.</extracomment>
        <translation>يحتوي هذا النمط على مجموعة متكررة تتكرر هي نفسها داخليًا (مثل &quot;⁦(x+)+⁩&quot;)، وهي صيغة معروفة بأنها تسبب تباطؤًا كارثيًا مع بعض المدخلات. أعد كتابته دون تضمين مُكمِّم داخل مجموعة متكررة.</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="192"/>
        <location filename="../pii_patterns.py" line="230"/>
        <source>A pattern labeled &quot;{label}&quot; already exists.</source>
        <extracomment>Custom PII pattern edit dialog. {label} is the label the user typed.</extracomment>
        <translation>يوجد بالفعل نمط تسميته &quot;{label}&quot;.</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="225"/>
        <source>Pattern &quot;{pattern_id}&quot; no longer exists.</source>
        <extracomment>Custom PII pattern edit dialog: the pattern was deleted (e.g. in another Scribby window) while it was being edited. {pattern_id} is its file id.</extracomment>
        <translation>النمط &quot;{pattern_id}&quot; لم يعد موجودًا.</translation>
    </message>
</context>
<context>
    <name>RedactionWorker</name>
    <message>
        <location filename="../workers.py" line="1183"/>
        <source>Failed to start redaction: {error}</source>
        <extracomment>Quoted in the &quot;Couldn&apos;t export redacted transcript&quot; dialog. {error} is the operating system&apos;s error text.</extracomment>
        <translation>تعذّر بدء التنقيح: ⁦{error}⁩</translation>
    </message>
    <message>
        <location filename="../workers.py" line="1200"/>
        <source>exit code {code}</source>
        <extracomment>Quoted in the &quot;Couldn&apos;t export redacted transcript&quot; dialog when the redaction helper process failed without saying why. {code} is its numeric exit code.</extracomment>
        <translation>رمز الخروج {code}</translation>
    </message>
</context>
<context>
    <name>RenameSpeakersDialog</name>
    <message>
        <location filename="../task_tab.py" line="2159"/>
        <source>Rename speakers</source>
        <translation>إعادة تسمية المتحدثين</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2180"/>
        <source>No transcript result available to rename speakers in — run a transcription first (or check that its _result.json file still exists).</source>
        <translation>لا توجد نتيجة تفريغ نصي متاحة لإعادة تسمية المتحدثين فيها — شغّل تفريغًا نصيًا أولًا (أو تحقّق من أن ملف _result.json ما زال موجودًا).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2198"/>
        <location filename="../task_tab.py" line="2295"/>
        <source>Cancel</source>
        <translation>إلغاء</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2202"/>
        <source>Save</source>
        <translation>حفظ</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2249"/>
        <source>{speaker} →</source>
        <translation>{speaker} ←</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2265"/>
        <source>Suggested match: was &quot;{speaker}&quot; — {confidence:.0f}% confidence</source>
        <translation>التطابق المقترح: كان سابقًا &quot;{speaker}&quot; — بثقة {confidence:.0f}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2275"/>
        <source>Save this voice as a profile</source>
        <translation>حفظ هذا الصوت كملف تعريف</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2286"/>
        <source>Replace voice profile?</source>
        <translation>هل تريد استبدال ملف تعريف الصوت؟</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2292"/>
        <source>The voice profile &quot;{name}&quot; holds only one voiceprint. Replace it with the voice of {speaker}?</source>
        <extracomment>Asked when a profile with this name exists, or when two speakers in the dialog are being saved under one name.</extracomment>
        <translation>يحتفظ ملف تعريف الصوت &quot;{name}&quot; ببصمة صوتية واحدة فقط. هل تريد استبدالها بصوت {speaker}؟</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2294"/>
        <source>Replace</source>
        <translation>استبدال</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2341"/>
        <source>Couldn&apos;t save renamed speakers</source>
        <translation>تعذّر حفظ المتحدثين بعد إعادة تسميتهم</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2343"/>
        <source>Renaming failed while writing to disk: {error}

Check that the output files aren&apos;t open in another program and the destination is writable, then try again.</source>
        <translation>فشلت كتابة إعادة التسمية على القرص: {error}

تحقّق من أن ملفات الإخراج ليست مفتوحة في برنامج آخر وأن الوجهة قابلة للكتابة، ثم أعد المحاولة.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2319"/>
        <location filename="../task_tab.py" line="2376"/>
        <location filename="../task_tab.py" line="2389"/>
        <source>Couldn&apos;t save voice profile</source>
        <translation>تعذّر حفظ ملف تعريف الصوت</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2391"/>
        <source>Saving this voice profile failed while writing to disk: {error}

This can happen if another Scribby window saved a profile with the same name at the same moment. Try again.</source>
        <translation>فشل حفظ ملف تعريف الصوت هذا على القرص: {error}

قد يحدث هذا إذا حفظت نافذة Scribby أخرى ملف تعريف بالاسم نفسه في اللحظة نفسها. أعد المحاولة.</translation>
    </message>
</context>
<context>
    <name>SettingsDialog</name>
    <message>
        <location filename="../main.py" line="209"/>
        <location filename="../main.py" line="212"/>
        <source>Settings</source>
        <translation>الإعدادات</translation>
    </message>
</context>
<context>
    <name>SettingsTab</name>
    <message>
        <location filename="../settings_tab.py" line="802"/>
        <source>Computation precision, trading quality for speed/memory. int8 = most economical, noticeable quality loss. int8_float16 = economical, minimal quality loss (usual GPU choice). float16 = more accurate, more VRAM. float32 = max accuracy, very memory-hungry. On CPU only int8 makes sense.</source>
        <translation>دقة الحساب، وهي مفاضلة بين الجودة والسرعة/الذاكرة. int8 = الأكثر اقتصادًا، مع فقدان ملحوظ في الجودة. int8_float16 = اقتصادي، مع فقدان طفيف في الجودة (الخيار المعتاد لوحدات معالجة الرسومات). float16 = أدق، ويستهلك ذاكرة رسومات أكبر. float32 = أقصى دقة، ويستهلك ذاكرة كبيرة جدًا. على المعالج (CPU) لا يُجدي سوى int8.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="809"/>
        <source>How many transcription candidates the model considers before picking the best one. 1 = fast but more errors. 5 = default, good balance. 8-10 = slightly more accurate but noticeably slower.</source>
        <translation>عدد مرشحات التفريغ النصي التي يدرسها النموذج قبل اختيار الأفضل. 1 = سريع لكن مع أخطاء أكثر. 5 = القيمة الافتراضية، وتوازن جيد. 8-10 = أدق قليلًا لكن أبطأ بشكل ملحوظ.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="814"/>
        <source>Language spoken in the recording. Specifying it is more accurate than auto. auto = model detects it itself, useful when unknown in advance, but can be less accurate on mixed speech. Type to search the full list (faster-whisper&apos;s ~100 supported languages).</source>
        <translation>اللغة المنطوقة في التسجيل. تحديدها أدق من auto. auto = يكتشفها النموذج بنفسه، وهو مفيد عندما تكون اللغة غير معروفة مسبقًا، لكنه قد يكون أقل دقة في الكلام المختلط. اكتب للبحث في القائمة الكاملة (نحو 100 لغة يدعمها faster-whisper).</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="828"/>
        <source>Where to run computation. cuda = NVIDIA GPU, several times faster. cpu = works everywhere but slowly. If cuda is unavailable, no suitable GPU was found or drivers/libraries are misconfigured.</source>
        <translation>أين تُجرى العملية الحسابية. cuda = وحدة معالجة رسومات من NVIDIA، أسرع بعدة مرات. cpu = يعمل في كل مكان لكن ببطء. إذا كان cuda غير متاح، فهذا يعني أنه لم يُعثر على وحدة معالجة رسومات مناسبة أو أن برامج التشغيل/المكتبات مهيأة بشكل غير صحيح.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="834"/>
        <source>Cuts out silent stretches before recognition. Speeds up processing and removes hallucinated text during pauses. Usually best left on.</source>
        <translation>يزيل المقاطع الصامتة قبل التعرّف. يسرّع المعالجة ويزيل النصوص المتوهَّمة أثناء فترات التوقف. الأفضل عادةً إبقاؤه مفعّلًا.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="839"/>
        <source>Use when the recording has speech in two languages: Scribby picks one of the two for each speech segment. Set the main language in &apos;Language&apos; (not auto). Needs the VAD filter (kept on automatically) and is slower, about 1.4x on large-v3, more on smaller models. Live mode uses only the main language.</source>
        <translation>استخدمه عندما يحتوي التسجيل على كلام بلغتين: يختار Scribby إحدى اللغتين لكل مقطع كلام. حدّد اللغة الرئيسية في &quot;اللغة&quot; (وليس الكشف التلقائي). يتطلب مرشّح VAD (يبقى مفعّلًا تلقائيًا) وهو أبطأ: نحو 1.4 ضعف على large-v3، وأكثر على النماذج الأصغر. يستخدم وضع التفريغ الفوري اللغة الرئيسية فقط.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="846"/>
        <source>Translates the speech to English text instead of transcribing it in its original language (faster-whisper&apos;s own task=translate, not a separate translation pass). Output filenames get an &apos;_en&apos; suffix, so a translated run never overwrites a plain transcription of the same file.</source>
        <translation>يترجم الكلام إلى نص إنجليزي بدلًا من تفريغه بلغته الأصلية (وضع task=translate الخاص بـ faster-whisper نفسه، وليس خطوة ترجمة منفصلة). تُضاف اللاحقة &quot;_en&quot; إلى أسماء ملفات الإخراج، لذا لا يستبدل التشغيل المترجَم أبدًا التفريغ النصي العادي لنفس الملف.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="853"/>
        <source>After a run, suggests renaming a detected speaker to a name you&apos;ve previously confirmed (e.g. &apos;Speaker 1&apos; -&gt; &apos;Nikolai&apos;), based on voice similarity -- never automatic, always a suggestion you confirm in the Rename speakers dialog. When on, the app computes and can save a voice profile for EVERY speaker in a recording you confirm, not just your own voice -- other participants may not know this is happening. Getting their consent is your responsibility, the same way it already is for recording the conversation at all. Off by default. Saved profiles are listed below and can be deleted at any time, including after turning this off.</source>
        <translation>بعد كل تشغيل، يقترح إعادة تسمية متحدث تم اكتشافه بالاسم الذي سبق أن أكّدته (مثل تغيير &quot;Speaker 1&quot; إلى &quot;Nikolai&quot;)، استنادًا إلى تشابه الصوت — لن يحدث ذلك تلقائيًا أبدًا، بل يكون دائمًا اقتراحًا تؤكده في مربع حوار إعادة تسمية المتحدثين. عند التفعيل، يحسب التطبيق ويمكن أن يحفظ ملف تعريف صوتي لكل متحدث في التسجيل تؤكّده، وليس فقط لصوتك — وقد لا يعلم المشاركون الآخرون بحدوث ذلك. الحصول على موافقتهم مسؤوليتك، تمامًا كما هي الحال بالفعل بالنسبة لتسجيل المحادثة نفسها. معطَّل افتراضيًا. ملفات التعريف المحفوظة مُدرجة أدناه ويمكن حذفها في أي وقت، حتى بعد تعطيل هذه الميزة.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="879"/>
        <source>After transcription finishes, also generate a text summary using a local LLM (llama.cpp). Runs after speech recognition/diarization are done and their GPU memory is freed, so it doesn&apos;t compete with them for VRAM. Needs a one-time model download (see &apos;Summary model&apos; below for sizes).</source>
        <translation>بعد انتهاء التفريغ النصي، يُولّد أيضًا ملخصًا نصيًا باستخدام نموذج لغوي كبير محلي (llama.cpp). يعمل بعد انتهاء التعرّف على الكلام/فصل المتحدثين وتحرير ذاكرة وحدة معالجة الرسومات الخاصة بهما، لذا لا يتنافس معهما على ذاكرة الرسومات (VRAM). يتطلب تنزيل النموذج مرة واحدة (راجع &quot;نموذج الملخص&quot; أدناه لمعرفة الأحجام).</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="892"/>
        <source>Which local LLM to use for the summary. Hover an item in the list for what it&apos;s best for.</source>
        <translation>أي نموذج لغوي محلي يُستخدم للملخص. مرّر المؤشر فوق عنصر في القائمة لمعرفة ما الذي يناسبه أكثر.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="898"/>
        <source>The section structure the summary is written to (Overview, Key topics, Decisions, ...). &apos;Add template...&apos; lets you use your own structure from a .md file; &apos;Export&apos; saves the selected template&apos;s markdown so you can inspect or edit it.</source>
        <translation>بنية الأقسام التي يُكتب بها الملخص (Overview، Key topics، Decisions، ...). &quot;إضافة قالب...&quot; يتيح لك استخدام بنيتك الخاصة من ملف .md؛ و&quot;تصدير&quot; يحفظ نص Markdown الخاص بالقالب المحدَّد حتى تتمكن من فحصه أو تعديله.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="920"/>
        <location filename="../settings_tab.py" line="3025"/>
        <source>Settings</source>
        <translation>الإعدادات</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="928"/>
        <location filename="../settings_tab.py" line="963"/>
        <location filename="../settings_tab.py" line="3027"/>
        <location filename="../settings_tab.py" line="3032"/>
        <source>Recognition</source>
        <translation>التعرّف</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="928"/>
        <location filename="../settings_tab.py" line="3027"/>
        <source>Privacy</source>
        <translation>الخصوصية</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="929"/>
        <location filename="../settings_tab.py" line="1290"/>
        <location filename="../settings_tab.py" line="3028"/>
        <location filename="../settings_tab.py" line="3098"/>
        <source>Summarization</source>
        <translation>توليد الملخص</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="929"/>
        <location filename="../settings_tab.py" line="3028"/>
        <source>General</source>
        <translation>عام</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="975"/>
        <location filename="../settings_tab.py" line="3033"/>
        <source>Engine</source>
        <extracomment>Settings -&gt; Recognition: the choice between Whisper, GigaAM and Parakeet.</extracomment>
        <translation>المحرّك</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="990"/>
        <location filename="../settings_tab.py" line="3036"/>
        <source>Model</source>
        <translation>النموذج</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="992"/>
        <location filename="../settings_tab.py" line="3038"/>
        <source>Precision</source>
        <translation>الدقة</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="999"/>
        <location filename="../settings_tab.py" line="3040"/>
        <source>Beam size</source>
        <translation>حجم الحزمة (beam size)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1059"/>
        <location filename="../settings_tab.py" line="3044"/>
        <source>Language</source>
        <translation>اللغة</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1070"/>
        <location filename="../settings_tab.py" line="3046"/>
        <source>Second language</source>
        <translation>اللغة الثانية</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1071"/>
        <location filename="../settings_tab.py" line="3047"/>
        <source>The recording has speech in two languages</source>
        <translation>يحتوي التسجيل على كلام بلغتين</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1075"/>
        <location filename="../settings_tab.py" line="3049"/>
        <source>Other language</source>
        <translation>لغة أخرى</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1085"/>
        <location filename="../settings_tab.py" line="3053"/>
        <source>Translate to English</source>
        <translation>ترجمة إلى الإنجليزية</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1086"/>
        <location filename="../settings_tab.py" line="3054"/>
        <source>Output text in English instead of the spoken language</source>
        <translation>إخراج النص بالإنجليزية بدلًا من اللغة المنطوقة</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1093"/>
        <location filename="../settings_tab.py" line="3056"/>
        <source>Terms glossary</source>
        <translation>قائمة مصطلحات</translation>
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
        <translation>المعالج (CPU)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1099"/>
        <location filename="../settings_tab.py" line="3058"/>
        <source>Device</source>
        <translation>الجهاز</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1106"/>
        <location filename="../settings_tab.py" line="3061"/>
        <source>VAD filter</source>
        <translation>مرشّح VAD</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1106"/>
        <location filename="../settings_tab.py" line="3062"/>
        <source>Skip stretches without speech</source>
        <translation>تخطّي المقاطع الخالية من الكلام</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1113"/>
        <location filename="../settings_tab.py" line="3064"/>
        <source>Reset to recommended</source>
        <translation>إعادة الضبط إلى القيم الموصى بها</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1121"/>
        <location filename="../settings_tab.py" line="1695"/>
        <location filename="../settings_tab.py" line="3066"/>
        <source>Terminology presets</source>
        <translation>قوالب المصطلحات</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1137"/>
        <location filename="../settings_tab.py" line="1268"/>
        <location filename="../settings_tab.py" line="3067"/>
        <location filename="../settings_tab.py" line="3094"/>
        <source>New…</source>
        <translation>جديد…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1140"/>
        <location filename="../settings_tab.py" line="1271"/>
        <location filename="../settings_tab.py" line="3068"/>
        <location filename="../settings_tab.py" line="3095"/>
        <source>Edit…</source>
        <translation>تعديل…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1143"/>
        <location filename="../settings_tab.py" line="1211"/>
        <location filename="../settings_tab.py" line="1274"/>
        <location filename="../settings_tab.py" line="3069"/>
        <location filename="../settings_tab.py" line="3084"/>
        <location filename="../settings_tab.py" line="3096"/>
        <source>Delete</source>
        <translation>حذف</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1165"/>
        <location filename="../settings_tab.py" line="1696"/>
        <location filename="../settings_tab.py" line="3072"/>
        <source>Voice identification</source>
        <translation>التعرّف على الصوت</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1176"/>
        <location filename="../settings_tab.py" line="3073"/>
        <source>Recognize speakers across recordings</source>
        <translation>التعرّف على المتحدثين عبر التسجيلات</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1177"/>
        <location filename="../settings_tab.py" line="3074"/>
        <source>Saves a voice profile for everyone in the recording, not just you</source>
        <translation>يحفظ ملف تعريف صوتي لكل شخص في التسجيل، وليس فقط لك</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1208"/>
        <location filename="../settings_tab.py" line="3083"/>
        <source>Rename…</source>
        <translation>إعادة تسمية…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1233"/>
        <location filename="../settings_tab.py" line="1697"/>
        <location filename="../settings_tab.py" line="3087"/>
        <source>PII masking</source>
        <translation>إخفاء البيانات الشخصية</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1244"/>
        <location filename="../settings_tab.py" line="3088"/>
        <source>Mask PII in redacted export</source>
        <translation>إخفاء البيانات الشخصية في التصدير المنقَّح</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1245"/>
        <location filename="../settings_tab.py" line="3089"/>
        <source>Phone/email/card/ID numbers -- built-in patterns plus your own</source>
        <translation>أرقام الهواتف/البريد الإلكتروني/البطاقات/الهوية — أنماط مدمجة إضافةً إلى أنماطك الخاصة</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1255"/>
        <location filename="../settings_tab.py" line="3092"/>
        <source>Custom patterns (e.g. case numbers, patient IDs) applied in addition to the built-in detectors above.</source>
        <translation>أنماط مخصَّصة (مثل أرقام القضايا ومعرّفات المرضى) تُطبَّق إضافةً إلى الكاشفات المدمجة أعلاه.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1301"/>
        <location filename="../settings_tab.py" line="3099"/>
        <location filename="../task_tab.py" line="1576"/>
        <source>Generate summary</source>
        <translation>توليد ملخص</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1302"/>
        <location filename="../settings_tab.py" line="3100"/>
        <source>Local LLM, runs after transcription</source>
        <translation>نموذج لغوي محلي، يعمل بعد التفريغ النصي</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1349"/>
        <location filename="../settings_tab.py" line="3102"/>
        <source>Summary model</source>
        <translation>نموذج الملخص</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1350"/>
        <location filename="../settings_tab.py" line="2261"/>
        <source>Picked automatically for this PC</source>
        <translation>تم اختياره تلقائيًا لهذا الكمبيوتر</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1392"/>
        <location filename="../settings_tab.py" line="3107"/>
        <source>Add template…</source>
        <translation>إضافة قالب…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1395"/>
        <location filename="../settings_tab.py" line="3108"/>
        <source>Export</source>
        <translation>تصدير</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1381"/>
        <location filename="../settings_tab.py" line="3105"/>
        <source>Summary template</source>
        <translation>قالب الملخص</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="820"/>
        <source>Hints the model about expected terminology, so English terms don&apos;t turn into phonetic mush. none = no hint. In a file, the hint affects only the first 30 seconds of speech, unless &apos;Language&apos; is Chinese or Auto-detect and no &apos;Second language&apos; is set. Also used by summarization (see &apos;Summary model&apos; below) if enabled, so the summary doesn&apos;t mangle the same terms.</source>
        <translation>يعطي النموذج تلميحًا عن المصطلحات المتوقعة، حتى لا تتحول المصطلحات الإنجليزية إلى تخمين صوتي غير دقيق. none = بلا تلميح. في الملف، لا يؤثر التلميح إلا في أول 30 ثانية من الكلام، ما لم تكن &quot;اللغة&quot; مضبوطة على &quot;الصينية&quot; أو &quot;الكشف التلقائي&quot; دون تعيين &quot;اللغة الثانية&quot;. يُستخدم أيضًا في توليد الملخص (راجع &quot;نموذج الملخص&quot; أدناه) إذا كان مفعّلًا، حتى لا يشوّه الملخص المصطلحات نفسها.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="866"/>
        <source>Regex-only first pass over common, well-structured PII shapes -- phone numbers, email addresses, credit/debit card numbers, and SSN/passport-shaped national IDs -- plus any custom patterns you add below. This is a best-effort detector, not a guarantee: it can both miss real PII in an unusual format and flag ordinary numbers (a date, a case number) that happen to look like one of these shapes -- always review a redacted export before sharing it. When on, a new &apos;Export redacted&apos; button appears next to the other export buttons; it never changes the existing TXT/SRT/VTT/DOCX/PDF exports, which always stay the full, unredacted transcript.</source>
        <translation>تمريرة أولى قائمة فقط على التعبيرات النمطية تغطي أشكال البيانات الشخصية الشائعة والمنظَّمة جيدًا — أرقام الهواتف وعناوين البريد الإلكتروني وأرقام بطاقات الائتمان/الخصم وأرقام الهوية الوطنية على غرار SSN/جواز السفر — إضافةً إلى أي أنماط مخصَّصة تضيفها أدناه. هذا كاشف يبذل أفضل جهد ممكن، وليس ضمانًا: فقد يفوّت بيانات شخصية حقيقية بتنسيق غير مألوف، وقد يُعلّم أيضًا أرقامًا عادية (تاريخًا، رقم قضية) تشبه صدفةً أحد هذه الأشكال — راجع دائمًا التصدير المُنقَّح قبل مشاركته. عند التفعيل، يظهر زر جديد &quot;تصدير منقَّح&quot; بجانب أزرار التصدير الأخرى؛ ولا يغيّر أبدًا عمليات التصدير الحالية بصيغ TXT/SRT/VTT/DOCX/PDF، التي تبقى دائمًا التفريغ النصي الكامل غير المنقَّح.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="907"/>
        <source>Use only models that are already downloaded. Scribby will not contact Hugging Face or GitHub: no downloads, no online integrity checks and no update check. A model that isn&apos;t downloaded yet stops the run with an error until you turn this off.</source>
        <extracomment>Tooltip of Settings -&gt; General -&gt; &quot;Offline mode&quot;. Hugging Face is the model hosting site, GitHub hosts Scribby&apos;s releases (the update check); keep both names as is.</extracomment>
        <translation>استخدم النماذج التي تم تنزيلها مسبقًا فقط. لن يتصل Scribby بـ Hugging Face أو GitHub: لا تنزيلات ولا عمليات تحقق من السلامة عبر الإنترنت ولا تحقق من وجود تحديثات. النموذج الذي لم يُنزَّل بعد يوقف التشغيل بخطأ إلى أن تعطِّل هذا الوضع.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1191"/>
        <location filename="../settings_tab.py" line="3077"/>
        <source>Saved voice profiles. These identify real people. Deleting a profile also removes that voice from the _speakers.json file it was saved from (if Scribby recorded that file). Other _speakers.json files next to your transcripts keep every speaker&apos;s voice until you delete them -- turning this feature off doesn&apos;t delete them.</source>
        <translation>ملفات تعريف الصوت المحفوظة. تُحدِّد هوية أشخاص حقيقيين. يؤدي حذف ملف تعريف إلى إزالة ذلك الصوت أيضًا من ملف ‎_speakers.json الذي حُفظ منه (إذا كان Scribby قد سجّل مسار ذلك الملف). أما ملفات ‎_speakers.json الأخرى الموجودة بجوار تفريغاتك النصية فتحتفظ بصوت كل متحدث إلى أن تحذف هذه الملفات — ولا يؤدي إيقاف هذه الميزة إلى حذفها.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1414"/>
        <location filename="../settings_tab.py" line="1424"/>
        <location filename="../settings_tab.py" line="3110"/>
        <location filename="../settings_tab.py" line="3111"/>
        <source>Appearance</source>
        <translation>المظهر</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1434"/>
        <location filename="../settings_tab.py" line="3112"/>
        <source>Interface language</source>
        <translation>لغة الواجهة</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1448"/>
        <location filename="../settings_tab.py" line="3114"/>
        <source>Network</source>
        <extracomment>Settings -&gt; General section header (the Offline mode switch).</extracomment>
        <translation>الشبكة</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1458"/>
        <location filename="../settings_tab.py" line="3115"/>
        <source>Offline mode</source>
        <translation>وضع عدم الاتصال</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1460"/>
        <location filename="../settings_tab.py" line="3116"/>
        <source>Use only downloaded models, never go online</source>
        <extracomment>Caption under the &quot;Offline mode&quot; switch.</extracomment>
        <translation>استخدام النماذج التي تم تنزيلها فقط، دون الاتصال بالإنترنت أبدًا</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1479"/>
        <location filename="../settings_tab.py" line="3119"/>
        <source>Updates</source>
        <extracomment>Settings -&gt; General section header: the installed version and the check for a newer Scribby release.</extracomment>
        <translation>التحديثات</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1489"/>
        <location filename="../settings_tab.py" line="3121"/>
        <source>Check for updates</source>
        <extracomment>Settings -&gt; General -&gt; Updates button: asks GitHub whether a newer Scribby release exists.</extracomment>
        <translation>التحقق من وجود تحديثات</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1512"/>
        <location filename="../settings_tab.py" line="3122"/>
        <source>Open release page</source>
        <extracomment>Settings -&gt; General -&gt; Updates link shown with a newer version: opens the Scribby releases page on GitHub in the browser.</extracomment>
        <translation>فتح صفحة الإصدار</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1523"/>
        <location filename="../settings_tab.py" line="3123"/>
        <source>Check every week</source>
        <extracomment>Settings -&gt; General -&gt; Updates switch: the automatic check.</extracomment>
        <translation>التحقق كل أسبوع</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1525"/>
        <location filename="../settings_tab.py" line="3124"/>
        <source>When Scribby starts, at most once a week. Never in Offline mode.</source>
        <extracomment>Caption under &quot;Check every week&quot;.</extracomment>
        <translation>عند بدء تشغيل Scribby، مرة واحدة في الأسبوع على الأكثر. ولا يحدث ذلك أبدًا في وضع عدم الاتصال.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1535"/>
        <location filename="../settings_tab.py" line="3127"/>
        <source>System</source>
        <translation>النظام</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1535"/>
        <location filename="../settings_tab.py" line="3128"/>
        <source>Rescan</source>
        <translation>إعادة الفحص</translation>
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
        <translation>السمة الداكنة</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1680"/>
        <source>Help</source>
        <extracomment>Screen-reader name of the &quot;?&quot; help buttons next to setting labels; the button&apos;s description is the help text itself.</extracomment>
        <translation>مساعدة</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1971"/>
        <source>{engine} doesn&apos;t recognize {language}, so this run uses Whisper.</source>
        <extracomment>Shown before a run, on the Task tab and in Settings. {engine} is GigaAM or Parakeet, {language} a name from the &quot;Languages&quot; context.</extracomment>
        <translation>لا يتعرّف ⁦{engine}⁩ على اللغة المختارة ({language})، لذلك يستخدم هذا التشغيل Whisper.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1990"/>
        <source>With {engine}, Language and Precision affect only Live mode. If {engine} doesn&apos;t recognize the chosen language, Whisper is used instead.</source>
        <extracomment>Shown while GigaAM or Parakeet is selected; {engine} is its name. &quot;Language&quot; and &quot;Precision&quot; are the names of two settings on the same page; &quot;Live mode&quot; is the live microphone transcription.</extracomment>
        <translation>مع ⁦{engine}⁩، يؤثر إعدادا &quot;اللغة&quot; و&quot;الدقة&quot; في وضع التفريغ الفوري فقط. وإذا لم يتعرّف ⁦{engine}⁩ على اللغة المختارة، فسيُستخدم Whisper بدلاً منه.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2105"/>
        <source>{engine} can&apos;t translate. Set Engine to Whisper.</source>
        <extracomment>Tooltip. &quot;Engine&quot; is the name of the choice above.</extracomment>
        <translation>لا يستطيع ⁦{engine}⁩ الترجمة. اضبط &quot;المحرّك&quot; على ⁦Whisper⁩.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2333"/>
        <source>None</source>
        <translation>بلا</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2150"/>
        <source>Pick a specific Language first: two languages can&apos;t be combined with Auto-detect.</source>
        <translation>اختر لغة محددة أولًا: لا يمكن استخدام لغة ثانية مع الكشف التلقائي عن اللغة.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="794"/>
        <source>Speech recognition model size. Bigger = more accurate but slower and more memory-hungry. tiny/base = rough draft, small/medium = good balance, large-v2/large-v3 = max accuracy, needs a powerful GPU. large-v3-turbo = much faster than large-v3, but it can&apos;t translate to English and is weak on Hindi. With Language on Auto-detect, Scribby can&apos;t warn you about Hindi in advance.</source>
        <translation>حجم نموذج التعرّف على الكلام. الأكبر = أدق لكنه أبطأ وأكثر استهلاكًا للذاكرة. tiny/base = مسودة تقريبية، small/medium = توازن جيد، large-v2/large-v3 = أقصى دقة، ويحتاج إلى وحدة معالجة رسومات قوية. ⁦large-v3-turbo⁩ = أسرع بكثير من ⁦large-v3⁩، لكنه لا يترجم إلى الإنجليزية وضعيف في الهندية. عند ضبط &quot;اللغة&quot; على &quot;الكشف التلقائي&quot;، لا يستطيع Scribby تنبيهك مسبقًا بشأن الهندية.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1979"/>
        <source>Russian and English. No terms glossary or translation.</source>
        <extracomment>Under the choice of recognition model in Settings -&gt; Recognition.</extracomment>
        <translation>الروسية والإنجليزية. من دون قائمة مصطلحات أو ترجمة.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1981"/>
        <source>25 European languages; no Chinese, Hindi or Arabic. No terms glossary or translation.</source>
        <translation>25 لغة أوروبية؛ لا تشمل الصينية أو الهندية أو العربية. من دون قائمة مصطلحات أو ترجمة.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1977"/>
        <source>About 100 languages.</source>
        <translation>نحو 100 لغة.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1834"/>
        <source>Can&apos;t translate to English; on Hindi it can skip sentences.</source>
        <extracomment>Settings -&gt; Recognition, under &quot;Model&quot; while large-v3-turbo is selected.</extracomment>
        <translation>لا يترجم إلى الإنجليزية، وقد يتخطى جملًا في الهندية.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1839"/>
        <source>rough draft</source>
        <extracomment>Follows a model name in the &quot;Model&quot; list: &quot;tiny — rough draft · 75 MB&quot;.</extracomment>
        <translation>مسودة تقريبية</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1842"/>
        <source>balanced</source>
        <extracomment>Follows a model name in the &quot;Model&quot; list: &quot;small — balanced · 484 MB&quot; (between speed and accuracy).</extracomment>
        <translation>متوازن</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1846"/>
        <source>previous large version</source>
        <extracomment>Follows the model name &quot;large-v2&quot; in the &quot;Model&quot; list.</extracomment>
        <translation>إصدار large السابق</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1848"/>
        <source>most accurate</source>
        <extracomment>Follows the model name &quot;large-v3&quot; in the &quot;Model&quot; list.</extracomment>
        <translation>الأدق</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1850"/>
        <source>fast, no translation, weak on Hindi</source>
        <extracomment>Follows the model name &quot;large-v3-turbo&quot; in the &quot;Model&quot; list. Keep it short.</extracomment>
        <translation>سريع، دون ترجمة، ضعيف في الهندية</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1856"/>
        <source>{mb} MB</source>
        <extracomment>Download size of a model, e.g. &quot;484 MB&quot;.</extracomment>
        <translation>{mb} ميغابايت</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1864"/>
        <source>downloaded</source>
        <extracomment>Last part of an item in the &quot;Model&quot; list: this model is already on this computer.</extracomment>
        <translation>تم تنزيله</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1872"/>
        <source>Economy (int8)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>اقتصادية (int8)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1874"/>
        <source>Balanced (int8_float16)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>متوازنة (int8_float16)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1876"/>
        <source>High (float16)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>عالية (float16)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1878"/>
        <source>Maximum (float32)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>قصوى (float32)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1888"/>
        <source>won&apos;t fit (~{gb} GB)</source>
        <extracomment>Settings -&gt; Recognition: why a model or a precision can&apos;t be picked, e.g. &quot;won&apos;t fit (~4.1 GB)&quot;. {gb} is the video memory it needs, or the RAM on the CPU.</extracomment>
        <translation>لن تكفي الذاكرة (~⁦{gb}⁩ غيغابايت)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1937"/>
        <source>Not supported on CPU.</source>
        <translation>غير مدعومة على CPU.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2006"/>
        <location filename="../settings_tab.py" line="2142"/>
        <source>{engine} doesn&apos;t use this setting.</source>
        <extracomment>Tooltip of a turned-off setting. {engine} is GigaAM or Parakeet.</extracomment>
        <translation>لا يستخدم ⁦{engine}⁩ هذا الإعداد.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2019"/>
        <source>{engine} doesn&apos;t use the glossary. Summaries still do.</source>
        <translation>لا يستخدم ⁦{engine}⁩ قائمة المصطلحات. لكنها ما زالت تُستخدم في الملخصات.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2108"/>
        <source>The large-v3-turbo model can&apos;t translate. Pick another model, for example large-v3.</source>
        <translation>لا يستطيع النموذج ⁦large-v3-turbo⁩ الترجمة. اختر نموذجًا آخر، مثل ⁦large-v3⁩.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2146"/>
        <source>Always on with {engine}.</source>
        <extracomment>Tooltip of the VAD filter switch. {engine} is GigaAM or Parakeet.</extracomment>
        <translation>قيد التشغيل دائمًا مع ⁦{engine}⁩.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2152"/>
        <source>A second language spoken in the recording. VAD filter stays on.</source>
        <translation>لغة ثانية يتم التحدث بها في التسجيل. يبقى مرشّح VAD قيد التشغيل.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2156"/>
        <source>Always on while a second language is set.</source>
        <translation>قيد التشغيل دائمًا ما دامت لغة ثانية محددة.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2265"/>
        <source>Recommended for this PC: {model}</source>
        <translation>الموصى به لهذا الكمبيوتر: ⁦{model}⁩</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2394"/>
        <source>Delete terminology preset</source>
        <translation>حذف قالب المصطلحات</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2395"/>
        <location filename="../settings_tab.py" line="2544"/>
        <source>Delete &quot;{name}&quot;? This can&apos;t be undone.</source>
        <translation>هل تريد حذف &quot;{name}&quot;؟ لا يمكن التراجع عن هذا الإجراء.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2419"/>
        <source>{name}  ·  saved {date}</source>
        <translation>{name}  ·  حُفظ في {date}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2453"/>
        <source>Rename voice profile</source>
        <translation>إعادة تسمية ملف تعريف الصوت</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2453"/>
        <source>Name</source>
        <translation>الاسم</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2459"/>
        <source>Couldn&apos;t rename profile</source>
        <translation>تعذّرت إعادة تسمية ملف التعريف</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2470"/>
        <source>Delete voice profile</source>
        <translation>حذف ملف تعريف الصوت</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2472"/>
        <source>Delete the saved voice profile &quot;{name}&quot;? This can&apos;t be undone -- the app will no longer suggest this name for that voice in future recordings.</source>
        <translation>هل تريد حذف ملف تعريف الصوت المحفوظ &quot;{name}&quot;؟ لا يمكن التراجع عن هذا الإجراء — لن يقترح التطبيق بعد الآن هذا الاسم لهذا الصوت في التسجيلات المستقبلية.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2543"/>
        <source>Delete PII pattern</source>
        <translation>حذف نمط PII</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2602"/>
        <source>Add summary template</source>
        <translation>إضافة قالب ملخص</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2602"/>
        <location filename="../settings_tab.py" line="2628"/>
        <source>Markdown files (*.md)</source>
        <translation>ملفات Markdown ‏(*.md)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2609"/>
        <source>Add template</source>
        <translation>إضافة قالب</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2621"/>
        <location filename="../settings_tab.py" line="2639"/>
        <source>Export template</source>
        <translation>تصدير القالب</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2626"/>
        <source>Export summary template</source>
        <translation>تصدير قالب الملخص</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2639"/>
        <source>Couldn&apos;t save &apos;{path}&apos;: {error}</source>
        <translation>تعذّر حفظ &quot;{path}&quot;: {error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2672"/>
        <source>Scanning (first run, ~10s)…</source>
        <translation>جارٍ الفحص (التشغيل الأول، نحو 10 ثوانٍ)…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2672"/>
        <source>Scanning…</source>
        <translation>جارٍ الفحص…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2718"/>
        <source>Failed to run: {error}</source>
        <extracomment>Settings -&gt; System, the GPU row after the hardware scan could not be started. {error} is the operating system&apos;s error text.</extracomment>
        <translation>تعذّر التشغيل: ⁦{error}⁩</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2722"/>
        <source>empty output</source>
        <extracomment>Settings -&gt; System, the GPU row after the hardware scan ended without printing a result. Shown after &quot;Error: &quot;.</extracomment>
        <translation>لا يوجد ناتج</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2725"/>
        <source>Error: {error}</source>
        <translation>خطأ: {error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2735"/>
        <source>{gpu} · CUDA not working</source>
        <translation>{gpu} · CUDA لا يعمل</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2737"/>
        <source>No CUDA detected</source>
        <translation>لم يُكتشف CUDA</translation>
    </message>
    <message numerus="yes">
        <location filename="../settings_tab.py" line="2742"/>
        <source>%n thread(s)</source>
        <extracomment>Settings -&gt; System, the CPU row: the number of logical processor threads.</extracomment>
        <translation>
            <numerusform>%n خيط معالجة</numerusform>
            <numerusform>خيط معالجة واحد</numerusform>
            <numerusform>خيطا معالجة</numerusform>
            <numerusform>%n خيوط معالجة</numerusform>
            <numerusform>%n خيط معالجة</numerusform>
            <numerusform>%n خيط معالجة</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2761"/>
        <source>Installed version: {version}</source>
        <extracomment>Settings -&gt; General -&gt; Updates, first row. {version} is the installed Scribby version, digits and dots like 0.1.0.</extracomment>
        <translation>الإصدار المثبَّت: ⁦{version}⁩</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2767"/>
        <source>Turn off Offline mode to check for updates.</source>
        <extracomment>Caption under the installed version while Offline mode is on (the &quot;Check for updates&quot; button is disabled then).</extracomment>
        <translation>عطِّل وضع عدم الاتصال للتحقق من وجود تحديثات.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2772"/>
        <source>Asks GitHub for the latest version number. GitHub sees your IP address and that the request is from Scribby; no files or settings are sent.</source>
        <extracomment>Caption under the installed version: what the check sends. GitHub is the site that hosts Scribby, keep the name as is. Must stay literally true: the request carries the IP address (as every connection does) and a fixed &quot;Scribby&quot; User-Agent, nothing else.</extracomment>
        <translation>يطلب من GitHub رقم أحدث إصدار. يرى GitHub عنوان IP الخاص بك ويعرف أن الطلب صادر من Scribby؛ ولا تُرسَل أي ملفات أو إعدادات.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2780"/>
        <source>Version {version} is available.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result. {version} is the newer version, digits and dots like 0.2.0.</extracomment>
        <translation>الإصدار ⁦{version}⁩ متاح.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2783"/>
        <source>You have the latest version.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: nothing newer exists.</extracomment>
        <translation>لديك أحدث إصدار.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2787"/>
        <source>No releases have been published yet.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: the project has not published any release on GitHub yet.</extracomment>
        <translation>لم يُنشر أي إصدار بعد.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2790"/>
        <source>Couldn&apos;t check for updates. Try again later.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: no network, GitHub did not answer, or the answer could not be read.</extracomment>
        <translation>تعذَّر التحقق من وجود تحديثات. حاول مرة أخرى لاحقًا.</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2823"/>
        <source>Checking for updates…</source>
        <extracomment>Settings -&gt; General -&gt; Updates, while a check the user started runs.</extracomment>
        <translation>جارٍ التحقق من وجود تحديثات…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1859"/>
        <location filename="../settings_tab.py" line="2732"/>
        <location filename="../settings_tab.py" line="2740"/>
        <source>{gb} GB</source>
        <extracomment>Download size of a model, e.g. &quot;1.5 GB&quot;.</extracomment>
        <translation>{gb} غيغابايت</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2747"/>
        <location filename="../settings_tab.py" line="3060"/>
        <source>CUDA not detected</source>
        <translation>لم يُكتشف CUDA</translation>
    </message>
</context>
<context>
    <name>SpeakerProfiles</name>
    <message>
        <location filename="../speaker_profiles.py" line="168"/>
        <source>Timed out waiting for another Scribby window to finish saving a voice profile. Try again.</source>
        <extracomment>Shown when saving or renaming a voice profile while another Scribby window holds the profile lock for too long.</extracomment>
        <translation>انتهت المهلة أثناء انتظار نافذة Scribby أخرى لإنهاء حفظ ملف تعريف الصوت. أعد المحاولة.</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="346"/>
        <location filename="../speaker_profiles.py" line="382"/>
        <source>Name can&apos;t be empty.</source>
        <extracomment>Voice profile save/rename: the name field is empty.</extracomment>
        <translation>يجب ملء حقل الاسم.</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="388"/>
        <source>Profile &quot;{profile_id}&quot; no longer exists.</source>
        <extracomment>Renaming a voice profile that was deleted meanwhile (e.g. in another Scribby window). {profile_id} is the profile&apos;s file id.</extracomment>
        <translation>ملف التعريف &quot;{profile_id}&quot; لم يعد موجودًا.</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="356"/>
        <location filename="../speaker_profiles.py" line="395"/>
        <source>A profile named &quot;{name}&quot; already exists.</source>
        <extracomment>Renaming a voice profile. {name} is the new name the user typed.</extracomment>
        <translation>يوجد بالفعل ملف تعريف باسم &quot;{name}&quot;.</translation>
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
        <translation>تلقائي</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="820"/>
        <location filename="../task_tab.py" line="881"/>
        <source>Exact</source>
        <translation>دقيق</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="820"/>
        <location filename="../task_tab.py" line="881"/>
        <source>Range</source>
        <translation>نطاق</translation>
    </message>
</context>
<context>
    <name>Stepper</name>
    <message>
        <location filename="../task_tab.py" line="752"/>
        <source>Decrease</source>
        <extracomment>Screen-reader name of the &quot;−&quot; button of a numeric stepper (e.g. the speaker count).</extracomment>
        <translation>تقليل</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="754"/>
        <source>Increase</source>
        <extracomment>Screen-reader name of the &quot;+&quot; button of a numeric stepper (e.g. the speaker count).</extracomment>
        <translation>زيادة</translation>
    </message>
</context>
<context>
    <name>SummarizeErrors</name>
    <message>
        <location filename="../summary_errors.py" line="59"/>
        <source>The built-in default summary template is missing from the installation (expected at &apos;{path}&apos;).</source>
        <extracomment>The bundled summary template file is missing (a broken installation). {path} is the full path where it was expected; keep it as is.</extracomment>
        <translation>قالب الملخص الافتراضي المدمج غير موجود في ملفات التثبيت (كان متوقعًا في &quot;⁦{path}⁩&quot;).</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="67"/>
        <source>Couldn&apos;t read summary template &apos;{template}&apos;: {error}</source>
        <extracomment>A summary template file could not be read while making a summary or exporting the template. {template} is the template&apos;s name as shown in Settings; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>تعذّرت قراءة قالب الملخص &quot;⁨{template}⁩&quot;: ⁦{error}⁩</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="75"/>
        <source>Summary template &apos;{template}&apos; is %n byte(s), over the {limit}-byte limit for a summary template.</source>
        <extracomment>A summary template in the templates folder is too large to use. %n is the file size in bytes; {template} is the template&apos;s name as shown in Settings; {limit} is the maximum size in bytes (a whole number).</extracomment>
        <translation>
            <numerusform>يبلغ حجم قالب الملخص &quot;⁨{template}⁩&quot; %n بايت، وهو أكبر من الحد المسموح به لقالب الملخص (الحد بالبايت: {limit}).</numerusform>
            <numerusform>يبلغ حجم قالب الملخص &quot;⁨{template}⁩&quot; بايتًا واحدًا، وهو أكبر من الحد المسموح به لقالب الملخص (الحد بالبايت: {limit}).</numerusform>
            <numerusform>يبلغ حجم قالب الملخص &quot;⁨{template}⁩&quot; بايتين، وهو أكبر من الحد المسموح به لقالب الملخص (الحد بالبايت: {limit}).</numerusform>
            <numerusform>يبلغ حجم قالب الملخص &quot;⁨{template}⁩&quot; %n بايتات، وهو أكبر من الحد المسموح به لقالب الملخص (الحد بالبايت: {limit}).</numerusform>
            <numerusform>يبلغ حجم قالب الملخص &quot;⁨{template}⁩&quot; %n بايتًا، وهو أكبر من الحد المسموح به لقالب الملخص (الحد بالبايت: {limit}).</numerusform>
            <numerusform>يبلغ حجم قالب الملخص &quot;⁨{template}⁩&quot; %n بايت، وهو أكبر من الحد المسموح به لقالب الملخص (الحد بالبايت: {limit}).</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="83"/>
        <source>Summary template &apos;{template}&apos; is empty.</source>
        <extracomment>The chosen summary template file has no text. {template} is the template&apos;s name as shown in Settings.</extracomment>
        <translation>قالب الملخص &quot;⁨{template}⁩&quot; فارغ.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="89"/>
        <source>Unknown summary template &apos;{key}&apos;.</source>
        <extracomment>Settings -&gt; Export template: the selected template no longer exists. {key} is the template&apos;s file name without &quot;.md&quot;.</extracomment>
        <translation>قالب الملخص &quot;⁨{key}⁩&quot; غير معروف.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="95"/>
        <source>&apos;{name}&apos; is not a .md (Markdown) file.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked is not a Markdown file. {name} is the file name. Keep &quot;.md&quot; as is.</extracomment>
        <translation>&quot;⁨{name}⁩&quot; ليس ملف Markdown (⁦.md⁩).</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="102"/>
        <source>Couldn&apos;t read &apos;{path}&apos;: {error}</source>
        <extracomment>Settings -&gt; Add template: the file the user picked could not be read. {path} is its full path; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>تعذّرت قراءة &quot;⁦{path}⁩&quot;: ⁦{error}⁩</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="109"/>
        <source>&apos;{name}&apos; is %n byte(s) -- summary templates are short structural instructions (section headings + brief notes), not full documents. The limit is {limit} bytes.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked is too large to be a summary template. %n is its size in bytes; {name} is the file name; {limit} is the maximum size in bytes (a whole number).</extracomment>
        <translation>
            <numerusform>يبلغ حجم الملف &quot;⁨{name}⁩&quot; %n بايت — قوالب الملخص تعليمات بنيوية قصيرة (عناوين الأقسام وملاحظات موجزة)، وليست مستندات كاملة. الحد الأقصى بالبايت: {limit}.</numerusform>
            <numerusform>يبلغ حجم الملف &quot;⁨{name}⁩&quot; بايتًا واحدًا — قوالب الملخص تعليمات بنيوية قصيرة (عناوين الأقسام وملاحظات موجزة)، وليست مستندات كاملة. الحد الأقصى بالبايت: {limit}.</numerusform>
            <numerusform>يبلغ حجم الملف &quot;⁨{name}⁩&quot; بايتين — قوالب الملخص تعليمات بنيوية قصيرة (عناوين الأقسام وملاحظات موجزة)، وليست مستندات كاملة. الحد الأقصى بالبايت: {limit}.</numerusform>
            <numerusform>يبلغ حجم الملف &quot;⁨{name}⁩&quot; %n بايتات — قوالب الملخص تعليمات بنيوية قصيرة (عناوين الأقسام وملاحظات موجزة)، وليست مستندات كاملة. الحد الأقصى بالبايت: {limit}.</numerusform>
            <numerusform>يبلغ حجم الملف &quot;⁨{name}⁩&quot; %n بايتًا — قوالب الملخص تعليمات بنيوية قصيرة (عناوين الأقسام وملاحظات موجزة)، وليست مستندات كاملة. الحد الأقصى بالبايت: {limit}.</numerusform>
            <numerusform>يبلغ حجم الملف &quot;⁨{name}⁩&quot; %n بايت — قوالب الملخص تعليمات بنيوية قصيرة (عناوين الأقسام وملاحظات موجزة)، وليست مستندات كاملة. الحد الأقصى بالبايت: {limit}.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="117"/>
        <source>&apos;{name}&apos; is empty.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked has no text. {name} is the file name.</extracomment>
        <translation>الملف &quot;⁨{name}⁩&quot; فارغ.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="124"/>
        <source>Couldn&apos;t copy &apos;{name}&apos; into the templates folder: {error}</source>
        <extracomment>Settings -&gt; Add template: the picked file could not be copied into Scribby&apos;s own templates folder. {name} is the file name; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>تعذّر نسخ &quot;⁨{name}⁩&quot; إلى مجلد القوالب: ⁦{error}⁩</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="134"/>
        <source>The downloaded summary model file &apos;{filename}&apos; ({model}) does not match the SHA256 Hugging Face publishes for it.
  expected: {expected}
  actual:   {actual}
This means a corrupted download or a modified file in the Hugging Face cache. Delete the cached copy (for example with `hf cache delete`) and let Scribby download it again.</source>
        <extracomment>A downloaded summary model file failed its integrity check. {filename} is the model file name; {model} is the model&apos;s name as shown in Settings; {expected} and {actual} are SHA256 checksums (keep the two aligned lines and the indentation). Keep `hf cache delete` as is: it is a command.</extracomment>
        <translation>لا يطابق ملف نموذج الملخص الذي تم تنزيله &quot;⁦{filename}⁩&quot; (⁦{model}⁩) قيمة SHA256 التي ينشرها Hugging Face لهذا الملف.
  المتوقع: ⁦{expected}⁩
  الفعلي:  ⁦{actual}⁩
هذا يعني أن التنزيل تالف أو أن ملفًا في ذاكرة التخزين المؤقت لـ Hugging Face قد عُدِّل. احذف النسخة المخزَّنة مؤقتًا (على سبيل المثال باستخدام ⁦`hf cache delete`⁩) ودع Scribby يعيد تنزيلها.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="151"/>
        <source>Offline mode is on, and the summary model &apos;{model}&apos; ({repo}) is not downloaded yet, so no summary was made. Turn off Offline mode in Settings -&gt; General to download it (~{gb} GB) with the next summary. You can turn Offline mode back on afterwards.</source>
        <extracomment>Offline mode is on and the summary model has never been downloaded. {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {gb} is the download size in gigabytes, already formatted for your language. &quot;Offline mode&quot;, &quot;Settings&quot; and &quot;General&quot; are the names of the switch, the window and its section: use the same words as there.</extracomment>
        <translation>وضع عدم الاتصال مفعَّل، ونموذج الملخص &quot;⁦{model}⁩&quot; (⁦{repo}⁩) لم يُنزّل بعد، لذا لم يتم إنشاء أي ملخص. عطِّل وضع عدم الاتصال من الإعدادات ← عام لتنزيله (~⁦{gb}⁩ غيغابايت) عند إنشاء الملخص التالي. يمكنك بعد ذلك إعادة تفعيل وضع عدم الاتصال.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="162"/>
        <source>Couldn&apos;t download the summary model &apos;{model}&apos; from Hugging Face ({repo}): {error}. Check your internet connection and try again.</source>
        <extracomment>Downloading the summary model failed. {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {error} is the download library&apos;s error text (English).</extracomment>
        <translation>تعذّر تنزيل نموذج الملخص &quot;⁦{model}⁩&quot; من Hugging Face (⁦{repo}⁩): ⁦{error}⁩. تحقّق من اتصالك بالإنترنت ثم أعد المحاولة.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="172"/>
        <source>Couldn&apos;t download the summary model &apos;{model}&apos; from Hugging Face ({repo}) because of an unexpected error: {error}. Try again; if it happens again, please report this message.</source>
        <extracomment>Downloading the summary model failed for a reason that is NOT a connection problem (e.g. a bug). {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {error} is the error&apos;s type and text (English, keep as is).</extracomment>
        <translation>تعذّر تنزيل نموذج الملخص &quot;⁦{model}⁩&quot; من Hugging Face (⁦{repo}⁩) بسبب خطأ غير متوقع: ⁦{error}⁩. حاول مرة أخرى؛ وإذا تكرر ذلك، فيُرجى الإبلاغ عن هذه الرسالة.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="182"/>
        <source>Summaries need NVIDIA&apos;s CUDA 13 cuBLAS libraries (cublas64_13.dll and cublasLt64_13.dll), and they were not found. To fix it, run setup.ps1 again, or reinstall them from the Scribby folder with: {command} -- then restart Scribby. Alternatively, install the NVIDIA CUDA Toolkit 13.x and restart Scribby. Transcription doesn&apos;t need them and still works.</source>
        <extracomment>Summaries need NVIDIA libraries that are not installed. Keep the file names (cublas64_13.dll, cublasLt64_13.dll, setup.ps1) as is. {command} is a command line the user can copy and run: keep it as is.</extracomment>
        <translation>تحتاج الملخصات إلى مكتبات ⁦NVIDIA CUDA 13 cuBLAS⁩ (الملفان ⁦cublas64_13.dll⁩ و⁦cublasLt64_13.dll⁩)، ولم يتم العثور عليها. لإصلاح ذلك، شغّل ⁦setup.ps1⁩ مرة أخرى، أو أعد تثبيتها من مجلد Scribby باستخدام الأمر: ⁦{command}⁩ — ثم أعد تشغيل Scribby. أو ثبّت ⁦NVIDIA CUDA Toolkit 13.x⁩ ثم أعد تشغيل Scribby. لا يحتاج التفريغ النصي إليها ويعمل كما هو.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="193"/>
        <source>Couldn&apos;t start the summary runtime (llama.cpp): {error}</source>
        <extracomment>The local summary runtime (llama.cpp, keep the name) could not start. {error} is the library&apos;s error text (English).</extracomment>
        <translation>تعذّر بدء بيئة تشغيل الملخص (⁦llama.cpp⁩): ⁦{error}⁩</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="200"/>
        <source>Couldn&apos;t load the summary model on GPU or CPU: {error}. The GPU may be out of memory (close other GPU-heavy apps and try again), or the downloaded file may be corrupted (delete it from the Hugging Face cache and let it re-download).</source>
        <extracomment>The summary model could not be loaded, neither on the graphics card (GPU) nor on the processor (CPU). {error} is the library&apos;s error text (English).</extracomment>
        <translation>تعذّر تحميل نموذج الملخص لا على وحدة معالجة الرسومات (GPU) ولا على المعالج (CPU): ⁦{error}⁩. ربما نفدت ذاكرة وحدة معالجة الرسومات (أغلق التطبيقات الأخرى التي تستخدمها بكثافة ثم أعد المحاولة)، أو ربما الملف الذي تم تنزيله تالف (احذفه من ذاكرة التخزين المؤقت لـ Hugging Face ودعه يُنزَّل من جديد).</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="208"/>
        <source>Summary generation failed: {error}</source>
        <extracomment>The summary model failed while writing the summary. {error} is the library&apos;s error text (English).</extracomment>
        <translation>حدث خطأ أثناء توليد الملخص: ⁦{error}⁩</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="217"/>
        <source>The transcript can&apos;t be summarized within this model&apos;s %n-token context window: the summary instructions (template and terminology) leave too little room. Try a shorter summary template or terminology preset, or free GPU memory so the model can load with its full context.</source>
        <extracomment>The summary instructions do not leave room for the transcript in the model&apos;s context window. %n is the window size in tokens (for example 4096). &quot;template&quot; and &quot;terminology preset&quot; are the summary template and the terminology preset chosen in Settings.</extracomment>
        <translation>
            <numerusform>لا يمكن تلخيص التفريغ النصي ضمن نافذة سياق هذا النموذج التي تبلغ %n رمز: تعليمات التلخيص (القالب والمصطلحات) لا تترك مساحة كافية. جرّب قالب ملخص أو قالب مصطلحات أقصر، أو حرّر ذاكرة وحدة معالجة الرسومات ليتمكن النموذج من التحميل بسياقه الكامل.</numerusform>
            <numerusform>لا يمكن تلخيص التفريغ النصي ضمن نافذة سياق هذا النموذج التي تبلغ رمزًا واحدًا: تعليمات التلخيص (القالب والمصطلحات) لا تترك مساحة كافية. جرّب قالب ملخص أو قالب مصطلحات أقصر، أو حرّر ذاكرة وحدة معالجة الرسومات ليتمكن النموذج من التحميل بسياقه الكامل.</numerusform>
            <numerusform>لا يمكن تلخيص التفريغ النصي ضمن نافذة سياق هذا النموذج التي تبلغ رمزين: تعليمات التلخيص (القالب والمصطلحات) لا تترك مساحة كافية. جرّب قالب ملخص أو قالب مصطلحات أقصر، أو حرّر ذاكرة وحدة معالجة الرسومات ليتمكن النموذج من التحميل بسياقه الكامل.</numerusform>
            <numerusform>لا يمكن تلخيص التفريغ النصي ضمن نافذة سياق هذا النموذج التي تبلغ %n رموز: تعليمات التلخيص (القالب والمصطلحات) لا تترك مساحة كافية. جرّب قالب ملخص أو قالب مصطلحات أقصر، أو حرّر ذاكرة وحدة معالجة الرسومات ليتمكن النموذج من التحميل بسياقه الكامل.</numerusform>
            <numerusform>لا يمكن تلخيص التفريغ النصي ضمن نافذة سياق هذا النموذج التي تبلغ %n رمزًا: تعليمات التلخيص (القالب والمصطلحات) لا تترك مساحة كافية. جرّب قالب ملخص أو قالب مصطلحات أقصر، أو حرّر ذاكرة وحدة معالجة الرسومات ليتمكن النموذج من التحميل بسياقه الكامل.</numerusform>
            <numerusform>لا يمكن تلخيص التفريغ النصي ضمن نافذة سياق هذا النموذج التي تبلغ %n رمز: تعليمات التلخيص (القالب والمصطلحات) لا تترك مساحة كافية. جرّب قالب ملخص أو قالب مصطلحات أقصر، أو حرّر ذاكرة وحدة معالجة الرسومات ليتمكن النموذج من التحميل بسياقه الكامل.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="225"/>
        <source>Unknown summary model &apos;{model}&apos;.</source>
        <extracomment>The summary model saved in the settings is not one Scribby knows. {model} is the saved model id (keep as is).</extracomment>
        <translation>نموذج الملخص &quot;⁦{model}⁩&quot; غير معروف.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="230"/>
        <source>The transcript is empty -- nothing to summarize.</source>
        <extracomment>Summary requested for a transcript with no text in it.</extracomment>
        <translation>التفريغ النصي فارغ — لا يوجد ما يمكن تلخيصه.</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="237"/>
        <source>Summary was generated but couldn&apos;t be saved to &apos;{path}&apos;: {error}</source>
        <extracomment>The summary was made but writing the summary file failed. {path} is the file&apos;s full path; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>تم توليد الملخص لكن تعذّر حفظه في &quot;⁦{path}⁩&quot;: ⁦{error}⁩</translation>
    </message>
</context>
<context>
    <name>SummarizeWorker</name>
    <message>
        <location filename="../workers.py" line="972"/>
        <source>Unexpected error during summarization: {error}</source>
        <extracomment>Shown as the reason in &quot;Summary failed: {error}&quot;. {error} is the underlying (English) Python error text.</extracomment>
        <translation>خطأ غير متوقع أثناء توليد الملخص: ⁦{error}⁩</translation>
    </message>
</context>
<context>
    <name>TaskTab</name>
    <message>
        <location filename="../task_tab.py" line="2798"/>
        <location filename="../task_tab.py" line="6351"/>
        <source>Transcription</source>
        <translation>التفريغ النصي</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2807"/>
        <location filename="../task_tab.py" line="6352"/>
        <source>Local transcription with speaker labels</source>
        <translation>تفريغ نصي محلي مع تسميات المتحدثين</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2821"/>
        <location filename="../task_tab.py" line="6354"/>
        <source>Live</source>
        <translation>التفريغ الفوري</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2832"/>
        <location filename="../task_tab.py" line="6353"/>
        <source>Settings</source>
        <translation>الإعدادات</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2888"/>
        <location filename="../task_tab.py" line="6361"/>
        <source>Save to</source>
        <translation>الحفظ في</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2889"/>
        <location filename="../task_tab.py" line="6362"/>
        <source>Next to the source file by default</source>
        <translation>بجانب الملف المصدر افتراضيًا</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2895"/>
        <location filename="../task_tab.py" line="6363"/>
        <source>Not selected</source>
        <translation>لم يُحدَّد</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2900"/>
        <location filename="../task_tab.py" line="6364"/>
        <source>Browse…</source>
        <translation>استعراض…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2912"/>
        <location filename="../task_tab.py" line="6365"/>
        <source>Speakers</source>
        <translation>المتحدثون</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2940"/>
        <location filename="../task_tab.py" line="6369"/>
        <source>Profile</source>
        <translation>ملف التعريف</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2948"/>
        <location filename="../task_tab.py" line="6370"/>
        <source>Change…</source>
        <translation>تغيير…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2963"/>
        <location filename="../task_tab.py" line="6371"/>
        <source>Set up speaker identification…</source>
        <translation>إعداد تحديد المتحدثين…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2984"/>
        <location filename="../task_tab.py" line="4596"/>
        <source>▶  Start</source>
        <translation>▶  بدء</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3028"/>
        <location filename="../task_tab.py" line="6378"/>
        <source>Overall progress</source>
        <translation>التقدّم الإجمالي</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3065"/>
        <location filename="../task_tab.py" line="6380"/>
        <source>Log</source>
        <translation>السجلّ</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3041"/>
        <location filename="../task_tab.py" line="6381"/>
        <source>Rename speakers…</source>
        <translation>إعادة تسمية المتحدثين…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3043"/>
        <location filename="../task_tab.py" line="6382"/>
        <source>Export as DOCX</source>
        <translation>تصدير بصيغة DOCX</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3045"/>
        <location filename="../task_tab.py" line="6383"/>
        <source>Export as PDF</source>
        <translation>تصدير بصيغة PDF</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3049"/>
        <location filename="../task_tab.py" line="6384"/>
        <source>Export redacted</source>
        <translation>تصدير منقَّح</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3181"/>
        <source>Audio and video files ({exts})</source>
        <translation>الملفات الصوتية وملفات الفيديو ‏({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3182"/>
        <source>Audio files ({exts})</source>
        <translation>الملفات الصوتية ‏({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3183"/>
        <source>Video files ({exts})</source>
        <translation>ملفات الفيديو ‏({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3184"/>
        <source>All files (*.*)</source>
        <translation>كل الملفات ‏(*.*)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3187"/>
        <source>Choose audio or video files</source>
        <translation>اختر ملفات صوتية أو ملفات فيديو</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3248"/>
        <source>Discard %n live recording(s)?</source>
        <extracomment>%n is the number of kept live recordings that will be deleted.</extracomment>
        <translation>
            <numerusform>حذف تسجيلات الميكروفون (%n)؟</numerusform>
            <numerusform>حذف تسجيل الميكروفون؟</numerusform>
            <numerusform>حذف تسجيلَي الميكروفون؟</numerusform>
            <numerusform>حذف تسجيلات الميكروفون (%n)؟</numerusform>
            <numerusform>حذف تسجيلات الميكروفون (%n)؟</numerusform>
            <numerusform>حذف تسجيلات الميكروفون (%n)؟</numerusform>
        </translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3251"/>
        <source>%n live recording(s) haven&apos;t been transcribed yet and aren&apos;t saved anywhere else. Discarding deletes them permanently.

Discard?</source>
        <extracomment>%n is the number of kept live recordings that will be deleted.</extracomment>
        <translation>
            <numerusform>تسجيلات الميكروفون هذه (%n) لم تُفرَّغ نصيًا بعد ولم تُحفظ في أي مكان آخر. حذفها يعني فقدانها نهائيًا.

هل تريد حذفها؟</numerusform>
            <numerusform>لم يُفرَّغ تسجيل الميكروفون نصيًا بعد، ولم يُحفظ في أي مكان آخر. حذفه يعني فقدانه نهائيًا.

هل تريد حذفه؟</numerusform>
            <numerusform>لم يُفرَّغ تسجيلا الميكروفون نصيًا بعد، ولم يُحفظا في أي مكان آخر. حذفهما يعني فقدانهما نهائيًا.

هل تريد حذفهما؟</numerusform>
            <numerusform>تسجيلات الميكروفون هذه (%n) لم تُفرَّغ نصيًا بعد ولم تُحفظ في أي مكان آخر. حذفها يعني فقدانها نهائيًا.

هل تريد حذفها؟</numerusform>
            <numerusform>تسجيلات الميكروفون هذه (%n) لم تُفرَّغ نصيًا بعد ولم تُحفظ في أي مكان آخر. حذفها يعني فقدانها نهائيًا.

هل تريد حذفها؟</numerusform>
            <numerusform>تسجيلات الميكروفون هذه (%n) لم تُفرَّغ نصيًا بعد ولم تُحفظ في أي مكان آخر. حذفها يعني فقدانها نهائيًا.

هل تريد حذفها؟</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3448"/>
        <source>Stop recording?</source>
        <translation>إيقاف التسجيل؟</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3450"/>
        <source>Scribby is still recording from your microphone. Closing this window stops the recording; what was recorded so far is then transcribed as usual.

Stop recording and close this window?</source>
        <translation>لا يزال Scribby يسجّل من الميكروفون. إغلاق هذه النافذة يوقف التسجيل؛ وسيُفرَّغ ما سُجّل حتى الآن نصيًا كالمعتاد.

هل تريد إيقاف التسجيل وإغلاق هذه النافذة؟</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3522"/>
        <source>Before you record</source>
        <translation>قبل التسجيل</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3554"/>
        <source>Preview clips in the temp folder are deleted when you stop. The recording is saved in {folder}, with its transcript and summaries unless you set a “Save to” folder (Live-window summaries always stay there). Scribby never deletes transcripts or summaries automatically. With “Recognize speakers across recordings” on (off by default), everyone&apos;s voice data is saved too.</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (what is stored where, must match what the app really does). {folder} is the Live recordings temp folder path (keep it). The quoted “Save to” and “Recognize speakers across recordings” are UI labels: use this locale&apos;s translation of those labels. Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>تُحذف مقاطع المعاينة الموجودة في المجلد المؤقت عند إيقاف التسجيل. يُحفظ التسجيل في ⁦{folder}⁩، مع تفريغه النصي وملخصاته، ما لم تحدد مجلدًا في &quot;الحفظ في&quot; (تبقى ملخصات نافذة التفريغ الفوري هناك دائمًا). لا يحذف Scribby التفريغات النصية ولا الملخصات تلقائيًا أبدًا. عند تفعيل &quot;التعرّف على المتحدثين عبر التسجيلات&quot; (معطّل افتراضيًا)، تُحفظ أيضًا بيانات أصوات جميع المتحدثين.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3567"/>
        <source>The raw recording is deleted once it is transcribed; otherwise it is kept for a retry until you discard it or %n hour(s) after recording ended (checked only while Scribby is open, at start and every {minutes} minutes, so it can stay longer). Audio and transcripts never leave this device; Scribby goes online only for model downloads and their integrity checks (huggingface.co) and for update checks (api.github.com). Shown once (again if it changes).</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (retention and network promise, must match what the app really does). %n is live_capture.LIVE_FAILED_RETENTION_HOURS, {minutes} is how often the running app re-checks it (keep both). Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>
            <numerusform>يُحذف التسجيل الخام فور تفريغه نصيًا؛ وإلا يُحتفَظ به لإعادة المحاولة إلى أن تحذفه أنت أو إلى حين مرور %n ساعة على انتهاء التسجيل (يُفحص ذلك فقط أثناء فتح Scribby، عند بدء التشغيل وكل {minutes} دقائق، لذا قد يبقى مدة أطول). لا يغادر الصوت والتفريغات النصية هذا الجهاز أبدًا؛ ولا يتصل Scribby بالإنترنت إلا لتنزيل النماذج ولإجراء عمليات التحقق من سلامتها (huggingface.co)، وللتحقق من وجود تحديثات (api.github.com). يظهر هذا مرة واحدة (ويظهر مجددًا إذا تغيّر).</numerusform>
            <numerusform>يُحذف التسجيل الخام فور تفريغه نصيًا؛ وإلا يُحتفَظ به لإعادة المحاولة إلى أن تحذفه أنت أو إلى حين مرور ساعة واحدة على انتهاء التسجيل (يُفحص ذلك فقط أثناء فتح Scribby، عند بدء التشغيل وكل {minutes} دقائق، لذا قد يبقى مدة أطول). لا يغادر الصوت والتفريغات النصية هذا الجهاز أبدًا؛ ولا يتصل Scribby بالإنترنت إلا لتنزيل النماذج ولإجراء عمليات التحقق من سلامتها (huggingface.co)، وللتحقق من وجود تحديثات (api.github.com). يظهر هذا مرة واحدة (ويظهر مجددًا إذا تغيّر).</numerusform>
            <numerusform>يُحذف التسجيل الخام فور تفريغه نصيًا؛ وإلا يُحتفَظ به لإعادة المحاولة إلى أن تحذفه أنت أو إلى حين مرور ساعتين على انتهاء التسجيل (يُفحص ذلك فقط أثناء فتح Scribby، عند بدء التشغيل وكل {minutes} دقائق، لذا قد يبقى مدة أطول). لا يغادر الصوت والتفريغات النصية هذا الجهاز أبدًا؛ ولا يتصل Scribby بالإنترنت إلا لتنزيل النماذج ولإجراء عمليات التحقق من سلامتها (huggingface.co)، وللتحقق من وجود تحديثات (api.github.com). يظهر هذا مرة واحدة (ويظهر مجددًا إذا تغيّر).</numerusform>
            <numerusform>يُحذف التسجيل الخام فور تفريغه نصيًا؛ وإلا يُحتفَظ به لإعادة المحاولة إلى أن تحذفه أنت أو إلى حين مرور %n ساعات على انتهاء التسجيل (يُفحص ذلك فقط أثناء فتح Scribby، عند بدء التشغيل وكل {minutes} دقائق، لذا قد يبقى مدة أطول). لا يغادر الصوت والتفريغات النصية هذا الجهاز أبدًا؛ ولا يتصل Scribby بالإنترنت إلا لتنزيل النماذج ولإجراء عمليات التحقق من سلامتها (huggingface.co)، وللتحقق من وجود تحديثات (api.github.com). يظهر هذا مرة واحدة (ويظهر مجددًا إذا تغيّر).</numerusform>
            <numerusform>يُحذف التسجيل الخام فور تفريغه نصيًا؛ وإلا يُحتفَظ به لإعادة المحاولة إلى أن تحذفه أنت أو إلى حين مرور %n ساعة على انتهاء التسجيل (يُفحص ذلك فقط أثناء فتح Scribby، عند بدء التشغيل وكل {minutes} دقائق، لذا قد يبقى مدة أطول). لا يغادر الصوت والتفريغات النصية هذا الجهاز أبدًا؛ ولا يتصل Scribby بالإنترنت إلا لتنزيل النماذج ولإجراء عمليات التحقق من سلامتها (huggingface.co)، وللتحقق من وجود تحديثات (api.github.com). يظهر هذا مرة واحدة (ويظهر مجددًا إذا تغيّر).</numerusform>
            <numerusform>يُحذف التسجيل الخام فور تفريغه نصيًا؛ وإلا يُحتفَظ به لإعادة المحاولة إلى أن تحذفه أنت أو إلى حين مرور %n ساعة على انتهاء التسجيل (يُفحص ذلك فقط أثناء فتح Scribby، عند بدء التشغيل وكل {minutes} دقائق، لذا قد يبقى مدة أطول). لا يغادر الصوت والتفريغات النصية هذا الجهاز أبدًا؛ ولا يتصل Scribby بالإنترنت إلا لتنزيل النماذج ولإجراء عمليات التحقق من سلامتها (huggingface.co)، وللتحقق من وجود تحديثات (api.github.com). يظهر هذا مرة واحدة (ويظهر مجددًا إذا تغيّر).</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3631"/>
        <source>Can&apos;t start live transcription</source>
        <extracomment>Title of the message shown when Live can&apos;t start (see the next message).</extracomment>
        <translation>تعذّر بدء التفريغ النصي الفوري</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3636"/>
        <source>The live transcription model ({model}) isn&apos;t downloaded yet, and Offline mode is on. Turn off Offline mode in Settings → General to download it (~{mb} MB).</source>
        <extracomment>{model} is the live speech-recognition model&apos;s name (&quot;small&quot;), {mb} its download size in megabytes. &quot;Offline mode&quot; and &quot;Settings → General&quot; are UI labels: use the same translation as everywhere else.</extracomment>
        <translation>نموذج التفريغ النصي الفوري (⁦{model}⁩) لم يُنزَّل بعد، ووضع عدم الاتصال مفعَّل. عطِّل وضع عدم الاتصال من الإعدادات ← عام لتنزيله (~⁦{mb}⁩ ميغابايت).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3701"/>
        <source>Scribby can&apos;t read audio in this microphone&apos;s format.</source>
        <extracomment>Microphone error, fills {message} in &quot;Microphone error: {message}&quot; and &quot;Recording from the microphone failed: {message}&quot;. The audio driver reports a sample format Scribby&apos;s recording library can&apos;t use.</extracomment>
        <translation>لا يستطيع Scribby قراءة الصوت بتنسيق هذا الميكروفون.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3707"/>
        <source>Windows didn&apos;t give a reason</source>
        <extracomment>Microphone error, fills {message} in &quot;Microphone error: {message}&quot; and &quot;Recording from the microphone failed: {message}&quot; when Windows reported the failure without any explanation.</extracomment>
        <translation>لم يذكر Windows سببًا</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3717"/>
        <source>Microphone error: {message}</source>
        <translation>خطأ في الميكروفون: {message}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3721"/>
        <source>Recording from the microphone failed: {message}

Recording has stopped. The audio recorded before the error will be transcribed.</source>
        <translation>تعذّر التسجيل من الميكروفون: {message}

توقّف التسجيل. سيتم تفريغ الصوت المسجَّل قبل حدوث الخطأ نصيًا.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3726"/>
        <source>Recording from the microphone failed: {message}

Recording has stopped. No audio was recorded, so there is nothing to transcribe.</source>
        <translation>تعذّر التسجيل من الميكروفون: {message}

توقّف التسجيل. لم يُسجَّل أي صوت، لذا لا يوجد ما يمكن تفريغه نصيًا.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3733"/>
        <source>Try another microphone (Windows Settings → System → Sound → Input), or record with another app and open the file with Browse….</source>
        <extracomment>Advice under a microphone error. The arrows are the path in Windows Settings; &quot;Browse…&quot; is the Task tab&apos;s button for choosing a file.</extracomment>
        <translation>جرّب ميكروفونًا آخر (في Windows: الإعدادات ← النظام ← الصوت ← الإدخال)، أو سجّل باستخدام تطبيق آخر وافتح الملف عبر &quot;استعراض…&quot;.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3736"/>
        <source>Microphone error</source>
        <translation>خطأ في الميكروفون</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3762"/>
        <source>Live transcription stopped</source>
        <extracomment>Title of the warning shown when the live engine ends on its own during a recording (the recording is then stopped too).</extracomment>
        <translation>توقّف التفريغ النصي الفوري</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3764"/>
        <source>The live transcription engine could not be started, so recording was stopped.</source>
        <translation>تعذّر تشغيل محرّك التفريغ النصي الفوري، لذلك تم إيقاف التسجيل.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3766"/>
        <source>The live transcription engine stopped unexpectedly, so recording was stopped.</source>
        <translation>توقّف محرّك التفريغ النصي الفوري بشكل غير متوقع، لذلك تم إيقاف التسجيل.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3830"/>
        <source>Nothing was recorded, so there is nothing to transcribe.</source>
        <translation>لم يُسجَّل أي شيء، لذا لا يوجد ما يمكن تفريغه نصيًا.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3907"/>
        <source>Live recording queued — it will be transcribed after the current run finishes.</source>
        <translation>أُضيف تسجيل الميكروفون إلى قائمة الانتظار — سيتم تفريغه نصيًا بعد انتهاء التشغيل الحالي.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="4044"/>
        <location filename="../task_tab.py" line="5508"/>
        <source>%n more file(s) queued</source>
        <translation>
            <numerusform>%n ملف إضافي في الانتظار</numerusform>
            <numerusform>%n ملف إضافي في الانتظار</numerusform>
            <numerusform>%n ملفين إضافيين في الانتظار</numerusform>
            <numerusform>%n ملفات إضافية في الانتظار</numerusform>
            <numerusform>%n ملف إضافي في الانتظار</numerusform>
            <numerusform>%n ملف إضافي في الانتظار</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4065"/>
        <source>Remove from queue</source>
        <translation>إزالة من قائمة الانتظار</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3943"/>
        <location filename="../task_tab.py" line="4178"/>
        <source>Stopped. Your live recording is kept in {folder} (deleted automatically after %n hour(s)) — press Start to transcribe it, or ✕ to discard it.</source>
        <translation>
            <numerusform>تم الإيقاف. تسجيل الميكروفون محفوظ في ⁦{folder}⁩ (يُحذف تلقائيًا بعد %n ساعة) — اضغط بدء لتفريغه نصيًا، أو ✕ لحذفه.</numerusform>
            <numerusform>تم الإيقاف. تسجيل الميكروفون محفوظ في ⁦{folder}⁩ (يُحذف تلقائيًا بعد ساعة واحدة) — اضغط بدء لتفريغه نصيًا، أو ✕ لحذفه.</numerusform>
            <numerusform>تم الإيقاف. تسجيل الميكروفون محفوظ في ⁦{folder}⁩ (يُحذف تلقائيًا بعد ساعتين) — اضغط بدء لتفريغه نصيًا، أو ✕ لحذفه.</numerusform>
            <numerusform>تم الإيقاف. تسجيل الميكروفون محفوظ في ⁦{folder}⁩ (يُحذف تلقائيًا بعد %n ساعات) — اضغط بدء لتفريغه نصيًا، أو ✕ لحذفه.</numerusform>
            <numerusform>تم الإيقاف. تسجيل الميكروفون محفوظ في ⁦{folder}⁩ (يُحذف تلقائيًا بعد %n ساعة) — اضغط بدء لتفريغه نصيًا، أو ✕ لحذفه.</numerusform>
            <numerusform>تم الإيقاف. تسجيل الميكروفون محفوظ في ⁦{folder}⁩ (يُحذف تلقائيًا بعد %n ساعة) — اضغط بدء لتفريغه نصيًا، أو ✕ لحذفه.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4196"/>
        <source>Choose a folder to save the result in</source>
        <translation>اختر مجلدًا لحفظ النتيجة</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4360"/>
        <source>no VAD</source>
        <extracomment>Task tab chip: Settings -&gt; VAD filter is off. Keep &quot;VAD&quot; as is and keep it short.</extracomment>
        <translation>بدون VAD</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4366"/>
        <source>beam {size}</source>
        <extracomment>Task tab chip: the beam size setting, e.g. &quot;beam 5&quot;. {size} is the number. Keep it short.</extracomment>
        <translation>حزمة {size}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4375"/>
        <source>Translate → EN</source>
        <extracomment>Task tab chip: Settings -&gt; &quot;Translate to English&quot; is on. &quot;EN&quot; is the target language code; keep the chip short.</extracomment>
        <translation>ترجمة ← EN</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4379"/>
        <source>Offline</source>
        <extracomment>Task tab chip shown while Settings -&gt; General -&gt; Offline mode is on (no downloads, no network). Keep it one short word.</extracomment>
        <translation>غير متصل</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4425"/>
        <source>⛔ Expected load ~{needed} GB exceeds available VRAM ({vram} GB). Pick a lighter model or a cheaper precision.</source>
        <translation>⛔ الحمل المتوقع ~{needed} غيغابايت يتجاوز VRAM المتاحة ({vram} غيغابايت). اختر نموذجًا أخف أو دقة أرخص.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4438"/>
        <source>⚠ Expected load ~{needed} GB is close to the VRAM limit ({vram} GB). Keep other heavy apps closed.</source>
        <translation>⚠ الحمل المتوقع ~{needed} غيغابايت قريب من حد VRAM ({vram} غيغابايت). أغلق التطبيقات الثقيلة الأخرى.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4444"/>
        <source>⛔ float16 isn&apos;t supported on CPU — pick int8 (fast) or float32 (slow and very heavy).</source>
        <translation>⛔ float16 غير مدعوم على CPU — اختر int8 (سريع) أو float32 (بطيء وثقيل جدًا).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4449"/>
        <source>⚠ Model {model} runs very slowly on CPU: an hour of audio can take several hours to process.</source>
        <translation>⚠ النموذج {model} يعمل ببطء شديد على CPU: قد تستغرق ساعة من الصوت عدة ساعات للمعالجة.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4455"/>
        <source>⚠ Expected load ~{needed} GB is large for {ram} GB of RAM — the system may start swapping and hang.</source>
        <translation>⚠ الحمل المتوقع ~{needed} غيغابايت كبير مقارنةً بـ {ram} غيغابايت من RAM — قد يبدأ النظام باستخدام الذاكرة الافتراضية (swap) ويتجمّد.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4466"/>
        <source>⚠ Beam size {beam} will noticeably slow things down.</source>
        <translation>⚠ حجم الحزمة (beam size) {beam} سيؤدي إلى إبطاء المعالجة بشكل ملحوظ.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4474"/>
        <source>⛔ Model {model} isn&apos;t downloaded yet, and Offline mode is on — the run will fail. Turn off Offline mode in Settings → General to download it (~{mb} MB).</source>
        <translation>⛔ النموذج ⁦{model}⁩ لم يُنزّل بعد، ووضع عدم الاتصال مفعَّل — سيفشل التشغيل. عطِّل وضع عدم الاتصال من الإعدادات ← عام لتنزيله (~⁦{mb}⁩ ميغابايت).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4479"/>
        <source>ℹ Model {model} isn&apos;t downloaded yet — needs ~{mb} MB and an internet connection.</source>
        <translation>ℹ النموذج {model} لم يُنزّل بعد — يحتاج إلى ~{mb} ميغابايت واتصالًا بالإنترنت.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4502"/>
        <source>⚠ Summary model {model} isn&apos;t downloaded yet, and Offline mode is on — no summary will be made. Turn off Offline mode in Settings → General to download it (~{gb} GB).</source>
        <translation>⚠ نموذج الملخص ⁦{model}⁩ لم يُنزّل بعد، ووضع عدم الاتصال مفعَّل — لن يتم إنشاء أي ملخص. عطِّل وضع عدم الاتصال من الإعدادات ← عام لتنزيله (~⁦{gb}⁩ غيغابايت).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4508"/>
        <source>ℹ Summary model {model} isn&apos;t downloaded yet — the first summary downloads ~{gb} GB and needs an internet connection.</source>
        <translation>ℹ نموذج الملخص ⁦{model}⁩ لم يُنزّل بعد — سيُنزَّل ~⁦{gb}⁩ غيغابايت عند إنشاء أول ملخص، ويلزم اتصال بالإنترنت.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4530"/>
        <source>⛔ No Hugging Face token found — diarization won&apos;t be able to download its model. Set the HF_TOKEN environment variable or sign in with “hf auth login”.</source>
        <translation>⛔ لم يُعثر على رمز Hugging Face — فصل المتحدثين لن يتمكن من تنزيل نموذجه. اضبط متغيّر البيئة HF_TOKEN أو سجّل الدخول باستخدام &quot;hf auth login&quot;.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5727"/>
        <source>Elapsed: {time}</source>
        <extracomment>Progress timer. {time} is the elapsed time, H:MM:SS or M:SS (Latin digits).</extracomment>
        <translation>الوقت المنقضي: {time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5731"/>
        <source>Elapsed: {elapsed}   |   Remaining (approx.): {remaining}</source>
        <extracomment>Progress timer with an estimate. {elapsed} and {remaining} are times, H:MM:SS or M:SS (Latin digits); the &quot;|&quot; only separates the two parts.</extracomment>
        <translation>الوقت المنقضي: {elapsed}   |   المتبقي (تقريبًا): {remaining}</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="5931"/>
        <source>Stopped (code {code}). Your live recording is kept in {folder} (deleted automatically after %n hour(s)) — press Start to retry, or ✕ to discard it.</source>
        <translation>
            <numerusform>تم الإيقاف (رمز الخطأ {code}). تسجيل الميكروفون محفوظ في ⁦{folder}⁩ (يُحذف تلقائيًا بعد %n ساعة) — اضغط بدء لإعادة المحاولة، أو ✕ لحذفه.</numerusform>
            <numerusform>تم الإيقاف (رمز الخطأ {code}). تسجيل الميكروفون محفوظ في ⁦{folder}⁩ (يُحذف تلقائيًا بعد ساعة واحدة) — اضغط بدء لإعادة المحاولة، أو ✕ لحذفه.</numerusform>
            <numerusform>تم الإيقاف (رمز الخطأ {code}). تسجيل الميكروفون محفوظ في ⁦{folder}⁩ (يُحذف تلقائيًا بعد ساعتين) — اضغط بدء لإعادة المحاولة، أو ✕ لحذفه.</numerusform>
            <numerusform>تم الإيقاف (رمز الخطأ {code}). تسجيل الميكروفون محفوظ في ⁦{folder}⁩ (يُحذف تلقائيًا بعد %n ساعات) — اضغط بدء لإعادة المحاولة، أو ✕ لحذفه.</numerusform>
            <numerusform>تم الإيقاف (رمز الخطأ {code}). تسجيل الميكروفون محفوظ في ⁦{folder}⁩ (يُحذف تلقائيًا بعد %n ساعة) — اضغط بدء لإعادة المحاولة، أو ✕ لحذفه.</numerusform>
            <numerusform>تم الإيقاف (رمز الخطأ {code}). تسجيل الميكروفون محفوظ في ⁦{folder}⁩ (يُحذف تلقائيًا بعد %n ساعة) — اضغط بدء لإعادة المحاولة، أو ✕ لحذفه.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4639"/>
        <location filename="../task_tab.py" line="4654"/>
        <location filename="../task_tab.py" line="4662"/>
        <location filename="../task_tab.py" line="4669"/>
        <location filename="../task_tab.py" line="4676"/>
        <source>No transcript available yet — finish a run first.</source>
        <translation>لا يتوفر تفريغ نصي بعد — أكمِل تشغيلًا أولًا.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4652"/>
        <source>This transcript has no speaker labels — there are no speakers to rename.</source>
        <translation>لا يحتوي هذا التفريغ النصي على تسميات للمتحدثين — لا يوجد متحدثون لإعادة تسميتهم.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4758"/>
        <location filename="../task_tab.py" line="4795"/>
        <location filename="../task_tab.py" line="4846"/>
        <source>Nothing to export</source>
        <translation>لا يوجد ما يُصدَّر</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4760"/>
        <location filename="../task_tab.py" line="4797"/>
        <location filename="../task_tab.py" line="4848"/>
        <source>No transcript result available to export — run a transcription first (or check that its _result.json file still exists).</source>
        <translation>لا توجد نتيجة تفريغ نصي متاحة للتصدير — شغّل تفريغًا نصيًا أولًا (أو تحقّق من أن ملف _result.json ما زال موجودًا).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4770"/>
        <source>Couldn&apos;t export DOCX</source>
        <translation>تعذّر تصدير DOCX</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4772"/>
        <location filename="../task_tab.py" line="4809"/>
        <source>Export failed while writing to disk: {error}

Check that the destination isn&apos;t open in another program and is writable, then try again.</source>
        <translation>فشلت كتابة التصدير على القرص: {error}

تحقّق من أن الوجهة ليست مفتوحة في برنامج آخر وأنها قابلة للكتابة، ثم أعد المحاولة.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4778"/>
        <location filename="../task_tab.py" line="4814"/>
        <location filename="../task_tab.py" line="4871"/>
        <source>Exported {filename}</source>
        <translation>تم تصدير {filename}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4807"/>
        <source>Couldn&apos;t export PDF</source>
        <translation>تعذّر تصدير PDF</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4858"/>
        <source>Redacting…</source>
        <translation>جارٍ التنقيح…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4880"/>
        <source>Redaction timed out — nothing exported</source>
        <translation>انتهت مهلة التنقيح — لم يُصدَّر أي شيء</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4887"/>
        <source>Redaction timed out</source>
        <translation>انتهت مهلة التنقيح</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4899"/>
        <source>Redaction failed — see message</source>
        <translation>فشل التنقيح — راجع الرسالة</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4901"/>
        <source>Couldn&apos;t export redacted transcript</source>
        <translation>تعذّر تصدير التفريغ النصي المنقَّح</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4903"/>
        <source>Export failed: {error}

Check that the destination isn&apos;t open in another program and is writable, then try again.</source>
        <translation>فشل التصدير: {error}

تحقّق من أن الوجهة ليست مفتوحة في برنامج آخر وأنها قابلة للكتابة، ثم أعد المحاولة.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5039"/>
        <source>Stopping summary…</source>
        <translation>جارٍ إيقاف الملخص…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2921"/>
        <location filename="../task_tab.py" line="6366"/>
        <source>Detect automatically or set the count; 1 = no speaker labels</source>
        <translation>اكتشاف تلقائي أو تحديد العدد؛ 1 = بدون تسميات للمتحدثين</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3268"/>
        <source>Couldn&apos;t delete the live recording (it may be in use). Scribby deletes it automatically later.</source>
        <translation>تعذّر حذف تسجيل الميكروفون (ربما يكون قيد الاستخدام). سيحذفه Scribby تلقائيًا لاحقًا.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3372"/>
        <location filename="../task_tab.py" line="4097"/>
        <source>Live recording discarded</source>
        <translation>تم حذف تسجيل الميكروفون</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3506"/>
        <source>Your live recording was deleted: it was kept for %n hour(s) without being transcribed.</source>
        <translation>
            <numerusform>تم حذف تسجيل الميكروفون: بقي محفوظًا لمدة %n ساعة دون تفريغه نصيًا.</numerusform>
            <numerusform>تم حذف تسجيل الميكروفون: بقي محفوظًا لمدة ساعة واحدة دون تفريغه نصيًا.</numerusform>
            <numerusform>تم حذف تسجيل الميكروفون: بقي محفوظًا لمدة ساعتين دون تفريغه نصيًا.</numerusform>
            <numerusform>تم حذف تسجيل الميكروفون: بقي محفوظًا لمدة %n ساعات دون تفريغه نصيًا.</numerusform>
            <numerusform>تم حذف تسجيل الميكروفون: بقي محفوظًا لمدة %n ساعة دون تفريغه نصيًا.</numerusform>
            <numerusform>تم حذف تسجيل الميكروفون: بقي محفوظًا لمدة %n ساعة دون تفريغه نصيًا.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3538"/>
        <source>Live mode records new audio from your microphone, including the voices of anyone else on the call or in the room -- not just your own. They may not know this is happening, and recording other people without their knowledge or consent may be restricted or illegal where you are (recording-consent laws vary by country and state, and by context -- a casual conversation is often treated differently than a work call). Getting the appropriate consent from everyone being recorded is your responsibility, not something this app verifies for you.</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (recording-consent warning). Translate faithfully and conservatively: do not soften or strengthen any obligation, keep the &quot;may be restricted or illegal&quot; hedge. Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>يسجّل وضع التفريغ الفوري صوتًا جديدًا من الميكروفون، بما في ذلك أصوات أي أشخاص آخرين في المكالمة أو في الغرفة، وليس صوتك وحدك. قد لا يعرفون أن هذا يحدث، وقد يكون تسجيل الآخرين دون علمهم أو موافقتهم مقيَّدًا أو غير قانوني في المكان الذي توجد فيه (تختلف قوانين الموافقة على التسجيل باختلاف البلد والولاية، وباختلاف السياق — فالمحادثة العادية كثيرًا ما تُعامَل بخلاف مكالمة العمل). الحصول على الموافقة المناسبة من جميع من يجري تسجيلهم مسؤوليتك أنت، وليس أمرًا يتحقق منه هذا التطبيق نيابةً عنك.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4063"/>
        <source>Discard live recording</source>
        <translation>حذف تسجيل الميكروفون</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4491"/>
        <source>ℹ The summary model {old} is no longer included, for licensing reasons. Summaries now use {new}; you can choose another model in Settings → Summarization.</source>
        <translation>ℹ نموذج الملخص ⁦{old}⁩ لم يعد مضمَّنًا لأسباب تتعلق بالترخيص. تستخدم الملخصات الآن ⁦{new}⁩؛ يمكنك اختيار نموذج آخر في الإعدادات ← توليد الملخص.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="4889"/>
        <source>Redaction took longer than %n second(s) and was stopped before finishing, so nothing was exported. This usually means one of the custom PII patterns in Settings → Privacy → &quot;PII masking&quot; is pathologically slow on this transcript&apos;s text — try removing or simplifying the most recently added one and export again.</source>
        <translation>
            <numerusform>استغرق التنقيح أكثر من %n ثانية وأُوقف قبل اكتماله، لذا لم يُصدَّر أي شيء. يعني هذا عادةً أن أحد أنماط PII المخصَّصة لديك في الإعدادات ← الخصوصية ← &quot;إخفاء البيانات الشخصية&quot; بطيء للغاية على نص هذا التفريغ النصي — جرّب إزالة آخر نمط أضفته أو تبسيطه، ثم أعد التصدير.</numerusform>
            <numerusform>استغرق التنقيح أكثر من %n ثانية وأُوقف قبل اكتماله، لذا لم يُصدَّر أي شيء. يعني هذا عادةً أن أحد أنماط PII المخصَّصة لديك في الإعدادات ← الخصوصية ← &quot;إخفاء البيانات الشخصية&quot; بطيء للغاية على نص هذا التفريغ النصي — جرّب إزالة آخر نمط أضفته أو تبسيطه، ثم أعد التصدير.</numerusform>
            <numerusform>استغرق التنقيح أكثر من %n ثانيتين وأُوقف قبل اكتماله، لذا لم يُصدَّر أي شيء. يعني هذا عادةً أن أحد أنماط PII المخصَّصة لديك في الإعدادات ← الخصوصية ← &quot;إخفاء البيانات الشخصية&quot; بطيء للغاية على نص هذا التفريغ النصي — جرّب إزالة آخر نمط أضفته أو تبسيطه، ثم أعد التصدير.</numerusform>
            <numerusform>استغرق التنقيح أكثر من %n ثوانٍ وأُوقف قبل اكتماله، لذا لم يُصدَّر أي شيء. يعني هذا عادةً أن أحد أنماط PII المخصَّصة لديك في الإعدادات ← الخصوصية ← &quot;إخفاء البيانات الشخصية&quot; بطيء للغاية على نص هذا التفريغ النصي — جرّب إزالة آخر نمط أضفته أو تبسيطه، ثم أعد التصدير.</numerusform>
            <numerusform>استغرق التنقيح أكثر من %n ثانية وأُوقف قبل اكتماله، لذا لم يُصدَّر أي شيء. يعني هذا عادةً أن أحد أنماط PII المخصَّصة لديك في الإعدادات ← الخصوصية ← &quot;إخفاء البيانات الشخصية&quot; بطيء للغاية على نص هذا التفريغ النصي — جرّب إزالة آخر نمط أضفته أو تبسيطه، ثم أعد التصدير.</numerusform>
            <numerusform>استغرق التنقيح أكثر من %n ثانية وأُوقف قبل اكتماله، لذا لم يُصدَّر أي شيء. يعني هذا عادةً أن أحد أنماط PII المخصَّصة لديك في الإعدادات ← الخصوصية ← &quot;إخفاء البيانات الشخصية&quot; بطيء للغاية على نص هذا التفريغ النصي — جرّب إزالة آخر نمط أضفته أو تبسيطه، ثم أعد التصدير.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5023"/>
        <source>Check cancelled. Nothing was started.</source>
        <translation>أُلغي التحقق. لم يبدأ أي شيء.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5055"/>
        <source>Choose an existing audio or video file</source>
        <translation>اختر ملفًا صوتيًا أو ملف فيديو موجودًا</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5076"/>
        <source>Possible problems</source>
        <translation>مشكلات محتملة</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5077"/>
        <source>Serious warnings were found:

{warnings}

Run anyway?</source>
        <translation>عُثر على تحذيرات جسيمة:

{warnings}

هل تريد المتابعة رغم ذلك؟</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3022"/>
        <location filename="../task_tab.py" line="5132"/>
        <location filename="../task_tab.py" line="5194"/>
        <source>Checking access to the speaker model…</source>
        <translation>جارٍ التحقق من الوصول إلى نموذج المتحدثين…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3039"/>
        <location filename="../task_tab.py" line="6386"/>
        <source>Open transcript</source>
        <translation>فتح التفريغ النصي</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3051"/>
        <location filename="../task_tab.py" line="6385"/>
        <source>Open folder</source>
        <translation>فتح المجلد</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4409"/>
        <source>⛔ GPU is selected, but no working CUDA was detected — the run will almost certainly fail. Switch Device to CPU in Settings → Recognition.</source>
        <translation>⛔ تم اختيار GPU، لكن لم يتم العثور على تثبيت CUDA يعمل بشكل صحيح — من شبه المؤكد أن التشغيل سيفشل. بدّل &quot;الجهاز&quot; إلى المعالج (CPU) من الإعدادات ← التعرّف.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4419"/>
        <source>⛔ {engine} needs ~{needed} GB of video memory, and this graphics card has {vram} GB. Switch Device to CPU in Settings → Recognition.</source>
        <extracomment>{engine} is GigaAM or Parakeet, which have no smaller model to pick, or Whisper when even its smallest does not fit.</extracomment>
        <translation>⛔ يحتاج ⁦{engine}⁩ إلى ~{needed} غيغابايت من ذاكرة الفيديو، وبطاقة الرسوميات هذه فيها {vram} غيغابايت. بدّل &quot;الجهاز&quot; إلى المعالج (CPU) من الإعدادات ← التعرّف.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4433"/>
        <source>If the recording has one speaker, set Speakers to “Exact” and 1: without speaker detection it needs ~{needed} GB.</source>
        <extracomment>Added after a &quot;not enough video memory&quot; warning. &quot;Speakers&quot; and &quot;Exact&quot; are the control&apos;s label and option on the Task tab.</extracomment>
        <translation>إذا كان في التسجيل متحدث واحد، فاضبط &quot;المتحدثون&quot; على &quot;دقيق&quot; = 1: من دون اكتشاف المتحدثين يلزم ~{needed} غيغابايت.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4461"/>
        <source>⚠ Model {model} is weak on Hindi: it makes more mistakes and can skip whole sentences. For Hindi, large-v3 is better.</source>
        <translation>⚠ النموذج ⁦{model}⁩ ضعيف في الهندية: يرتكب أخطاء أكثر وقد يتخطى جملًا كاملة. النموذج ⁦large-v3⁩ أفضل للهندية.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4596"/>
        <source>■  Stop</source>
        <translation>■  إيقاف</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5201"/>
        <source>Downloading a model…</source>
        <translation>جارٍ تنزيل نموذج…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5208"/>
        <source>Downloading the speech recognition model (~{gb} GB). This happens only once.</source>
        <translation>جارٍ تنزيل نموذج التعرّف على الكلام (~⁦{gb}⁩ غيغابايت). يحدث هذا مرة واحدة فقط.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5212"/>
        <source>Downloading the speaker identification model. This happens only once.</source>
        <translation>جارٍ تنزيل نموذج المتحدثين. يحدث هذا مرة واحدة فقط.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5218"/>
        <source>Couldn&apos;t reach the model download server. Check your internet connection and run again.</source>
        <translation>تعذّر الوصول إلى خادم تنزيل النموذج. تحقّق من اتصالك بالإنترنت ثم أعد التشغيل.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5221"/>
        <source>The model download didn&apos;t finish. See the details below.</source>
        <translation>لم يكتمل تنزيل النموذج. راجع التفاصيل أدناه.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5229"/>
        <source>Stopped: the GPU ran out of memory. Switch Device to CPU in Settings → Recognition, or close other GPU-heavy programs. Details are in the log below.</source>
        <extracomment>As the next message, for a run with GigaAM or Parakeet: they have no smaller Model or lighter Precision to choose.</extracomment>
        <translation>تم الإيقاف: نفدت ذاكرة GPU. بدّل &quot;الجهاز&quot; إلى المعالج (CPU) من الإعدادات ← التعرّف، أو أغلق البرامج الأخرى التي تستهلك GPU بكثافة. التفاصيل في السجلّ أدناه.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5236"/>
        <source>Stopped: the GPU ran out of memory. Choose a smaller Model or a lighter Precision in Settings → Recognition, or close other GPU-heavy programs. Details are in the log below.</source>
        <extracomment>Status line after a transcription failed because the graphics card (GPU) ran out of memory. &quot;Settings → Recognition&quot;, &quot;Model&quot; and &quot;Precision&quot; are the names of that settings page and its controls.</extracomment>
        <translation>تم الإيقاف: نفدت ذاكرة GPU. اختر من الإعدادات ← التعرّف نموذجًا أصغر في &quot;النموذج&quot; أو دقة أخف في &quot;الدقة&quot;، أو أغلق البرامج الأخرى التي تستهلك GPU بكثافة. التفاصيل في السجلّ أدناه.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5244"/>
        <source>Stopped: the GPU (CUDA) isn&apos;t working on this computer. Switch Device to CPU in Settings → Recognition, or update the NVIDIA driver. Details are in the log below.</source>
        <extracomment>Status line after a transcription failed because CUDA (the NVIDIA GPU runtime, keep the name) doesn&apos;t work: no GPU, a driver or library error. &quot;Settings → Recognition&quot; and &quot;Device&quot; are the names of that settings page and its control.</extracomment>
        <translation>تم الإيقاف: لا يعمل GPU (CUDA) على هذا الكمبيوتر. بدّل &quot;الجهاز&quot; إلى المعالج (CPU) من الإعدادات ← التعرّف، أو حدّث برنامج تشغيل NVIDIA. التفاصيل في السجلّ أدناه.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5314"/>
        <source>Batch paused: speaker identification isn&apos;t set up. Fix it, then press Start.</source>
        <translation>أُوقفت الدفعة مؤقتًا: تحديد المتحدثين غير مُعدّ. أصلح ذلك، ثم اضغط بدء.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5338"/>
        <source>Not started: speaker identification isn&apos;t ready.</source>
        <extracomment>TaskTab status line after Start with speaker labels failed the Hugging Face access check (no token, invalid token, no access, or Hugging Face unreachable) and the user closed the setup dialog without starting. &quot;isn&apos;t ready&quot; covers all of these causes, not only &quot;not configured&quot;; keep it that general.</extracomment>
        <translation>لم يبدأ: تحديد المتحدثين غير جاهز.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5401"/>
        <source>Check cancelled, but the pasted token stayed in the Hugging Face token file.</source>
        <extracomment>TaskTab status line, shown after the user closed the speaker setup dialog while a pasted token was being saved and putting the token file back failed. &quot;Hugging Face token file&quot; as elsewhere.</extracomment>
        <translation>أُلغي التحقق، لكن الرمز الذي لصقته بقي في ملف رمز Hugging Face.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5469"/>
        <source>Replace edited transcript?</source>
        <translation>هل تريد استبدال التفريغ النصي المعدَّل؟</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5471"/>
        <source>A transcript of &quot;{filename}&quot; with renamed speakers already exists in:
{folder}

Running it again replaces that transcript, and the speaker names you entered will be lost. Replace it?</source>
        <translation>يوجد بالفعل تفريغ نصي لـ &quot;{filename}&quot; بأسماء متحدثين معدَّلة في:
{folder}

ستؤدي إعادة التشغيل إلى استبدال هذا التفريغ النصي، وستُفقد أسماء المتحدثين التي أدخلتها. هل تريد استبداله؟</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5498"/>
        <source>Starting (loading the model may take a while)…</source>
        <translation>جارٍ البدء (قد يستغرق تحميل النموذج بعض الوقت)…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5508"/>
        <source>last file in this batch</source>
        <translation>آخر ملف في هذه الدفعة</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5509"/>
        <source>▶ Batch: {filename} — {more}</source>
        <translation>▶ الدفعة: {filename} — {more}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5577"/>
        <source>No news from the speech engine for {time}. It may still be downloading or loading the model. If this doesn&apos;t change in a few minutes, press Stop and try again.</source>
        <extracomment>Status line, shown (not a dialog) when the speech engine has printed nothing for a while; the run keeps going. {time} is how long, M:SS or H:MM:SS (Latin digits). &quot;Stop&quot; is the Stop button.</extracomment>
        <translation>لا أخبار من محرّك التعرّف على الكلام منذ ⁦{time}⁩. ربما لا يزال ينزّل النموذج أو يحمّله. إذا لم يتغيّر ذلك خلال بضع دقائق، فاضغط &quot;إيقاف&quot; وحاول مرة أخرى.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5649"/>
        <source>Speech recognition</source>
        <translation>التعرّف على الكلام</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5651"/>
        <source>Speaker detection</source>
        <translation>اكتشاف المتحدثين</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5653"/>
        <source>Assembling result</source>
        <translation>جارٍ تجميع النتيجة</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5668"/>
        <source>{title}{sub_suffix}: {percent:.0f}%</source>
        <translation>{title}{sub_suffix}: ‏{percent:.0f}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5851"/>
        <location filename="../task_tab.py" line="6218"/>
        <source>Done</source>
        <translation>اكتمل</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5852"/>
        <location filename="../task_tab.py" line="6148"/>
        <source>Took: {time}</source>
        <translation>المدة: {time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5944"/>
        <source>Stopped.</source>
        <extracomment>Status line after the user pressed Stop during a transcription.</extracomment>
        <translation>تم الإيقاف.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5946"/>
        <source>Stopped by you.</source>
        <extracomment>Log line after the user pressed Stop during a transcription.</extracomment>
        <translation>تم الإيقاف بطلب منك.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5957"/>
        <source>Stopped with an error (code {code}) — see the log below</source>
        <translation>توقّف مع خطأ (رمز الخطأ {code}) — راجع السجلّ أدناه</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5958"/>
        <source>Stopped after: {time}</source>
        <translation>توقّف بعد: {time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5982"/>
        <source>Summarizing — starting…</source>
        <translation>توليد الملخص — جارٍ البدء…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6007"/>
        <source>Downloading model</source>
        <translation>جارٍ تنزيل النموذج</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6009"/>
        <source>Loading model</source>
        <translation>جارٍ تحميل النموذج</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6011"/>
        <source>Generating summary</source>
        <translation>جارٍ توليد الملخص</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6024"/>
        <source>Summarizing — {title}: {percent:.0f}%</source>
        <translation>توليد الملخص — {title}: ‏{percent:.0f}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6033"/>
        <source>one-time download of ~{gb} GB</source>
        <translation>تنزيل لمرة واحدة بحجم ~⁦{gb}⁩ غيغابايت</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6043"/>
        <source>the first summary after Scribby starts can take up to a minute while the graphics card gets ready; later ones are much faster.</source>
        <translation>قد يستغرق أول ملخص بعد تشغيل Scribby ما يصل إلى دقيقة بينما تتهيأ بطاقة الرسوميات؛ أما الملخصات اللاحقة فأسرع بكثير.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6055"/>
        <source>Done — summary ready</source>
        <translation>اكتمل — الملخص جاهز</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6070"/>
        <source>Done (summary failed — see Details)</source>
        <translation>اكتمل (فشل توليد الملخص — راجع &quot;التفاصيل&quot;)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6087"/>
        <source>Done (summary cancelled)</source>
        <translation>اكتمل (أُلغي توليد الملخص)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6154"/>
        <source>Writing the summary… {percent}%</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card while the summary is generated.</extracomment>
        <translation>جارٍ توليد الملخص… {percent}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6157"/>
        <source>Summary saved</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card: the summary file is on disk.</extracomment>
        <translation>تم حفظ الملخص</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6161"/>
        <source>No summary — see Details</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card: the summary failed or was stopped. &quot;Details&quot; is the button below that opens the log.</extracomment>
        <translation>لا يوجد ملخص — راجع &quot;التفاصيل&quot;</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6224"/>
        <source>Ready to start</source>
        <translation>جاهز للبدء</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6226"/>
        <source>No file selected</source>
        <translation>لم يُحدَّد أي ملف</translation>
    </message>
</context>
<context>
    <name>TranscriptWindow</name>
    <message>
        <location filename="../task_tab.py" line="1475"/>
        <source>Transcript</source>
        <translation>التفريغ النصي</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1475"/>
        <source>Summary</source>
        <translation>الملخص</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1477"/>
        <source>Search transcript…</source>
        <translation>ابحث في التفريغ النصي…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1481"/>
        <source>Transcript not available — couldn&apos;t find or read the transcript output files (_result.json or .srt). Check the Log panel for details.</source>
        <extracomment>Shown instead of the transcript when it could not be loaded. &quot;_result.json&quot; and &quot;.srt&quot; are file names/extensions, keep them as is.</extracomment>
        <translation>التفريغ النصي غير متاح — تعذّر العثور على ملفات مخرجات التفريغ النصي (‎_result.json أو ‎.srt) أو قراءتها. راجع لوحة السجلّ لمعرفة التفاصيل.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1483"/>
        <source>No lines match your search.</source>
        <translation>لا توجد أسطر تطابق بحثك.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1492"/>
        <source>Scribby — Transcript — {title_hint}</source>
        <extracomment>Window title. {title_hint} is the transcript&apos;s output file name (e.g. &quot;meeting_transcript_speakers.txt&quot;); keep it verbatim.</extracomment>
        <translation>Scribby — التفريغ النصي — {title_hint}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1494"/>
        <source>Scribby — Transcript</source>
        <translation>Scribby — التفريغ النصي</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1500"/>
        <source>All</source>
        <extracomment>Speaker filter chip that shows the lines of every speaker (the other chips are the speaker codes S1, S2, ...).</extracomment>
        <translation>الكل</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1581"/>
        <source>Summary wasn&apos;t enabled for this run. Turn on &quot;{setting}&quot; in Settings, then run the transcription again.</source>
        <extracomment>{setting} is the name of the &quot;Generate summary&quot; switch in Settings, inserted already translated; keep the quotes around it (use your language&apos;s quotation marks).</extracomment>
        <translation>لم يكن الملخص مفعّلًا في هذا التشغيل. فعّل &quot;{setting}&quot; في الإعدادات، ثم أعد تشغيل التفريغ النصي.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1588"/>
        <source>Generating summary… {percent}%

This can take a while the first time (downloading and loading the model).</source>
        <extracomment>{percent} is a whole number 0-100 (Latin digits). The &quot;%&quot; sign is part of this text: place and space it as your language writes percentages.</extracomment>
        <translation>جارٍ توليد الملخص… {percent}%

قد يستغرق ذلك بعض الوقت في المرة الأولى (تنزيل النموذج ثم تحميله في الذاكرة).</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1595"/>
        <source>(empty summary)</source>
        <translation>(ملخص فارغ)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1599"/>
        <source>Summary failed: {error}</source>
        <extracomment>{error} is the reason, already translated (an error text from the system or a library inside it stays English); keep it as is.</extracomment>
        <translation>تعذّر توليد الملخص: {error}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1602"/>
        <source>Summary generation was cancelled.</source>
        <translation>تم إلغاء توليد الملخص.</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1604"/>
        <source>The summary will be generated after transcription finishes.</source>
        <translation>سيتم توليد الملخص بعد انتهاء التفريغ النصي.</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="1741"/>
        <source>Showing {shown} of %n line(s)</source>
        <extracomment>Line counter above the transcript. %n is the TOTAL number of lines and picks the plural form (e.g. ru &quot;из %n строки/строк&quot;); {shown} is how many of them match the current search/speaker filter (0 to %n).</extracomment>
        <translation>
            <numerusform>عرض {shown} من أصل %n سطر</numerusform>
            <numerusform>عرض {shown} من أصل سطر واحد</numerusform>
            <numerusform>عرض {shown} من أصل سطرين</numerusform>
            <numerusform>عرض {shown} من أصل %n أسطر</numerusform>
            <numerusform>عرض {shown} من أصل %n سطرًا</numerusform>
            <numerusform>عرض {shown} من أصل %n سطر</numerusform>
        </translation>
    </message>
</context>
<context>
    <name>UpdateNoticeBar</name>
    <message>
        <location filename="../main.py" line="337"/>
        <source>Scribby {version} is available.</source>
        <extracomment>Notice bar at the top of the main window after the weekly check. {version} is the new version, digits and dots like 0.2.0.</extracomment>
        <translation>يتوفر Scribby ⁦{version}⁩.</translation>
    </message>
    <message>
        <location filename="../main.py" line="341"/>
        <source>Open release page</source>
        <extracomment>Notice bar button: opens the Scribby releases page on GitHub.</extracomment>
        <translation>فتح صفحة الإصدار</translation>
    </message>
    <message>
        <location filename="../main.py" line="344"/>
        <source>Close</source>
        <extracomment>Notice bar button: hides the notice (it returns after the next weekly check).</extracomment>
        <translation>إغلاق</translation>
    </message>
    <message>
        <location filename="../main.py" line="346"/>
        <source>Close the update notice</source>
        <extracomment>Screen-reader name of the notice bar&apos;s &quot;Close&quot; button.</extracomment>
        <translation>إغلاق إشعار التحديث</translation>
    </message>
</context>
<context>
    <name>_ScrollableModalDialog</name>
    <message>
        <location filename="../main.py" line="170"/>
        <location filename="../main.py" line="182"/>
        <source>Done</source>
        <translation>اكتمل</translation>
    </message>
</context>
</TS>
