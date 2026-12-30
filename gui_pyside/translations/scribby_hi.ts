<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="hi" sourcelanguage="en">
<context>
    <name>DoneCard</name>
    <message>
        <location filename="../done_card.py" line="94"/>
        <source>The transcript is empty</source>
        <extracomment>Title of the result card: the run succeeded, but no speech was found, so the transcript has no text.</extracomment>
        <translation>ट्रांसक्रिप्ट खाली है</translation>
    </message>
    <message>
        <location filename="../done_card.py" line="130"/>
        <source>Details</source>
        <translation>विवरण</translation>
    </message>
    <message>
        <location filename="../done_card.py" line="97"/>
        <source>Transcript ready</source>
        <extracomment>Title of the card shown after a transcription finished successfully.</extracomment>
        <translation>ट्रांसक्रिप्ट तैयार है</translation>
    </message>
</context>
<context>
    <name>DropZone</name>
    <message>
        <location filename="../task_tab.py" line="230"/>
        <source>mono</source>
        <extracomment>Drop zone subtitle: a one-channel audio file.</extracomment>
        <translation>मोनो</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="233"/>
        <source>stereo</source>
        <extracomment>Drop zone subtitle: a two-channel audio file.</extracomment>
        <translation>स्टीरियो</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="237"/>
        <source>{count}ch</source>
        <extracomment>Drop zone subtitle: the channel count of an audio file with neither one nor two channels, abbreviated (&quot;6ch&quot;). {count} is the number.</extracomment>
        <translation>{count} चैनल</translation>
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
        <translation>यहां एक ऑडियो या वीडियो फ़ाइल खींचकर छोड़ें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="945"/>
        <location filename="../task_tab.py" line="1151"/>
        <source>wav, mp3, m4a, flac, mp4, mkv — or choose manually</source>
        <translation>wav, mp3, m4a, flac, mp4, mkv — या मैन्युअल रूप से चुनें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="964"/>
        <location filename="../task_tab.py" line="1085"/>
        <source>Browse…</source>
        <translation>ब्राउज़ करें…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1008"/>
        <source>Discard live recording</source>
        <translation>लाइव रिकॉर्डिंग हटाएं</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1010"/>
        <source>Clear selection</source>
        <translation>चयन हटाएं</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1129"/>
        <source>Unsupported format — audio or video only</source>
        <translation>फ़ॉर्मेट समर्थित नहीं है — केवल ऑडियो या वीडियो</translation>
    </message>
</context>
<context>
    <name>Glossaries</name>
    <message>
        <location filename="../glossaries.py" line="152"/>
        <location filename="../glossaries.py" line="169"/>
        <source>Name and terms can&apos;t be empty.</source>
        <extracomment>Shown in the terminology-preset edit dialog when Save is pressed with an empty name or an empty terms box.</extracomment>
        <translation>नाम और शब्द खाली नहीं हो सकते।</translation>
    </message>
    <message>
        <location filename="../glossaries.py" line="156"/>
        <location filename="../glossaries.py" line="178"/>
        <source>A preset named &quot;{name}&quot; already exists.</source>
        <extracomment>Terminology-preset edit dialog. {name} is the preset name the user typed.</extracomment>
        <translation>“{name}” नाम का प्रीसेट पहले से मौजूद है।</translation>
    </message>
    <message>
        <location filename="../glossaries.py" line="173"/>
        <source>Preset &quot;{preset_id}&quot; no longer exists.</source>
        <extracomment>Terminology-preset edit dialog: the preset was deleted (e.g. in another Scribby window) while it was being edited. {preset_id} is its file id.</extracomment>
        <translation>प्रीसेट “{preset_id}” अब मौजूद नहीं है।</translation>
    </message>
</context>
<context>
    <name>GlossaryEditDialog</name>
    <message>
        <location filename="../settings_tab.py" line="449"/>
        <source>Edit terminology preset</source>
        <translation>शब्दावली प्रीसेट संपादित करें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="449"/>
        <source>New terminology preset</source>
        <translation>नया शब्दावली प्रीसेट</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="459"/>
        <source>Name</source>
        <translation>नाम</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="466"/>
        <source>Terms</source>
        <translation>शब्द</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="469"/>
        <source>Get prompt</source>
        <translation>प्रॉम्प्ट पाएं</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="474"/>
        <source>Scribby recognizes names, titles and specialized words better when it knows them in advance. Click &quot;Get prompt&quot;, paste it into any chatbot (ChatGPT, Claude, Gemini and so on), copy the list of terms it returns and paste it into the Terms field. Scribby itself sends nothing anywhere. Don&apos;t put personal data in the list.</source>
        <translation>अगर Scribby को नाम, शीर्षक और खास शब्द पहले से पता हों, तो वह उन्हें बेहतर पहचानता है। “प्रॉम्प्ट पाएं” पर क्लिक करें, प्रॉम्प्ट को किसी भी चैटबॉट (ChatGPT, Claude, Gemini वगैरह) में पेस्ट करें, उससे मिली शब्दों की सूची कॉपी करें और उसे “शब्द” फ़ील्ड में पेस्ट करें। Scribby खुद कहीं कुछ नहीं भेजता। सूची में व्यक्तिगत डेटा न डालें।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="478"/>
        <source>Help</source>
        <translation>सहायता</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="490"/>
        <source>Prompt copied. Paste it into any chatbot.</source>
        <translation>प्रॉम्प्ट कॉपी हो गया। इसे किसी भी चैटबॉट में पेस्ट करें।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="505"/>
        <source>Cancel</source>
        <translation>रद्द करें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="509"/>
        <source>Save</source>
        <translation>सहेजें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="535"/>
        <source>I use a speech-to-text app. Give me a list of terms that are likely to be spoken in recordings on this topic: {name}. Include names, product and company names, abbreviations and specialized words that a speech recognizer could get wrong. Rules: one line, terms separated by commas, no explanations, no numbering; at most 50 terms, most important last; write each term the way it should appear in the transcript (keep English terms in English). If the topic is broader than the title, I will add a few words below.</source>
        <extracomment>Copied to the clipboard by &quot;Get prompt&quot; for the user to paste into a chatbot. {name} is the preset name; keep it as is. Whisper keeps the END of a long term list, so &quot;most important last&quot; must stay last.</extracomment>
        <translation>मेरे पास एक स्पीच-टू-टेक्स्ट ऐप है। इस विषय की रिकॉर्डिंग्स में जिन शब्दों के बोले जाने की संभावना है, उनकी सूची दें: {name}। इसमें नाम, प्रोडक्ट और कंपनियों के नाम, संक्षिप्त रूप और ऐसे खास शब्द शामिल करें जिन्हें स्पीच रिकग्निशन गलत समझ सकता है। नियम: एक ही पंक्ति, शब्द कॉमा से अलग, कोई व्याख्या नहीं, कोई क्रमांक नहीं; ज़्यादा से ज़्यादा 50 शब्द, सबसे ज़रूरी आख़िर में; हर शब्द वैसे ही लिखें जैसे वह ट्रांसक्रिप्ट में दिखना चाहिए (अंग्रेज़ी शब्द अंग्रेज़ी में ही रखें)। अगर विषय शीर्षक से ज़्यादा व्यापक है, तो नीचे कुछ और शब्द लिखे होंगे।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="551"/>
        <source>Enter a name first: the chatbot uses it to understand the topic.</source>
        <translation>पहले नाम दर्ज करें: चैटबॉट इसी से विषय समझता है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="561"/>
        <source>Terms: about {n}. Fits.</source>
        <extracomment>Under the Terms box. {n} is the number of terms typed.</extracomment>
        <translation>शब्द: लगभग {n}। सीमा के भीतर।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="565"/>
        <source>Terms: about {n}. Too long: Whisper only uses the last ~224 tokens, the rest will be dropped.</source>
        <extracomment>Under the Terms box; saving still works. {n} is the number of terms typed.</extracomment>
        <translation>शब्द: लगभग {n}। बहुत लंबा: Whisper सिर्फ़ आखिरी लगभग 224 टोकन इस्तेमाल करता है, बाकी हटा दिए जाएंगे।</translation>
    </message>
</context>
<context>
    <name>HfAccessDialog</name>
    <message>
        <location filename="../hf_access_dialog.py" line="447"/>
        <source>Set up speaker identification</source>
        <translation>बोलने वालों की पहचान सेट अप करें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="448"/>
        <source>What to do</source>
        <translation>क्या करना है</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="449"/>
        <source>About the models</source>
        <translation>मॉडलों के बारे में</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="451"/>
        <source>Create a free Hugging Face account</source>
        <translation>मुफ़्त Hugging Face खाता बनाएं</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="452"/>
        <source>Accept the model&apos;s conditions</source>
        <translation>मॉडल की शर्तें स्वीकार करें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="453"/>
        <source>Create a Read token</source>
        <translation>Read टोकन बनाएं</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="454"/>
        <source>Make the token available to Scribby</source>
        <translation>टोकन को Scribby के लिए उपलब्ध कराएं</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="457"/>
        <source>Skip this if you already have one.</source>
        <translation>अगर आपके पास पहले से खाता है, तो इसे छोड़ दें।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="458"/>
        <source>Open the model page while signed in and fill in the form. It asks for some details about you and how you plan to use the model; read it before you submit. Only you can accept it: Scribby can&apos;t do it for you.</source>
        <translation>साइन इन रहते हुए मॉडल पेज खोलें और फ़ॉर्म भरें। इसमें आपके बारे में और आप मॉडल का उपयोग कैसे करना चाहते हैं, इसके बारे में कुछ जानकारी मांगी जाती है; सबमिट करने से पहले इसे पढ़ लें। इसे केवल आप ही स्वीकार कर सकते हैं: Scribby आपके लिए यह नहीं कर सकता।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="462"/>
        <source>On the tokens page choose New token, set its type to Read, give it any name and create it. Copy it when it is shown: Hugging Face shows it only once.</source>
        <extracomment>&quot;New token&quot; and &quot;Read&quot; are the labels on the Hugging Face tokens page. Do not translate &quot;Read&quot;.</extracomment>
        <translation>टोकन पेज पर “New token” चुनें, उसका टाइप Read सेट करें, कोई भी नाम दें और उसे बनाएं। दिखाई देते ही उसे कॉपी कर लें: Hugging Face उसे केवल एक बार दिखाता है।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="464"/>
        <source>Pick one of the options below.</source>
        <translation>नीचे दिए गए विकल्पों में से एक चुनें।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="467"/>
        <source>Open the sign-up page</source>
        <translation>साइन-अप पेज खोलें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="468"/>
        <source>Open the model page</source>
        <translation>मॉडल पेज खोलें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="469"/>
        <source>Open the tokens page</source>
        <translation>टोकन पेज खोलें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="480"/>
        <source>Option A (recommended): paste it here</source>
        <translation>विकल्प A (अनुशंसित): इसे यहां पेस्ट करें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="483"/>
        <source>Paste the token into the field and press Save and check. Scribby first checks it with Hugging Face, then saves it in the Hugging Face token file, the same file “hf auth login” writes. It isn&apos;t stored anywhere else and is never shown.</source>
        <extracomment>“hf auth login” is a command name. Do not translate it.</extracomment>
        <translation>टोकन को फ़ील्ड में पेस्ट करें और “सहेजें और जांचें” दबाएं। Scribby पहले इसे Hugging Face से जांचता है, फिर इसे Hugging Face टोकन फ़ाइल में सहेजता है, वही फ़ाइल जिसमें “hf auth login” लिखता है। यह कहीं और संग्रहीत नहीं होता और कभी दिखाया नहीं जाता।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="486"/>
        <location filename="../hf_access_dialog.py" line="487"/>
        <source>Hugging Face token</source>
        <translation>Hugging Face टोकन</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="488"/>
        <source>Save and check</source>
        <translation>सहेजें और जांचें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="491"/>
        <source>A Hugging Face token file already exists on this PC. Replace the token in it with the one you pasted?</source>
        <translation>इस पीसी पर पहले से एक Hugging Face टोकन फ़ाइल मौजूद है। क्या उसमें मौजूद टोकन को आपके पेस्ट किए गए टोकन से बदलना है?</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="493"/>
        <source>Replace it</source>
        <translation>बदलें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="495"/>
        <source>Keep the existing token</source>
        <translation>मौजूदा टोकन रखें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="498"/>
        <source>Option B: sign in from PowerShell</source>
        <translation>विकल्प B: PowerShell से साइन इन करें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="502"/>
        <source>Open PowerShell, paste the command below and press Enter. When it asks for the token, paste it and press Enter; nothing is shown while you paste. If it asks about git credentials, answer n. Never type the token into the command itself.</source>
        <extracomment>“n” is the answer the hf command expects. Do not translate it.</extracomment>
        <translation>PowerShell खोलें, नीचे दिया गया कमांड पेस्ट करें और Enter दबाएं। जब यह टोकन मांगे, तो उसे पेस्ट करें और Enter दबाएं; पेस्ट करते समय कुछ भी दिखाई नहीं देता। अगर यह git credentials के बारे में पूछे, तो n उत्तर दें। टोकन को कभी भी कमांड में ही टाइप न करें।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="508"/>
        <source>Sign in with the “hf auth login” command of Scribby&apos;s engine environment, as described in the README. Never type the token into the command itself.</source>
        <extracomment>“hf auth login” is a command name. Do not translate it.</extracomment>
        <translation>Scribby के इंजन एनवायरनमेंट के “hf auth login” कमांड से साइन इन करें, जैसा README में बताया गया है। टोकन को कभी भी कमांड में ही टाइप न करें।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="510"/>
        <location filename="../hf_access_dialog.py" line="511"/>
        <source>Copy command</source>
        <translation>कमांड कॉपी करें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="513"/>
        <source>Command copied</source>
        <translation>कमांड कॉपी हो गया</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="515"/>
        <source>Option C: an environment variable</source>
        <translation>विकल्प C: एक एनवायरनमेंट वेरिएबल</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="518"/>
        <source>Press Start, type “Edit environment variables for your account”, open it, choose New under User variables, enter HF_TOKEN as the name and paste the token as the value. Then close and reopen Scribby: a running program doesn&apos;t see new variables.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it. The quoted text is the Windows Start-menu search entry.</extracomment>
        <translation>Start दबाएं, “Edit environment variables for your account” टाइप करें, उसे खोलें, User variables के नीचे New चुनें, नाम के रूप में HF_TOKEN डालें और मान के रूप में टोकन पेस्ट करें। फिर Scribby को बंद करके दोबारा खोलें: चल रहा प्रोग्राम नए वेरिएबल नहीं देखता।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="524"/>
        <source>Speaker identification uses pyannote&apos;s speaker-diarization-community-1 model, released by pyannote under the CC-BY-4.0 licence. Hugging Face lists it as “gated”: you accept its conditions with your own account and Scribby downloads it from Hugging Face to your PC. Scribby doesn&apos;t include or redistribute it.</source>
        <extracomment>Model, licence and format names (pyannote, speaker-diarization-community-1, CC-BY-4.0) stay as they are.</extracomment>
        <translation>बोलने वालों की पहचान के लिए pyannote का speaker-diarization-community-1 मॉडल उपयोग होता है, जिसे pyannote ने CC-BY-4.0 लाइसेंस के तहत जारी किया है। Hugging Face इसे “gated” (सीमित पहुंच वाला) के रूप में सूचीबद्ध करता है: आप अपने खाते से इसकी शर्तें स्वीकार करते हैं और Scribby इसे Hugging Face से आपके पीसी पर डाउनलोड करता है। Scribby इसे शामिल नहीं करता और न ही इसे फिर से वितरित करता है।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="530"/>
        <source>Speech recognition uses Whisper models (MIT licence) in the faster-whisper format, or GigaAM (MIT licence) or Parakeet (CC-BY-4.0 licence) if you choose them in Settings. The optional summaries use Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct or Vikhr-Qwen-2.5-1.5B-Instruct model files (Apache-2.0 licence). These download without any token.</source>
        <extracomment>Model, licence and format names (Whisper, MIT, faster-whisper, GigaAM, Parakeet, CC-BY-4.0, Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct, Vikhr-Qwen-2.5-1.5B-Instruct, Apache-2.0) stay as they are.</extracomment>
        <translation>स्पीच रिकग्निशन के लिए faster-whisper फ़ॉर्मेट में Whisper मॉडल (MIT लाइसेंस) उपयोग होते हैं, या सेटिंग्स में चुनने पर GigaAM (MIT लाइसेंस) या Parakeet (CC-BY-4.0 लाइसेंस)। वैकल्पिक सारांशों के लिए Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct या Vikhr-Qwen-2.5-1.5B-Instruct मॉडल फ़ाइलें (Apache-2.0 लाइसेंस) उपयोग होती हैं। ये बिना किसी टोकन के डाउनलोड होते हैं।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="535"/>
        <source>Your audio and transcripts stay on this PC. The only thing Scribby sends to Hugging Face for this setup is your token: when you press Check my setup or Save and check, when you press Start on a run that identifies speakers while the model isn&apos;t downloaded yet, and when a run downloads the gated model.</source>
        <translation>आपका ऑडियो और ट्रांसक्रिप्ट इसी पीसी पर रहते हैं। इस सेटअप के लिए Scribby, Hugging Face को केवल आपका टोकन भेजता है: जब आप “मेरा सेटअप जांचें” या “सहेजें और जांचें” दबाते हैं, जब आप बोलने वालों की पहचान करने वाले किसी रन पर “शुरू करें” दबाते हैं जबकि मॉडल अभी डाउनलोड नहीं हुआ है, और जब कोई रन सीमित पहुंच वाला मॉडल डाउनलोड करता है।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="540"/>
        <source>Checking contacts huggingface.co and sends your token to Hugging Face only. No audio and no file names are sent.</source>
        <translation>जांच huggingface.co से संपर्क करती है और आपका टोकन केवल Hugging Face को भेजती है। कोई ऑडियो और कोई फ़ाइल नाम नहीं भेजा जाता।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="542"/>
        <source>Transcribe without speaker labels</source>
        <translation>बोलने वालों के लेबल के बिना ट्रांसक्राइब करें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="544"/>
        <source>Runs this file once without identifying speakers, the same as setting Speakers to Exact = 1. Your Speakers setting isn&apos;t changed.</source>
        <translation>इस फ़ाइल को एक बार बोलने वालों की पहचान किए बिना चलाता है, ठीक वैसे ही जैसे “बोलने वाले” को “सटीक” = 1 पर सेट करना। आपकी “बोलने वाले” सेटिंग नहीं बदली जाती।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="548"/>
        <source>Try anyway</source>
        <translation>फिर भी कोशिश करें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="550"/>
        <source>Close</source>
        <translation>बंद करें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="552"/>
        <source>Checking with Hugging Face</source>
        <translation>Hugging Face से जांच हो रही है</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="557"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <location filename="../hf_access_dialog.py" line="769"/>
        <source>Done</source>
        <translation>हो गया</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="562"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <source>To do</source>
        <translation>करना बाकी</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="563"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <source>Not checked</source>
        <translation>जांचा नहीं गया</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="575"/>
        <source>Offline mode is on</source>
        <translation>ऑफ़लाइन मोड चालू है</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="576"/>
        <source>Scribby can&apos;t check your access while Offline mode is on. Turn it off in Settings → General to check.</source>
        <translation>ऑफ़लाइन मोड चालू रहते हुए Scribby आपकी पहुंच नहीं जांच सकता। जांचने के लिए इसे सेटिंग्स → सामान्य में बंद करें।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="579"/>
        <source>Checking with Hugging Face…</source>
        <translation>Hugging Face से जांच हो रही है…</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="579"/>
        <source>This takes a few seconds.</source>
        <translation>इसमें कुछ सेकंड लगते हैं।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="583"/>
        <source>Speaker identification uses a model that Hugging Face gives only to signed-in users who accepted its conditions. Scribby looked for a token in the HF_TOKEN environment variable and in the Hugging Face token file, and found neither. It takes about five minutes and is free.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>बोलने वालों की पहचान एक ऐसे मॉडल का उपयोग करती है जिसे Hugging Face केवल उन साइन-इन उपयोगकर्ताओं को देता है जिन्होंने इसकी शर्तें स्वीकार की हैं। Scribby ने HF_TOKEN एनवायरनमेंट वेरिएबल और Hugging Face टोकन फ़ाइल में टोकन खोजा, और दोनों में से किसी में नहीं मिला। इसमें लगभग पांच मिनट लगते हैं और यह मुफ़्त है।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="589"/>
        <location filename="../hf_access_dialog.py" line="603"/>
        <source>What you pasted doesn&apos;t look like a Hugging Face token, so nothing was sent or saved. Copy it again from the tokens page.</source>
        <translation>आपने जो पेस्ट किया वह Hugging Face टोकन जैसा नहीं दिखता, इसलिए न कुछ भेजा गया और न सहेजा गया। इसे टोकन पेज से फिर से कॉपी करें।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="592"/>
        <source>Nothing was started and no audio was processed.</source>
        <translation>कुछ भी शुरू नहीं हुआ और कोई ऑडियो प्रोसेस नहीं हुआ।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="593"/>
        <source>No Hugging Face token found</source>
        <translation>Hugging Face टोकन नहीं मिला</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="596"/>
        <source>It is in the HF_TOKEN environment variable. Scribby hasn&apos;t checked it with Hugging Face yet.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>यह HF_TOKEN एनवायरनमेंट वेरिएबल में है। Scribby ने अभी तक इसे Hugging Face से नहीं जांचा है।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="598"/>
        <source>It is in the Hugging Face token file. Scribby hasn&apos;t checked it with Hugging Face yet.</source>
        <translation>यह Hugging Face टोकन फ़ाइल में है। Scribby ने अभी तक इसे Hugging Face से नहीं जांचा है।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="605"/>
        <source>A token was found</source>
        <translation>एक टोकन मिला</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="609"/>
        <source>Hugging Face rejected the token you pasted, so it wasn&apos;t saved. It may be mistyped, expired or deleted, or it may not be a Read token.</source>
        <translation>Hugging Face ने आपका पेस्ट किया हुआ टोकन अस्वीकार कर दिया, इसलिए उसे सहेजा नहीं गया। हो सकता है वह गलत टाइप हुआ हो, उसकी अवधि खत्म हो गई हो या उसे हटा दिया गया हो, या वह Read टोकन न हो।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="614"/>
        <source>The token in the HF_TOKEN environment variable was rejected. It may be mistyped, expired or deleted, or it may not be a Read token. This variable takes priority over the Hugging Face token file.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>HF_TOKEN एनवायरनमेंट वेरिएबल में मौजूद टोकन अस्वीकार कर दिया गया। हो सकता है वह गलत टाइप हुआ हो, उसकी अवधि खत्म हो गई हो या उसे हटा दिया गया हो, या वह Read टोकन न हो। यह वेरिएबल Hugging Face टोकन फ़ाइल से ऊपर प्राथमिकता रखता है।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="619"/>
        <source>The token in the Hugging Face token file was rejected. It may be mistyped, expired or deleted, or it may not be a Read token.</source>
        <translation>Hugging Face टोकन फ़ाइल में मौजूद टोकन अस्वीकार कर दिया गया। हो सकता है वह गलत टाइप हुआ हो, उसकी अवधि खत्म हो गई हो या उसे हटा दिया गया हो, या वह Read टोकन न हो।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="621"/>
        <source>Hugging Face didn&apos;t accept the token</source>
        <translation>Hugging Face ने टोकन स्वीकार नहीं किया</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="624"/>
        <source>Your token works, but its Hugging Face account hasn&apos;t accepted the conditions for the speaker model yet. Accept them on the model page while signed in to that same account, then check again. A fine-grained token must also be allowed to read gated repositories.</source>
        <translation>आपका टोकन काम करता है, लेकिन उसके Hugging Face खाते ने अभी तक बोलने वालों की पहचान के मॉडल की शर्तें स्वीकार नहीं की हैं। उसी खाते में साइन इन रहते हुए मॉडल पेज पर उन्हें स्वीकार करें, फिर दोबारा जांचें। fine-grained टोकन को gated रिपॉज़िटरी पढ़ने की अनुमति भी होनी चाहिए।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="628"/>
        <source>One step left: accept the model&apos;s conditions</source>
        <translation>बस एक कदम बाकी: मॉडल की शर्तें स्वीकार करें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="630"/>
        <source>Scribby couldn&apos;t check your access, but the speaker model is already on this PC, so a run may still work.</source>
        <translation>Scribby आपकी पहुंच नहीं जांच सका, लेकिन बोलने वालों की पहचान का मॉडल पहले से इस पीसी पर है, इसलिए रन फिर भी काम कर सकता है।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="632"/>
        <source>Scribby couldn&apos;t check your access. Check your internet connection and try again. The first speaker-identification run needs the internet to download the model.</source>
        <translation>Scribby आपकी पहुंच नहीं जांच सका। अपना इंटरनेट कनेक्शन जांचें और फिर से कोशिश करें। बोलने वालों की पहचान वाले पहले रन को मॉडल डाउनलोड करने के लिए इंटरनेट चाहिए।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="635"/>
        <source>Couldn&apos;t reach Hugging Face</source>
        <translation>Hugging Face तक नहीं पहुंच सके</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="639"/>
        <source>Hugging Face answered with an unexpected error (code {code}). Try again in a few minutes.</source>
        <extracomment>{code} is an HTTP status number, e.g. 429 or 503.</extracomment>
        <translation>Hugging Face ने एक अप्रत्याशित त्रुटि (कोड {code}) के साथ जवाब दिया। कुछ मिनट बाद फिर से कोशिश करें।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="642"/>
        <source>Hugging Face answered with an unexpected error. Try again in a few minutes.</source>
        <translation>Hugging Face ने एक अप्रत्याशित त्रुटि के साथ जवाब दिया। कुछ मिनट बाद फिर से कोशिश करें।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="643"/>
        <source>Hugging Face returned an error</source>
        <translation>Hugging Face ने एक त्रुटि लौटाई</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="648"/>
        <source>Hugging Face refused the token you pasted (code 403), so it wasn&apos;t saved. A fine-grained token may not be allowed to read gated repositories: allow that in the token&apos;s settings, or use a Read token, then paste it again.</source>
        <translation>Hugging Face ने आपका पेस्ट किया हुआ टोकन अस्वीकार कर दिया (कोड 403), इसलिए उसे सहेजा नहीं गया। हो सकता है fine-grained टोकन को gated रिपॉज़िटरी पढ़ने की अनुमति न हो: टोकन की सेटिंग्स में इसकी अनुमति दें, या Read टोकन का उपयोग करें, फिर उसे दोबारा पेस्ट करें।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="653"/>
        <source>Hugging Face refused the request (code 403). A fine-grained token may not be allowed to read gated repositories: allow that in the token&apos;s settings, or use a Read token, then check again.</source>
        <translation>Hugging Face ने अनुरोध अस्वीकार कर दिया (कोड 403)। हो सकता है fine-grained टोकन को gated रिपॉज़िटरी पढ़ने की अनुमति न हो: टोकन की सेटिंग्स में इसकी अनुमति दें, या Read टोकन का उपयोग करें, फिर दोबारा जांचें।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="656"/>
        <source>This token can&apos;t read the speaker model</source>
        <translation>यह टोकन बोलने वालों की पहचान के मॉडल को नहीं पढ़ सकता</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="659"/>
        <source>Your token works and its account can download the speaker model. Checked just now with Hugging Face.</source>
        <translation>आपका टोकन काम करता है और उसका खाता बोलने वालों की पहचान का मॉडल डाउनलोड कर सकता है। अभी-अभी Hugging Face से जांचा गया।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="662"/>
        <source>Your token works and its account was able to download the speaker model when Scribby last checked.</source>
        <translation>आपका टोकन काम करता है और Scribby ने पिछली बार जब जांचा था, तब उसका खाता बोलने वालों की पहचान का मॉडल डाउनलोड कर सका था।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="667"/>
        <source>The token you pasted works</source>
        <translation>आपका पेस्ट किया हुआ टोकन काम करता है</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="668"/>
        <source>Speaker identification is ready</source>
        <translation>बोलने वालों की पहचान तैयार है</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="674"/>
        <source>The token was saved in the Hugging Face token file.</source>
        <translation>टोकन Hugging Face टोकन फ़ाइल में सहेज दिया गया।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="678"/>
        <source>The HF_TOKEN environment variable is also set and takes priority over the file, so Scribby keeps using the variable&apos;s token.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>HF_TOKEN एनवायरनमेंट वेरिएबल भी सेट है और फ़ाइल से ऊपर प्राथमिकता रखता है, इसलिए Scribby वेरिएबल वाले टोकन का ही उपयोग करता रहेगा।</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="682"/>
        <source>Hugging Face accepted the token, but Scribby couldn&apos;t save it. Try again, or use option B or C.</source>
        <translation>Hugging Face ने टोकन स्वीकार कर लिया, लेकिन Scribby उसे सहेज नहीं सका। फिर से कोशिश करें, या विकल्प B या C का उपयोग करें।</translation>
    </message>
    <message numerus="yes">
        <location filename="../hf_access_dialog.py" line="690"/>
        <source>Your recording was saved and is kept for %n hour(s), so you can start the transcription as soon as this is set up.</source>
        <extracomment>%n is live_capture.LIVE_FAILED_RETENTION_HOURS.</extracomment>
        <translation>
            <numerusform>आपकी रिकॉर्डिंग सहेज ली गई है और %n घंटे तक रखी जाएगी, इसलिए यह सेट अप होते ही आप ट्रांसक्रिप्शन शुरू कर सकते हैं।</numerusform>
            <numerusform>आपकी रिकॉर्डिंग सहेज ली गई है और %n घंटे तक रखी जाएगी, इसलिए यह सेट अप होते ही आप ट्रांसक्रिप्शन शुरू कर सकते हैं।</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="756"/>
        <source>Step {n} of {total}, {title}, {state}</source>
        <extracomment>{n} is the step number, {total} the number of steps, {title} the step title, {state} Done/To do/Not checked.</extracomment>
        <translation>चरण {total} में से {n}, {title}, {state}</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="767"/>
        <source>Checking…</source>
        <translation>जांच हो रही है…</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="769"/>
        <source>Start transcription</source>
        <translation>ट्रांसक्रिप्शन शुरू करें</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="771"/>
        <source>Check my setup</source>
        <translation>मेरा सेटअप जांचें</translation>
    </message>
</context>
<context>
    <name>Languages</name>
    <message>
        <location filename="../params.py" line="66"/>
        <source>Auto-detect</source>
        <translation>स्वतः पहचान</translation>
    </message>
    <message>
        <location filename="../params.py" line="67"/>
        <source>Afrikaans</source>
        <translation>अफ़्रीकान्स</translation>
    </message>
    <message>
        <location filename="../params.py" line="68"/>
        <source>Amharic</source>
        <translation>अम्हारिक</translation>
    </message>
    <message>
        <location filename="../params.py" line="69"/>
        <source>Arabic</source>
        <translation>अरबी</translation>
    </message>
    <message>
        <location filename="../params.py" line="70"/>
        <source>Assamese</source>
        <translation>असमिया</translation>
    </message>
    <message>
        <location filename="../params.py" line="71"/>
        <source>Azerbaijani</source>
        <translation>अज़रबैजानी</translation>
    </message>
    <message>
        <location filename="../params.py" line="72"/>
        <source>Bashkir</source>
        <translation>बश्किर</translation>
    </message>
    <message>
        <location filename="../params.py" line="73"/>
        <source>Belarusian</source>
        <translation>बेलारूसी</translation>
    </message>
    <message>
        <location filename="../params.py" line="74"/>
        <source>Bulgarian</source>
        <translation>बुल्गारियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="75"/>
        <source>Bengali</source>
        <translation>बंगाली</translation>
    </message>
    <message>
        <location filename="../params.py" line="76"/>
        <source>Tibetan</source>
        <translation>तिब्बती</translation>
    </message>
    <message>
        <location filename="../params.py" line="77"/>
        <source>Breton</source>
        <translation>ब्रेटन</translation>
    </message>
    <message>
        <location filename="../params.py" line="78"/>
        <source>Bosnian</source>
        <translation>बोस्नियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="79"/>
        <source>Catalan</source>
        <translation>कैटलन</translation>
    </message>
    <message>
        <location filename="../params.py" line="80"/>
        <source>Czech</source>
        <translation>चेक</translation>
    </message>
    <message>
        <location filename="../params.py" line="81"/>
        <source>Welsh</source>
        <translation>वेल्श</translation>
    </message>
    <message>
        <location filename="../params.py" line="82"/>
        <source>Danish</source>
        <translation>डेनिश</translation>
    </message>
    <message>
        <location filename="../params.py" line="83"/>
        <source>German</source>
        <translation>जर्मन</translation>
    </message>
    <message>
        <location filename="../params.py" line="84"/>
        <source>Greek</source>
        <translation>यूनानी</translation>
    </message>
    <message>
        <location filename="../params.py" line="85"/>
        <source>English</source>
        <translation>अंग्रेज़ी</translation>
    </message>
    <message>
        <location filename="../params.py" line="86"/>
        <source>Spanish</source>
        <translation>स्पेनिश</translation>
    </message>
    <message>
        <location filename="../params.py" line="87"/>
        <source>Estonian</source>
        <translation>एस्टोनियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="88"/>
        <source>Basque</source>
        <translation>बास्क</translation>
    </message>
    <message>
        <location filename="../params.py" line="89"/>
        <source>Persian</source>
        <translation>फ़ारसी</translation>
    </message>
    <message>
        <location filename="../params.py" line="90"/>
        <source>Finnish</source>
        <translation>फ़िनिश</translation>
    </message>
    <message>
        <location filename="../params.py" line="91"/>
        <source>Faroese</source>
        <translation>फ़रोइज़</translation>
    </message>
    <message>
        <location filename="../params.py" line="92"/>
        <source>French</source>
        <translation>फ़्रेंच</translation>
    </message>
    <message>
        <location filename="../params.py" line="93"/>
        <source>Galician</source>
        <translation>गैलिशियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="94"/>
        <source>Gujarati</source>
        <translation>गुजराती</translation>
    </message>
    <message>
        <location filename="../params.py" line="95"/>
        <source>Hausa</source>
        <translation>हौसा</translation>
    </message>
    <message>
        <location filename="../params.py" line="96"/>
        <source>Hawaiian</source>
        <translation>हवाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="97"/>
        <source>Hebrew</source>
        <translation>हिब्रू</translation>
    </message>
    <message>
        <location filename="../params.py" line="98"/>
        <source>Hindi</source>
        <translation>हिन्दी</translation>
    </message>
    <message>
        <location filename="../params.py" line="99"/>
        <source>Croatian</source>
        <translation>क्रोएशियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="100"/>
        <source>Haitian Creole</source>
        <translation>हैतियाई क्रियोल</translation>
    </message>
    <message>
        <location filename="../params.py" line="101"/>
        <source>Hungarian</source>
        <translation>हंगेरियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="102"/>
        <source>Armenian</source>
        <translation>आर्मेनियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="103"/>
        <source>Indonesian</source>
        <translation>इंडोनेशियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="104"/>
        <source>Icelandic</source>
        <translation>आइसलैंडिक</translation>
    </message>
    <message>
        <location filename="../params.py" line="105"/>
        <source>Italian</source>
        <translation>इतालवी</translation>
    </message>
    <message>
        <location filename="../params.py" line="106"/>
        <source>Japanese</source>
        <translation>जापानी</translation>
    </message>
    <message>
        <location filename="../params.py" line="107"/>
        <source>Javanese</source>
        <translation>जावानी</translation>
    </message>
    <message>
        <location filename="../params.py" line="108"/>
        <source>Georgian</source>
        <translation>जॉर्जियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="109"/>
        <source>Kazakh</source>
        <translation>कज़ाख़</translation>
    </message>
    <message>
        <location filename="../params.py" line="110"/>
        <source>Khmer</source>
        <translation>खमेर</translation>
    </message>
    <message>
        <location filename="../params.py" line="111"/>
        <source>Kannada</source>
        <translation>कन्नड़</translation>
    </message>
    <message>
        <location filename="../params.py" line="112"/>
        <source>Korean</source>
        <translation>कोरियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="113"/>
        <source>Latin</source>
        <translation>लैटिन</translation>
    </message>
    <message>
        <location filename="../params.py" line="114"/>
        <source>Luxembourgish</source>
        <translation>लग्ज़मबर्गी</translation>
    </message>
    <message>
        <location filename="../params.py" line="115"/>
        <source>Lingala</source>
        <translation>लिंगाला</translation>
    </message>
    <message>
        <location filename="../params.py" line="116"/>
        <source>Lao</source>
        <translation>लाओ</translation>
    </message>
    <message>
        <location filename="../params.py" line="117"/>
        <source>Lithuanian</source>
        <translation>लिथुआनियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="118"/>
        <source>Latvian</source>
        <translation>लातवियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="119"/>
        <source>Malagasy</source>
        <translation>मालागासी</translation>
    </message>
    <message>
        <location filename="../params.py" line="120"/>
        <source>Maori</source>
        <translation>माओरी</translation>
    </message>
    <message>
        <location filename="../params.py" line="121"/>
        <source>Macedonian</source>
        <translation>मैसिडोनियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="122"/>
        <source>Malayalam</source>
        <translation>मलयालम</translation>
    </message>
    <message>
        <location filename="../params.py" line="123"/>
        <source>Mongolian</source>
        <translation>मंगोलियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="124"/>
        <source>Marathi</source>
        <translation>मराठी</translation>
    </message>
    <message>
        <location filename="../params.py" line="125"/>
        <source>Malay</source>
        <translation>मलय</translation>
    </message>
    <message>
        <location filename="../params.py" line="126"/>
        <source>Maltese</source>
        <translation>माल्टीज़</translation>
    </message>
    <message>
        <location filename="../params.py" line="127"/>
        <source>Myanmar</source>
        <translation>बर्मी</translation>
    </message>
    <message>
        <location filename="../params.py" line="128"/>
        <source>Nepali</source>
        <translation>नेपाली</translation>
    </message>
    <message>
        <location filename="../params.py" line="129"/>
        <source>Dutch</source>
        <translation>डच</translation>
    </message>
    <message>
        <location filename="../params.py" line="130"/>
        <source>Nynorsk</source>
        <translation>नॉर्वेजियन नाइनॉर्स्क</translation>
    </message>
    <message>
        <location filename="../params.py" line="131"/>
        <source>Norwegian</source>
        <translation>नॉर्वेजियन</translation>
    </message>
    <message>
        <location filename="../params.py" line="132"/>
        <source>Occitan</source>
        <translation>ऑक्सीटान</translation>
    </message>
    <message>
        <location filename="../params.py" line="133"/>
        <source>Punjabi</source>
        <translation>पंजाबी</translation>
    </message>
    <message>
        <location filename="../params.py" line="134"/>
        <source>Polish</source>
        <translation>पोलिश</translation>
    </message>
    <message>
        <location filename="../params.py" line="135"/>
        <source>Pashto</source>
        <translation>पश्तो</translation>
    </message>
    <message>
        <location filename="../params.py" line="136"/>
        <source>Portuguese</source>
        <translation>पुर्तगाली</translation>
    </message>
    <message>
        <location filename="../params.py" line="137"/>
        <source>Romanian</source>
        <translation>रोमानियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="138"/>
        <source>Russian</source>
        <translation>रूसी</translation>
    </message>
    <message>
        <location filename="../params.py" line="139"/>
        <source>Sanskrit</source>
        <translation>संस्कृत</translation>
    </message>
    <message>
        <location filename="../params.py" line="140"/>
        <source>Sindhi</source>
        <translation>सिंधी</translation>
    </message>
    <message>
        <location filename="../params.py" line="141"/>
        <source>Sinhala</source>
        <translation>सिंहला</translation>
    </message>
    <message>
        <location filename="../params.py" line="142"/>
        <source>Slovak</source>
        <translation>स्लोवाक</translation>
    </message>
    <message>
        <location filename="../params.py" line="143"/>
        <source>Slovenian</source>
        <translation>स्लोवेनियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="144"/>
        <source>Shona</source>
        <translation>शोना</translation>
    </message>
    <message>
        <location filename="../params.py" line="145"/>
        <source>Somali</source>
        <translation>सोमाली</translation>
    </message>
    <message>
        <location filename="../params.py" line="146"/>
        <source>Albanian</source>
        <translation>अल्बानियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="147"/>
        <source>Serbian</source>
        <translation>सर्बियाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="148"/>
        <source>Sundanese</source>
        <translation>सुंडानी</translation>
    </message>
    <message>
        <location filename="../params.py" line="149"/>
        <source>Swedish</source>
        <translation>स्वीडिश</translation>
    </message>
    <message>
        <location filename="../params.py" line="150"/>
        <source>Swahili</source>
        <translation>स्वाहिली</translation>
    </message>
    <message>
        <location filename="../params.py" line="151"/>
        <source>Tamil</source>
        <translation>तमिल</translation>
    </message>
    <message>
        <location filename="../params.py" line="152"/>
        <source>Telugu</source>
        <translation>तेलुगु</translation>
    </message>
    <message>
        <location filename="../params.py" line="153"/>
        <source>Tajik</source>
        <translation>ताजिक</translation>
    </message>
    <message>
        <location filename="../params.py" line="154"/>
        <source>Thai</source>
        <translation>थाई</translation>
    </message>
    <message>
        <location filename="../params.py" line="155"/>
        <source>Turkmen</source>
        <translation>तुर्कमेन</translation>
    </message>
    <message>
        <location filename="../params.py" line="156"/>
        <source>Tagalog</source>
        <translation>तागालोग</translation>
    </message>
    <message>
        <location filename="../params.py" line="157"/>
        <source>Turkish</source>
        <translation>तुर्की</translation>
    </message>
    <message>
        <location filename="../params.py" line="158"/>
        <source>Tatar</source>
        <translation>तातार</translation>
    </message>
    <message>
        <location filename="../params.py" line="159"/>
        <source>Ukrainian</source>
        <translation>यूक्रेनी</translation>
    </message>
    <message>
        <location filename="../params.py" line="160"/>
        <source>Urdu</source>
        <translation>उर्दू</translation>
    </message>
    <message>
        <location filename="../params.py" line="161"/>
        <source>Uzbek</source>
        <translation>उज़्बेक</translation>
    </message>
    <message>
        <location filename="../params.py" line="162"/>
        <source>Vietnamese</source>
        <translation>वियतनामी</translation>
    </message>
    <message>
        <location filename="../params.py" line="163"/>
        <source>Yiddish</source>
        <translation>यिडिश</translation>
    </message>
    <message>
        <location filename="../params.py" line="164"/>
        <source>Yoruba</source>
        <translation>योरूबा</translation>
    </message>
    <message>
        <location filename="../params.py" line="165"/>
        <source>Cantonese</source>
        <translation>कैंटोनीज़</translation>
    </message>
    <message>
        <location filename="../params.py" line="166"/>
        <source>Chinese</source>
        <translation>चीनी</translation>
    </message>
</context>
<context>
    <name>LivePanel</name>
    <message>
        <location filename="../task_tab.py" line="2491"/>
        <location filename="../task_tab.py" line="2518"/>
        <source>● Start recording</source>
        <translation>● रिकॉर्डिंग शुरू करें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2499"/>
        <location filename="../task_tab.py" line="2526"/>
        <source>Live transcript will appear here once recording starts…</source>
        <translation>रिकॉर्डिंग शुरू होते ही लाइव ट्रांसक्रिप्ट यहां दिखाई देगा…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2518"/>
        <source>■ Stop recording</source>
        <translation>■ रिकॉर्डिंग रोकें</translation>
    </message>
</context>
<context>
    <name>LiveTranscriptionWindow</name>
    <message>
        <location filename="../task_tab.py" line="1825"/>
        <location filename="../task_tab.py" line="1939"/>
        <source>Scribby — Live transcription</source>
        <translation>Scribby — लाइव ट्रांसक्रिप्शन</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1834"/>
        <location filename="../task_tab.py" line="1940"/>
        <source>Live</source>
        <translation>लाइव</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1834"/>
        <location filename="../task_tab.py" line="1940"/>
        <source>Summary</source>
        <translation>सारांश</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1852"/>
        <location filename="../task_tab.py" line="1943"/>
        <source>Search live transcript…</source>
        <translation>लाइव ट्रांसक्रिप्ट में खोजें…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1881"/>
        <location filename="../task_tab.py" line="1944"/>
        <source>Generate summary</source>
        <translation>सारांश तैयार करें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2034"/>
        <source>Generating summary…</source>
        <translation>सारांश तैयार हो रहा है…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2036"/>
        <source>(empty summary)</source>
        <translation>(खाली सारांश)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2038"/>
        <source>Summary failed: {error}</source>
        <translation>सारांश तैयार नहीं किया जा सका: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="2075"/>
        <source>%n match(es)</source>
        <translation>
            <numerusform>%n मिलान</numerusform>
            <numerusform>%n मिलान</numerusform>
        </translation>
    </message>
</context>
<context>
    <name>MainWindow</name>
    <message>
        <location filename="../main.py" line="491"/>
        <source>Stop recording?</source>
        <translation>रिकॉर्डिंग रोकें?</translation>
    </message>
    <message numerus="yes">
        <location filename="../main.py" line="493"/>
        <source>Scribby is still recording from your microphone. Closing Scribby stops the recording. What was recorded so far is not transcribed: it stays in the temp folder and is deleted automatically after %n hour(s).

Stop recording and close Scribby?</source>
        <translation>
            <numerusform>Scribby अभी भी आपके माइक्रोफ़ोन से रिकॉर्ड कर रहा है। Scribby बंद करने पर रिकॉर्डिंग रुक जाएगी। अब तक जो रिकॉर्ड हुआ है वह ट्रांसक्राइब नहीं किया जाएगा: वह अस्थायी फ़ोल्डर में रहेगा और %n घंटे बाद अपने-आप हटा दिया जाएगा।

रिकॉर्डिंग रोककर Scribby बंद करें?</numerusform>
            <numerusform>Scribby अभी भी आपके माइक्रोफ़ोन से रिकॉर्ड कर रहा है। Scribby बंद करने पर रिकॉर्डिंग रुक जाएगी। अब तक जो रिकॉर्ड हुआ है वह ट्रांसक्राइब नहीं किया जाएगा: वह अस्थायी फ़ोल्डर में रहेगा और %n घंटे बाद अपने-आप हटा दिया जाएगा।

रिकॉर्डिंग रोककर Scribby बंद करें?</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../main.py" line="507"/>
        <source>Transcription running</source>
        <translation>ट्रांसक्रिप्शन चल रहा है</translation>
    </message>
    <message>
        <location filename="../main.py" line="508"/>
        <source>Transcription is still running. Stop it and close?</source>
        <translation>ट्रांसक्रिप्शन अभी भी चल रहा है। इसे रोककर बंद करें?</translation>
    </message>
    <message>
        <location filename="../main.py" line="518"/>
        <source>Summary running</source>
        <translation>सारांश तैयार हो रहा है</translation>
    </message>
    <message>
        <location filename="../main.py" line="520"/>
        <source>Summary generation is still running. Stop it and close?

It may take a few seconds to actually stop -- a single in-progress generation step can&apos;t be interrupted instantly (see SummarizeWorker.stop()).</source>
        <translation>सारांश तैयार करने की प्रक्रिया अभी भी चल रही है। इसे रोककर बंद करें?

वास्तव में रुकने में कुछ सेकंड लग सकते हैं — पहले से चल रहे किसी जनरेशन चरण को तुरंत रोका नहीं जा सकता (देखें SummarizeWorker.stop())।</translation>
    </message>
</context>
<context>
    <name>PIIPatternEditDialog</name>
    <message>
        <location filename="../settings_tab.py" line="617"/>
        <source>Edit PII pattern</source>
        <translation>PII पैटर्न संपादित करें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="617"/>
        <source>New PII pattern</source>
        <translation>नया PII पैटर्न</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="627"/>
        <source>Label</source>
        <translation>लेबल</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="632"/>
        <source>Pattern (regular expression)</source>
        <translation>पैटर्न (रेगुलर एक्सप्रेशन)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="646"/>
        <source>Cancel</source>
        <translation>रद्द करें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="650"/>
        <source>Save</source>
        <translation>सहेजें</translation>
    </message>
</context>
<context>
    <name>PIIPatterns</name>
    <message>
        <location filename="../pii_patterns.py" line="172"/>
        <location filename="../pii_patterns.py" line="205"/>
        <source>Label and pattern can&apos;t be empty.</source>
        <extracomment>Shown in the custom PII pattern edit dialog when Save is pressed with an empty label or an empty pattern.</extracomment>
        <translation>लेबल और पैटर्न खाली नहीं हो सकते।</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="178"/>
        <location filename="../pii_patterns.py" line="211"/>
        <source>Not a valid regular expression: {error}</source>
        <extracomment>Custom PII pattern edit dialog. {error} is Python&apos;s own (English) regex error, e.g. &quot;missing ), unterminated subpattern at position 3&quot;.</extracomment>
        <translation>मान्य रेगुलर एक्सप्रेशन नहीं है: {error}</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="182"/>
        <location filename="../pii_patterns.py" line="215"/>
        <source>This pattern contains a repeated group that is itself repeated internally (e.g. &quot;(x+)+&quot;), a shape known to cause catastrophic slowdown on certain input. Rewrite it without nesting a quantifier inside a repeated group.</source>
        <extracomment>Custom PII pattern edit dialog. &quot;(x+)+&quot; is regex syntax: keep it as is.</extracomment>
        <translation>इस पैटर्न में एक दोहराया जाने वाला ग्रुप है, जो अंदर से भी खुद दोहराया जाता है (जैसे “(x+)+”) — ऐसी संरचना कुछ इनपुट पर भारी धीमेपन का कारण बनने के लिए जानी जाती है। इसे इस तरह दोबारा लिखें कि दोहराए जाने वाले ग्रुप के अंदर कोई क्वांटिफ़ायर नेस्ट न हो।</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="192"/>
        <location filename="../pii_patterns.py" line="230"/>
        <source>A pattern labeled &quot;{label}&quot; already exists.</source>
        <extracomment>Custom PII pattern edit dialog. {label} is the label the user typed.</extracomment>
        <translation>“{label}” लेबल वाला पैटर्न पहले से मौजूद है।</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="225"/>
        <source>Pattern &quot;{pattern_id}&quot; no longer exists.</source>
        <extracomment>Custom PII pattern edit dialog: the pattern was deleted (e.g. in another Scribby window) while it was being edited. {pattern_id} is its file id.</extracomment>
        <translation>पैटर्न “{pattern_id}” अब मौजूद नहीं है।</translation>
    </message>
</context>
<context>
    <name>RedactionWorker</name>
    <message>
        <location filename="../workers.py" line="1183"/>
        <source>Failed to start redaction: {error}</source>
        <extracomment>Quoted in the &quot;Couldn&apos;t export redacted transcript&quot; dialog. {error} is the operating system&apos;s error text.</extracomment>
        <translation>रिडैक्शन शुरू नहीं किया जा सका: {error}</translation>
    </message>
    <message>
        <location filename="../workers.py" line="1200"/>
        <source>exit code {code}</source>
        <extracomment>Quoted in the &quot;Couldn&apos;t export redacted transcript&quot; dialog when the redaction helper process failed without saying why. {code} is its numeric exit code.</extracomment>
        <translation>एग्ज़िट कोड {code}</translation>
    </message>
</context>
<context>
    <name>RenameSpeakersDialog</name>
    <message>
        <location filename="../task_tab.py" line="2159"/>
        <source>Rename speakers</source>
        <translation>बोलने वालों का नाम बदलें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2180"/>
        <source>No transcript result available to rename speakers in — run a transcription first (or check that its _result.json file still exists).</source>
        <translation>बोलने वालों का नाम बदलने के लिए कोई ट्रांसक्रिप्शन परिणाम उपलब्ध नहीं है — पहले एक ट्रांसक्रिप्शन चलाएं (या जांचें कि इसकी _result.json फ़ाइल अभी भी मौजूद है)।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2198"/>
        <location filename="../task_tab.py" line="2295"/>
        <source>Cancel</source>
        <translation>रद्द करें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2202"/>
        <source>Save</source>
        <translation>सहेजें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2249"/>
        <source>{speaker} →</source>
        <translation>{speaker} →</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2265"/>
        <source>Suggested match: was &quot;{speaker}&quot; — {confidence:.0f}% confidence</source>
        <translation>सुझाया गया मिलान: पहले “{speaker}” था — {confidence:.0f}% विश्वास</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2275"/>
        <source>Save this voice as a profile</source>
        <translation>इस आवाज़ को प्रोफ़ाइल के रूप में सहेजें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2286"/>
        <source>Replace voice profile?</source>
        <translation>आवाज़ प्रोफ़ाइल बदलें?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2292"/>
        <source>The voice profile &quot;{name}&quot; holds only one voiceprint. Replace it with the voice of {speaker}?</source>
        <extracomment>Asked when a profile with this name exists, or when two speakers in the dialog are being saved under one name.</extracomment>
        <translation>आवाज़ प्रोफ़ाइल “{name}” में केवल एक वॉइसप्रिंट रहता है। क्या इसे {speaker} की आवाज़ से बदलना है?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2294"/>
        <source>Replace</source>
        <translation>बदलें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2341"/>
        <source>Couldn&apos;t save renamed speakers</source>
        <translation>नाम बदले गए बोलने वालों को सहेजा नहीं जा सका</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2343"/>
        <source>Renaming failed while writing to disk: {error}

Check that the output files aren&apos;t open in another program and the destination is writable, then try again.</source>
        <translation>नाम बदलने को डिस्क पर लिखना विफल रहा: {error}

जांचें कि आउटपुट फ़ाइलें किसी अन्य प्रोग्राम में खुली न हों और गंतव्य लिखने योग्य हो, फिर दोबारा कोशिश करें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2319"/>
        <location filename="../task_tab.py" line="2376"/>
        <location filename="../task_tab.py" line="2389"/>
        <source>Couldn&apos;t save voice profile</source>
        <translation>आवाज़ प्रोफ़ाइल सहेजी नहीं जा सकी</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2391"/>
        <source>Saving this voice profile failed while writing to disk: {error}

This can happen if another Scribby window saved a profile with the same name at the same moment. Try again.</source>
        <translation>इस आवाज़ प्रोफ़ाइल को डिस्क पर सहेजना विफल रहा: {error}

ऐसा तब हो सकता है जब किसी अन्य Scribby विंडो ने उसी क्षण उसी नाम की प्रोफ़ाइल सहेजी हो। दोबारा कोशिश करें।</translation>
    </message>
</context>
<context>
    <name>SettingsDialog</name>
    <message>
        <location filename="../main.py" line="209"/>
        <location filename="../main.py" line="212"/>
        <source>Settings</source>
        <translation>सेटिंग्स</translation>
    </message>
</context>
<context>
    <name>SettingsTab</name>
    <message>
        <location filename="../settings_tab.py" line="802"/>
        <source>Computation precision, trading quality for speed/memory. int8 = most economical, noticeable quality loss. int8_float16 = economical, minimal quality loss (usual GPU choice). float16 = more accurate, more VRAM. float32 = max accuracy, very memory-hungry. On CPU only int8 makes sense.</source>
        <translation>गणना की सटीकता, गुणवत्ता और गति/मेमोरी के बीच एक समझौता। int8 = सबसे किफ़ायती, स्पष्ट गुणवत्ता हानि। int8_float16 = किफ़ायती, न्यूनतम गुणवत्ता हानि (GPU के लिए सामान्य विकल्प)। float16 = अधिक सटीक, अधिक VRAM। float32 = अधिकतम सटीकता, बहुत अधिक मेमोरी लेने वाला। CPU पर केवल int8 ही उपयोगी है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="809"/>
        <source>How many transcription candidates the model considers before picking the best one. 1 = fast but more errors. 5 = default, good balance. 8-10 = slightly more accurate but noticeably slower.</source>
        <translation>सबसे अच्छा चुनने से पहले मॉडल कितने ट्रांसक्रिप्शन विकल्पों पर विचार करता है। 1 = तेज़ लेकिन ज़्यादा गलतियां। 5 = डिफ़ॉल्ट मान, अच्छा संतुलन। 8-10 = थोड़ा अधिक सटीक लेकिन काफ़ी धीमा।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="814"/>
        <source>Language spoken in the recording. Specifying it is more accurate than auto. auto = model detects it itself, useful when unknown in advance, but can be less accurate on mixed speech. Type to search the full list (faster-whisper&apos;s ~100 supported languages).</source>
        <translation>रिकॉर्डिंग में बोली गई भाषा। इसे बताना auto से ज़्यादा सटीक है। auto = मॉडल खुद इसका पता लगाता है, जब भाषा पहले से पता न हो तो उपयोगी, लेकिन मिली-जुली बोली पर कम सटीक हो सकता है। पूरी सूची में खोजने के लिए टाइप करें (faster-whisper द्वारा समर्थित लगभग 100 भाषाएं)।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="828"/>
        <source>Where to run computation. cuda = NVIDIA GPU, several times faster. cpu = works everywhere but slowly. If cuda is unavailable, no suitable GPU was found or drivers/libraries are misconfigured.</source>
        <translation>गणना कहां चलाई जाए। cuda = NVIDIA GPU, कई गुना तेज़। cpu = हर जगह काम करता है लेकिन धीरे। अगर cuda उपलब्ध नहीं है, तो इसका मतलब है कि कोई उपयुक्त GPU नहीं मिला या ड्राइवर/लाइब्रेरी सही तरह कॉन्फ़िगर नहीं हैं।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="834"/>
        <source>Cuts out silent stretches before recognition. Speeds up processing and removes hallucinated text during pauses. Usually best left on.</source>
        <translation>पहचान से पहले खामोश हिस्सों को हटा देता है। प्रोसेसिंग तेज़ करता है और रुकावटों के दौरान भ्रामक (hallucinated) टेक्स्ट हटा देता है। आमतौर पर इसे चालू ही रखना बेहतर है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="839"/>
        <source>Use when the recording has speech in two languages: Scribby picks one of the two for each speech segment. Set the main language in &apos;Language&apos; (not auto). Needs the VAD filter (kept on automatically) and is slower, about 1.4x on large-v3, more on smaller models. Live mode uses only the main language.</source>
        <translation>जब रिकॉर्डिंग में दो भाषाओं में बोली गई बातें हों, तब इसका उपयोग करें: Scribby हर बोले गए हिस्से के लिए इन दोनों में से एक भाषा चुनता है। मुख्य भाषा “भाषा” में तय करें (स्वतः पहचान नहीं)। इसके लिए VAD फ़िल्टर ज़रूरी है (अपने-आप चालू रखा जाता है) और प्रोसेसिंग धीमी होती है: large-v3 पर लगभग 1.4 गुना, छोटे मॉडलों पर और ज़्यादा। लाइव मोड में केवल मुख्य भाषा का उपयोग होता है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="846"/>
        <source>Translates the speech to English text instead of transcribing it in its original language (faster-whisper&apos;s own task=translate, not a separate translation pass). Output filenames get an &apos;_en&apos; suffix, so a translated run never overwrites a plain transcription of the same file.</source>
        <translation>बोली को उसकी मूल भाषा में ट्रांसक्राइब करने के बजाय अंग्रेज़ी टेक्स्ट में अनुवाद करता है (faster-whisper का अपना task=translate मोड, कोई अलग अनुवाद चरण नहीं)। आउटपुट फ़ाइल के नामों में “_en” प्रत्यय जुड़ जाता है, इसलिए अनुवाद वाला रन उसी फ़ाइल की सामान्य ट्रांसक्रिप्शन को कभी ओवरराइट नहीं करता।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="853"/>
        <source>After a run, suggests renaming a detected speaker to a name you&apos;ve previously confirmed (e.g. &apos;Speaker 1&apos; -&gt; &apos;Nikolai&apos;), based on voice similarity -- never automatic, always a suggestion you confirm in the Rename speakers dialog. When on, the app computes and can save a voice profile for EVERY speaker in a recording you confirm, not just your own voice -- other participants may not know this is happening. Getting their consent is your responsibility, the same way it already is for recording the conversation at all. Off by default. Saved profiles are listed below and can be deleted at any time, including after turning this off.</source>
        <translation>रन के बाद, आवाज़ की समानता के आधार पर पहचाने गए किसी बोलने वाले का नाम उस नाम में बदलने का सुझाव देता है जिसे आप पहले पुष्टि कर चुके हैं (जैसे “Speaker 1” -&gt; “Nikolai”) — कभी भी अपने आप नहीं, हमेशा केवल एक सुझाव जिसकी पुष्टि आप “बोलने वालों का नाम बदलें” डायलॉग में करते हैं। चालू होने पर, ऐप आपकी पुष्टि की गई रिकॉर्डिंग के हर बोलने वाले के लिए आवाज़ प्रोफ़ाइल बना और सहेज सकता है, न कि सिर्फ़ आपकी अपनी आवाज़ के लिए — हो सकता है बाकी लोगों को इसकी जानकारी न हो। उनकी सहमति लेना आपकी ज़िम्मेदारी है, ठीक वैसे ही जैसे बातचीत रिकॉर्ड करने के लिए है। डिफ़ॉल्ट रूप से बंद। सहेजी गई प्रोफ़ाइलें नीचे सूचीबद्ध हैं और इसे बंद करने के बाद भी किसी भी समय हटाई जा सकती हैं।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="879"/>
        <source>After transcription finishes, also generate a text summary using a local LLM (llama.cpp). Runs after speech recognition/diarization are done and their GPU memory is freed, so it doesn&apos;t compete with them for VRAM. Needs a one-time model download (see &apos;Summary model&apos; below for sizes).</source>
        <translation>ट्रांसक्रिप्शन पूरा होने के बाद, एक लोकल LLM (llama.cpp) का उपयोग करके टेक्स्ट सारांश भी तैयार करता है। स्पीच रिकग्निशन/डायराइज़ेशन पूरा होने और उनकी GPU मेमोरी खाली होने के बाद चलता है, इसलिए VRAM के लिए उनसे प्रतिस्पर्धा नहीं करता। इसके लिए एक बार मॉडल डाउनलोड करना ज़रूरी है (आकार के लिए नीचे “सारांश मॉडल” देखें)।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="892"/>
        <source>Which local LLM to use for the summary. Hover an item in the list for what it&apos;s best for.</source>
        <translation>सारांश के लिए कौन-सा लोकल LLM इस्तेमाल करना है। किसी आइटम पर सूची में होवर करें, यह देखने के लिए कि वह किस काम के लिए सबसे अच्छा है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="898"/>
        <source>The section structure the summary is written to (Overview, Key topics, Decisions, ...). &apos;Add template...&apos; lets you use your own structure from a .md file; &apos;Export&apos; saves the selected template&apos;s markdown so you can inspect or edit it.</source>
        <translation>वह सेक्शन संरचना जिसमें सारांश लिखा जाता है (Overview, Key topics, Decisions, ...)। “टेम्पलेट जोड़ें…” से आप .md फ़ाइल से अपनी खुद की संरचना इस्तेमाल कर सकते हैं; “एक्सपोर्ट” चुने गए टेम्पलेट का markdown सहेजता है ताकि आप उसे देख या संपादित कर सकें।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="920"/>
        <location filename="../settings_tab.py" line="3025"/>
        <source>Settings</source>
        <translation>सेटिंग्स</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="928"/>
        <location filename="../settings_tab.py" line="963"/>
        <location filename="../settings_tab.py" line="3027"/>
        <location filename="../settings_tab.py" line="3032"/>
        <source>Recognition</source>
        <translation>रिकग्निशन</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="928"/>
        <location filename="../settings_tab.py" line="3027"/>
        <source>Privacy</source>
        <translation>निजता</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="929"/>
        <location filename="../settings_tab.py" line="1290"/>
        <location filename="../settings_tab.py" line="3028"/>
        <location filename="../settings_tab.py" line="3098"/>
        <source>Summarization</source>
        <translation>सारांश तैयार करना</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="929"/>
        <location filename="../settings_tab.py" line="3028"/>
        <source>General</source>
        <translation>सामान्य</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="975"/>
        <location filename="../settings_tab.py" line="3033"/>
        <source>Engine</source>
        <extracomment>Settings -&gt; Recognition: the choice between Whisper, GigaAM and Parakeet.</extracomment>
        <translation>इंजन</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="990"/>
        <location filename="../settings_tab.py" line="3036"/>
        <source>Model</source>
        <translation>मॉडल</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="992"/>
        <location filename="../settings_tab.py" line="3038"/>
        <source>Precision</source>
        <translation>सटीकता</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="999"/>
        <location filename="../settings_tab.py" line="3040"/>
        <source>Beam size</source>
        <translation>बीम साइज़</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1059"/>
        <location filename="../settings_tab.py" line="3044"/>
        <source>Language</source>
        <translation>भाषा</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1070"/>
        <location filename="../settings_tab.py" line="3046"/>
        <source>Second language</source>
        <translation>दूसरी भाषा</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1071"/>
        <location filename="../settings_tab.py" line="3047"/>
        <source>The recording has speech in two languages</source>
        <translation>रिकॉर्डिंग में दो भाषाओं में बातचीत है</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1075"/>
        <location filename="../settings_tab.py" line="3049"/>
        <source>Other language</source>
        <translation>अन्य भाषा</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1085"/>
        <location filename="../settings_tab.py" line="3053"/>
        <source>Translate to English</source>
        <translation>अंग्रेज़ी में अनुवाद करें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1086"/>
        <location filename="../settings_tab.py" line="3054"/>
        <source>Output text in English instead of the spoken language</source>
        <translation>बोली गई भाषा के बजाय अंग्रेज़ी में टेक्स्ट दिखाएं</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1093"/>
        <location filename="../settings_tab.py" line="3056"/>
        <source>Terms glossary</source>
        <translation>शब्दावली ग्लॉसरी</translation>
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
        <translation>डिवाइस</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1106"/>
        <location filename="../settings_tab.py" line="3061"/>
        <source>VAD filter</source>
        <translation>VAD फ़िल्टर</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1106"/>
        <location filename="../settings_tab.py" line="3062"/>
        <source>Skip stretches without speech</source>
        <translation>बिना बोली वाले हिस्से छोड़ दें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1113"/>
        <location filename="../settings_tab.py" line="3064"/>
        <source>Reset to recommended</source>
        <translation>अनुशंसित मानों पर रीसेट करें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1121"/>
        <location filename="../settings_tab.py" line="1695"/>
        <location filename="../settings_tab.py" line="3066"/>
        <source>Terminology presets</source>
        <translation>शब्दावली प्रीसेट</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1137"/>
        <location filename="../settings_tab.py" line="1268"/>
        <location filename="../settings_tab.py" line="3067"/>
        <location filename="../settings_tab.py" line="3094"/>
        <source>New…</source>
        <translation>नया…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1140"/>
        <location filename="../settings_tab.py" line="1271"/>
        <location filename="../settings_tab.py" line="3068"/>
        <location filename="../settings_tab.py" line="3095"/>
        <source>Edit…</source>
        <translation>संपादित करें…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1143"/>
        <location filename="../settings_tab.py" line="1211"/>
        <location filename="../settings_tab.py" line="1274"/>
        <location filename="../settings_tab.py" line="3069"/>
        <location filename="../settings_tab.py" line="3084"/>
        <location filename="../settings_tab.py" line="3096"/>
        <source>Delete</source>
        <translation>हटाएं</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1165"/>
        <location filename="../settings_tab.py" line="1696"/>
        <location filename="../settings_tab.py" line="3072"/>
        <source>Voice identification</source>
        <translation>आवाज़ की पहचान</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1176"/>
        <location filename="../settings_tab.py" line="3073"/>
        <source>Recognize speakers across recordings</source>
        <translation>रिकॉर्डिंग्स में बोलने वालों को पहचानें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1177"/>
        <location filename="../settings_tab.py" line="3074"/>
        <source>Saves a voice profile for everyone in the recording, not just you</source>
        <translation>रिकॉर्डिंग में मौजूद हर व्यक्ति की आवाज़ प्रोफ़ाइल सहेजता है, न कि सिर्फ़ आपकी</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1208"/>
        <location filename="../settings_tab.py" line="3083"/>
        <source>Rename…</source>
        <translation>नाम बदलें…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1233"/>
        <location filename="../settings_tab.py" line="1697"/>
        <location filename="../settings_tab.py" line="3087"/>
        <source>PII masking</source>
        <translation>PII मास्किंग</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1244"/>
        <location filename="../settings_tab.py" line="3088"/>
        <source>Mask PII in redacted export</source>
        <translation>रिडैक्टेड एक्सपोर्ट में PII मास्क करें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1245"/>
        <location filename="../settings_tab.py" line="3089"/>
        <source>Phone/email/card/ID numbers -- built-in patterns plus your own</source>
        <translation>फ़ोन/ईमेल/कार्ड/ID नंबर — बिल्ट-इन पैटर्न प्लस आपके अपने</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1255"/>
        <location filename="../settings_tab.py" line="3092"/>
        <source>Custom patterns (e.g. case numbers, patient IDs) applied in addition to the built-in detectors above.</source>
        <translation>कस्टम पैटर्न (जैसे केस नंबर, पेशेंट ID) जो ऊपर दिए बिल्ट-इन डिटेक्टरों के अलावा लागू होते हैं।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1301"/>
        <location filename="../settings_tab.py" line="3099"/>
        <location filename="../task_tab.py" line="1576"/>
        <source>Generate summary</source>
        <translation>सारांश तैयार करें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1302"/>
        <location filename="../settings_tab.py" line="3100"/>
        <source>Local LLM, runs after transcription</source>
        <translation>लोकल LLM, ट्रांसक्रिप्शन के बाद चलता है</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1349"/>
        <location filename="../settings_tab.py" line="3102"/>
        <source>Summary model</source>
        <translation>सारांश मॉडल</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1350"/>
        <location filename="../settings_tab.py" line="2261"/>
        <source>Picked automatically for this PC</source>
        <translation>इस पीसी के लिए स्वतः चुना गया</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1392"/>
        <location filename="../settings_tab.py" line="3107"/>
        <source>Add template…</source>
        <translation>टेम्पलेट जोड़ें…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1395"/>
        <location filename="../settings_tab.py" line="3108"/>
        <source>Export</source>
        <translation>एक्सपोर्ट</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1381"/>
        <location filename="../settings_tab.py" line="3105"/>
        <source>Summary template</source>
        <translation>सारांश टेम्पलेट</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="820"/>
        <source>Hints the model about expected terminology, so English terms don&apos;t turn into phonetic mush. none = no hint. In a file, the hint affects only the first 30 seconds of speech, unless &apos;Language&apos; is Chinese or Auto-detect and no &apos;Second language&apos; is set. Also used by summarization (see &apos;Summary model&apos; below) if enabled, so the summary doesn&apos;t mangle the same terms.</source>
        <translation>मॉडल को अपेक्षित शब्दावली का संकेत देता है, ताकि अंग्रेज़ी शब्द ध्वन्यात्मक गड़बड़ी में न बदल जाएं। none = कोई संकेत नहीं। फ़ाइल में संकेत सिर्फ़ स्पीच के पहले 30 सेकंड पर असर डालता है, जब तक कि “भाषा” में “चीनी” या “स्वतः पहचान” न चुना गया हो और “दूसरी भाषा” सेट न हो। यदि सारांश तैयार करना चालू है (नीचे “सारांश मॉडल” देखें) तो इसका उपयोग वहां भी होता है, ताकि सारांश उन्हीं शब्दों को गलत न बनाए।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="866"/>
        <source>Regex-only first pass over common, well-structured PII shapes -- phone numbers, email addresses, credit/debit card numbers, and SSN/passport-shaped national IDs -- plus any custom patterns you add below. This is a best-effort detector, not a guarantee: it can both miss real PII in an unusual format and flag ordinary numbers (a date, a case number) that happen to look like one of these shapes -- always review a redacted export before sharing it. When on, a new &apos;Export redacted&apos; button appears next to the other export buttons; it never changes the existing TXT/SRT/VTT/DOCX/PDF exports, which always stay the full, unredacted transcript.</source>
        <translation>सिर्फ़ रेगुलर एक्सप्रेशन पर आधारित पहला पास, जो आम और अच्छी तरह संरचित निजी जानकारी के रूपों — फ़ोन नंबर, ईमेल पते, क्रेडिट/डेबिट कार्ड नंबर, और SSN/पासपोर्ट जैसे राष्ट्रीय पहचान नंबर — के साथ-साथ नीचे आपके जोड़े गए किसी भी कस्टम पैटर्न पर भी काम करता है। यह पूरी कोशिश करने वाला डिटेक्टर है, कोई गारंटी नहीं: यह असामान्य फ़ॉर्मेट में असली निजी जानकारी को चूक भी सकता है और साधारण नंबरों (तारीख, केस नंबर) को गलती से इनमें से किसी रूप जैसा मानकर चिह्नित भी कर सकता है — शेयर करने से पहले हमेशा रिडैक्टेड एक्सपोर्ट की जांच करें। चालू होने पर, बाकी एक्सपोर्ट बटनों के साथ एक नया “रिडैक्टेड एक्सपोर्ट करें” बटन दिखाई देता है; यह मौजूदा TXT/SRT/VTT/DOCX/PDF एक्सपोर्ट को कभी नहीं बदलता, जो हमेशा पूरा, बिना रिडैक्ट किया हुआ ट्रांसक्रिप्ट ही रहते हैं।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="907"/>
        <source>Use only models that are already downloaded. Scribby will not contact Hugging Face or GitHub: no downloads, no online integrity checks and no update check. A model that isn&apos;t downloaded yet stops the run with an error until you turn this off.</source>
        <extracomment>Tooltip of Settings -&gt; General -&gt; &quot;Offline mode&quot;. Hugging Face is the model hosting site, GitHub hosts Scribby&apos;s releases (the update check); keep both names as is.</extracomment>
        <translation>केवल वे मॉडल इस्तेमाल करें जो पहले से डाउनलोड हो चुके हैं। Scribby, Hugging Face या GitHub से संपर्क नहीं करेगा: न डाउनलोड होंगे, न ऑनलाइन अखंडता जांच, न अपडेट जांच। जो मॉडल अभी डाउनलोड नहीं हुआ है, वह इस मोड को बंद करने तक रन को त्रुटि के साथ रोक देता है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1191"/>
        <location filename="../settings_tab.py" line="3077"/>
        <source>Saved voice profiles. These identify real people. Deleting a profile also removes that voice from the _speakers.json file it was saved from (if Scribby recorded that file). Other _speakers.json files next to your transcripts keep every speaker&apos;s voice until you delete them -- turning this feature off doesn&apos;t delete them.</source>
        <translation>सहेजी गई आवाज़ प्रोफ़ाइलें। ये असली लोगों की पहचान करती हैं। प्रोफ़ाइल हटाने पर वह आवाज़ उस _speakers.json फ़ाइल से भी हटा दी जाती है जिससे प्रोफ़ाइल सहेजी गई थी (यदि Scribby ने उस फ़ाइल का पथ दर्ज किया था)। आपके ट्रांसक्रिप्ट के पास मौजूद अन्य _speakers.json फ़ाइलें हर बोलने वाले की आवाज़ तब तक रखती हैं जब तक आप इन फ़ाइलों को हटा नहीं देते — यह सुविधा बंद करने से वे नहीं हटतीं।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1414"/>
        <location filename="../settings_tab.py" line="1424"/>
        <location filename="../settings_tab.py" line="3110"/>
        <location filename="../settings_tab.py" line="3111"/>
        <source>Appearance</source>
        <translation>दिखावट</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1434"/>
        <location filename="../settings_tab.py" line="3112"/>
        <source>Interface language</source>
        <translation>इंटरफ़ेस की भाषा</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1448"/>
        <location filename="../settings_tab.py" line="3114"/>
        <source>Network</source>
        <extracomment>Settings -&gt; General section header (the Offline mode switch).</extracomment>
        <translation>नेटवर्क</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1458"/>
        <location filename="../settings_tab.py" line="3115"/>
        <source>Offline mode</source>
        <translation>ऑफ़लाइन मोड</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1460"/>
        <location filename="../settings_tab.py" line="3116"/>
        <source>Use only downloaded models, never go online</source>
        <extracomment>Caption under the &quot;Offline mode&quot; switch.</extracomment>
        <translation>केवल डाउनलोड किए गए मॉडल इस्तेमाल करें, कभी ऑनलाइन न जाएं</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1479"/>
        <location filename="../settings_tab.py" line="3119"/>
        <source>Updates</source>
        <extracomment>Settings -&gt; General section header: the installed version and the check for a newer Scribby release.</extracomment>
        <translation>अपडेट</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1489"/>
        <location filename="../settings_tab.py" line="3121"/>
        <source>Check for updates</source>
        <extracomment>Settings -&gt; General -&gt; Updates button: asks GitHub whether a newer Scribby release exists.</extracomment>
        <translation>अपडेट जांचें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1512"/>
        <location filename="../settings_tab.py" line="3122"/>
        <source>Open release page</source>
        <extracomment>Settings -&gt; General -&gt; Updates link shown with a newer version: opens the Scribby releases page on GitHub in the browser.</extracomment>
        <translation>रिलीज़ पेज खोलें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1523"/>
        <location filename="../settings_tab.py" line="3123"/>
        <source>Check every week</source>
        <extracomment>Settings -&gt; General -&gt; Updates switch: the automatic check.</extracomment>
        <translation>हर हफ़्ते जांचें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1525"/>
        <location filename="../settings_tab.py" line="3124"/>
        <source>When Scribby starts, at most once a week. Never in Offline mode.</source>
        <extracomment>Caption under &quot;Check every week&quot;.</extracomment>
        <translation>Scribby शुरू होने पर, हफ़्ते में अधिकतम एक बार। ऑफ़लाइन मोड में कभी नहीं।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1535"/>
        <location filename="../settings_tab.py" line="3127"/>
        <source>System</source>
        <translation>सिस्टम</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1535"/>
        <location filename="../settings_tab.py" line="3128"/>
        <source>Rescan</source>
        <translation>फिर से स्कैन करें</translation>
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
        <translation>डार्क थीम</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1680"/>
        <source>Help</source>
        <extracomment>Screen-reader name of the &quot;?&quot; help buttons next to setting labels; the button&apos;s description is the help text itself.</extracomment>
        <translation>सहायता</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1971"/>
        <source>{engine} doesn&apos;t recognize {language}, so this run uses Whisper.</source>
        <extracomment>Shown before a run, on the Task tab and in Settings. {engine} is GigaAM or Parakeet, {language} a name from the &quot;Languages&quot; context.</extracomment>
        <translation>{engine} चुनी गई भाषा ({language}) नहीं पहचानता, इसलिए इस रन में Whisper का इस्तेमाल होगा।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1990"/>
        <source>With {engine}, Language and Precision affect only Live mode. If {engine} doesn&apos;t recognize the chosen language, Whisper is used instead.</source>
        <extracomment>Shown while GigaAM or Parakeet is selected; {engine} is its name. &quot;Language&quot; and &quot;Precision&quot; are the names of two settings on the same page; &quot;Live mode&quot; is the live microphone transcription.</extracomment>
        <translation>{engine} के साथ “भाषा” और “सटीकता” का असर केवल लाइव मोड पर होता है। अगर {engine} चुनी गई भाषा नहीं पहचानता, तो उसकी जगह Whisper का इस्तेमाल होता है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2105"/>
        <source>{engine} can&apos;t translate. Set Engine to Whisper.</source>
        <extracomment>Tooltip. &quot;Engine&quot; is the name of the choice above.</extracomment>
        <translation>{engine} अनुवाद नहीं कर सकता। “इंजन” को Whisper पर सेट करें।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2333"/>
        <source>None</source>
        <translation>कोई नहीं</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2150"/>
        <source>Pick a specific Language first: two languages can&apos;t be combined with Auto-detect.</source>
        <translation>पहले कोई विशिष्ट भाषा चुनें: दूसरी भाषा को भाषा के स्वतः पहचान के साथ नहीं जोड़ा जा सकता।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="794"/>
        <source>Speech recognition model size. Bigger = more accurate but slower and more memory-hungry. tiny/base = rough draft, small/medium = good balance, large-v2/large-v3 = max accuracy, needs a powerful GPU. large-v3-turbo = much faster than large-v3, but it can&apos;t translate to English and is weak on Hindi. With Language on Auto-detect, Scribby can&apos;t warn you about Hindi in advance.</source>
        <translation>स्पीच रिकग्निशन मॉडल का आकार। बड़ा = अधिक सटीक लेकिन धीमा और अधिक मेमोरी लेने वाला। tiny/base = मोटा-मोटा ड्राफ्ट, small/medium = अच्छा संतुलन, large-v2/large-v3 = अधिकतम सटीकता, इसके लिए शक्तिशाली GPU चाहिए। large-v3-turbo = large-v3 से काफ़ी तेज़, लेकिन अंग्रेज़ी में अनुवाद नहीं कर सकता और हिन्दी में कमज़ोर है। “भाषा” में “स्वतः पहचान” चुनी हो, तो Scribby हिन्दी के बारे में पहले से चेतावनी नहीं दे सकता।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1979"/>
        <source>Russian and English. No terms glossary or translation.</source>
        <extracomment>Under the choice of recognition model in Settings -&gt; Recognition.</extracomment>
        <translation>रूसी और अंग्रेज़ी। शब्दावली ग्लॉसरी और अनुवाद नहीं।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1981"/>
        <source>25 European languages; no Chinese, Hindi or Arabic. No terms glossary or translation.</source>
        <translation>25 यूरोपीय भाषाएं; चीनी, हिन्दी या अरबी नहीं। शब्दावली ग्लॉसरी और अनुवाद नहीं।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1977"/>
        <source>About 100 languages.</source>
        <translation>लगभग 100 भाषाएं।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1834"/>
        <source>Can&apos;t translate to English; on Hindi it can skip sentences.</source>
        <extracomment>Settings -&gt; Recognition, under &quot;Model&quot; while large-v3-turbo is selected.</extracomment>
        <translation>अंग्रेज़ी में अनुवाद नहीं कर सकता; हिन्दी में वाक्य छोड़ सकता है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1839"/>
        <source>rough draft</source>
        <extracomment>Follows a model name in the &quot;Model&quot; list: &quot;tiny — rough draft · 75 MB&quot;.</extracomment>
        <translation>मोटा-मोटा ड्राफ्ट</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1842"/>
        <source>balanced</source>
        <extracomment>Follows a model name in the &quot;Model&quot; list: &quot;small — balanced · 484 MB&quot; (between speed and accuracy).</extracomment>
        <translation>संतुलित</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1846"/>
        <source>previous large version</source>
        <extracomment>Follows the model name &quot;large-v2&quot; in the &quot;Model&quot; list.</extracomment>
        <translation>पिछला large संस्करण</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1848"/>
        <source>most accurate</source>
        <extracomment>Follows the model name &quot;large-v3&quot; in the &quot;Model&quot; list.</extracomment>
        <translation>सबसे सटीक</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1850"/>
        <source>fast, no translation, weak on Hindi</source>
        <extracomment>Follows the model name &quot;large-v3-turbo&quot; in the &quot;Model&quot; list. Keep it short.</extracomment>
        <translation>तेज़, अनुवाद नहीं, हिन्दी में कमज़ोर</translation>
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
        <translation>डाउनलोड किया गया</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1872"/>
        <source>Economy (int8)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>किफ़ायती (int8)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1874"/>
        <source>Balanced (int8_float16)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>संतुलित (int8_float16)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1876"/>
        <source>High (float16)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>उच्च (float16)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1878"/>
        <source>Maximum (float32)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>अधिकतम (float32)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1888"/>
        <source>won&apos;t fit (~{gb} GB)</source>
        <extracomment>Settings -&gt; Recognition: why a model or a precision can&apos;t be picked, e.g. &quot;won&apos;t fit (~4.1 GB)&quot;. {gb} is the video memory it needs, or the RAM on the CPU.</extracomment>
        <translation>फ़िट नहीं होगा (~{gb} GB)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1937"/>
        <source>Not supported on CPU.</source>
        <translation>CPU पर समर्थित नहीं है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2006"/>
        <location filename="../settings_tab.py" line="2142"/>
        <source>{engine} doesn&apos;t use this setting.</source>
        <extracomment>Tooltip of a turned-off setting. {engine} is GigaAM or Parakeet.</extracomment>
        <translation>{engine} इस सेटिंग का इस्तेमाल नहीं करता।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2019"/>
        <source>{engine} doesn&apos;t use the glossary. Summaries still do.</source>
        <translation>{engine} ग्लॉसरी का इस्तेमाल नहीं करता। सारांश में वह अब भी इस्तेमाल होती है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2108"/>
        <source>The large-v3-turbo model can&apos;t translate. Pick another model, for example large-v3.</source>
        <translation>large-v3-turbo मॉडल अनुवाद नहीं कर सकता। कोई दूसरा मॉडल चुनें, जैसे large-v3।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2146"/>
        <source>Always on with {engine}.</source>
        <extracomment>Tooltip of the VAD filter switch. {engine} is GigaAM or Parakeet.</extracomment>
        <translation>{engine} के साथ हमेशा चालू रहता है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2152"/>
        <source>A second language spoken in the recording. VAD filter stays on.</source>
        <translation>रिकॉर्डिंग में बोली जाने वाली दूसरी भाषा। VAD फ़िल्टर चालू रहता है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2156"/>
        <source>Always on while a second language is set.</source>
        <translation>दूसरी भाषा सेट होने पर हमेशा चालू रहता है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2265"/>
        <source>Recommended for this PC: {model}</source>
        <translation>इस पीसी के लिए अनुशंसित: {model}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2394"/>
        <source>Delete terminology preset</source>
        <translation>शब्दावली प्रीसेट हटाएं</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2395"/>
        <location filename="../settings_tab.py" line="2544"/>
        <source>Delete &quot;{name}&quot;? This can&apos;t be undone.</source>
        <translation>क्या “{name}” हटाएं? इसे पूर्ववत नहीं किया जा सकता।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2419"/>
        <source>{name}  ·  saved {date}</source>
        <translation>{name}  ·  सहेजा गया {date}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2453"/>
        <source>Rename voice profile</source>
        <translation>आवाज़ प्रोफ़ाइल का नाम बदलें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2453"/>
        <source>Name</source>
        <translation>नाम</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2459"/>
        <source>Couldn&apos;t rename profile</source>
        <translation>प्रोफ़ाइल का नाम नहीं बदला जा सका</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2470"/>
        <source>Delete voice profile</source>
        <translation>आवाज़ प्रोफ़ाइल हटाएं</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2472"/>
        <source>Delete the saved voice profile &quot;{name}&quot;? This can&apos;t be undone -- the app will no longer suggest this name for that voice in future recordings.</source>
        <translation>क्या सहेजी गई आवाज़ प्रोफ़ाइल “{name}” हटाएं? इसे पूर्ववत नहीं किया जा सकता — ऐप भविष्य की रिकॉर्डिंग्स में इस आवाज़ के लिए अब यह नाम सुझाएगा नहीं।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2543"/>
        <source>Delete PII pattern</source>
        <translation>PII पैटर्न हटाएं</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2602"/>
        <source>Add summary template</source>
        <translation>सारांश टेम्पलेट जोड़ें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2602"/>
        <location filename="../settings_tab.py" line="2628"/>
        <source>Markdown files (*.md)</source>
        <translation>Markdown फ़ाइलें (*.md)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2609"/>
        <source>Add template</source>
        <translation>टेम्पलेट जोड़ें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2621"/>
        <location filename="../settings_tab.py" line="2639"/>
        <source>Export template</source>
        <translation>टेम्पलेट एक्सपोर्ट करें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2626"/>
        <source>Export summary template</source>
        <translation>सारांश टेम्पलेट एक्सपोर्ट करें</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2639"/>
        <source>Couldn&apos;t save &apos;{path}&apos;: {error}</source>
        <translation>“{path}” सहेजा नहीं जा सका: {error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2672"/>
        <source>Scanning (first run, ~10s)…</source>
        <translation>स्कैन हो रहा है (पहली बार चलाने पर, लगभग 10 सेकंड)…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2672"/>
        <source>Scanning…</source>
        <translation>स्कैन हो रहा है…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2718"/>
        <source>Failed to run: {error}</source>
        <extracomment>Settings -&gt; System, the GPU row after the hardware scan could not be started. {error} is the operating system&apos;s error text.</extracomment>
        <translation>चलाना विफल रहा: {error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2722"/>
        <source>empty output</source>
        <extracomment>Settings -&gt; System, the GPU row after the hardware scan ended without printing a result. Shown after &quot;Error: &quot;.</extracomment>
        <translation>खाली आउटपुट</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2725"/>
        <source>Error: {error}</source>
        <translation>त्रुटि: {error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2735"/>
        <source>{gpu} · CUDA not working</source>
        <translation>{gpu} · CUDA काम नहीं कर रहा</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2737"/>
        <source>No CUDA detected</source>
        <translation>कोई CUDA नहीं मिला</translation>
    </message>
    <message numerus="yes">
        <location filename="../settings_tab.py" line="2742"/>
        <source>%n thread(s)</source>
        <extracomment>Settings -&gt; System, the CPU row: the number of logical processor threads.</extracomment>
        <translation>
            <numerusform>%n थ्रेड</numerusform>
            <numerusform>%n थ्रेड्स</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2761"/>
        <source>Installed version: {version}</source>
        <extracomment>Settings -&gt; General -&gt; Updates, first row. {version} is the installed Scribby version, digits and dots like 0.1.0.</extracomment>
        <translation>इंस्टॉल किया गया वर्शन: {version}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2767"/>
        <source>Turn off Offline mode to check for updates.</source>
        <extracomment>Caption under the installed version while Offline mode is on (the &quot;Check for updates&quot; button is disabled then).</extracomment>
        <translation>अपडेट जांचने के लिए ऑफ़लाइन मोड बंद करें।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2772"/>
        <source>Asks GitHub for the latest version number. GitHub sees your IP address and that the request is from Scribby; no files or settings are sent.</source>
        <extracomment>Caption under the installed version: what the check sends. GitHub is the site that hosts Scribby, keep the name as is. Must stay literally true: the request carries the IP address (as every connection does) and a fixed &quot;Scribby&quot; User-Agent, nothing else.</extracomment>
        <translation>GitHub से नवीनतम वर्शन नंबर पूछता है। GitHub आपका IP पता देखता है और यह भी कि अनुरोध Scribby से आया है; कोई फ़ाइल या सेटिंग नहीं भेजी जाती।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2780"/>
        <source>Version {version} is available.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result. {version} is the newer version, digits and dots like 0.2.0.</extracomment>
        <translation>वर्शन {version} उपलब्ध है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2783"/>
        <source>You have the latest version.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: nothing newer exists.</extracomment>
        <translation>आपके पास नवीनतम वर्शन है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2787"/>
        <source>No releases have been published yet.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: the project has not published any release on GitHub yet.</extracomment>
        <translation>अभी तक कोई रिलीज़ प्रकाशित नहीं हुई है।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2790"/>
        <source>Couldn&apos;t check for updates. Try again later.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: no network, GitHub did not answer, or the answer could not be read.</extracomment>
        <translation>अपडेट की जांच नहीं हो सकी। बाद में फिर से कोशिश करें।</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2823"/>
        <source>Checking for updates…</source>
        <extracomment>Settings -&gt; General -&gt; Updates, while a check the user started runs.</extracomment>
        <translation>अपडेट की जांच हो रही है…</translation>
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
        <translation>CUDA नहीं मिला</translation>
    </message>
</context>
<context>
    <name>SpeakerProfiles</name>
    <message>
        <location filename="../speaker_profiles.py" line="168"/>
        <source>Timed out waiting for another Scribby window to finish saving a voice profile. Try again.</source>
        <extracomment>Shown when saving or renaming a voice profile while another Scribby window holds the profile lock for too long.</extracomment>
        <translation>किसी अन्य Scribby विंडो के आवाज़ प्रोफ़ाइल सहेजना पूरा करने की प्रतीक्षा में समय समाप्त हो गया। दोबारा कोशिश करें।</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="346"/>
        <location filename="../speaker_profiles.py" line="382"/>
        <source>Name can&apos;t be empty.</source>
        <extracomment>Voice profile save/rename: the name field is empty.</extracomment>
        <translation>नाम खाली नहीं हो सकता।</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="388"/>
        <source>Profile &quot;{profile_id}&quot; no longer exists.</source>
        <extracomment>Renaming a voice profile that was deleted meanwhile (e.g. in another Scribby window). {profile_id} is the profile&apos;s file id.</extracomment>
        <translation>प्रोफ़ाइल “{profile_id}” अब मौजूद नहीं है।</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="356"/>
        <location filename="../speaker_profiles.py" line="395"/>
        <source>A profile named &quot;{name}&quot; already exists.</source>
        <extracomment>Renaming a voice profile. {name} is the new name the user typed.</extracomment>
        <translation>“{name}” नाम की प्रोफ़ाइल पहले से मौजूद है।</translation>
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
        <translation>ऑटो</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="820"/>
        <location filename="../task_tab.py" line="881"/>
        <source>Exact</source>
        <translation>सटीक</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="820"/>
        <location filename="../task_tab.py" line="881"/>
        <source>Range</source>
        <translation>सीमा</translation>
    </message>
</context>
<context>
    <name>Stepper</name>
    <message>
        <location filename="../task_tab.py" line="752"/>
        <source>Decrease</source>
        <extracomment>Screen-reader name of the &quot;−&quot; button of a numeric stepper (e.g. the speaker count).</extracomment>
        <translation>घटाएं</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="754"/>
        <source>Increase</source>
        <extracomment>Screen-reader name of the &quot;+&quot; button of a numeric stepper (e.g. the speaker count).</extracomment>
        <translation>बढ़ाएं</translation>
    </message>
</context>
<context>
    <name>SummarizeErrors</name>
    <message>
        <location filename="../summary_errors.py" line="59"/>
        <source>The built-in default summary template is missing from the installation (expected at &apos;{path}&apos;).</source>
        <extracomment>The bundled summary template file is missing (a broken installation). {path} is the full path where it was expected; keep it as is.</extracomment>
        <translation>इंस्टॉलेशन में अंतर्निहित डिफ़ॉल्ट सारांश टेम्पलेट मौजूद नहीं है (अपेक्षित स्थान: “{path}”)।</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="67"/>
        <source>Couldn&apos;t read summary template &apos;{template}&apos;: {error}</source>
        <extracomment>A summary template file could not be read while making a summary or exporting the template. {template} is the template&apos;s name as shown in Settings; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>सारांश टेम्पलेट “{template}” पढ़ा नहीं जा सका: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="75"/>
        <source>Summary template &apos;{template}&apos; is %n byte(s), over the {limit}-byte limit for a summary template.</source>
        <extracomment>A summary template in the templates folder is too large to use. %n is the file size in bytes; {template} is the template&apos;s name as shown in Settings; {limit} is the maximum size in bytes (a whole number).</extracomment>
        <translation>
            <numerusform>सारांश टेम्पलेट “{template}” का आकार %n बाइट है, जो सारांश टेम्पलेट की {limit} बाइट की सीमा से अधिक है।</numerusform>
            <numerusform>सारांश टेम्पलेट “{template}” का आकार %n बाइट है, जो सारांश टेम्पलेट की {limit} बाइट की सीमा से अधिक है।</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="83"/>
        <source>Summary template &apos;{template}&apos; is empty.</source>
        <extracomment>The chosen summary template file has no text. {template} is the template&apos;s name as shown in Settings.</extracomment>
        <translation>सारांश टेम्पलेट “{template}” खाली है।</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="89"/>
        <source>Unknown summary template &apos;{key}&apos;.</source>
        <extracomment>Settings -&gt; Export template: the selected template no longer exists. {key} is the template&apos;s file name without &quot;.md&quot;.</extracomment>
        <translation>अज्ञात सारांश टेम्पलेट “{key}”।</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="95"/>
        <source>&apos;{name}&apos; is not a .md (Markdown) file.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked is not a Markdown file. {name} is the file name. Keep &quot;.md&quot; as is.</extracomment>
        <translation>“{name}” .md (Markdown) फ़ाइल नहीं है।</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="102"/>
        <source>Couldn&apos;t read &apos;{path}&apos;: {error}</source>
        <extracomment>Settings -&gt; Add template: the file the user picked could not be read. {path} is its full path; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>“{path}” पढ़ा नहीं जा सका: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="109"/>
        <source>&apos;{name}&apos; is %n byte(s) -- summary templates are short structural instructions (section headings + brief notes), not full documents. The limit is {limit} bytes.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked is too large to be a summary template. %n is its size in bytes; {name} is the file name; {limit} is the maximum size in bytes (a whole number).</extracomment>
        <translation>
            <numerusform>“{name}” का आकार %n बाइट है — सारांश टेम्पलेट छोटे संरचनात्मक निर्देश होते हैं (अनुभागों के शीर्षक और संक्षिप्त टिप्पणियां), पूरे दस्तावेज़ नहीं। सीमा {limit} बाइट है।</numerusform>
            <numerusform>“{name}” का आकार %n बाइट है — सारांश टेम्पलेट छोटे संरचनात्मक निर्देश होते हैं (अनुभागों के शीर्षक और संक्षिप्त टिप्पणियां), पूरे दस्तावेज़ नहीं। सीमा {limit} बाइट है।</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="117"/>
        <source>&apos;{name}&apos; is empty.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked has no text. {name} is the file name.</extracomment>
        <translation>“{name}” खाली है।</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="124"/>
        <source>Couldn&apos;t copy &apos;{name}&apos; into the templates folder: {error}</source>
        <extracomment>Settings -&gt; Add template: the picked file could not be copied into Scribby&apos;s own templates folder. {name} is the file name; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>“{name}” को टेम्पलेट फ़ोल्डर में कॉपी नहीं किया जा सका: {error}</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="134"/>
        <source>The downloaded summary model file &apos;{filename}&apos; ({model}) does not match the SHA256 Hugging Face publishes for it.
  expected: {expected}
  actual:   {actual}
This means a corrupted download or a modified file in the Hugging Face cache. Delete the cached copy (for example with `hf cache delete`) and let Scribby download it again.</source>
        <extracomment>A downloaded summary model file failed its integrity check. {filename} is the model file name; {model} is the model&apos;s name as shown in Settings; {expected} and {actual} are SHA256 checksums (keep the two aligned lines and the indentation). Keep `hf cache delete` as is: it is a command.</extracomment>
        <translation>डाउनलोड की गई सारांश मॉडल फ़ाइल “{filename}” ({model}) Hugging Face द्वारा उसके लिए प्रकाशित SHA256 से मेल नहीं खाती।
  अपेक्षित: {expected}
  वास्तविक: {actual}
इसका मतलब है कि डाउनलोड दूषित है या Hugging Face कैश में मौजूद फ़ाइल बदल दी गई है। कैश की गई प्रति को हटाएं (उदाहरण के लिए `hf cache delete` से) और Scribby को उसे दोबारा डाउनलोड करने दें।</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="151"/>
        <source>Offline mode is on, and the summary model &apos;{model}&apos; ({repo}) is not downloaded yet, so no summary was made. Turn off Offline mode in Settings -&gt; General to download it (~{gb} GB) with the next summary. You can turn Offline mode back on afterwards.</source>
        <extracomment>Offline mode is on and the summary model has never been downloaded. {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {gb} is the download size in gigabytes, already formatted for your language. &quot;Offline mode&quot;, &quot;Settings&quot; and &quot;General&quot; are the names of the switch, the window and its section: use the same words as there.</extracomment>
        <translation>ऑफ़लाइन मोड चालू है, और सारांश मॉडल “{model}” ({repo}) अभी डाउनलोड नहीं हुआ है, इसलिए कोई सारांश नहीं बना। अगला सारांश बनाते समय इसे डाउनलोड करने (~{gb} GB) के लिए सेटिंग्स → सामान्य में ऑफ़लाइन मोड बंद करें। बाद में आप ऑफ़लाइन मोड फिर से चालू कर सकते हैं।</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="162"/>
        <source>Couldn&apos;t download the summary model &apos;{model}&apos; from Hugging Face ({repo}): {error}. Check your internet connection and try again.</source>
        <extracomment>Downloading the summary model failed. {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {error} is the download library&apos;s error text (English).</extracomment>
        <translation>Hugging Face ({repo}) से सारांश मॉडल “{model}” डाउनलोड नहीं किया जा सका: {error}। अपना इंटरनेट कनेक्शन जांचें और फिर से कोशिश करें।</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="172"/>
        <source>Couldn&apos;t download the summary model &apos;{model}&apos; from Hugging Face ({repo}) because of an unexpected error: {error}. Try again; if it happens again, please report this message.</source>
        <extracomment>Downloading the summary model failed for a reason that is NOT a connection problem (e.g. a bug). {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {error} is the error&apos;s type and text (English, keep as is).</extracomment>
        <translation>एक अप्रत्याशित त्रुटि के कारण Hugging Face ({repo}) से सारांश मॉडल “{model}” डाउनलोड नहीं किया जा सका: {error}। फिर से कोशिश करें; अगर ऐसा दोबारा हो, तो कृपया यह संदेश रिपोर्ट करें।</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="182"/>
        <source>Summaries need NVIDIA&apos;s CUDA 13 cuBLAS libraries (cublas64_13.dll and cublasLt64_13.dll), and they were not found. To fix it, run setup.ps1 again, or reinstall them from the Scribby folder with: {command} -- then restart Scribby. Alternatively, install the NVIDIA CUDA Toolkit 13.x and restart Scribby. Transcription doesn&apos;t need them and still works.</source>
        <extracomment>Summaries need NVIDIA libraries that are not installed. Keep the file names (cublas64_13.dll, cublasLt64_13.dll, setup.ps1) as is. {command} is a command line the user can copy and run: keep it as is.</extracomment>
        <translation>सारांश के लिए NVIDIA की CUDA 13 cuBLAS लाइब्रेरी (cublas64_13.dll और cublasLt64_13.dll) चाहिए, और वे नहीं मिलीं। इसे ठीक करने के लिए setup.ps1 दोबारा चलाएं, या Scribby फ़ोल्डर से इन्हें इस कमांड से दोबारा इंस्टॉल करें: {command} — फिर Scribby को फिर से शुरू करें। वैकल्पिक रूप से NVIDIA CUDA Toolkit 13.x इंस्टॉल करें और Scribby को फिर से शुरू करें। ट्रांसक्रिप्शन को इनकी ज़रूरत नहीं है और वह पहले की तरह काम करता है।</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="193"/>
        <source>Couldn&apos;t start the summary runtime (llama.cpp): {error}</source>
        <extracomment>The local summary runtime (llama.cpp, keep the name) could not start. {error} is the library&apos;s error text (English).</extracomment>
        <translation>सारांश रनटाइम (llama.cpp) शुरू नहीं हो सका: {error}</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="200"/>
        <source>Couldn&apos;t load the summary model on GPU or CPU: {error}. The GPU may be out of memory (close other GPU-heavy apps and try again), or the downloaded file may be corrupted (delete it from the Hugging Face cache and let it re-download).</source>
        <extracomment>The summary model could not be loaded, neither on the graphics card (GPU) nor on the processor (CPU). {error} is the library&apos;s error text (English).</extracomment>
        <translation>सारांश मॉडल न तो GPU पर और न ही CPU पर लोड किया जा सका: {error}। हो सकता है GPU की मेमोरी कम पड़ गई हो (GPU का भारी उपयोग करने वाले अन्य ऐप बंद करें और फिर से कोशिश करें), या डाउनलोड की गई फ़ाइल दूषित हो (उसे Hugging Face कैश से हटाएं और दोबारा डाउनलोड होने दें)।</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="208"/>
        <source>Summary generation failed: {error}</source>
        <extracomment>The summary model failed while writing the summary. {error} is the library&apos;s error text (English).</extracomment>
        <translation>सारांश तैयार करने में त्रुटि: {error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="217"/>
        <source>The transcript can&apos;t be summarized within this model&apos;s %n-token context window: the summary instructions (template and terminology) leave too little room. Try a shorter summary template or terminology preset, or free GPU memory so the model can load with its full context.</source>
        <extracomment>The summary instructions do not leave room for the transcript in the model&apos;s context window. %n is the window size in tokens (for example 4096). &quot;template&quot; and &quot;terminology preset&quot; are the summary template and the terminology preset chosen in Settings.</extracomment>
        <translation>
            <numerusform>इस मॉडल की %n टोकन की संदर्भ विंडो में ट्रांसक्रिप्ट का सारांश नहीं बनाया जा सकता: सारांश के निर्देश (टेम्पलेट और शब्दावली) बहुत कम जगह छोड़ते हैं। छोटा सारांश टेम्पलेट या शब्दावली प्रीसेट आज़माएं, या GPU मेमोरी खाली करें ताकि मॉडल अपने पूरे संदर्भ के साथ लोड हो सके।</numerusform>
            <numerusform>इस मॉडल की %n टोकन की संदर्भ विंडो में ट्रांसक्रिप्ट का सारांश नहीं बनाया जा सकता: सारांश के निर्देश (टेम्पलेट और शब्दावली) बहुत कम जगह छोड़ते हैं। छोटा सारांश टेम्पलेट या शब्दावली प्रीसेट आज़माएं, या GPU मेमोरी खाली करें ताकि मॉडल अपने पूरे संदर्भ के साथ लोड हो सके।</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="225"/>
        <source>Unknown summary model &apos;{model}&apos;.</source>
        <extracomment>The summary model saved in the settings is not one Scribby knows. {model} is the saved model id (keep as is).</extracomment>
        <translation>अज्ञात सारांश मॉडल “{model}”।</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="230"/>
        <source>The transcript is empty -- nothing to summarize.</source>
        <extracomment>Summary requested for a transcript with no text in it.</extracomment>
        <translation>ट्रांसक्रिप्ट खाली है — सारांश बनाने के लिए कुछ नहीं है।</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="237"/>
        <source>Summary was generated but couldn&apos;t be saved to &apos;{path}&apos;: {error}</source>
        <extracomment>The summary was made but writing the summary file failed. {path} is the file&apos;s full path; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>सारांश तैयार हो गया था, लेकिन उसे “{path}” में सहेजा नहीं जा सका: {error}</translation>
    </message>
</context>
<context>
    <name>SummarizeWorker</name>
    <message>
        <location filename="../workers.py" line="972"/>
        <source>Unexpected error during summarization: {error}</source>
        <extracomment>Shown as the reason in &quot;Summary failed: {error}&quot;. {error} is the underlying (English) Python error text.</extracomment>
        <translation>सारांश तैयार करते समय अप्रत्याशित त्रुटि: {error}</translation>
    </message>
</context>
<context>
    <name>TaskTab</name>
    <message>
        <location filename="../task_tab.py" line="2798"/>
        <location filename="../task_tab.py" line="6351"/>
        <source>Transcription</source>
        <translation>ट्रांसक्रिप्शन</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2807"/>
        <location filename="../task_tab.py" line="6352"/>
        <source>Local transcription with speaker labels</source>
        <translation>बोलने वालों के लेबल के साथ लोकल ट्रांसक्रिप्शन</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2821"/>
        <location filename="../task_tab.py" line="6354"/>
        <source>Live</source>
        <translation>लाइव</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2832"/>
        <location filename="../task_tab.py" line="6353"/>
        <source>Settings</source>
        <translation>सेटिंग्स</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2888"/>
        <location filename="../task_tab.py" line="6361"/>
        <source>Save to</source>
        <translation>यहां सहेजें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2889"/>
        <location filename="../task_tab.py" line="6362"/>
        <source>Next to the source file by default</source>
        <translation>डिफ़ॉल्ट रूप से स्रोत फ़ाइल के बगल में</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2895"/>
        <location filename="../task_tab.py" line="6363"/>
        <source>Not selected</source>
        <translation>चुना नहीं गया</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2900"/>
        <location filename="../task_tab.py" line="6364"/>
        <source>Browse…</source>
        <translation>ब्राउज़ करें…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2912"/>
        <location filename="../task_tab.py" line="6365"/>
        <source>Speakers</source>
        <translation>बोलने वाले</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2940"/>
        <location filename="../task_tab.py" line="6369"/>
        <source>Profile</source>
        <translation>प्रोफ़ाइल</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2948"/>
        <location filename="../task_tab.py" line="6370"/>
        <source>Change…</source>
        <translation>बदलें…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2963"/>
        <location filename="../task_tab.py" line="6371"/>
        <source>Set up speaker identification…</source>
        <translation>बोलने वालों की पहचान सेट अप करें…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2984"/>
        <location filename="../task_tab.py" line="4596"/>
        <source>▶  Start</source>
        <translation>▶  शुरू करें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3028"/>
        <location filename="../task_tab.py" line="6378"/>
        <source>Overall progress</source>
        <translation>कुल प्रगति</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3065"/>
        <location filename="../task_tab.py" line="6380"/>
        <source>Log</source>
        <translation>लॉग</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3041"/>
        <location filename="../task_tab.py" line="6381"/>
        <source>Rename speakers…</source>
        <translation>बोलने वालों का नाम बदलें…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3043"/>
        <location filename="../task_tab.py" line="6382"/>
        <source>Export as DOCX</source>
        <translation>DOCX के रूप में एक्सपोर्ट करें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3045"/>
        <location filename="../task_tab.py" line="6383"/>
        <source>Export as PDF</source>
        <translation>PDF के रूप में एक्सपोर्ट करें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3049"/>
        <location filename="../task_tab.py" line="6384"/>
        <source>Export redacted</source>
        <translation>रिडैक्टेड एक्सपोर्ट करें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3181"/>
        <source>Audio and video files ({exts})</source>
        <translation>ऑडियो और वीडियो फ़ाइलें ({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3182"/>
        <source>Audio files ({exts})</source>
        <translation>ऑडियो फ़ाइलें ({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3183"/>
        <source>Video files ({exts})</source>
        <translation>वीडियो फ़ाइलें ({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3184"/>
        <source>All files (*.*)</source>
        <translation>सभी फ़ाइलें (*.*)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3187"/>
        <source>Choose audio or video files</source>
        <translation>ऑडियो या वीडियो फ़ाइलें चुनें</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3248"/>
        <source>Discard %n live recording(s)?</source>
        <extracomment>%n is the number of kept live recordings that will be deleted.</extracomment>
        <translation>
            <numerusform>%n लाइव रिकॉर्डिंग हटाएं?</numerusform>
            <numerusform>%n लाइव रिकॉर्डिंग हटाएं?</numerusform>
        </translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3251"/>
        <source>%n live recording(s) haven&apos;t been transcribed yet and aren&apos;t saved anywhere else. Discarding deletes them permanently.

Discard?</source>
        <extracomment>%n is the number of kept live recordings that will be deleted.</extracomment>
        <translation>
            <numerusform>%n लाइव रिकॉर्डिंग अभी ट्रांसक्राइब नहीं हुई है और कहीं और सहेजी नहीं गई है। इसे हटाने पर यह हमेशा के लिए मिट जाएगी।

क्या हटाना है?</numerusform>
            <numerusform>%n लाइव रिकॉर्डिंग अभी ट्रांसक्राइब नहीं हुई हैं और कहीं और सहेजी नहीं गई हैं। इन्हें हटाने पर ये हमेशा के लिए मिट जाएंगी।

क्या हटाना है?</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3448"/>
        <source>Stop recording?</source>
        <translation>रिकॉर्डिंग रोकें?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3450"/>
        <source>Scribby is still recording from your microphone. Closing this window stops the recording; what was recorded so far is then transcribed as usual.

Stop recording and close this window?</source>
        <translation>Scribby अभी भी आपके माइक्रोफ़ोन से रिकॉर्ड कर रहा है। यह विंडो बंद करने पर रिकॉर्डिंग रुक जाएगी; अब तक जो रिकॉर्ड हुआ है उसे फिर सामान्य रूप से ट्रांसक्राइब किया जाएगा।

रिकॉर्डिंग रोककर यह विंडो बंद करें?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3522"/>
        <source>Before you record</source>
        <translation>रिकॉर्डिंग से पहले</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3554"/>
        <source>Preview clips in the temp folder are deleted when you stop. The recording is saved in {folder}, with its transcript and summaries unless you set a “Save to” folder (Live-window summaries always stay there). Scribby never deletes transcripts or summaries automatically. With “Recognize speakers across recordings” on (off by default), everyone&apos;s voice data is saved too.</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (what is stored where, must match what the app really does). {folder} is the Live recordings temp folder path (keep it). The quoted “Save to” and “Recognize speakers across recordings” are UI labels: use this locale&apos;s translation of those labels. Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>अस्थायी फ़ोल्डर में मौजूद प्रीव्यू क्लिप रोकने पर हटा दिए जाते हैं। रिकॉर्डिंग {folder} में सहेजी जाती है, उसके ट्रांसक्रिप्ट और सारांश के साथ, जब तक आप “यहां सहेजें” में कोई फ़ोल्डर तय न करें (लाइव विंडो के सारांश हमेशा वहीं रहते हैं)। Scribby ट्रांसक्रिप्ट या सारांश को कभी अपने-आप नहीं हटाता। “रिकॉर्डिंग्स में बोलने वालों को पहचानें” चालू होने पर (डिफ़ॉल्ट रूप से यह बंद रहता है), सभी बोलने वालों की आवाज़ का डेटा भी सहेजा जाता है।</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3567"/>
        <source>The raw recording is deleted once it is transcribed; otherwise it is kept for a retry until you discard it or %n hour(s) after recording ended (checked only while Scribby is open, at start and every {minutes} minutes, so it can stay longer). Audio and transcripts never leave this device; Scribby goes online only for model downloads and their integrity checks (huggingface.co) and for update checks (api.github.com). Shown once (again if it changes).</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (retention and network promise, must match what the app really does). %n is live_capture.LIVE_FAILED_RETENTION_HOURS, {minutes} is how often the running app re-checks it (keep both). Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>
            <numerusform>मूल रिकॉर्डिंग ट्रांसक्राइब होते ही हटा दी जाती है; अन्यथा उसे दोबारा कोशिश के लिए तब तक रखा जाता है जब तक आप उसे हटा न दें या रिकॉर्डिंग खत्म होने के %n घंटे बाद तक (जांच केवल तब होती है जब Scribby खुला हो — शुरू होने पर और हर {minutes} मिनट पर — इसलिए वह इससे ज़्यादा समय तक रह सकती है)। ऑडियो और ट्रांसक्रिप्ट इस डिवाइस से बाहर कभी नहीं जाते; Scribby केवल मॉडल डाउनलोड और उनकी अखंडता जांच (huggingface.co) तथा अपडेट की जांच (api.github.com) के लिए ही ऑनलाइन जाता है। यह केवल एक बार दिखाया जाता है (बदलाव होने पर फिर से)।</numerusform>
            <numerusform>मूल रिकॉर्डिंग ट्रांसक्राइब होते ही हटा दी जाती है; अन्यथा उसे दोबारा कोशिश के लिए तब तक रखा जाता है जब तक आप उसे हटा न दें या रिकॉर्डिंग खत्म होने के %n घंटे बाद तक (जांच केवल तब होती है जब Scribby खुला हो — शुरू होने पर और हर {minutes} मिनट पर — इसलिए वह इससे ज़्यादा समय तक रह सकती है)। ऑडियो और ट्रांसक्रिप्ट इस डिवाइस से बाहर कभी नहीं जाते; Scribby केवल मॉडल डाउनलोड और उनकी अखंडता जांच (huggingface.co) तथा अपडेट की जांच (api.github.com) के लिए ही ऑनलाइन जाता है। यह केवल एक बार दिखाया जाता है (बदलाव होने पर फिर से)।</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3631"/>
        <source>Can&apos;t start live transcription</source>
        <extracomment>Title of the message shown when Live can&apos;t start (see the next message).</extracomment>
        <translation>लाइव ट्रांसक्रिप्शन शुरू नहीं हो सका</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3636"/>
        <source>The live transcription model ({model}) isn&apos;t downloaded yet, and Offline mode is on. Turn off Offline mode in Settings → General to download it (~{mb} MB).</source>
        <extracomment>{model} is the live speech-recognition model&apos;s name (&quot;small&quot;), {mb} its download size in megabytes. &quot;Offline mode&quot; and &quot;Settings → General&quot; are UI labels: use the same translation as everywhere else.</extracomment>
        <translation>लाइव ट्रांसक्रिप्शन मॉडल ({model}) अभी डाउनलोड नहीं हुआ है, और ऑफ़लाइन मोड चालू है। इसे डाउनलोड करने (~{mb} MB) के लिए सेटिंग्स → सामान्य में ऑफ़लाइन मोड बंद करें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3701"/>
        <source>Scribby can&apos;t read audio in this microphone&apos;s format.</source>
        <extracomment>Microphone error, fills {message} in &quot;Microphone error: {message}&quot; and &quot;Recording from the microphone failed: {message}&quot;. The audio driver reports a sample format Scribby&apos;s recording library can&apos;t use.</extracomment>
        <translation>Scribby इस माइक्रोफ़ोन के फ़ॉर्मैट में ऑडियो नहीं पढ़ सकता।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3707"/>
        <source>Windows didn&apos;t give a reason</source>
        <extracomment>Microphone error, fills {message} in &quot;Microphone error: {message}&quot; and &quot;Recording from the microphone failed: {message}&quot; when Windows reported the failure without any explanation.</extracomment>
        <translation>Windows ने कोई कारण नहीं बताया</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3717"/>
        <source>Microphone error: {message}</source>
        <translation>माइक्रोफ़ोन त्रुटि: {message}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3721"/>
        <source>Recording from the microphone failed: {message}

Recording has stopped. The audio recorded before the error will be transcribed.</source>
        <translation>माइक्रोफ़ोन से रिकॉर्डिंग विफल रही: {message}

रिकॉर्डिंग रोक दी गई है। त्रुटि से पहले रिकॉर्ड किया गया ऑडियो ट्रांसक्राइब किया जाएगा।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3726"/>
        <source>Recording from the microphone failed: {message}

Recording has stopped. No audio was recorded, so there is nothing to transcribe.</source>
        <translation>माइक्रोफ़ोन से रिकॉर्डिंग विफल रही: {message}

रिकॉर्डिंग रोक दी गई है। कोई ऑडियो रिकॉर्ड नहीं हुआ, इसलिए ट्रांसक्राइब करने के लिए कुछ नहीं है।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3733"/>
        <source>Try another microphone (Windows Settings → System → Sound → Input), or record with another app and open the file with Browse….</source>
        <extracomment>Advice under a microphone error. The arrows are the path in Windows Settings; &quot;Browse…&quot; is the Task tab&apos;s button for choosing a file.</extracomment>
        <translation>कोई दूसरा माइक्रोफ़ोन आज़माएं (Windows सेटिंग्स → सिस्टम → ध्वनि → इनपुट), या किसी दूसरे ऐप से रिकॉर्ड करें और फ़ाइल को “ब्राउज़ करें…” से खोलें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3736"/>
        <source>Microphone error</source>
        <translation>माइक्रोफ़ोन त्रुटि</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3762"/>
        <source>Live transcription stopped</source>
        <extracomment>Title of the warning shown when the live engine ends on its own during a recording (the recording is then stopped too).</extracomment>
        <translation>लाइव ट्रांसक्रिप्शन रुक गया</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3764"/>
        <source>The live transcription engine could not be started, so recording was stopped.</source>
        <translation>लाइव ट्रांसक्रिप्शन इंजन शुरू नहीं हो सका, इसलिए रिकॉर्डिंग रोक दी गई।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3766"/>
        <source>The live transcription engine stopped unexpectedly, so recording was stopped.</source>
        <translation>लाइव ट्रांसक्रिप्शन इंजन अप्रत्याशित रूप से रुक गया, इसलिए रिकॉर्डिंग रोक दी गई।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3830"/>
        <source>Nothing was recorded, so there is nothing to transcribe.</source>
        <translation>कुछ भी रिकॉर्ड नहीं हुआ, इसलिए ट्रांसक्राइब करने के लिए कुछ नहीं है।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3907"/>
        <source>Live recording queued — it will be transcribed after the current run finishes.</source>
        <translation>लाइव रिकॉर्डिंग कतार में जोड़ दी गई — मौजूदा रन पूरा होने के बाद इसे ट्रांसक्राइब किया जाएगा।</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="4044"/>
        <location filename="../task_tab.py" line="5508"/>
        <source>%n more file(s) queued</source>
        <translation>
            <numerusform>%n और फ़ाइल कतार में</numerusform>
            <numerusform>%n और फ़ाइलें कतार में</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4065"/>
        <source>Remove from queue</source>
        <translation>कतार से हटाएं</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3943"/>
        <location filename="../task_tab.py" line="4178"/>
        <source>Stopped. Your live recording is kept in {folder} (deleted automatically after %n hour(s)) — press Start to transcribe it, or ✕ to discard it.</source>
        <translation>
            <numerusform>रोक दिया गया। आपकी लाइव रिकॉर्डिंग {folder} में रखी है (%n घंटे बाद अपने-आप हटा दी जाएगी) — इसे ट्रांसक्राइब करने के लिए शुरू करें दबाएं, या हटाने के लिए ✕ दबाएं।</numerusform>
            <numerusform>रोक दिया गया। आपकी लाइव रिकॉर्डिंग {folder} में रखी है (%n घंटे बाद अपने-आप हटा दी जाएगी) — इसे ट्रांसक्राइब करने के लिए शुरू करें दबाएं, या हटाने के लिए ✕ दबाएं।</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4196"/>
        <source>Choose a folder to save the result in</source>
        <translation>परिणाम सहेजने के लिए एक फ़ोल्डर चुनें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4360"/>
        <source>no VAD</source>
        <extracomment>Task tab chip: Settings -&gt; VAD filter is off. Keep &quot;VAD&quot; as is and keep it short.</extracomment>
        <translation>बिना VAD</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4366"/>
        <source>beam {size}</source>
        <extracomment>Task tab chip: the beam size setting, e.g. &quot;beam 5&quot;. {size} is the number. Keep it short.</extracomment>
        <translation>बीम {size}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4375"/>
        <source>Translate → EN</source>
        <extracomment>Task tab chip: Settings -&gt; &quot;Translate to English&quot; is on. &quot;EN&quot; is the target language code; keep the chip short.</extracomment>
        <translation>अनुवाद → EN</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4379"/>
        <source>Offline</source>
        <extracomment>Task tab chip shown while Settings -&gt; General -&gt; Offline mode is on (no downloads, no network). Keep it one short word.</extracomment>
        <translation>ऑफ़लाइन</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4425"/>
        <source>⛔ Expected load ~{needed} GB exceeds available VRAM ({vram} GB). Pick a lighter model or a cheaper precision.</source>
        <translation>⛔ अनुमानित लोड ~{needed} GB उपलब्ध VRAM ({vram} GB) से अधिक है। हल्का मॉडल या सस्ती precision चुनें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4438"/>
        <source>⚠ Expected load ~{needed} GB is close to the VRAM limit ({vram} GB). Keep other heavy apps closed.</source>
        <translation>⚠ अनुमानित लोड ~{needed} GB, VRAM की सीमा ({vram} GB) के करीं है। दूसरे भारी ऐप्स बंद रखें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4444"/>
        <source>⛔ float16 isn&apos;t supported on CPU — pick int8 (fast) or float32 (slow and very heavy).</source>
        <translation>⛔ CPU पर float16 समर्थित नहीं है — int8 (तेज़) या float32 (धीमा और बहुत भारी) चुनें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4449"/>
        <source>⚠ Model {model} runs very slowly on CPU: an hour of audio can take several hours to process.</source>
        <translation>⚠ मॉडल {model} CPU पर बहुत धीमा चलता है: एक घंटे के ऑडियो को प्रोसेस होने में कई घंटे लग सकते हैं।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4455"/>
        <source>⚠ Expected load ~{needed} GB is large for {ram} GB of RAM — the system may start swapping and hang.</source>
        <translation>⚠ अनुमानित लोड ~{needed} GB, {ram} GB RAM के लिए बड़ा है — सिस्टम स्वैप करना शुरू कर सकता है और हैंग हो सकता है।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4466"/>
        <source>⚠ Beam size {beam} will noticeably slow things down.</source>
        <translation>⚠ बीम साइज़ {beam} प्रोसेसिंग को काफ़ी धीमा कर देगा।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4474"/>
        <source>⛔ Model {model} isn&apos;t downloaded yet, and Offline mode is on — the run will fail. Turn off Offline mode in Settings → General to download it (~{mb} MB).</source>
        <translation>⛔ मॉडल {model} अभी डाउनलोड नहीं हुआ है, और ऑफ़लाइन मोड चालू है — रन विफल हो जाएगा। इसे डाउनलोड करने (~{mb} MB) के लिए सेटिंग्स → सामान्य में ऑफ़लाइन मोड बंद करें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4479"/>
        <source>ℹ Model {model} isn&apos;t downloaded yet — needs ~{mb} MB and an internet connection.</source>
        <translation>ℹ मॉडल {model} अभी डाउनलोड नहीं हुआ है — इसके लिए ~{mb} MB और इंटरनेट कनेक्शन चाहिए।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4502"/>
        <source>⚠ Summary model {model} isn&apos;t downloaded yet, and Offline mode is on — no summary will be made. Turn off Offline mode in Settings → General to download it (~{gb} GB).</source>
        <translation>⚠ सारांश मॉडल {model} अभी डाउनलोड नहीं हुआ है, और ऑफ़लाइन मोड चालू है — कोई सारांश नहीं बनेगा। इसे डाउनलोड करने (~{gb} GB) के लिए सेटिंग्स → सामान्य में ऑफ़लाइन मोड बंद करें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4508"/>
        <source>ℹ Summary model {model} isn&apos;t downloaded yet — the first summary downloads ~{gb} GB and needs an internet connection.</source>
        <translation>ℹ सारांश मॉडल {model} अभी डाउनलोड नहीं हुआ है — पहला सारांश तैयार करते समय ~{gb} GB डाउनलोड होगा और इंटरनेट कनेक्शन चाहिए।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4530"/>
        <source>⛔ No Hugging Face token found — diarization won&apos;t be able to download its model. Set the HF_TOKEN environment variable or sign in with “hf auth login”.</source>
        <translation>⛔ Hugging Face टोकन नहीं मिला — स्पीकर डायराइज़ेशन अपना मॉडल डाउनलोड नहीं कर पाएगा। HF_TOKEN एनवायरनमेंट वेरिएबल सेट करें या “hf auth login” से साइन इन करें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5727"/>
        <source>Elapsed: {time}</source>
        <extracomment>Progress timer. {time} is the elapsed time, H:MM:SS or M:SS (Latin digits).</extracomment>
        <translation>बीता हुआ समय: {time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5731"/>
        <source>Elapsed: {elapsed}   |   Remaining (approx.): {remaining}</source>
        <extracomment>Progress timer with an estimate. {elapsed} and {remaining} are times, H:MM:SS or M:SS (Latin digits); the &quot;|&quot; only separates the two parts.</extracomment>
        <translation>बीता हुआ समय: {elapsed}   |   शेष (लगभग): {remaining}</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="5931"/>
        <source>Stopped (code {code}). Your live recording is kept in {folder} (deleted automatically after %n hour(s)) — press Start to retry, or ✕ to discard it.</source>
        <translation>
            <numerusform>रोक दिया गया (कोड {code})। आपकी लाइव रिकॉर्डिंग {folder} में रखी है (%n घंटे बाद अपने-आप हटा दी जाएगी) — दोबारा कोशिश करने के लिए शुरू करें दबाएं, या हटाने के लिए ✕ दबाएं।</numerusform>
            <numerusform>रोक दिया गया (कोड {code})। आपकी लाइव रिकॉर्डिंग {folder} में रखी है (%n घंटे बाद अपने-आप हटा दी जाएगी) — दोबारा कोशिश करने के लिए शुरू करें दबाएं, या हटाने के लिए ✕ दबाएं।</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4639"/>
        <location filename="../task_tab.py" line="4654"/>
        <location filename="../task_tab.py" line="4662"/>
        <location filename="../task_tab.py" line="4669"/>
        <location filename="../task_tab.py" line="4676"/>
        <source>No transcript available yet — finish a run first.</source>
        <translation>अभी कोई ट्रांसक्रिप्ट उपलब्ध नहीं है — पहले एक रन पूरा करें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4652"/>
        <source>This transcript has no speaker labels — there are no speakers to rename.</source>
        <translation>इस ट्रांसक्रिप्ट में बोलने वालों के लेबल नहीं हैं — नाम बदलने के लिए कोई बोलने वाला नहीं है।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4758"/>
        <location filename="../task_tab.py" line="4795"/>
        <location filename="../task_tab.py" line="4846"/>
        <source>Nothing to export</source>
        <translation>एक्सपोर्ट करने के लिए कुछ नहीं है</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4760"/>
        <location filename="../task_tab.py" line="4797"/>
        <location filename="../task_tab.py" line="4848"/>
        <source>No transcript result available to export — run a transcription first (or check that its _result.json file still exists).</source>
        <translation>एक्सपोर्ट करने के लिए कोई ट्रांसक्रिप्शन परिणाम उपलब्ध नहीं है — पहले एक ट्रांसक्रिप्शन चलाएं (या जांचें कि इसकी _result.json फ़ाइल अभी भी मौजूद है)।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4770"/>
        <source>Couldn&apos;t export DOCX</source>
        <translation>DOCX एक्सपोर्ट नहीं किया जा सका</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4772"/>
        <location filename="../task_tab.py" line="4809"/>
        <source>Export failed while writing to disk: {error}

Check that the destination isn&apos;t open in another program and is writable, then try again.</source>
        <translation>एक्सपोर्ट को डिस्क पर लिखना विफल रहा: {error}

जांचें कि गंतव्य किसी अन्य प्रोग्राम में खुला न हो और लिखने योग्य हो, फिर दोबारा कोशिश करें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4778"/>
        <location filename="../task_tab.py" line="4814"/>
        <location filename="../task_tab.py" line="4871"/>
        <source>Exported {filename}</source>
        <translation>{filename} एक्सपोर्ट किया गया</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4807"/>
        <source>Couldn&apos;t export PDF</source>
        <translation>PDF एक्सपोर्ट नहीं किया जा सका</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4858"/>
        <source>Redacting…</source>
        <translation>रिडैक्ट किया जा रहा है…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4880"/>
        <source>Redaction timed out — nothing exported</source>
        <translation>रिडैक्शन का समय समाप्त — कुछ भी एक्सपोर्ट नहीं हुआ</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4887"/>
        <source>Redaction timed out</source>
        <translation>रिडैक्शन का समय समाप्त</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4899"/>
        <source>Redaction failed — see message</source>
        <translation>रिडैक्शन विफल — संदेश देखें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4901"/>
        <source>Couldn&apos;t export redacted transcript</source>
        <translation>रिडैक्टेड ट्रांसक्रिप्ट एक्सपोर्ट नहीं किया जा सका</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4903"/>
        <source>Export failed: {error}

Check that the destination isn&apos;t open in another program and is writable, then try again.</source>
        <translation>एक्सपोर्ट विफल रहा: {error}

जांचें कि गंतव्य किसी अन्य प्रोग्राम में खुला न हो और लिखने योग्य हो, फिर दोबारा कोशिश करें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5039"/>
        <source>Stopping summary…</source>
        <translation>सारांश रोका जा रहा है…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2921"/>
        <location filename="../task_tab.py" line="6366"/>
        <source>Detect automatically or set the count; 1 = no speaker labels</source>
        <translation>स्वतः पहचानें या संख्या तय करें; 1 = बोलने वालों के लेबल नहीं</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3268"/>
        <source>Couldn&apos;t delete the live recording (it may be in use). Scribby deletes it automatically later.</source>
        <translation>लाइव रिकॉर्डिंग मिटाई नहीं जा सकी (हो सकता है वह उपयोग में हो)। Scribby इसे बाद में अपने-आप मिटा देगा।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3372"/>
        <location filename="../task_tab.py" line="4097"/>
        <source>Live recording discarded</source>
        <translation>लाइव रिकॉर्डिंग हटा दी गई</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3506"/>
        <source>Your live recording was deleted: it was kept for %n hour(s) without being transcribed.</source>
        <translation>
            <numerusform>आपकी लाइव रिकॉर्डिंग मिटा दी गई: वह ट्रांसक्राइब हुए बिना %n घंटे तक रखी रही।</numerusform>
            <numerusform>आपकी लाइव रिकॉर्डिंग मिटा दी गई: वह ट्रांसक्राइब हुए बिना %n घंटे तक रखी रही।</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3538"/>
        <source>Live mode records new audio from your microphone, including the voices of anyone else on the call or in the room -- not just your own. They may not know this is happening, and recording other people without their knowledge or consent may be restricted or illegal where you are (recording-consent laws vary by country and state, and by context -- a casual conversation is often treated differently than a work call). Getting the appropriate consent from everyone being recorded is your responsibility, not something this app verifies for you.</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (recording-consent warning). Translate faithfully and conservatively: do not soften or strengthen any obligation, keep the &quot;may be restricted or illegal&quot; hedge. Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>लाइव मोड आपके माइक्रोफ़ोन से नया ऑडियो रिकॉर्ड करता है, जिसमें कॉल पर या कमरे में मौजूद किसी भी अन्य व्यक्ति की आवाज़ें भी शामिल हैं — सिर्फ़ आपकी अपनी नहीं। हो सकता है उन्हें पता न हो कि ऐसा हो रहा है, और दूसरों को उनकी जानकारी या सहमति के बिना रिकॉर्ड करना आप जहां हैं वहां प्रतिबंधित या गैरकानूनी हो सकता है (रिकॉर्डिंग की सहमति से जुड़े कानून देश और राज्य के अनुसार, और संदर्भ के अनुसार अलग-अलग होते हैं — सामान्य बातचीत को अक्सर काम की कॉल से अलग तरह से देखा जाता है)। रिकॉर्ड किए जा रहे सभी लोगों से उचित सहमति लेना आपकी ज़िम्मेदारी है; यह ऐप आपके लिए इसकी जांच नहीं करता।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4063"/>
        <source>Discard live recording</source>
        <translation>लाइव रिकॉर्डिंग हटाएं</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4491"/>
        <source>ℹ The summary model {old} is no longer included, for licensing reasons. Summaries now use {new}; you can choose another model in Settings → Summarization.</source>
        <translation>ℹ सारांश मॉडल {old} लाइसेंस संबंधी कारणों से अब शामिल नहीं है। सारांश अब {new} का उपयोग करते हैं; आप सेटिंग्स → सारांश तैयार करना में कोई दूसरा मॉडल चुन सकते हैं।</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="4889"/>
        <source>Redaction took longer than %n second(s) and was stopped before finishing, so nothing was exported. This usually means one of the custom PII patterns in Settings → Privacy → &quot;PII masking&quot; is pathologically slow on this transcript&apos;s text — try removing or simplifying the most recently added one and export again.</source>
        <translation>
            <numerusform>रिडैक्शन में %n सेकंड से ज़्यादा समय लगा और इसे पूरा होने से पहले रोक दिया गया, इसलिए कुछ भी एक्सपोर्ट नहीं हुआ। आमतौर पर इसका मतलब है कि सेटिंग्स → निजता → “PII मास्किंग” में आपके कस्टम PII पैटर्न में से कोई एक इस ट्रांसक्रिप्ट के टेक्स्ट पर बेहद धीमा चल रहा है — सबसे हाल में जोड़े गए पैटर्न को हटाकर या सरल बनाकर देखें और फिर से एक्सपोर्ट करें।</numerusform>
            <numerusform>रिडैक्शन में %n सेकंड से ज़्यादा समय लगा और इसे पूरा होने से पहले रोक दिया गया, इसलिए कुछ भी एक्सपोर्ट नहीं हुआ। आमतौर पर इसका मतलब है कि सेटिंग्स → निजता → “PII मास्किंग” में आपके कस्टम PII पैटर्न में से कोई एक इस ट्रांसक्रिप्ट के टेक्स्ट पर बेहद धीमा चल रहा है — सबसे हाल में जोड़े गए पैटर्न को हटाकर या सरल बनाकर देखें और फिर से एक्सपोर्ट करें।</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5023"/>
        <source>Check cancelled. Nothing was started.</source>
        <translation>जांच रद्द की गई। कुछ भी शुरू नहीं हुआ।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5055"/>
        <source>Choose an existing audio or video file</source>
        <translation>कोई मौजूदा ऑडियो या वीडियो फ़ाइल चुनें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5076"/>
        <source>Possible problems</source>
        <translation>संभावित समस्याएं</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5077"/>
        <source>Serious warnings were found:

{warnings}

Run anyway?</source>
        <translation>गंभीर चेतावनियां मिलीं:

{warnings}

फिर भी चलाएं?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3022"/>
        <location filename="../task_tab.py" line="5132"/>
        <location filename="../task_tab.py" line="5194"/>
        <source>Checking access to the speaker model…</source>
        <translation>बोलने वालों की पहचान के मॉडल तक पहुंच जांची जा रही है…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3039"/>
        <location filename="../task_tab.py" line="6386"/>
        <source>Open transcript</source>
        <translation>ट्रांसक्रिप्ट खोलें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3051"/>
        <location filename="../task_tab.py" line="6385"/>
        <source>Open folder</source>
        <translation>फ़ोल्डर खोलें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4409"/>
        <source>⛔ GPU is selected, but no working CUDA was detected — the run will almost certainly fail. Switch Device to CPU in Settings → Recognition.</source>
        <translation>⛔ GPU चुना गया है, लेकिन कोई काम करने वाला CUDA नहीं मिला — रन लगभग निश्चित रूप से विफल होगा। सेटिंग्स → रिकग्निशन में “डिवाइस” को CPU पर स्विच करें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4419"/>
        <source>⛔ {engine} needs ~{needed} GB of video memory, and this graphics card has {vram} GB. Switch Device to CPU in Settings → Recognition.</source>
        <extracomment>{engine} is GigaAM or Parakeet, which have no smaller model to pick, or Whisper when even its smallest does not fit.</extracomment>
        <translation>⛔ {engine} को ~{needed} GB वीडियो मेमोरी चाहिए, जबकि इस ग्राफ़िक्स कार्ड में {vram} GB है। सेटिंग्स → रिकग्निशन में “डिवाइस” को CPU पर स्विच करें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4433"/>
        <source>If the recording has one speaker, set Speakers to “Exact” and 1: without speaker detection it needs ~{needed} GB.</source>
        <extracomment>Added after a &quot;not enough video memory&quot; warning. &quot;Speakers&quot; and &quot;Exact&quot; are the control&apos;s label and option on the Task tab.</extracomment>
        <translation>अगर रिकॉर्डिंग में एक ही बोलने वाला है, तो “बोलने वाले” को “सटीक” = 1 पर सेट करें: बोलने वालों की पहचान के बिना ~{needed} GB चाहिए।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4461"/>
        <source>⚠ Model {model} is weak on Hindi: it makes more mistakes and can skip whole sentences. For Hindi, large-v3 is better.</source>
        <translation>⚠ मॉडल {model} हिन्दी में कमज़ोर है: यह ज़्यादा गलतियां करता है और पूरे वाक्य छोड़ सकता है। हिन्दी के लिए large-v3 बेहतर है।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4596"/>
        <source>■  Stop</source>
        <translation>■  रोकें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5201"/>
        <source>Downloading a model…</source>
        <translation>एक मॉडल डाउनलोड हो रहा है…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5208"/>
        <source>Downloading the speech recognition model (~{gb} GB). This happens only once.</source>
        <translation>स्पीच रिकग्निशन मॉडल डाउनलोड हो रहा है (~{gb} GB)। ऐसा केवल एक बार होता है।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5212"/>
        <source>Downloading the speaker identification model. This happens only once.</source>
        <translation>बोलने वालों की पहचान का मॉडल डाउनलोड हो रहा है। ऐसा केवल एक बार होता है।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5218"/>
        <source>Couldn&apos;t reach the model download server. Check your internet connection and run again.</source>
        <translation>मॉडल डाउनलोड सर्वर से संपर्क नहीं हो सका। अपना इंटरनेट कनेक्शन जांचें और फिर से चलाएं।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5221"/>
        <source>The model download didn&apos;t finish. See the details below.</source>
        <translation>मॉडल का डाउनलोड पूरा नहीं हुआ। विवरण नीचे देखें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5229"/>
        <source>Stopped: the GPU ran out of memory. Switch Device to CPU in Settings → Recognition, or close other GPU-heavy programs. Details are in the log below.</source>
        <extracomment>As the next message, for a run with GigaAM or Parakeet: they have no smaller Model or lighter Precision to choose.</extracomment>
        <translation>रोका गया: GPU की मेमोरी ख़त्म हो गई। सेटिंग्स → रिकग्निशन में “डिवाइस” को CPU पर स्विच करें, या GPU का ज़्यादा इस्तेमाल करने वाले दूसरे प्रोग्राम बंद करें। विवरण नीचे लॉग में है।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5236"/>
        <source>Stopped: the GPU ran out of memory. Choose a smaller Model or a lighter Precision in Settings → Recognition, or close other GPU-heavy programs. Details are in the log below.</source>
        <extracomment>Status line after a transcription failed because the graphics card (GPU) ran out of memory. &quot;Settings → Recognition&quot;, &quot;Model&quot; and &quot;Precision&quot; are the names of that settings page and its controls.</extracomment>
        <translation>रोका गया: GPU की मेमोरी ख़त्म हो गई। सेटिंग्स → रिकग्निशन में छोटा “मॉडल” या हल्की “सटीकता” चुनें, या GPU का ज़्यादा इस्तेमाल करने वाले दूसरे प्रोग्राम बंद करें। विवरण नीचे लॉग में है।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5244"/>
        <source>Stopped: the GPU (CUDA) isn&apos;t working on this computer. Switch Device to CPU in Settings → Recognition, or update the NVIDIA driver. Details are in the log below.</source>
        <extracomment>Status line after a transcription failed because CUDA (the NVIDIA GPU runtime, keep the name) doesn&apos;t work: no GPU, a driver or library error. &quot;Settings → Recognition&quot; and &quot;Device&quot; are the names of that settings page and its control.</extracomment>
        <translation>रोका गया: इस कंप्यूटर पर GPU (CUDA) काम नहीं कर रहा है। सेटिंग्स → रिकग्निशन में “डिवाइस” को CPU पर स्विच करें, या NVIDIA ड्राइवर अपडेट करें। विवरण नीचे लॉग में है।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5314"/>
        <source>Batch paused: speaker identification isn&apos;t set up. Fix it, then press Start.</source>
        <translation>बैच रुका हुआ है: बोलने वालों की पहचान सेट अप नहीं है। इसे ठीक करें, फिर “शुरू करें” दबाएं।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5338"/>
        <source>Not started: speaker identification isn&apos;t ready.</source>
        <extracomment>TaskTab status line after Start with speaker labels failed the Hugging Face access check (no token, invalid token, no access, or Hugging Face unreachable) and the user closed the setup dialog without starting. &quot;isn&apos;t ready&quot; covers all of these causes, not only &quot;not configured&quot;; keep it that general.</extracomment>
        <translation>शुरू नहीं हुआ: बोलने वालों की पहचान तैयार नहीं है।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5401"/>
        <source>Check cancelled, but the pasted token stayed in the Hugging Face token file.</source>
        <extracomment>TaskTab status line, shown after the user closed the speaker setup dialog while a pasted token was being saved and putting the token file back failed. &quot;Hugging Face token file&quot; as elsewhere.</extracomment>
        <translation>जांच रद्द की गई, लेकिन आपका पेस्ट किया हुआ टोकन अब भी Hugging Face टोकन फ़ाइल में है।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5469"/>
        <source>Replace edited transcript?</source>
        <translation>संपादित ट्रांसक्रिप्ट को बदलें?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5471"/>
        <source>A transcript of &quot;{filename}&quot; with renamed speakers already exists in:
{folder}

Running it again replaces that transcript, and the speaker names you entered will be lost. Replace it?</source>
        <translation>“{filename}” का ट्रांसक्रिप्ट, जिसमें बोलने वालों के नाम बदले गए हैं, पहले से यहां मौजूद है:
{folder}

इसे फिर से चलाने पर वह ट्रांसक्रिप्ट बदल जाएगा, और आपके दर्ज किए गए बोलने वालों के नाम खो जाएंगे। क्या आप इसे बदलना चाहते हैं?</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5498"/>
        <source>Starting (loading the model may take a while)…</source>
        <translation>शुरू हो रहा है (मॉडल लोड होने में कुछ समय लग सकता है)…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5508"/>
        <source>last file in this batch</source>
        <translation>इस बैच की आख़िरी फ़ाइल</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5509"/>
        <source>▶ Batch: {filename} — {more}</source>
        <translation>▶ बैच: {filename} — {more}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5577"/>
        <source>No news from the speech engine for {time}. It may still be downloading or loading the model. If this doesn&apos;t change in a few minutes, press Stop and try again.</source>
        <extracomment>Status line, shown (not a dialog) when the speech engine has printed nothing for a while; the run keeps going. {time} is how long, M:SS or H:MM:SS (Latin digits). &quot;Stop&quot; is the Stop button.</extracomment>
        <translation>स्पीच इंजन से {time} से कोई ख़बर नहीं मिली है। हो सकता है कि वह अभी भी मॉडल डाउनलोड या लोड कर रहा हो। अगर कुछ मिनटों में यह नहीं बदलता, तो “रोकें” दबाएं और फिर से कोशिश करें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5649"/>
        <source>Speech recognition</source>
        <translation>स्पीच रिकग्निशन</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5651"/>
        <source>Speaker detection</source>
        <translation>बोलने वालों की पहचान</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5653"/>
        <source>Assembling result</source>
        <translation>परिणाम तैयार किया जा रहा है</translation>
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
        <translation>हो गया</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5852"/>
        <location filename="../task_tab.py" line="6148"/>
        <source>Took: {time}</source>
        <translation>लगा समय: {time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5944"/>
        <source>Stopped.</source>
        <extracomment>Status line after the user pressed Stop during a transcription.</extracomment>
        <translation>रोका गया।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5946"/>
        <source>Stopped by you.</source>
        <extracomment>Log line after the user pressed Stop during a transcription.</extracomment>
        <translation>आपने रोका।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5957"/>
        <source>Stopped with an error (code {code}) — see the log below</source>
        <translation>त्रुटि के साथ रुका (कोड {code}) — नीचे लॉग देखें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5958"/>
        <source>Stopped after: {time}</source>
        <translation>इसके बाद रुका: {time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5982"/>
        <source>Summarizing — starting…</source>
        <translation>सारांश तैयार हो रहा है — शुरू हो रहा है…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6007"/>
        <source>Downloading model</source>
        <translation>मॉडल डाउनलोड हो रहा है</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6009"/>
        <source>Loading model</source>
        <translation>मॉडल लोड हो रहा है</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6011"/>
        <source>Generating summary</source>
        <translation>सारांश तैयार हो रहा है</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6024"/>
        <source>Summarizing — {title}: {percent:.0f}%</source>
        <translation>सारांश तैयार हो रहा है — {title}: {percent:.0f}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6033"/>
        <source>one-time download of ~{gb} GB</source>
        <translation>एक बार का डाउनलोड ~{gb} GB</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6043"/>
        <source>the first summary after Scribby starts can take up to a minute while the graphics card gets ready; later ones are much faster.</source>
        <translation>Scribby शुरू होने के बाद पहला सारांश बनने में एक मिनट तक लग सकता है, क्योंकि तब तक ग्राफ़िक्स कार्ड तैयार हो रहा होता है; बाद वाले काफ़ी तेज़ बनते हैं।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6055"/>
        <source>Done — summary ready</source>
        <translation>हो गया — सारांश तैयार है</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6070"/>
        <source>Done (summary failed — see Details)</source>
        <translation>हो गया (सारांश तैयार करना विफल रहा — “विवरण” देखें)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6087"/>
        <source>Done (summary cancelled)</source>
        <translation>हो गया (सारांश तैयार करना रद्द किया गया)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6154"/>
        <source>Writing the summary… {percent}%</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card while the summary is generated.</extracomment>
        <translation>सारांश तैयार हो रहा है… {percent}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6157"/>
        <source>Summary saved</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card: the summary file is on disk.</extracomment>
        <translation>सारांश सहेजा गया</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6161"/>
        <source>No summary — see Details</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card: the summary failed or was stopped. &quot;Details&quot; is the button below that opens the log.</extracomment>
        <translation>सारांश नहीं है — “विवरण” देखें</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6224"/>
        <source>Ready to start</source>
        <translation>शुरू करने के लिए तैयार</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6226"/>
        <source>No file selected</source>
        <translation>कोई फ़ाइल नहीं चुनी गई</translation>
    </message>
</context>
<context>
    <name>TranscriptWindow</name>
    <message>
        <location filename="../task_tab.py" line="1475"/>
        <source>Transcript</source>
        <translation>ट्रांसक्रिप्ट</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1475"/>
        <source>Summary</source>
        <translation>सारांश</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1477"/>
        <source>Search transcript…</source>
        <translation>ट्रांसक्रिप्ट में खोजें…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1481"/>
        <source>Transcript not available — couldn&apos;t find or read the transcript output files (_result.json or .srt). Check the Log panel for details.</source>
        <extracomment>Shown instead of the transcript when it could not be loaded. &quot;_result.json&quot; and &quot;.srt&quot; are file names/extensions, keep them as is.</extracomment>
        <translation>ट्रांसक्रिप्ट उपलब्ध नहीं है — ट्रांसक्रिप्ट की आउटपुट फ़ाइलें (_result.json या .srt) नहीं मिलीं या पढ़ी नहीं जा सकीं। विवरण के लिए लॉग पैनल देखें।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1483"/>
        <source>No lines match your search.</source>
        <translation>आपकी खोज से कोई पंक्ति मेल नहीं खाती।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1492"/>
        <source>Scribby — Transcript — {title_hint}</source>
        <extracomment>Window title. {title_hint} is the transcript&apos;s output file name (e.g. &quot;meeting_transcript_speakers.txt&quot;); keep it verbatim.</extracomment>
        <translation>Scribby — ट्रांसक्रिप्ट — {title_hint}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1494"/>
        <source>Scribby — Transcript</source>
        <translation>Scribby — ट्रांसक्रिप्ट</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1500"/>
        <source>All</source>
        <extracomment>Speaker filter chip that shows the lines of every speaker (the other chips are the speaker codes S1, S2, ...).</extracomment>
        <translation>सभी</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1581"/>
        <source>Summary wasn&apos;t enabled for this run. Turn on &quot;{setting}&quot; in Settings, then run the transcription again.</source>
        <extracomment>{setting} is the name of the &quot;Generate summary&quot; switch in Settings, inserted already translated; keep the quotes around it (use your language&apos;s quotation marks).</extracomment>
        <translation>इस रन के लिए सारांश चालू नहीं था। सेटिंग्स में “{setting}” चालू करें, फिर ट्रांसक्रिप्शन दोबारा चलाएं।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1588"/>
        <source>Generating summary… {percent}%

This can take a while the first time (downloading and loading the model).</source>
        <extracomment>{percent} is a whole number 0-100 (Latin digits). The &quot;%&quot; sign is part of this text: place and space it as your language writes percentages.</extracomment>
        <translation>सारांश तैयार किया जा रहा है… {percent}%

पहली बार इसमें कुछ समय लग सकता है (मॉडल को डाउनलोड और लोड करना होता है)।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1595"/>
        <source>(empty summary)</source>
        <translation>(खाली सारांश)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1599"/>
        <source>Summary failed: {error}</source>
        <extracomment>{error} is the reason, already translated (an error text from the system or a library inside it stays English); keep it as is.</extracomment>
        <translation>सारांश तैयार नहीं किया जा सका: {error}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1602"/>
        <source>Summary generation was cancelled.</source>
        <translation>सारांश तैयार करना रद्द कर दिया गया।</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1604"/>
        <source>The summary will be generated after transcription finishes.</source>
        <translation>ट्रांसक्रिप्शन पूरा होने के बाद सारांश तैयार किया जाएगा।</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="1741"/>
        <source>Showing {shown} of %n line(s)</source>
        <extracomment>Line counter above the transcript. %n is the TOTAL number of lines and picks the plural form (e.g. ru &quot;из %n строки/строк&quot;); {shown} is how many of them match the current search/speaker filter (0 to %n).</extracomment>
        <translation>
            <numerusform>दिखाई गई पंक्तियां: {shown} / %n</numerusform>
            <numerusform>दिखाई गई पंक्तियां: {shown} / %n</numerusform>
        </translation>
    </message>
</context>
<context>
    <name>UpdateNoticeBar</name>
    <message>
        <location filename="../main.py" line="337"/>
        <source>Scribby {version} is available.</source>
        <extracomment>Notice bar at the top of the main window after the weekly check. {version} is the new version, digits and dots like 0.2.0.</extracomment>
        <translation>Scribby {version} उपलब्ध है।</translation>
    </message>
    <message>
        <location filename="../main.py" line="341"/>
        <source>Open release page</source>
        <extracomment>Notice bar button: opens the Scribby releases page on GitHub.</extracomment>
        <translation>रिलीज़ पेज खोलें</translation>
    </message>
    <message>
        <location filename="../main.py" line="344"/>
        <source>Close</source>
        <extracomment>Notice bar button: hides the notice (it returns after the next weekly check).</extracomment>
        <translation>बंद करें</translation>
    </message>
    <message>
        <location filename="../main.py" line="346"/>
        <source>Close the update notice</source>
        <extracomment>Screen-reader name of the notice bar&apos;s &quot;Close&quot; button.</extracomment>
        <translation>अपडेट सूचना बंद करें</translation>
    </message>
</context>
<context>
    <name>_ScrollableModalDialog</name>
    <message>
        <location filename="../main.py" line="170"/>
        <location filename="../main.py" line="182"/>
        <source>Done</source>
        <translation>हो गया</translation>
    </message>
</context>
</TS>
