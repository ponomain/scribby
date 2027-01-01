<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="zh_CN" sourcelanguage="en">
<context>
    <name>DoneCard</name>
    <message>
        <location filename="../done_card.py" line="94"/>
        <source>The transcript is empty</source>
        <extracomment>Title of the result card: the run succeeded, but no speech was found, so the transcript has no text.</extracomment>
        <translation>转录文本为空</translation>
    </message>
    <message>
        <location filename="../done_card.py" line="130"/>
        <source>Details</source>
        <translation>详细信息</translation>
    </message>
    <message>
        <location filename="../done_card.py" line="97"/>
        <source>Transcript ready</source>
        <extracomment>Title of the card shown after a transcription finished successfully.</extracomment>
        <translation>转录文本已就绪</translation>
    </message>
</context>
<context>
    <name>DropZone</name>
    <message>
        <location filename="../task_tab.py" line="230"/>
        <source>mono</source>
        <extracomment>Drop zone subtitle: a one-channel audio file.</extracomment>
        <translation>单声道</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="233"/>
        <source>stereo</source>
        <extracomment>Drop zone subtitle: a two-channel audio file.</extracomment>
        <translation>立体声</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="237"/>
        <source>{count}ch</source>
        <extracomment>Drop zone subtitle: the channel count of an audio file with neither one nor two channels, abbreviated (&quot;6ch&quot;). {count} is the number.</extracomment>
        <translation>{count}声道</translation>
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
        <translation>将音频或视频文件拖到此处</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="945"/>
        <location filename="../task_tab.py" line="1151"/>
        <source>wav, mp3, m4a, flac, mp4, mkv — or choose manually</source>
        <translation>wav、mp3、m4a、flac、mp4、mkv — 或手动选择</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="964"/>
        <location filename="../task_tab.py" line="1085"/>
        <source>Browse…</source>
        <translation>浏览…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1008"/>
        <source>Discard live recording</source>
        <translation>删除实时录音</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1010"/>
        <source>Clear selection</source>
        <translation>清除选择</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1129"/>
        <source>Unsupported format — audio or video only</source>
        <translation>不支持的格式 — 仅限音频或视频</translation>
    </message>
</context>
<context>
    <name>Glossaries</name>
    <message>
        <location filename="../glossaries.py" line="152"/>
        <location filename="../glossaries.py" line="169"/>
        <source>Name and terms can&apos;t be empty.</source>
        <extracomment>Shown in the terminology-preset edit dialog when Save is pressed with an empty name or an empty terms box.</extracomment>
        <translation>名称和术语不能为空。</translation>
    </message>
    <message>
        <location filename="../glossaries.py" line="156"/>
        <location filename="../glossaries.py" line="178"/>
        <source>A preset named &quot;{name}&quot; already exists.</source>
        <extracomment>Terminology-preset edit dialog. {name} is the preset name the user typed.</extracomment>
        <translation>已存在名为“{name}”的预设。</translation>
    </message>
    <message>
        <location filename="../glossaries.py" line="173"/>
        <source>Preset &quot;{preset_id}&quot; no longer exists.</source>
        <extracomment>Terminology-preset edit dialog: the preset was deleted (e.g. in another Scribby window) while it was being edited. {preset_id} is its file id.</extracomment>
        <translation>预设“{preset_id}”已不存在。</translation>
    </message>
</context>
<context>
    <name>GlossaryEditDialog</name>
    <message>
        <location filename="../settings_tab.py" line="449"/>
        <source>Edit terminology preset</source>
        <translation>编辑术语预设</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="449"/>
        <source>New terminology preset</source>
        <translation>新建术语预设</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="459"/>
        <source>Name</source>
        <translation>名称</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="466"/>
        <source>Terms</source>
        <translation>术语</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="469"/>
        <source>Get prompt</source>
        <translation>获取提示词</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="474"/>
        <source>Scribby recognizes names, titles and specialized words better when it knows them in advance. Click &quot;Get prompt&quot;, paste it into any chatbot (ChatGPT, Claude, Gemini and so on), copy the list of terms it returns and paste it into the Terms field. Scribby itself sends nothing anywhere. Don&apos;t put personal data in the list.</source>
        <translation>如果事先知道人名、名称和专业词汇，Scribby 能更准确地识别它们。点击“获取提示词”，将提示词粘贴到任意聊天机器人（ChatGPT、Claude、Gemini 等）中，复制它返回的术语列表，再粘贴到“术语”字段中。Scribby 本身不会向任何地方发送任何内容。请勿在列表中填写个人信息。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="478"/>
        <source>Help</source>
        <translation>帮助</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="490"/>
        <source>Prompt copied. Paste it into any chatbot.</source>
        <translation>提示词已复制。请将其粘贴到任意聊天机器人中。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="505"/>
        <source>Cancel</source>
        <translation>取消</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="509"/>
        <source>Save</source>
        <translation>保存</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="535"/>
        <source>I use a speech-to-text app. Give me a list of terms that are likely to be spoken in recordings on this topic: {name}. Include names, product and company names, abbreviations and specialized words that a speech recognizer could get wrong. Rules: one line, terms separated by commas, no explanations, no numbering; at most 50 terms, most important last; write each term the way it should appear in the transcript (keep English terms in English). If the topic is broader than the title, I will add a few words below.</source>
        <extracomment>Copied to the clipboard by &quot;Get prompt&quot; for the user to paste into a chatbot. {name} is the preset name; keep it as is. Whisper keeps the END of a long term list, so &quot;most important last&quot; must stay last.</extracomment>
        <translation>我在使用一款语音转文字应用。请给我一份术语列表，列出在以下主题的录音中可能会说到的术语：{name}。请包括人名、产品和公司名称、缩写，以及语音识别可能识别错误的专业词汇。要求：只写一行，术语之间用英文逗号（,）分隔，不要解释，不要编号；最多 50 个术语，最重要的放在最后；每个术语按它在转录文本中应有的写法书写（英文术语保留英文）。如果主题比标题更宽泛，我会在下面补充几句话。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="551"/>
        <source>Enter a name first: the chatbot uses it to understand the topic.</source>
        <translation>请先输入名称：聊天机器人会根据名称理解主题。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="561"/>
        <source>Terms: about {n}. Fits.</source>
        <extracomment>Under the Terms box. {n} is the number of terms typed.</extracomment>
        <translation>术语：约 {n} 个。长度合适。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="565"/>
        <source>Terms: about {n}. Too long: Whisper only uses the last ~224 tokens, the rest will be dropped.</source>
        <extracomment>Under the Terms box; saving still works. {n} is the number of terms typed.</extracomment>
        <translation>术语：约 {n} 个。过长：Whisper 只使用最后约 224 个 token，其余部分将被丢弃。</translation>
    </message>
</context>
<context>
    <name>HfAccessDialog</name>
    <message>
        <location filename="../hf_access_dialog.py" line="447"/>
        <source>Set up speaker identification</source>
        <translation>设置说话人识别</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="448"/>
        <source>What to do</source>
        <translation>需要做什么</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="449"/>
        <source>About the models</source>
        <translation>关于模型</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="451"/>
        <source>Create a free Hugging Face account</source>
        <translation>创建免费的 Hugging Face 账户</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="452"/>
        <source>Accept the model&apos;s conditions</source>
        <translation>接受模型的条件</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="453"/>
        <source>Create a Read token</source>
        <translation>创建 Read 类型的令牌</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="454"/>
        <source>Make the token available to Scribby</source>
        <translation>让 Scribby 能使用该令牌</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="457"/>
        <source>Skip this if you already have one.</source>
        <translation>如果你已有账户，请跳过此步。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="458"/>
        <source>Open the model page while signed in and fill in the form. It asks for some details about you and how you plan to use the model; read it before you submit. Only you can accept it: Scribby can&apos;t do it for you.</source>
        <translation>在已登录状态下打开模型页面并填写表单。表单会询问一些关于你以及你打算如何使用该模型的信息；提交前请先阅读。只有你本人才能接受：Scribby 无法代你完成。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="462"/>
        <source>On the tokens page choose New token, set its type to Read, give it any name and create it. Copy it when it is shown: Hugging Face shows it only once.</source>
        <extracomment>&quot;New token&quot; and &quot;Read&quot; are the labels on the Hugging Face tokens page. Do not translate &quot;Read&quot;.</extracomment>
        <translation>在令牌页面选择“New token”，将类型设为 Read，随意命名并创建。令牌显示时请立即复制：Hugging Face 只会显示一次。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="464"/>
        <source>Pick one of the options below.</source>
        <translation>请从下面的选项中选择一种。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="467"/>
        <source>Open the sign-up page</source>
        <translation>打开注册页面</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="468"/>
        <source>Open the model page</source>
        <translation>打开模型页面</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="469"/>
        <source>Open the tokens page</source>
        <translation>打开令牌页面</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="480"/>
        <source>Option A (recommended): paste it here</source>
        <translation>选项 A（推荐）：粘贴到这里</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="483"/>
        <source>Paste the token into the field and press Save and check. Scribby first checks it with Hugging Face, then saves it in the Hugging Face token file, the same file “hf auth login” writes. It isn&apos;t stored anywhere else and is never shown.</source>
        <extracomment>“hf auth login” is a command name. Do not translate it.</extracomment>
        <translation>将令牌粘贴到输入框中，然后点击“保存并检查”。Scribby 会先向 Hugging Face 检查它，然后将其保存到 Hugging Face 令牌文件中，也就是“hf auth login”写入的同一个文件。它不会存储在其他任何地方，也永远不会显示。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="486"/>
        <location filename="../hf_access_dialog.py" line="487"/>
        <source>Hugging Face token</source>
        <translation>Hugging Face 令牌</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="488"/>
        <source>Save and check</source>
        <translation>保存并检查</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="491"/>
        <source>A Hugging Face token file already exists on this PC. Replace the token in it with the one you pasted?</source>
        <translation>此电脑上已有 Hugging Face 令牌文件。要用你粘贴的令牌替换其中的令牌吗？</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="493"/>
        <source>Replace it</source>
        <translation>替换</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="495"/>
        <source>Keep the existing token</source>
        <translation>保留现有令牌</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="498"/>
        <source>Option B: sign in from PowerShell</source>
        <translation>选项 B：通过 PowerShell 登录</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="502"/>
        <source>Open PowerShell, paste the command below and press Enter. When it asks for the token, paste it and press Enter; nothing is shown while you paste. If it asks about git credentials, answer n. Never type the token into the command itself.</source>
        <extracomment>“n” is the answer the hf command expects. Do not translate it.</extracomment>
        <translation>打开 PowerShell，粘贴下面的命令并按 Enter 键。当它要求输入令牌时，粘贴令牌并按 Enter 键；粘贴时不会显示任何内容。如果它询问 git 凭据（git credentials），请回答 n。切勿把令牌直接写进命令本身。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="508"/>
        <source>Sign in with the “hf auth login” command of Scribby&apos;s engine environment, as described in the README. Never type the token into the command itself.</source>
        <extracomment>“hf auth login” is a command name. Do not translate it.</extracomment>
        <translation>使用 Scribby 引擎环境中的“hf auth login”命令登录，具体见 README。切勿把令牌直接写进命令本身。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="510"/>
        <location filename="../hf_access_dialog.py" line="511"/>
        <source>Copy command</source>
        <translation>复制命令</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="513"/>
        <source>Command copied</source>
        <translation>命令已复制</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="515"/>
        <source>Option C: an environment variable</source>
        <translation>选项 C：环境变量</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="518"/>
        <source>Press Start, type “Edit environment variables for your account”, open it, choose New under User variables, enter HF_TOKEN as the name and paste the token as the value. Then close and reopen Scribby: a running program doesn&apos;t see new variables.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it. The quoted text is the Windows Start-menu search entry.</extracomment>
        <translation>点击“开始”，输入“编辑账户的环境变量”并打开，在“用户变量”下选择“新建”，名称填写 HF_TOKEN，值粘贴令牌。然后关闭并重新打开 Scribby：正在运行的程序看不到新变量。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="524"/>
        <source>Speaker identification uses pyannote&apos;s speaker-diarization-community-1 model, released by pyannote under the CC-BY-4.0 licence. Hugging Face lists it as “gated”: you accept its conditions with your own account and Scribby downloads it from Hugging Face to your PC. Scribby doesn&apos;t include or redistribute it.</source>
        <extracomment>Model, licence and format names (pyannote, speaker-diarization-community-1, CC-BY-4.0) stay as they are.</extracomment>
        <translation>说话人识别使用 pyannote 的 speaker-diarization-community-1 模型，该模型由 pyannote 以 CC-BY-4.0 许可证发布。Hugging Face 将其标为“gated”（受限访问）：你需要用自己的账户接受其条件，Scribby 会从 Hugging Face 将其下载到你的电脑。Scribby 不包含也不再分发该模型。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="530"/>
        <source>Speech recognition uses Whisper models (MIT licence) in the faster-whisper format, or GigaAM (MIT licence) or Parakeet (CC-BY-4.0 licence) if you choose them in Settings. The optional summaries use Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct or Vikhr-Qwen-2.5-1.5B-Instruct model files (Apache-2.0 licence). These download without any token.</source>
        <extracomment>Model, licence and format names (Whisper, MIT, faster-whisper, GigaAM, Parakeet, CC-BY-4.0, Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct, Vikhr-Qwen-2.5-1.5B-Instruct, Apache-2.0) stay as they are.</extracomment>
        <translation>语音识别使用 faster-whisper 格式的 Whisper 模型（MIT 许可证）；如果在设置中选择，则使用 GigaAM（MIT 许可证）或 Parakeet（CC-BY-4.0 许可证）。可选的摘要功能使用 Qwen3.5-9B、Qwen3.5-4B、Qwen2.5-7B-Instruct 或 Vikhr-Qwen-2.5-1.5B-Instruct 模型文件（Apache-2.0 许可证）。这些模型无需任何令牌即可下载。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="535"/>
        <source>Your audio and transcripts stay on this PC. The only thing Scribby sends to Hugging Face for this setup is your token: when you press Check my setup or Save and check, when you press Start on a run that identifies speakers while the model isn&apos;t downloaded yet, and when a run downloads the gated model.</source>
        <translation>你的音频和转录文本都保留在此电脑上。在此设置中，Scribby 发送给 Hugging Face 的唯一内容是你的令牌：在你点击“检查我的设置”或“保存并检查”时；在模型尚未下载、而你对一次需要识别说话人的运行点击“开始”时；以及某次运行下载该受限模型时。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="540"/>
        <source>Checking contacts huggingface.co and sends your token to Hugging Face only. No audio and no file names are sent.</source>
        <translation>检查会连接 huggingface.co，且只把你的令牌发送给 Hugging Face。不会发送任何音频或文件名。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="542"/>
        <source>Transcribe without speaker labels</source>
        <translation>不标注说话人直接转录</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="544"/>
        <source>Runs this file once without identifying speakers, the same as setting Speakers to Exact = 1. Your Speakers setting isn&apos;t changed.</source>
        <translation>对此文件进行一次不识别说话人的处理，效果等同于将“说话人”设为“精确”= 1。你的“说话人”设置不会更改。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="548"/>
        <source>Try anyway</source>
        <translation>仍然尝试</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="550"/>
        <source>Close</source>
        <translation>关闭</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="552"/>
        <source>Checking with Hugging Face</source>
        <translation>正在向 Hugging Face 检查</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="557"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <location filename="../hf_access_dialog.py" line="769"/>
        <source>Done</source>
        <translation>已完成</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="562"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <source>To do</source>
        <translation>待完成</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="563"/>
        <location filename="../hf_access_dialog.py" line="566"/>
        <source>Not checked</source>
        <translation>未检查</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="575"/>
        <source>Offline mode is on</source>
        <translation>离线模式已开启</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="576"/>
        <source>Scribby can&apos;t check your access while Offline mode is on. Turn it off in Settings → General to check.</source>
        <translation>离线模式开启时，Scribby 无法检查你的访问权限。请在设置 → 常规中将其关闭，然后再检查。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="579"/>
        <source>Checking with Hugging Face…</source>
        <translation>正在向 Hugging Face 检查…</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="579"/>
        <source>This takes a few seconds.</source>
        <translation>这需要几秒钟。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="583"/>
        <source>Speaker identification uses a model that Hugging Face gives only to signed-in users who accepted its conditions. Scribby looked for a token in the HF_TOKEN environment variable and in the Hugging Face token file, and found neither. It takes about five minutes and is free.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>说话人识别使用的模型，Hugging Face 只提供给已登录并接受其条件的用户。Scribby 在环境变量 HF_TOKEN 和 Hugging Face 令牌文件中查找令牌，但两处都没有找到。整个过程约需五分钟，且免费。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="589"/>
        <location filename="../hf_access_dialog.py" line="603"/>
        <source>What you pasted doesn&apos;t look like a Hugging Face token, so nothing was sent or saved. Copy it again from the tokens page.</source>
        <translation>你粘贴的内容看起来不像 Hugging Face 令牌，因此没有发送或保存任何内容。请从令牌页面重新复制。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="592"/>
        <source>Nothing was started and no audio was processed.</source>
        <translation>没有启动任何操作，也没有处理任何音频。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="593"/>
        <source>No Hugging Face token found</source>
        <translation>未找到 Hugging Face 令牌</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="596"/>
        <source>It is in the HF_TOKEN environment variable. Scribby hasn&apos;t checked it with Hugging Face yet.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>令牌位于环境变量 HF_TOKEN 中。Scribby 尚未向 Hugging Face 检查它。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="598"/>
        <source>It is in the Hugging Face token file. Scribby hasn&apos;t checked it with Hugging Face yet.</source>
        <translation>令牌位于 Hugging Face 令牌文件中。Scribby 尚未向 Hugging Face 检查它。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="605"/>
        <source>A token was found</source>
        <translation>已找到令牌</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="609"/>
        <source>Hugging Face rejected the token you pasted, so it wasn&apos;t saved. It may be mistyped, expired or deleted, or it may not be a Read token.</source>
        <translation>Hugging Face 拒绝了你粘贴的令牌，因此未保存。令牌可能输错、已过期或已被删除，也可能不是 Read 类型的令牌。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="614"/>
        <source>The token in the HF_TOKEN environment variable was rejected. It may be mistyped, expired or deleted, or it may not be a Read token. This variable takes priority over the Hugging Face token file.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>环境变量 HF_TOKEN 中的令牌被拒绝。令牌可能输错、已过期或已被删除，也可能不是 Read 类型的令牌。此变量优先于 Hugging Face 令牌文件。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="619"/>
        <source>The token in the Hugging Face token file was rejected. It may be mistyped, expired or deleted, or it may not be a Read token.</source>
        <translation>Hugging Face 令牌文件中的令牌被拒绝。令牌可能输错、已过期或已被删除，也可能不是 Read 类型的令牌。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="621"/>
        <source>Hugging Face didn&apos;t accept the token</source>
        <translation>Hugging Face 未接受该令牌</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="624"/>
        <source>Your token works, but its Hugging Face account hasn&apos;t accepted the conditions for the speaker model yet. Accept them on the model page while signed in to that same account, then check again. A fine-grained token must also be allowed to read gated repositories.</source>
        <translation>你的令牌有效，但其 Hugging Face 账户尚未接受说话人模型的条件。请在登录同一账户的状态下，在模型页面接受条件，然后重新检查。细粒度令牌（fine-grained）还必须获得读取受限（gated）仓库的权限。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="628"/>
        <source>One step left: accept the model&apos;s conditions</source>
        <translation>还差一步：接受模型的条件</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="630"/>
        <source>Scribby couldn&apos;t check your access, but the speaker model is already on this PC, so a run may still work.</source>
        <translation>Scribby 无法检查你的访问权限，但说话人模型已在此电脑上，因此运行仍可能成功。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="632"/>
        <source>Scribby couldn&apos;t check your access. Check your internet connection and try again. The first speaker-identification run needs the internet to download the model.</source>
        <translation>Scribby 无法检查你的访问权限。请检查网络连接后重试。首次进行说话人识别的运行需要联网下载模型。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="635"/>
        <source>Couldn&apos;t reach Hugging Face</source>
        <translation>无法连接 Hugging Face</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="639"/>
        <source>Hugging Face answered with an unexpected error (code {code}). Try again in a few minutes.</source>
        <extracomment>{code} is an HTTP status number, e.g. 429 or 503.</extracomment>
        <translation>Hugging Face 返回了意外错误（代码 {code}）。请几分钟后重试。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="642"/>
        <source>Hugging Face answered with an unexpected error. Try again in a few minutes.</source>
        <translation>Hugging Face 返回了意外错误。请几分钟后重试。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="643"/>
        <source>Hugging Face returned an error</source>
        <translation>Hugging Face 返回了错误</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="648"/>
        <source>Hugging Face refused the token you pasted (code 403), so it wasn&apos;t saved. A fine-grained token may not be allowed to read gated repositories: allow that in the token&apos;s settings, or use a Read token, then paste it again.</source>
        <translation>Hugging Face 拒绝了你粘贴的令牌（代码 403），因此未保存。细粒度令牌（fine-grained）可能没有读取受限（gated）仓库的权限：请在令牌设置中允许此权限，或使用 Read 类型的令牌，然后重新粘贴。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="653"/>
        <source>Hugging Face refused the request (code 403). A fine-grained token may not be allowed to read gated repositories: allow that in the token&apos;s settings, or use a Read token, then check again.</source>
        <translation>Hugging Face 拒绝了该请求（代码 403）。细粒度令牌（fine-grained）可能没有读取受限（gated）仓库的权限：请在令牌设置中允许此权限，或使用 Read 类型的令牌，然后重新检查。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="656"/>
        <source>This token can&apos;t read the speaker model</source>
        <translation>此令牌无法读取说话人模型</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="659"/>
        <source>Your token works and its account can download the speaker model. Checked just now with Hugging Face.</source>
        <translation>你的令牌有效，其账户可以下载说话人模型。刚刚已向 Hugging Face 检查。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="662"/>
        <source>Your token works and its account was able to download the speaker model when Scribby last checked.</source>
        <translation>你的令牌有效，在 Scribby 上次检查时，其账户能够下载说话人模型。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="667"/>
        <source>The token you pasted works</source>
        <translation>你粘贴的令牌有效</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="668"/>
        <source>Speaker identification is ready</source>
        <translation>说话人识别已就绪</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="674"/>
        <source>The token was saved in the Hugging Face token file.</source>
        <translation>令牌已保存到 Hugging Face 令牌文件中。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="678"/>
        <source>The HF_TOKEN environment variable is also set and takes priority over the file, so Scribby keeps using the variable&apos;s token.</source>
        <extracomment>HF_TOKEN is a variable name. Do not translate it.</extracomment>
        <translation>环境变量 HF_TOKEN 也已设置，且优先于该文件，因此 Scribby 会继续使用该变量中的令牌。</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="682"/>
        <source>Hugging Face accepted the token, but Scribby couldn&apos;t save it. Try again, or use option B or C.</source>
        <translation>Hugging Face 已接受该令牌，但 Scribby 无法保存它。请重试，或使用选项 B 或 C。</translation>
    </message>
    <message numerus="yes">
        <location filename="../hf_access_dialog.py" line="690"/>
        <source>Your recording was saved and is kept for %n hour(s), so you can start the transcription as soon as this is set up.</source>
        <extracomment>%n is live_capture.LIVE_FAILED_RETENTION_HOURS.</extracomment>
        <translation>
            <numerusform>你的录音已保存，将保留 %n 小时，因此设置完成后即可开始转录。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="756"/>
        <source>Step {n} of {total}, {title}, {state}</source>
        <extracomment>{n} is the step number, {total} the number of steps, {title} the step title, {state} Done/To do/Not checked.</extracomment>
        <translation>第 {n} 步，共 {total} 步，{title}，{state}</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="767"/>
        <source>Checking…</source>
        <translation>正在检查…</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="769"/>
        <source>Start transcription</source>
        <translation>开始转录</translation>
    </message>
    <message>
        <location filename="../hf_access_dialog.py" line="771"/>
        <source>Check my setup</source>
        <translation>检查我的设置</translation>
    </message>
</context>
<context>
    <name>Languages</name>
    <message>
        <location filename="../params.py" line="66"/>
        <source>Auto-detect</source>
        <translation>自动检测</translation>
    </message>
    <message>
        <location filename="../params.py" line="67"/>
        <source>Afrikaans</source>
        <translation>南非荷兰语</translation>
    </message>
    <message>
        <location filename="../params.py" line="68"/>
        <source>Amharic</source>
        <translation>阿姆哈拉语</translation>
    </message>
    <message>
        <location filename="../params.py" line="69"/>
        <source>Arabic</source>
        <translation>阿拉伯语</translation>
    </message>
    <message>
        <location filename="../params.py" line="70"/>
        <source>Assamese</source>
        <translation>阿萨姆语</translation>
    </message>
    <message>
        <location filename="../params.py" line="71"/>
        <source>Azerbaijani</source>
        <translation>阿塞拜疆语</translation>
    </message>
    <message>
        <location filename="../params.py" line="72"/>
        <source>Bashkir</source>
        <translation>巴什基尔语</translation>
    </message>
    <message>
        <location filename="../params.py" line="73"/>
        <source>Belarusian</source>
        <translation>白俄罗斯语</translation>
    </message>
    <message>
        <location filename="../params.py" line="74"/>
        <source>Bulgarian</source>
        <translation>保加利亚语</translation>
    </message>
    <message>
        <location filename="../params.py" line="75"/>
        <source>Bengali</source>
        <translation>孟加拉语</translation>
    </message>
    <message>
        <location filename="../params.py" line="76"/>
        <source>Tibetan</source>
        <translation>藏语</translation>
    </message>
    <message>
        <location filename="../params.py" line="77"/>
        <source>Breton</source>
        <translation>布列塔尼语</translation>
    </message>
    <message>
        <location filename="../params.py" line="78"/>
        <source>Bosnian</source>
        <translation>波斯尼亚语</translation>
    </message>
    <message>
        <location filename="../params.py" line="79"/>
        <source>Catalan</source>
        <translation>加泰罗尼亚语</translation>
    </message>
    <message>
        <location filename="../params.py" line="80"/>
        <source>Czech</source>
        <translation>捷克语</translation>
    </message>
    <message>
        <location filename="../params.py" line="81"/>
        <source>Welsh</source>
        <translation>威尔士语</translation>
    </message>
    <message>
        <location filename="../params.py" line="82"/>
        <source>Danish</source>
        <translation>丹麦语</translation>
    </message>
    <message>
        <location filename="../params.py" line="83"/>
        <source>German</source>
        <translation>德语</translation>
    </message>
    <message>
        <location filename="../params.py" line="84"/>
        <source>Greek</source>
        <translation>希腊语</translation>
    </message>
    <message>
        <location filename="../params.py" line="85"/>
        <source>English</source>
        <translation>英语</translation>
    </message>
    <message>
        <location filename="../params.py" line="86"/>
        <source>Spanish</source>
        <translation>西班牙语</translation>
    </message>
    <message>
        <location filename="../params.py" line="87"/>
        <source>Estonian</source>
        <translation>爱沙尼亚语</translation>
    </message>
    <message>
        <location filename="../params.py" line="88"/>
        <source>Basque</source>
        <translation>巴斯克语</translation>
    </message>
    <message>
        <location filename="../params.py" line="89"/>
        <source>Persian</source>
        <translation>波斯语</translation>
    </message>
    <message>
        <location filename="../params.py" line="90"/>
        <source>Finnish</source>
        <translation>芬兰语</translation>
    </message>
    <message>
        <location filename="../params.py" line="91"/>
        <source>Faroese</source>
        <translation>法罗语</translation>
    </message>
    <message>
        <location filename="../params.py" line="92"/>
        <source>French</source>
        <translation>法语</translation>
    </message>
    <message>
        <location filename="../params.py" line="93"/>
        <source>Galician</source>
        <translation>加利西亚语</translation>
    </message>
    <message>
        <location filename="../params.py" line="94"/>
        <source>Gujarati</source>
        <translation>古吉拉特语</translation>
    </message>
    <message>
        <location filename="../params.py" line="95"/>
        <source>Hausa</source>
        <translation>豪萨语</translation>
    </message>
    <message>
        <location filename="../params.py" line="96"/>
        <source>Hawaiian</source>
        <translation>夏威夷语</translation>
    </message>
    <message>
        <location filename="../params.py" line="97"/>
        <source>Hebrew</source>
        <translation>希伯来语</translation>
    </message>
    <message>
        <location filename="../params.py" line="98"/>
        <source>Hindi</source>
        <translation>印地语</translation>
    </message>
    <message>
        <location filename="../params.py" line="99"/>
        <source>Croatian</source>
        <translation>克罗地亚语</translation>
    </message>
    <message>
        <location filename="../params.py" line="100"/>
        <source>Haitian Creole</source>
        <translation>海地克里奥尔语</translation>
    </message>
    <message>
        <location filename="../params.py" line="101"/>
        <source>Hungarian</source>
        <translation>匈牙利语</translation>
    </message>
    <message>
        <location filename="../params.py" line="102"/>
        <source>Armenian</source>
        <translation>亚美尼亚语</translation>
    </message>
    <message>
        <location filename="../params.py" line="103"/>
        <source>Indonesian</source>
        <translation>印度尼西亚语</translation>
    </message>
    <message>
        <location filename="../params.py" line="104"/>
        <source>Icelandic</source>
        <translation>冰岛语</translation>
    </message>
    <message>
        <location filename="../params.py" line="105"/>
        <source>Italian</source>
        <translation>意大利语</translation>
    </message>
    <message>
        <location filename="../params.py" line="106"/>
        <source>Japanese</source>
        <translation>日语</translation>
    </message>
    <message>
        <location filename="../params.py" line="107"/>
        <source>Javanese</source>
        <translation>爪哇语</translation>
    </message>
    <message>
        <location filename="../params.py" line="108"/>
        <source>Georgian</source>
        <translation>格鲁吉亚语</translation>
    </message>
    <message>
        <location filename="../params.py" line="109"/>
        <source>Kazakh</source>
        <translation>哈萨克语</translation>
    </message>
    <message>
        <location filename="../params.py" line="110"/>
        <source>Khmer</source>
        <translation>高棉语</translation>
    </message>
    <message>
        <location filename="../params.py" line="111"/>
        <source>Kannada</source>
        <translation>卡纳达语</translation>
    </message>
    <message>
        <location filename="../params.py" line="112"/>
        <source>Korean</source>
        <translation>韩语</translation>
    </message>
    <message>
        <location filename="../params.py" line="113"/>
        <source>Latin</source>
        <translation>拉丁语</translation>
    </message>
    <message>
        <location filename="../params.py" line="114"/>
        <source>Luxembourgish</source>
        <translation>卢森堡语</translation>
    </message>
    <message>
        <location filename="../params.py" line="115"/>
        <source>Lingala</source>
        <translation>林加拉语</translation>
    </message>
    <message>
        <location filename="../params.py" line="116"/>
        <source>Lao</source>
        <translation>老挝语</translation>
    </message>
    <message>
        <location filename="../params.py" line="117"/>
        <source>Lithuanian</source>
        <translation>立陶宛语</translation>
    </message>
    <message>
        <location filename="../params.py" line="118"/>
        <source>Latvian</source>
        <translation>拉脱维亚语</translation>
    </message>
    <message>
        <location filename="../params.py" line="119"/>
        <source>Malagasy</source>
        <translation>马达加斯加语</translation>
    </message>
    <message>
        <location filename="../params.py" line="120"/>
        <source>Maori</source>
        <translation>毛利语</translation>
    </message>
    <message>
        <location filename="../params.py" line="121"/>
        <source>Macedonian</source>
        <translation>马其顿语</translation>
    </message>
    <message>
        <location filename="../params.py" line="122"/>
        <source>Malayalam</source>
        <translation>马拉雅拉姆语</translation>
    </message>
    <message>
        <location filename="../params.py" line="123"/>
        <source>Mongolian</source>
        <translation>蒙古语</translation>
    </message>
    <message>
        <location filename="../params.py" line="124"/>
        <source>Marathi</source>
        <translation>马拉地语</translation>
    </message>
    <message>
        <location filename="../params.py" line="125"/>
        <source>Malay</source>
        <translation>马来语</translation>
    </message>
    <message>
        <location filename="../params.py" line="126"/>
        <source>Maltese</source>
        <translation>马耳他语</translation>
    </message>
    <message>
        <location filename="../params.py" line="127"/>
        <source>Myanmar</source>
        <translation>缅甸语</translation>
    </message>
    <message>
        <location filename="../params.py" line="128"/>
        <source>Nepali</source>
        <translation>尼泊尔语</translation>
    </message>
    <message>
        <location filename="../params.py" line="129"/>
        <source>Dutch</source>
        <translation>荷兰语</translation>
    </message>
    <message>
        <location filename="../params.py" line="130"/>
        <source>Nynorsk</source>
        <translation>挪威尼诺斯克语</translation>
    </message>
    <message>
        <location filename="../params.py" line="131"/>
        <source>Norwegian</source>
        <translation>挪威语</translation>
    </message>
    <message>
        <location filename="../params.py" line="132"/>
        <source>Occitan</source>
        <translation>奥克语</translation>
    </message>
    <message>
        <location filename="../params.py" line="133"/>
        <source>Punjabi</source>
        <translation>旁遮普语</translation>
    </message>
    <message>
        <location filename="../params.py" line="134"/>
        <source>Polish</source>
        <translation>波兰语</translation>
    </message>
    <message>
        <location filename="../params.py" line="135"/>
        <source>Pashto</source>
        <translation>普什图语</translation>
    </message>
    <message>
        <location filename="../params.py" line="136"/>
        <source>Portuguese</source>
        <translation>葡萄牙语</translation>
    </message>
    <message>
        <location filename="../params.py" line="137"/>
        <source>Romanian</source>
        <translation>罗马尼亚语</translation>
    </message>
    <message>
        <location filename="../params.py" line="138"/>
        <source>Russian</source>
        <translation>俄语</translation>
    </message>
    <message>
        <location filename="../params.py" line="139"/>
        <source>Sanskrit</source>
        <translation>梵语</translation>
    </message>
    <message>
        <location filename="../params.py" line="140"/>
        <source>Sindhi</source>
        <translation>信德语</translation>
    </message>
    <message>
        <location filename="../params.py" line="141"/>
        <source>Sinhala</source>
        <translation>僧伽罗语</translation>
    </message>
    <message>
        <location filename="../params.py" line="142"/>
        <source>Slovak</source>
        <translation>斯洛伐克语</translation>
    </message>
    <message>
        <location filename="../params.py" line="143"/>
        <source>Slovenian</source>
        <translation>斯洛文尼亚语</translation>
    </message>
    <message>
        <location filename="../params.py" line="144"/>
        <source>Shona</source>
        <translation>绍纳语</translation>
    </message>
    <message>
        <location filename="../params.py" line="145"/>
        <source>Somali</source>
        <translation>索马里语</translation>
    </message>
    <message>
        <location filename="../params.py" line="146"/>
        <source>Albanian</source>
        <translation>阿尔巴尼亚语</translation>
    </message>
    <message>
        <location filename="../params.py" line="147"/>
        <source>Serbian</source>
        <translation>塞尔维亚语</translation>
    </message>
    <message>
        <location filename="../params.py" line="148"/>
        <source>Sundanese</source>
        <translation>巽他语</translation>
    </message>
    <message>
        <location filename="../params.py" line="149"/>
        <source>Swedish</source>
        <translation>瑞典语</translation>
    </message>
    <message>
        <location filename="../params.py" line="150"/>
        <source>Swahili</source>
        <translation>斯瓦希里语</translation>
    </message>
    <message>
        <location filename="../params.py" line="151"/>
        <source>Tamil</source>
        <translation>泰米尔语</translation>
    </message>
    <message>
        <location filename="../params.py" line="152"/>
        <source>Telugu</source>
        <translation>泰卢固语</translation>
    </message>
    <message>
        <location filename="../params.py" line="153"/>
        <source>Tajik</source>
        <translation>塔吉克语</translation>
    </message>
    <message>
        <location filename="../params.py" line="154"/>
        <source>Thai</source>
        <translation>泰语</translation>
    </message>
    <message>
        <location filename="../params.py" line="155"/>
        <source>Turkmen</source>
        <translation>土库曼语</translation>
    </message>
    <message>
        <location filename="../params.py" line="156"/>
        <source>Tagalog</source>
        <translation>他加禄语</translation>
    </message>
    <message>
        <location filename="../params.py" line="157"/>
        <source>Turkish</source>
        <translation>土耳其语</translation>
    </message>
    <message>
        <location filename="../params.py" line="158"/>
        <source>Tatar</source>
        <translation>鞑靼语</translation>
    </message>
    <message>
        <location filename="../params.py" line="159"/>
        <source>Ukrainian</source>
        <translation>乌克兰语</translation>
    </message>
    <message>
        <location filename="../params.py" line="160"/>
        <source>Urdu</source>
        <translation>乌尔都语</translation>
    </message>
    <message>
        <location filename="../params.py" line="161"/>
        <source>Uzbek</source>
        <translation>乌兹别克语</translation>
    </message>
    <message>
        <location filename="../params.py" line="162"/>
        <source>Vietnamese</source>
        <translation>越南语</translation>
    </message>
    <message>
        <location filename="../params.py" line="163"/>
        <source>Yiddish</source>
        <translation>意第绪语</translation>
    </message>
    <message>
        <location filename="../params.py" line="164"/>
        <source>Yoruba</source>
        <translation>约鲁巴语</translation>
    </message>
    <message>
        <location filename="../params.py" line="165"/>
        <source>Cantonese</source>
        <translation>粤语</translation>
    </message>
    <message>
        <location filename="../params.py" line="166"/>
        <source>Chinese</source>
        <translation>中文</translation>
    </message>
</context>
<context>
    <name>LivePanel</name>
    <message>
        <location filename="../task_tab.py" line="2491"/>
        <location filename="../task_tab.py" line="2518"/>
        <source>● Start recording</source>
        <translation>● 开始录音</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2499"/>
        <location filename="../task_tab.py" line="2526"/>
        <source>Live transcript will appear here once recording starts…</source>
        <translation>开始录音后，实时转录文本将显示在这里…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2518"/>
        <source>■ Stop recording</source>
        <translation>■ 停止录音</translation>
    </message>
</context>
<context>
    <name>LiveTranscriptionWindow</name>
    <message>
        <location filename="../task_tab.py" line="1825"/>
        <location filename="../task_tab.py" line="1939"/>
        <source>Scribby — Live transcription</source>
        <translation>Scribby — 实时转录</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1834"/>
        <location filename="../task_tab.py" line="1940"/>
        <source>Live</source>
        <translation>实时</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1834"/>
        <location filename="../task_tab.py" line="1940"/>
        <source>Summary</source>
        <translation>摘要</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1852"/>
        <location filename="../task_tab.py" line="1943"/>
        <source>Search live transcript…</source>
        <translation>搜索实时转录文本…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1881"/>
        <location filename="../task_tab.py" line="1944"/>
        <source>Generate summary</source>
        <translation>生成摘要</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2034"/>
        <source>Generating summary…</source>
        <translation>正在生成摘要…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2036"/>
        <source>(empty summary)</source>
        <translation>（空摘要）</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2038"/>
        <source>Summary failed: {error}</source>
        <translation>无法生成摘要：{error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="2075"/>
        <source>%n match(es)</source>
        <translation>
            <numerusform>%n 个匹配项</numerusform>
        </translation>
    </message>
</context>
<context>
    <name>MainWindow</name>
    <message>
        <location filename="../main.py" line="491"/>
        <source>Stop recording?</source>
        <translation>停止录音？</translation>
    </message>
    <message numerus="yes">
        <location filename="../main.py" line="493"/>
        <source>Scribby is still recording from your microphone. Closing Scribby stops the recording. What was recorded so far is not transcribed: it stays in the temp folder and is deleted automatically after %n hour(s).

Stop recording and close Scribby?</source>
        <translation>
            <numerusform>Scribby 仍在通过你的麦克风录音。关闭 Scribby 会停止录音。到目前为止录下的内容不会被转录：它会保留在临时文件夹中，并在 %n 小时后自动删除。

要停止录音并关闭 Scribby 吗？</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../main.py" line="507"/>
        <source>Transcription running</source>
        <translation>转录进行中</translation>
    </message>
    <message>
        <location filename="../main.py" line="508"/>
        <source>Transcription is still running. Stop it and close?</source>
        <translation>转录仍在进行中。要停止并关闭吗？</translation>
    </message>
    <message>
        <location filename="../main.py" line="518"/>
        <source>Summary running</source>
        <translation>摘要生成进行中</translation>
    </message>
    <message>
        <location filename="../main.py" line="520"/>
        <source>Summary generation is still running. Stop it and close?

It may take a few seconds to actually stop -- a single in-progress generation step can&apos;t be interrupted instantly (see SummarizeWorker.stop()).</source>
        <translation>摘要生成仍在进行中。要停止并关闭吗？

真正停止可能需要几秒钟——正在进行的生成步骤无法立即中断（参见 SummarizeWorker.stop()）。</translation>
    </message>
</context>
<context>
    <name>PIIPatternEditDialog</name>
    <message>
        <location filename="../settings_tab.py" line="617"/>
        <source>Edit PII pattern</source>
        <translation>编辑 PII 模式</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="617"/>
        <source>New PII pattern</source>
        <translation>新建 PII 模式</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="627"/>
        <source>Label</source>
        <translation>标签</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="632"/>
        <source>Pattern (regular expression)</source>
        <translation>模式（正则表达式）</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="646"/>
        <source>Cancel</source>
        <translation>取消</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="650"/>
        <source>Save</source>
        <translation>保存</translation>
    </message>
</context>
<context>
    <name>PIIPatterns</name>
    <message>
        <location filename="../pii_patterns.py" line="172"/>
        <location filename="../pii_patterns.py" line="205"/>
        <source>Label and pattern can&apos;t be empty.</source>
        <extracomment>Shown in the custom PII pattern edit dialog when Save is pressed with an empty label or an empty pattern.</extracomment>
        <translation>标签和模式不能为空。</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="178"/>
        <location filename="../pii_patterns.py" line="211"/>
        <source>Not a valid regular expression: {error}</source>
        <extracomment>Custom PII pattern edit dialog. {error} is Python&apos;s own (English) regex error, e.g. &quot;missing ), unterminated subpattern at position 3&quot;.</extracomment>
        <translation>不是有效的正则表达式：{error}</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="182"/>
        <location filename="../pii_patterns.py" line="215"/>
        <source>This pattern contains a repeated group that is itself repeated internally (e.g. &quot;(x+)+&quot;), a shape known to cause catastrophic slowdown on certain input. Rewrite it without nesting a quantifier inside a repeated group.</source>
        <extracomment>Custom PII pattern edit dialog. &quot;(x+)+&quot; is regex syntax: keep it as is.</extracomment>
        <translation>此模式包含一个本身在内部又被重复的重复分组（例如“(x+)+”），这种结构已知会在某些输入上造成灾难性的速度下降。请改写该模式，避免在重复分组内部嵌套量词。</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="192"/>
        <location filename="../pii_patterns.py" line="230"/>
        <source>A pattern labeled &quot;{label}&quot; already exists.</source>
        <extracomment>Custom PII pattern edit dialog. {label} is the label the user typed.</extracomment>
        <translation>已存在标签为“{label}”的模式。</translation>
    </message>
    <message>
        <location filename="../pii_patterns.py" line="225"/>
        <source>Pattern &quot;{pattern_id}&quot; no longer exists.</source>
        <extracomment>Custom PII pattern edit dialog: the pattern was deleted (e.g. in another Scribby window) while it was being edited. {pattern_id} is its file id.</extracomment>
        <translation>模式“{pattern_id}”已不存在。</translation>
    </message>
</context>
<context>
    <name>RedactionWorker</name>
    <message>
        <location filename="../workers.py" line="1183"/>
        <source>Failed to start redaction: {error}</source>
        <extracomment>Quoted in the &quot;Couldn&apos;t export redacted transcript&quot; dialog. {error} is the operating system&apos;s error text.</extracomment>
        <translation>无法启动脱敏：{error}</translation>
    </message>
    <message>
        <location filename="../workers.py" line="1200"/>
        <source>exit code {code}</source>
        <extracomment>Quoted in the &quot;Couldn&apos;t export redacted transcript&quot; dialog when the redaction helper process failed without saying why. {code} is its numeric exit code.</extracomment>
        <translation>退出代码 {code}</translation>
    </message>
</context>
<context>
    <name>RenameSpeakersDialog</name>
    <message>
        <location filename="../task_tab.py" line="2159"/>
        <source>Rename speakers</source>
        <translation>重命名说话人</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2180"/>
        <source>No transcript result available to rename speakers in — run a transcription first (or check that its _result.json file still exists).</source>
        <translation>没有可用于重命名说话人的转录结果——请先运行一次转录（或确认其 _result.json 文件仍然存在）。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2198"/>
        <location filename="../task_tab.py" line="2295"/>
        <source>Cancel</source>
        <translation>取消</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2202"/>
        <source>Save</source>
        <translation>保存</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2249"/>
        <source>{speaker} →</source>
        <translation>{speaker} →</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2265"/>
        <source>Suggested match: was &quot;{speaker}&quot; — {confidence:.0f}% confidence</source>
        <translation>建议匹配：原为“{speaker}” — 置信度 {confidence:.0f}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2275"/>
        <source>Save this voice as a profile</source>
        <translation>将此声音保存为档案</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2286"/>
        <source>Replace voice profile?</source>
        <translation>替换声纹档案？</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2292"/>
        <source>The voice profile &quot;{name}&quot; holds only one voiceprint. Replace it with the voice of {speaker}?</source>
        <extracomment>Asked when a profile with this name exists, or when two speakers in the dialog are being saved under one name.</extracomment>
        <translation>声纹档案“{name}”只能保存一个声纹。要用“{speaker}”的声音替换它吗？</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2294"/>
        <source>Replace</source>
        <translation>替换</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2341"/>
        <source>Couldn&apos;t save renamed speakers</source>
        <translation>无法保存重命名后的说话人</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2343"/>
        <source>Renaming failed while writing to disk: {error}

Check that the output files aren&apos;t open in another program and the destination is writable, then try again.</source>
        <translation>重命名写入磁盘失败：{error}

请确认输出文件未在其他程序中打开，且目标位置可写，然后重试。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2319"/>
        <location filename="../task_tab.py" line="2376"/>
        <location filename="../task_tab.py" line="2389"/>
        <source>Couldn&apos;t save voice profile</source>
        <translation>无法保存声纹档案</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2391"/>
        <source>Saving this voice profile failed while writing to disk: {error}

This can happen if another Scribby window saved a profile with the same name at the same moment. Try again.</source>
        <translation>此声纹档案写入磁盘失败：{error}

如果另一个 Scribby 窗口在同一时刻保存了同名的档案，就可能发生这种情况。请重试。</translation>
    </message>
</context>
<context>
    <name>SettingsDialog</name>
    <message>
        <location filename="../main.py" line="209"/>
        <location filename="../main.py" line="212"/>
        <source>Settings</source>
        <translation>设置</translation>
    </message>
</context>
<context>
    <name>SettingsTab</name>
    <message>
        <location filename="../settings_tab.py" line="802"/>
        <source>Computation precision, trading quality for speed/memory. int8 = most economical, noticeable quality loss. int8_float16 = economical, minimal quality loss (usual GPU choice). float16 = more accurate, more VRAM. float32 = max accuracy, very memory-hungry. On CPU only int8 makes sense.</source>
        <translation>计算精度，是质量与速度/内存之间的权衡。int8＝最省资源，质量损失明显。int8_float16＝省资源，质量损失极小（GPU 的常用选择）。float16＝更准确，占用更多显存。float32＝最高准确度，极耗内存。在 CPU 上只有 int8 才有意义。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="809"/>
        <source>How many transcription candidates the model considers before picking the best one. 1 = fast but more errors. 5 = default, good balance. 8-10 = slightly more accurate but noticeably slower.</source>
        <translation>模型在选出最佳结果前会考虑多少个转录候选。1＝快速但错误较多。5＝默认值，平衡较好。8-10＝稍微更准确，但明显更慢。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="814"/>
        <source>Language spoken in the recording. Specifying it is more accurate than auto. auto = model detects it itself, useful when unknown in advance, but can be less accurate on mixed speech. Type to search the full list (faster-whisper&apos;s ~100 supported languages).</source>
        <translation>录音中所说的语言。明确指定比 auto 更准确。auto＝由模型自行检测，在事先不知道语言时很有用，但在混合语音上可能不够准确。输入以在完整列表中搜索（faster-whisper 支持的约 100 种语言）。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="828"/>
        <source>Where to run computation. cuda = NVIDIA GPU, several times faster. cpu = works everywhere but slowly. If cuda is unavailable, no suitable GPU was found or drivers/libraries are misconfigured.</source>
        <translation>在哪里进行计算。cuda＝NVIDIA GPU，速度快好几倍。cpu＝到处都能用，但速度慢。如果 cuda 不可用，说明未找到合适的 GPU，或驱动程序/库配置有误。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="834"/>
        <source>Cuts out silent stretches before recognition. Speeds up processing and removes hallucinated text during pauses. Usually best left on.</source>
        <translation>在识别前去除静音片段。可加快处理速度，并减少停顿期间出现的幻听文本。通常最好保持开启。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="839"/>
        <source>Use when the recording has speech in two languages: Scribby picks one of the two for each speech segment. Set the main language in &apos;Language&apos; (not auto). Needs the VAD filter (kept on automatically) and is slower, about 1.4x on large-v3, more on smaller models. Live mode uses only the main language.</source>
        <translation>录音中包含两种语言的语音时使用：Scribby 会为每个语音片段在这两种语言中选择一种。请在“语言”中设置主要语言（不要选择自动检测）。需要 VAD 过滤（会自动保持开启），并且速度更慢：在 large-v3 上约为 1.4 倍，模型越小，慢得越多。实时模式只使用主要语言。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="846"/>
        <source>Translates the speech to English text instead of transcribing it in its original language (faster-whisper&apos;s own task=translate, not a separate translation pass). Output filenames get an &apos;_en&apos; suffix, so a translated run never overwrites a plain transcription of the same file.</source>
        <translation>将语音翻译为英文文本，而不是以原始语言转录（使用 faster-whisper 自带的 task=translate 模式，而非单独的翻译步骤）。输出文件名会带上“_en”后缀，因此翻译运行永远不会覆盖同一文件的普通转录结果。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="853"/>
        <source>After a run, suggests renaming a detected speaker to a name you&apos;ve previously confirmed (e.g. &apos;Speaker 1&apos; -&gt; &apos;Nikolai&apos;), based on voice similarity -- never automatic, always a suggestion you confirm in the Rename speakers dialog. When on, the app computes and can save a voice profile for EVERY speaker in a recording you confirm, not just your own voice -- other participants may not know this is happening. Getting their consent is your responsibility, the same way it already is for recording the conversation at all. Off by default. Saved profiles are listed below and can be deleted at any time, including after turning this off.</source>
        <translation>运行结束后，会根据声音相似度，建议将识别出的说话人重命名为你之前确认过的名字（例如把“Speaker 1”改成“Nikolai”）——绝不会自动进行，始终只是一个建议，需要你在“重命名说话人”对话框中确认。启用后，应用会为你确认过的录音中的每一位说话人计算并可能保存声纹档案，而不仅是你自己的声音——其他参与者可能并不知情。征得他们的同意是你的责任，就像录制对话本身一样。默认关闭。已保存的档案会列在下方，任何时候都可以删除，即使在关闭此功能之后也一样。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="879"/>
        <source>After transcription finishes, also generate a text summary using a local LLM (llama.cpp). Runs after speech recognition/diarization are done and their GPU memory is freed, so it doesn&apos;t compete with them for VRAM. Needs a one-time model download (see &apos;Summary model&apos; below for sizes).</source>
        <translation>转录完成后，还会使用本地 LLM（llama.cpp）生成一份文字摘要。会在语音识别/说话人分离完成并释放其 GPU 显存后才运行，因此不会与它们争抢显存。需要一次性下载模型（大小见下方“摘要模型”）。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="892"/>
        <source>Which local LLM to use for the summary. Hover an item in the list for what it&apos;s best for.</source>
        <translation>摘要使用哪个本地 LLM。将鼠标悬停在列表项上可查看它最适合什么场景。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="898"/>
        <source>The section structure the summary is written to (Overview, Key topics, Decisions, ...). &apos;Add template...&apos; lets you use your own structure from a .md file; &apos;Export&apos; saves the selected template&apos;s markdown so you can inspect or edit it.</source>
        <translation>撰写摘要所依据的分节结构（Overview、Key topics、Decisions 等）。“添加模板…”允许你从 .md 文件使用自己的结构；“导出”会保存所选模板的 markdown，方便你查看或编辑。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="920"/>
        <location filename="../settings_tab.py" line="3025"/>
        <source>Settings</source>
        <translation>设置</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="928"/>
        <location filename="../settings_tab.py" line="963"/>
        <location filename="../settings_tab.py" line="3027"/>
        <location filename="../settings_tab.py" line="3032"/>
        <source>Recognition</source>
        <translation>识别</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="928"/>
        <location filename="../settings_tab.py" line="3027"/>
        <source>Privacy</source>
        <translation>隐私</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="929"/>
        <location filename="../settings_tab.py" line="1290"/>
        <location filename="../settings_tab.py" line="3028"/>
        <location filename="../settings_tab.py" line="3098"/>
        <source>Summarization</source>
        <translation>摘要生成</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="929"/>
        <location filename="../settings_tab.py" line="3028"/>
        <source>General</source>
        <translation>常规</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="975"/>
        <location filename="../settings_tab.py" line="3033"/>
        <source>Engine</source>
        <extracomment>Settings -&gt; Recognition: the choice between Whisper, GigaAM and Parakeet.</extracomment>
        <translation>引擎</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="990"/>
        <location filename="../settings_tab.py" line="3036"/>
        <source>Model</source>
        <translation>模型</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="992"/>
        <location filename="../settings_tab.py" line="3038"/>
        <source>Precision</source>
        <translation>精度</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="999"/>
        <location filename="../settings_tab.py" line="3040"/>
        <source>Beam size</source>
        <translation>束宽（beam size）</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1059"/>
        <location filename="../settings_tab.py" line="3044"/>
        <source>Language</source>
        <translation>语言</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1070"/>
        <location filename="../settings_tab.py" line="3046"/>
        <source>Second language</source>
        <translation>第二语言</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1071"/>
        <location filename="../settings_tab.py" line="3047"/>
        <source>The recording has speech in two languages</source>
        <translation>录音中包含两种语言的语音</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1075"/>
        <location filename="../settings_tab.py" line="3049"/>
        <source>Other language</source>
        <translation>另一种语言</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1085"/>
        <location filename="../settings_tab.py" line="3053"/>
        <source>Translate to English</source>
        <translation>翻译为英文</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1086"/>
        <location filename="../settings_tab.py" line="3054"/>
        <source>Output text in English instead of the spoken language</source>
        <translation>输出英文文本，而非所说的语言</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1093"/>
        <location filename="../settings_tab.py" line="3056"/>
        <source>Terms glossary</source>
        <translation>术语表</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1097"/>
        <source>GPU (cuda)</source>
        <translation>GPU（cuda）</translation>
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
        <translation>设备</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1106"/>
        <location filename="../settings_tab.py" line="3061"/>
        <source>VAD filter</source>
        <translation>VAD 过滤</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1106"/>
        <location filename="../settings_tab.py" line="3062"/>
        <source>Skip stretches without speech</source>
        <translation>跳过无语音的片段</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1113"/>
        <location filename="../settings_tab.py" line="3064"/>
        <source>Reset to recommended</source>
        <translation>重置为推荐值</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1121"/>
        <location filename="../settings_tab.py" line="1695"/>
        <location filename="../settings_tab.py" line="3066"/>
        <source>Terminology presets</source>
        <translation>术语预设</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1137"/>
        <location filename="../settings_tab.py" line="1268"/>
        <location filename="../settings_tab.py" line="3067"/>
        <location filename="../settings_tab.py" line="3094"/>
        <source>New…</source>
        <translation>新建…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1140"/>
        <location filename="../settings_tab.py" line="1271"/>
        <location filename="../settings_tab.py" line="3068"/>
        <location filename="../settings_tab.py" line="3095"/>
        <source>Edit…</source>
        <translation>编辑…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1143"/>
        <location filename="../settings_tab.py" line="1211"/>
        <location filename="../settings_tab.py" line="1274"/>
        <location filename="../settings_tab.py" line="3069"/>
        <location filename="../settings_tab.py" line="3084"/>
        <location filename="../settings_tab.py" line="3096"/>
        <source>Delete</source>
        <translation>删除</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1165"/>
        <location filename="../settings_tab.py" line="1696"/>
        <location filename="../settings_tab.py" line="3072"/>
        <source>Voice identification</source>
        <translation>声纹识别</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1176"/>
        <location filename="../settings_tab.py" line="3073"/>
        <source>Recognize speakers across recordings</source>
        <translation>跨录音识别说话人</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1177"/>
        <location filename="../settings_tab.py" line="3074"/>
        <source>Saves a voice profile for everyone in the recording, not just you</source>
        <translation>为录音中的每个人（而不仅是你）保存一份声纹档案</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1208"/>
        <location filename="../settings_tab.py" line="3083"/>
        <source>Rename…</source>
        <translation>重命名…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1233"/>
        <location filename="../settings_tab.py" line="1697"/>
        <location filename="../settings_tab.py" line="3087"/>
        <source>PII masking</source>
        <translation>个人信息脱敏</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1244"/>
        <location filename="../settings_tab.py" line="3088"/>
        <source>Mask PII in redacted export</source>
        <translation>在脱敏导出中屏蔽个人信息</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1245"/>
        <location filename="../settings_tab.py" line="3089"/>
        <source>Phone/email/card/ID numbers -- built-in patterns plus your own</source>
        <translation>电话/邮箱/卡号/证件号码 — 内置模式加上你自己的模式</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1255"/>
        <location filename="../settings_tab.py" line="3092"/>
        <source>Custom patterns (e.g. case numbers, patient IDs) applied in addition to the built-in detectors above.</source>
        <translation>除上方内置检测器外，另外应用的自定义模式（例如案件编号、患者 ID）。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1301"/>
        <location filename="../settings_tab.py" line="3099"/>
        <location filename="../task_tab.py" line="1576"/>
        <source>Generate summary</source>
        <translation>生成摘要</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1302"/>
        <location filename="../settings_tab.py" line="3100"/>
        <source>Local LLM, runs after transcription</source>
        <translation>本地 LLM，在转录完成后运行</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1349"/>
        <location filename="../settings_tab.py" line="3102"/>
        <source>Summary model</source>
        <translation>摘要模型</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1350"/>
        <location filename="../settings_tab.py" line="2261"/>
        <source>Picked automatically for this PC</source>
        <translation>已为此电脑自动选择</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1392"/>
        <location filename="../settings_tab.py" line="3107"/>
        <source>Add template…</source>
        <translation>添加模板…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1395"/>
        <location filename="../settings_tab.py" line="3108"/>
        <source>Export</source>
        <translation>导出</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1381"/>
        <location filename="../settings_tab.py" line="3105"/>
        <source>Summary template</source>
        <translation>摘要模板</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="820"/>
        <source>Hints the model about expected terminology, so English terms don&apos;t turn into phonetic mush. none = no hint. In a file, the hint affects only the first 30 seconds of speech, unless &apos;Language&apos; is Chinese or Auto-detect and no &apos;Second language&apos; is set. Also used by summarization (see &apos;Summary model&apos; below) if enabled, so the summary doesn&apos;t mangle the same terms.</source>
        <translation>向模型提示预期的术语，避免英文术语被识别成含糊的音译。none＝不提供提示。处理文件时，提示只作用于语音的前 30 秒，除非“语言”设为“中文”或“自动检测”，且未设置“第二语言”。如果启用了摘要生成（见下方“摘要模型”），也会用于摘要，避免摘要曲解相同的术语。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="866"/>
        <source>Regex-only first pass over common, well-structured PII shapes -- phone numbers, email addresses, credit/debit card numbers, and SSN/passport-shaped national IDs -- plus any custom patterns you add below. This is a best-effort detector, not a guarantee: it can both miss real PII in an unusual format and flag ordinary numbers (a date, a case number) that happen to look like one of these shapes -- always review a redacted export before sharing it. When on, a new &apos;Export redacted&apos; button appears next to the other export buttons; it never changes the existing TXT/SRT/VTT/DOCX/PDF exports, which always stay the full, unredacted transcript.</source>
        <translation>仅基于正则表达式的第一遍检测，针对常见且结构规范的个人信息形式——电话号码、电子邮件地址、信用卡/借记卡号码，以及类似 SSN/护照格式的身份证件号码——再加上你在下方添加的任何自定义模式。这是一个尽力而为的检测器，并非万无一失：它既可能漏掉格式不常见的真实个人信息，也可能把碰巧形似这些形式的普通数字（日期、案件编号）误判出来——分享脱敏导出的文件前请务必检查。启用后，其他导出按钮旁边会出现一个新的“导出脱敏版本”按钮；它不会改变现有的 TXT/SRT/VTT/DOCX/PDF 导出结果，这些结果始终保持完整、未脱敏的转录内容。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="907"/>
        <source>Use only models that are already downloaded. Scribby will not contact Hugging Face or GitHub: no downloads, no online integrity checks and no update check. A model that isn&apos;t downloaded yet stops the run with an error until you turn this off.</source>
        <extracomment>Tooltip of Settings -&gt; General -&gt; &quot;Offline mode&quot;. Hugging Face is the model hosting site, GitHub hosts Scribby&apos;s releases (the update check); keep both names as is.</extracomment>
        <translation>仅使用已下载的模型。Scribby 不会连接 Hugging Face 或 GitHub：不下载，不进行在线完整性校验，也不检查更新。在关闭此模式之前，尚未下载的模型会使运行因错误而中止。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1191"/>
        <location filename="../settings_tab.py" line="3077"/>
        <source>Saved voice profiles. These identify real people. Deleting a profile also removes that voice from the _speakers.json file it was saved from (if Scribby recorded that file). Other _speakers.json files next to your transcripts keep every speaker&apos;s voice until you delete them -- turning this feature off doesn&apos;t delete them.</source>
        <translation>已保存的声纹档案。它们可用于识别真实的人。删除档案时，也会从该档案所来自的 _speakers.json 文件中移除这个声音（前提是 Scribby 记录了该文件的路径）。转录文本旁的其他 _speakers.json 文件会一直保留每位说话人的声音，直到你删除这些文件——关闭此功能不会删除它们。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1414"/>
        <location filename="../settings_tab.py" line="1424"/>
        <location filename="../settings_tab.py" line="3110"/>
        <location filename="../settings_tab.py" line="3111"/>
        <source>Appearance</source>
        <translation>外观</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1434"/>
        <location filename="../settings_tab.py" line="3112"/>
        <source>Interface language</source>
        <translation>界面语言</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1448"/>
        <location filename="../settings_tab.py" line="3114"/>
        <source>Network</source>
        <extracomment>Settings -&gt; General section header (the Offline mode switch).</extracomment>
        <translation>网络</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1458"/>
        <location filename="../settings_tab.py" line="3115"/>
        <source>Offline mode</source>
        <translation>离线模式</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1460"/>
        <location filename="../settings_tab.py" line="3116"/>
        <source>Use only downloaded models, never go online</source>
        <extracomment>Caption under the &quot;Offline mode&quot; switch.</extracomment>
        <translation>仅使用已下载的模型，绝不联网</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1479"/>
        <location filename="../settings_tab.py" line="3119"/>
        <source>Updates</source>
        <extracomment>Settings -&gt; General section header: the installed version and the check for a newer Scribby release.</extracomment>
        <translation>更新</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1489"/>
        <location filename="../settings_tab.py" line="3121"/>
        <source>Check for updates</source>
        <extracomment>Settings -&gt; General -&gt; Updates button: asks GitHub whether a newer Scribby release exists.</extracomment>
        <translation>检查更新</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1512"/>
        <location filename="../settings_tab.py" line="3122"/>
        <source>Open release page</source>
        <extracomment>Settings -&gt; General -&gt; Updates link shown with a newer version: opens the Scribby releases page on GitHub in the browser.</extracomment>
        <translation>打开发布页面</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1523"/>
        <location filename="../settings_tab.py" line="3123"/>
        <source>Check every week</source>
        <extracomment>Settings -&gt; General -&gt; Updates switch: the automatic check.</extracomment>
        <translation>每周检查</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1525"/>
        <location filename="../settings_tab.py" line="3124"/>
        <source>When Scribby starts, at most once a week. Never in Offline mode.</source>
        <extracomment>Caption under &quot;Check every week&quot;.</extracomment>
        <translation>在 Scribby 启动时检查，每周最多一次。离线模式下从不检查。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1535"/>
        <location filename="../settings_tab.py" line="3127"/>
        <source>System</source>
        <translation>系统</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1535"/>
        <location filename="../settings_tab.py" line="3128"/>
        <source>Rescan</source>
        <translation>重新扫描</translation>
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
        <translation>深色主题</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1680"/>
        <source>Help</source>
        <extracomment>Screen-reader name of the &quot;?&quot; help buttons next to setting labels; the button&apos;s description is the help text itself.</extracomment>
        <translation>帮助</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1971"/>
        <source>{engine} doesn&apos;t recognize {language}, so this run uses Whisper.</source>
        <extracomment>Shown before a run, on the Task tab and in Settings. {engine} is GigaAM or Parakeet, {language} a name from the &quot;Languages&quot; context.</extracomment>
        <translation>{engine} 无法识别{language}，因此本次运行使用 Whisper。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1990"/>
        <source>With {engine}, Language and Precision affect only Live mode. If {engine} doesn&apos;t recognize the chosen language, Whisper is used instead.</source>
        <extracomment>Shown while GigaAM or Parakeet is selected; {engine} is its name. &quot;Language&quot; and &quot;Precision&quot; are the names of two settings on the same page; &quot;Live mode&quot; is the live microphone transcription.</extracomment>
        <translation>使用 {engine} 时，“语言”和“精度”仅影响实时模式。如果 {engine} 无法识别所选语言，则改用 Whisper。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2105"/>
        <source>{engine} can&apos;t translate. Set Engine to Whisper.</source>
        <extracomment>Tooltip. &quot;Engine&quot; is the name of the choice above.</extracomment>
        <translation>{engine} 不能翻译。请将“引擎”设为 Whisper。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2333"/>
        <source>None</source>
        <translation>无</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2150"/>
        <source>Pick a specific Language first: two languages can&apos;t be combined with Auto-detect.</source>
        <translation>请先选择具体的语言：第二语言无法与自动检测语言搭配使用。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="794"/>
        <source>Speech recognition model size. Bigger = more accurate but slower and more memory-hungry. tiny/base = rough draft, small/medium = good balance, large-v2/large-v3 = max accuracy, needs a powerful GPU. large-v3-turbo = much faster than large-v3, but it can&apos;t translate to English and is weak on Hindi. With Language on Auto-detect, Scribby can&apos;t warn you about Hindi in advance.</source>
        <translation>语音识别模型的大小。越大＝越准确，但速度更慢、更耗内存。tiny/base＝粗略草稿，small/medium＝较好的平衡，large-v2/large-v3＝最高准确度，需要强劲的 GPU。large-v3-turbo＝比 large-v3 快得多，但不能翻译为英文，且印地语识别较差。“语言”设为“自动检测”时，Scribby 无法提前就印地语发出提醒。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1979"/>
        <source>Russian and English. No terms glossary or translation.</source>
        <extracomment>Under the choice of recognition model in Settings -&gt; Recognition.</extracomment>
        <translation>俄语和英语。不支持术语表和翻译。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1981"/>
        <source>25 European languages; no Chinese, Hindi or Arabic. No terms glossary or translation.</source>
        <translation>25 种欧洲语言；不支持中文、印地语和阿拉伯语。不支持术语表和翻译。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1977"/>
        <source>About 100 languages.</source>
        <translation>约 100 种语言。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1834"/>
        <source>Can&apos;t translate to English; on Hindi it can skip sentences.</source>
        <extracomment>Settings -&gt; Recognition, under &quot;Model&quot; while large-v3-turbo is selected.</extracomment>
        <translation>不能翻译为英文；识别印地语时可能漏掉句子。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1839"/>
        <source>rough draft</source>
        <extracomment>Follows a model name in the &quot;Model&quot; list: &quot;tiny — rough draft · 75 MB&quot;.</extracomment>
        <translation>粗略草稿</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1842"/>
        <source>balanced</source>
        <extracomment>Follows a model name in the &quot;Model&quot; list: &quot;small — balanced · 484 MB&quot; (between speed and accuracy).</extracomment>
        <translation>均衡</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1846"/>
        <source>previous large version</source>
        <extracomment>Follows the model name &quot;large-v2&quot; in the &quot;Model&quot; list.</extracomment>
        <translation>上一个 large 版本</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1848"/>
        <source>most accurate</source>
        <extracomment>Follows the model name &quot;large-v3&quot; in the &quot;Model&quot; list.</extracomment>
        <translation>最准确</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1850"/>
        <source>fast, no translation, weak on Hindi</source>
        <extracomment>Follows the model name &quot;large-v3-turbo&quot; in the &quot;Model&quot; list. Keep it short.</extracomment>
        <translation>速度快，不能翻译，印地语识别较差</translation>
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
        <translation>已下载</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1872"/>
        <source>Economy (int8)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>节省（int8）</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1874"/>
        <source>Balanced (int8_float16)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>均衡（int8_float16）</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1876"/>
        <source>High (float16)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>高（float16）</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1878"/>
        <source>Maximum (float32)</source>
        <extracomment>Item of the &quot;Precision&quot; list. Keep the value in brackets as is.</extracomment>
        <translation>最高（float32）</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1888"/>
        <source>won&apos;t fit (~{gb} GB)</source>
        <extracomment>Settings -&gt; Recognition: why a model or a precision can&apos;t be picked, e.g. &quot;won&apos;t fit (~4.1 GB)&quot;. {gb} is the video memory it needs, or the RAM on the CPU.</extracomment>
        <translation>放不下（约需 {gb} GB）</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="1937"/>
        <source>Not supported on CPU.</source>
        <translation>CPU 不支持。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2006"/>
        <location filename="../settings_tab.py" line="2142"/>
        <source>{engine} doesn&apos;t use this setting.</source>
        <extracomment>Tooltip of a turned-off setting. {engine} is GigaAM or Parakeet.</extracomment>
        <translation>{engine} 不使用此设置。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2019"/>
        <source>{engine} doesn&apos;t use the glossary. Summaries still do.</source>
        <translation>{engine} 不使用术语表。摘要仍会使用。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2108"/>
        <source>The large-v3-turbo model can&apos;t translate. Pick another model, for example large-v3.</source>
        <translation>large-v3-turbo 模型不能翻译。请选择其他模型，例如 large-v3。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2146"/>
        <source>Always on with {engine}.</source>
        <extracomment>Tooltip of the VAD filter switch. {engine} is GigaAM or Parakeet.</extracomment>
        <translation>使用 {engine} 时始终开启。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2152"/>
        <source>A second language spoken in the recording. VAD filter stays on.</source>
        <translation>录音中使用的第二种语言。VAD 过滤将保持开启。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2156"/>
        <source>Always on while a second language is set.</source>
        <translation>设置了第二语言时始终开启。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2265"/>
        <source>Recommended for this PC: {model}</source>
        <translation>此电脑推荐使用：{model}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2394"/>
        <source>Delete terminology preset</source>
        <translation>删除术语预设</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2395"/>
        <location filename="../settings_tab.py" line="2544"/>
        <source>Delete &quot;{name}&quot;? This can&apos;t be undone.</source>
        <translation>要删除“{name}”吗？此操作无法撤销。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2419"/>
        <source>{name}  ·  saved {date}</source>
        <translation>{name}  ·  保存于 {date}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2453"/>
        <source>Rename voice profile</source>
        <translation>重命名声纹档案</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2453"/>
        <source>Name</source>
        <translation>名称</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2459"/>
        <source>Couldn&apos;t rename profile</source>
        <translation>无法重命名档案</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2470"/>
        <source>Delete voice profile</source>
        <translation>删除声纹档案</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2472"/>
        <source>Delete the saved voice profile &quot;{name}&quot;? This can&apos;t be undone -- the app will no longer suggest this name for that voice in future recordings.</source>
        <translation>要删除已保存的声纹档案“{name}”吗？此操作无法撤销——此后应用将不再为该声音建议这个名字。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2543"/>
        <source>Delete PII pattern</source>
        <translation>删除 PII 模式</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2602"/>
        <source>Add summary template</source>
        <translation>添加摘要模板</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2602"/>
        <location filename="../settings_tab.py" line="2628"/>
        <source>Markdown files (*.md)</source>
        <translation>Markdown 文件 (*.md)</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2609"/>
        <source>Add template</source>
        <translation>添加模板</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2621"/>
        <location filename="../settings_tab.py" line="2639"/>
        <source>Export template</source>
        <translation>导出模板</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2626"/>
        <source>Export summary template</source>
        <translation>导出摘要模板</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2639"/>
        <source>Couldn&apos;t save &apos;{path}&apos;: {error}</source>
        <translation>无法保存“{path}”：{error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2672"/>
        <source>Scanning (first run, ~10s)…</source>
        <translation>正在扫描（首次运行，约需 10 秒）…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2672"/>
        <source>Scanning…</source>
        <translation>正在扫描…</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2718"/>
        <source>Failed to run: {error}</source>
        <extracomment>Settings -&gt; System, the GPU row after the hardware scan could not be started. {error} is the operating system&apos;s error text.</extracomment>
        <translation>运行失败：{error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2722"/>
        <source>empty output</source>
        <extracomment>Settings -&gt; System, the GPU row after the hardware scan ended without printing a result. Shown after &quot;Error: &quot;.</extracomment>
        <translation>输出为空</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2725"/>
        <source>Error: {error}</source>
        <translation>错误：{error}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2735"/>
        <source>{gpu} · CUDA not working</source>
        <translation>{gpu} · CUDA 不可用</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2737"/>
        <source>No CUDA detected</source>
        <translation>未检测到 CUDA</translation>
    </message>
    <message numerus="yes">
        <location filename="../settings_tab.py" line="2742"/>
        <source>%n thread(s)</source>
        <extracomment>Settings -&gt; System, the CPU row: the number of logical processor threads.</extracomment>
        <translation>
            <numerusform>%n 个线程</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2761"/>
        <source>Installed version: {version}</source>
        <extracomment>Settings -&gt; General -&gt; Updates, first row. {version} is the installed Scribby version, digits and dots like 0.1.0.</extracomment>
        <translation>已安装版本：{version}</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2767"/>
        <source>Turn off Offline mode to check for updates.</source>
        <extracomment>Caption under the installed version while Offline mode is on (the &quot;Check for updates&quot; button is disabled then).</extracomment>
        <translation>请关闭离线模式以检查更新。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2772"/>
        <source>Asks GitHub for the latest version number. GitHub sees your IP address and that the request is from Scribby; no files or settings are sent.</source>
        <extracomment>Caption under the installed version: what the check sends. GitHub is the site that hosts Scribby, keep the name as is. Must stay literally true: the request carries the IP address (as every connection does) and a fixed &quot;Scribby&quot; User-Agent, nothing else.</extracomment>
        <translation>向 GitHub 查询最新版本号。GitHub 会看到你的 IP 地址，并知道该请求来自 Scribby；不会发送任何文件或设置。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2780"/>
        <source>Version {version} is available.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result. {version} is the newer version, digits and dots like 0.2.0.</extracomment>
        <translation>版本 {version} 现已可用。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2783"/>
        <source>You have the latest version.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: nothing newer exists.</extracomment>
        <translation>你使用的是最新版本。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2787"/>
        <source>No releases have been published yet.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: the project has not published any release on GitHub yet.</extracomment>
        <translation>尚未发布任何版本。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2790"/>
        <source>Couldn&apos;t check for updates. Try again later.</source>
        <extracomment>Settings -&gt; General -&gt; Updates result: no network, GitHub did not answer, or the answer could not be read.</extracomment>
        <translation>无法检查更新。请稍后重试。</translation>
    </message>
    <message>
        <location filename="../settings_tab.py" line="2823"/>
        <source>Checking for updates…</source>
        <extracomment>Settings -&gt; General -&gt; Updates, while a check the user started runs.</extracomment>
        <translation>正在检查更新…</translation>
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
        <translation>未检测到 CUDA</translation>
    </message>
</context>
<context>
    <name>SpeakerProfiles</name>
    <message>
        <location filename="../speaker_profiles.py" line="168"/>
        <source>Timed out waiting for another Scribby window to finish saving a voice profile. Try again.</source>
        <extracomment>Shown when saving or renaming a voice profile while another Scribby window holds the profile lock for too long.</extracomment>
        <translation>等待另一个 Scribby 窗口完成声纹档案保存时超时。请重试。</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="346"/>
        <location filename="../speaker_profiles.py" line="382"/>
        <source>Name can&apos;t be empty.</source>
        <extracomment>Voice profile save/rename: the name field is empty.</extracomment>
        <translation>名称不能为空。</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="388"/>
        <source>Profile &quot;{profile_id}&quot; no longer exists.</source>
        <extracomment>Renaming a voice profile that was deleted meanwhile (e.g. in another Scribby window). {profile_id} is the profile&apos;s file id.</extracomment>
        <translation>档案“{profile_id}”已不存在。</translation>
    </message>
    <message>
        <location filename="../speaker_profiles.py" line="356"/>
        <location filename="../speaker_profiles.py" line="395"/>
        <source>A profile named &quot;{name}&quot; already exists.</source>
        <extracomment>Renaming a voice profile. {name} is the new name the user typed.</extracomment>
        <translation>已存在名为“{name}”的档案。</translation>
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
        <translation>自动</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="820"/>
        <location filename="../task_tab.py" line="881"/>
        <source>Exact</source>
        <translation>精确</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="820"/>
        <location filename="../task_tab.py" line="881"/>
        <source>Range</source>
        <translation>范围</translation>
    </message>
</context>
<context>
    <name>Stepper</name>
    <message>
        <location filename="../task_tab.py" line="752"/>
        <source>Decrease</source>
        <extracomment>Screen-reader name of the &quot;−&quot; button of a numeric stepper (e.g. the speaker count).</extracomment>
        <translation>减少</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="754"/>
        <source>Increase</source>
        <extracomment>Screen-reader name of the &quot;+&quot; button of a numeric stepper (e.g. the speaker count).</extracomment>
        <translation>增加</translation>
    </message>
</context>
<context>
    <name>SummarizeErrors</name>
    <message>
        <location filename="../summary_errors.py" line="59"/>
        <source>The built-in default summary template is missing from the installation (expected at &apos;{path}&apos;).</source>
        <extracomment>The bundled summary template file is missing (a broken installation). {path} is the full path where it was expected; keep it as is.</extracomment>
        <translation>安装中缺少内置的默认摘要模板（应位于“{path}”）。</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="67"/>
        <source>Couldn&apos;t read summary template &apos;{template}&apos;: {error}</source>
        <extracomment>A summary template file could not be read while making a summary or exporting the template. {template} is the template&apos;s name as shown in Settings; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>无法读取摘要模板“{template}”：{error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="75"/>
        <source>Summary template &apos;{template}&apos; is %n byte(s), over the {limit}-byte limit for a summary template.</source>
        <extracomment>A summary template in the templates folder is too large to use. %n is the file size in bytes; {template} is the template&apos;s name as shown in Settings; {limit} is the maximum size in bytes (a whole number).</extracomment>
        <translation>
            <numerusform>摘要模板“{template}”的大小为 %n 字节，超过了摘要模板 {limit} 字节的上限。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="83"/>
        <source>Summary template &apos;{template}&apos; is empty.</source>
        <extracomment>The chosen summary template file has no text. {template} is the template&apos;s name as shown in Settings.</extracomment>
        <translation>摘要模板“{template}”为空。</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="89"/>
        <source>Unknown summary template &apos;{key}&apos;.</source>
        <extracomment>Settings -&gt; Export template: the selected template no longer exists. {key} is the template&apos;s file name without &quot;.md&quot;.</extracomment>
        <translation>未知的摘要模板“{key}”。</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="95"/>
        <source>&apos;{name}&apos; is not a .md (Markdown) file.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked is not a Markdown file. {name} is the file name. Keep &quot;.md&quot; as is.</extracomment>
        <translation>“{name}”不是 .md（Markdown）文件。</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="102"/>
        <source>Couldn&apos;t read &apos;{path}&apos;: {error}</source>
        <extracomment>Settings -&gt; Add template: the file the user picked could not be read. {path} is its full path; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>无法读取“{path}”：{error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="109"/>
        <source>&apos;{name}&apos; is %n byte(s) -- summary templates are short structural instructions (section headings + brief notes), not full documents. The limit is {limit} bytes.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked is too large to be a summary template. %n is its size in bytes; {name} is the file name; {limit} is the maximum size in bytes (a whole number).</extracomment>
        <translation>
            <numerusform>“{name}”的大小为 %n 字节——摘要模板应是简短的结构性说明（章节标题和简要备注），而不是完整文档。上限为 {limit} 字节。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="117"/>
        <source>&apos;{name}&apos; is empty.</source>
        <extracomment>Settings -&gt; Add template: the file the user picked has no text. {name} is the file name.</extracomment>
        <translation>“{name}”为空。</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="124"/>
        <source>Couldn&apos;t copy &apos;{name}&apos; into the templates folder: {error}</source>
        <extracomment>Settings -&gt; Add template: the picked file could not be copied into Scribby&apos;s own templates folder. {name} is the file name; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>无法将“{name}”复制到模板文件夹：{error}</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="134"/>
        <source>The downloaded summary model file &apos;{filename}&apos; ({model}) does not match the SHA256 Hugging Face publishes for it.
  expected: {expected}
  actual:   {actual}
This means a corrupted download or a modified file in the Hugging Face cache. Delete the cached copy (for example with `hf cache delete`) and let Scribby download it again.</source>
        <extracomment>A downloaded summary model file failed its integrity check. {filename} is the model file name; {model} is the model&apos;s name as shown in Settings; {expected} and {actual} are SHA256 checksums (keep the two aligned lines and the indentation). Keep `hf cache delete` as is: it is a command.</extracomment>
        <translation>已下载的摘要模型文件“{filename}”（{model}）与 Hugging Face 为其公布的 SHA256 不一致。
  预期：{expected}
  实际：{actual}
这意味着下载已损坏，或 Hugging Face 缓存中的文件被修改过。请删除缓存的副本（例如使用 `hf cache delete`），然后让 Scribby 重新下载。</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="151"/>
        <source>Offline mode is on, and the summary model &apos;{model}&apos; ({repo}) is not downloaded yet, so no summary was made. Turn off Offline mode in Settings -&gt; General to download it (~{gb} GB) with the next summary. You can turn Offline mode back on afterwards.</source>
        <extracomment>Offline mode is on and the summary model has never been downloaded. {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {gb} is the download size in gigabytes, already formatted for your language. &quot;Offline mode&quot;, &quot;Settings&quot; and &quot;General&quot; are the names of the switch, the window and its section: use the same words as there.</extracomment>
        <translation>离线模式已开启，摘要模型“{model}”（{repo}）尚未下载，因此未生成摘要。请在“设置 → 常规”中关闭离线模式，以便在下次生成摘要时下载该模型（约 {gb} GB）。之后可以再次开启离线模式。</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="162"/>
        <source>Couldn&apos;t download the summary model &apos;{model}&apos; from Hugging Face ({repo}): {error}. Check your internet connection and try again.</source>
        <extracomment>Downloading the summary model failed. {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {error} is the download library&apos;s error text (English).</extracomment>
        <translation>无法从 Hugging Face 下载摘要模型“{model}”（{repo}）：{error}。请检查网络连接后重试。</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="172"/>
        <source>Couldn&apos;t download the summary model &apos;{model}&apos; from Hugging Face ({repo}) because of an unexpected error: {error}. Try again; if it happens again, please report this message.</source>
        <extracomment>Downloading the summary model failed for a reason that is NOT a connection problem (e.g. a bug). {model} is the model&apos;s name as shown in Settings; {repo} is its Hugging Face repository id (keep as is); {error} is the error&apos;s type and text (English, keep as is).</extracomment>
        <translation>由于意外错误，无法从 Hugging Face 下载摘要模型“{model}”（{repo}）：{error}。请重试；如果问题再次出现，请报告此消息。</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="182"/>
        <source>Summaries need NVIDIA&apos;s CUDA 13 cuBLAS libraries (cublas64_13.dll and cublasLt64_13.dll), and they were not found. To fix it, run setup.ps1 again, or reinstall them from the Scribby folder with: {command} -- then restart Scribby. Alternatively, install the NVIDIA CUDA Toolkit 13.x and restart Scribby. Transcription doesn&apos;t need them and still works.</source>
        <extracomment>Summaries need NVIDIA libraries that are not installed. Keep the file names (cublas64_13.dll, cublasLt64_13.dll, setup.ps1) as is. {command} is a command line the user can copy and run: keep it as is.</extracomment>
        <translation>生成摘要需要 NVIDIA 的 CUDA 13 cuBLAS 库（cublas64_13.dll 和 cublasLt64_13.dll），但未找到。要解决此问题，请重新运行 setup.ps1，或在 Scribby 文件夹中用以下命令重新安装它们：{command} ——然后重启 Scribby。或者，安装 NVIDIA CUDA Toolkit 13.x 并重启 Scribby。转录不需要这些库，仍可正常使用。</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="193"/>
        <source>Couldn&apos;t start the summary runtime (llama.cpp): {error}</source>
        <extracomment>The local summary runtime (llama.cpp, keep the name) could not start. {error} is the library&apos;s error text (English).</extracomment>
        <translation>无法启动摘要运行时（llama.cpp）：{error}</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="200"/>
        <source>Couldn&apos;t load the summary model on GPU or CPU: {error}. The GPU may be out of memory (close other GPU-heavy apps and try again), or the downloaded file may be corrupted (delete it from the Hugging Face cache and let it re-download).</source>
        <extracomment>The summary model could not be loaded, neither on the graphics card (GPU) nor on the processor (CPU). {error} is the library&apos;s error text (English).</extracomment>
        <translation>无法在 GPU 或 CPU 上加载摘要模型：{error}。可能是 GPU 显存不足（请关闭其他占用 GPU 的程序后重试），也可能是已下载的文件已损坏（请将其从 Hugging Face 缓存中删除并重新下载）。</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="208"/>
        <source>Summary generation failed: {error}</source>
        <extracomment>The summary model failed while writing the summary. {error} is the library&apos;s error text (English).</extracomment>
        <translation>生成摘要时出错：{error}</translation>
    </message>
    <message numerus="yes">
        <location filename="../summary_errors.py" line="217"/>
        <source>The transcript can&apos;t be summarized within this model&apos;s %n-token context window: the summary instructions (template and terminology) leave too little room. Try a shorter summary template or terminology preset, or free GPU memory so the model can load with its full context.</source>
        <extracomment>The summary instructions do not leave room for the transcript in the model&apos;s context window. %n is the window size in tokens (for example 4096). &quot;template&quot; and &quot;terminology preset&quot; are the summary template and the terminology preset chosen in Settings.</extracomment>
        <translation>
            <numerusform>无法在该模型 %n 个 token 的上下文窗口内为转录文本生成摘要：摘要指令（模板和术语）占用的空间过多，剩余空间不足。请尝试更短的摘要模板或术语预设，或释放 GPU 显存，以便模型以完整上下文加载。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="225"/>
        <source>Unknown summary model &apos;{model}&apos;.</source>
        <extracomment>The summary model saved in the settings is not one Scribby knows. {model} is the saved model id (keep as is).</extracomment>
        <translation>未知的摘要模型“{model}”。</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="230"/>
        <source>The transcript is empty -- nothing to summarize.</source>
        <extracomment>Summary requested for a transcript with no text in it.</extracomment>
        <translation>转录文本为空——没有可摘要的内容。</translation>
    </message>
    <message>
        <location filename="../summary_errors.py" line="237"/>
        <source>Summary was generated but couldn&apos;t be saved to &apos;{path}&apos;: {error}</source>
        <extracomment>The summary was made but writing the summary file failed. {path} is the file&apos;s full path; {error} is the operating system&apos;s error text (usually English).</extracomment>
        <translation>摘要已生成，但无法保存到“{path}”：{error}</translation>
    </message>
</context>
<context>
    <name>SummarizeWorker</name>
    <message>
        <location filename="../workers.py" line="972"/>
        <source>Unexpected error during summarization: {error}</source>
        <extracomment>Shown as the reason in &quot;Summary failed: {error}&quot;. {error} is the underlying (English) Python error text.</extracomment>
        <translation>生成摘要时发生意外错误：{error}</translation>
    </message>
</context>
<context>
    <name>TaskTab</name>
    <message>
        <location filename="../task_tab.py" line="2798"/>
        <location filename="../task_tab.py" line="6351"/>
        <source>Transcription</source>
        <translation>转录</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2807"/>
        <location filename="../task_tab.py" line="6352"/>
        <source>Local transcription with speaker labels</source>
        <translation>本地转录，带说话人标签</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2821"/>
        <location filename="../task_tab.py" line="6354"/>
        <source>Live</source>
        <translation>实时</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2832"/>
        <location filename="../task_tab.py" line="6353"/>
        <source>Settings</source>
        <translation>设置</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2888"/>
        <location filename="../task_tab.py" line="6361"/>
        <source>Save to</source>
        <translation>保存到</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2889"/>
        <location filename="../task_tab.py" line="6362"/>
        <source>Next to the source file by default</source>
        <translation>默认在源文件旁边</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2895"/>
        <location filename="../task_tab.py" line="6363"/>
        <source>Not selected</source>
        <translation>未选择</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2900"/>
        <location filename="../task_tab.py" line="6364"/>
        <source>Browse…</source>
        <translation>浏览…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2912"/>
        <location filename="../task_tab.py" line="6365"/>
        <source>Speakers</source>
        <translation>说话人</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2940"/>
        <location filename="../task_tab.py" line="6369"/>
        <source>Profile</source>
        <translation>档案</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2948"/>
        <location filename="../task_tab.py" line="6370"/>
        <source>Change…</source>
        <translation>更改…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2963"/>
        <location filename="../task_tab.py" line="6371"/>
        <source>Set up speaker identification…</source>
        <translation>设置说话人识别…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2984"/>
        <location filename="../task_tab.py" line="4596"/>
        <source>▶  Start</source>
        <translation>▶  开始</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3028"/>
        <location filename="../task_tab.py" line="6378"/>
        <source>Overall progress</source>
        <translation>总体进度</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3065"/>
        <location filename="../task_tab.py" line="6380"/>
        <source>Log</source>
        <translation>日志</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3041"/>
        <location filename="../task_tab.py" line="6381"/>
        <source>Rename speakers…</source>
        <translation>重命名说话人…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3043"/>
        <location filename="../task_tab.py" line="6382"/>
        <source>Export as DOCX</source>
        <translation>导出为 DOCX</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3045"/>
        <location filename="../task_tab.py" line="6383"/>
        <source>Export as PDF</source>
        <translation>导出为 PDF</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3049"/>
        <location filename="../task_tab.py" line="6384"/>
        <source>Export redacted</source>
        <translation>导出脱敏版本</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3181"/>
        <source>Audio and video files ({exts})</source>
        <translation>音频和视频文件 ({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3182"/>
        <source>Audio files ({exts})</source>
        <translation>音频文件 ({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3183"/>
        <source>Video files ({exts})</source>
        <translation>视频文件 ({exts})</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3184"/>
        <source>All files (*.*)</source>
        <translation>所有文件 (*.*)</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3187"/>
        <source>Choose audio or video files</source>
        <translation>选择音频或视频文件</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3248"/>
        <source>Discard %n live recording(s)?</source>
        <extracomment>%n is the number of kept live recordings that will be deleted.</extracomment>
        <translation>
            <numerusform>要删除 %n 个实时录音吗？</numerusform>
        </translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3251"/>
        <source>%n live recording(s) haven&apos;t been transcribed yet and aren&apos;t saved anywhere else. Discarding deletes them permanently.

Discard?</source>
        <extracomment>%n is the number of kept live recordings that will be deleted.</extracomment>
        <translation>
            <numerusform>%n 个实时录音尚未转录，也没有保存在其他任何地方。此操作会将它们永久删除。

要删除吗？</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3448"/>
        <source>Stop recording?</source>
        <translation>停止录音？</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3450"/>
        <source>Scribby is still recording from your microphone. Closing this window stops the recording; what was recorded so far is then transcribed as usual.

Stop recording and close this window?</source>
        <translation>Scribby 仍在通过你的麦克风录音。关闭此窗口会停止录音；到目前为止录下的内容随后会照常转录。

要停止录音并关闭此窗口吗？</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3522"/>
        <source>Before you record</source>
        <translation>开始录音前</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3554"/>
        <source>Preview clips in the temp folder are deleted when you stop. The recording is saved in {folder}, with its transcript and summaries unless you set a “Save to” folder (Live-window summaries always stay there). Scribby never deletes transcripts or summaries automatically. With “Recognize speakers across recordings” on (off by default), everyone&apos;s voice data is saved too.</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (what is stored where, must match what the app really does). {folder} is the Live recordings temp folder path (keep it). The quoted “Save to” and “Recognize speakers across recordings” are UI labels: use this locale&apos;s translation of those labels. Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>停止录音时，临时文件夹中的预览片段会被删除。录音保存在 {folder} 中，同时保存其转录文本和摘要，除非你设置了“保存到”文件夹（实时窗口中的摘要始终保存在该处）。Scribby 绝不会自动删除转录文本或摘要。开启“跨录音识别说话人”后（默认关闭），所有说话人的声音数据也会被保存。</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3567"/>
        <source>The raw recording is deleted once it is transcribed; otherwise it is kept for a retry until you discard it or %n hour(s) after recording ended (checked only while Scribby is open, at start and every {minutes} minutes, so it can stay longer). Audio and transcripts never leave this device; Scribby goes online only for model downloads and their integrity checks (huggingface.co) and for update checks (api.github.com). Shown once (again if it changes).</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (retention and network promise, must match what the app really does). %n is live_capture.LIVE_FAILED_RETENTION_HOURS, {minutes} is how often the running app re-checks it (keep both). Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>
            <numerusform>原始录音在转录完成后即被删除；否则会保留以供重试，直到你将其删除，或直到录音结束 %n 小时后（仅在 Scribby 打开期间检查：启动时检查一次，之后每 {minutes} 分钟检查一次，因此保留时间可能更长）。音频和转录文本绝不会离开本设备；Scribby 仅在下载模型及校验其完整性时（huggingface.co）以及检查更新时（api.github.com）才会联网。此提示只显示一次（内容有变化时会再次显示）。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3631"/>
        <source>Can&apos;t start live transcription</source>
        <extracomment>Title of the message shown when Live can&apos;t start (see the next message).</extracomment>
        <translation>无法启动实时转录</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3636"/>
        <source>The live transcription model ({model}) isn&apos;t downloaded yet, and Offline mode is on. Turn off Offline mode in Settings → General to download it (~{mb} MB).</source>
        <extracomment>{model} is the live speech-recognition model&apos;s name (&quot;small&quot;), {mb} its download size in megabytes. &quot;Offline mode&quot; and &quot;Settings → General&quot; are UI labels: use the same translation as everywhere else.</extracomment>
        <translation>实时转录模型（{model}）尚未下载，且离线模式已开启。请在“设置 → 常规”中关闭离线模式，以下载该模型（约 {mb} MB）。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3701"/>
        <source>Scribby can&apos;t read audio in this microphone&apos;s format.</source>
        <extracomment>Microphone error, fills {message} in &quot;Microphone error: {message}&quot; and &quot;Recording from the microphone failed: {message}&quot;. The audio driver reports a sample format Scribby&apos;s recording library can&apos;t use.</extracomment>
        <translation>Scribby 无法读取此麦克风格式的音频。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3707"/>
        <source>Windows didn&apos;t give a reason</source>
        <extracomment>Microphone error, fills {message} in &quot;Microphone error: {message}&quot; and &quot;Recording from the microphone failed: {message}&quot; when Windows reported the failure without any explanation.</extracomment>
        <translation>Windows 未给出原因</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3717"/>
        <source>Microphone error: {message}</source>
        <translation>麦克风错误：{message}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3721"/>
        <source>Recording from the microphone failed: {message}

Recording has stopped. The audio recorded before the error will be transcribed.</source>
        <translation>麦克风录音失败：{message}

录音已停止。出错前录下的音频将被转录。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3726"/>
        <source>Recording from the microphone failed: {message}

Recording has stopped. No audio was recorded, so there is nothing to transcribe.</source>
        <translation>麦克风录音失败：{message}

录音已停止。没有录到任何音频，因此没有可转录的内容。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3733"/>
        <source>Try another microphone (Windows Settings → System → Sound → Input), or record with another app and open the file with Browse….</source>
        <extracomment>Advice under a microphone error. The arrows are the path in Windows Settings; &quot;Browse…&quot; is the Task tab&apos;s button for choosing a file.</extracomment>
        <translation>请尝试其他麦克风（Windows 设置 → 系统 → 声音 → 输入），或用其他应用录音，然后通过“浏览…”打开该文件。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3736"/>
        <source>Microphone error</source>
        <translation>麦克风错误</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3762"/>
        <source>Live transcription stopped</source>
        <extracomment>Title of the warning shown when the live engine ends on its own during a recording (the recording is then stopped too).</extracomment>
        <translation>实时转录已停止</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3764"/>
        <source>The live transcription engine could not be started, so recording was stopped.</source>
        <translation>实时转录引擎无法启动，因此录音已停止。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3766"/>
        <source>The live transcription engine stopped unexpectedly, so recording was stopped.</source>
        <translation>实时转录引擎意外停止，因此录音已停止。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3830"/>
        <source>Nothing was recorded, so there is nothing to transcribe.</source>
        <translation>没有录到任何内容，因此没有可转录的内容。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3907"/>
        <source>Live recording queued — it will be transcribed after the current run finishes.</source>
        <translation>实时录音已加入队列——将在当前运行结束后进行转录。</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="4044"/>
        <location filename="../task_tab.py" line="5508"/>
        <source>%n more file(s) queued</source>
        <translation>
            <numerusform>还有 %n 个文件排队中</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4065"/>
        <source>Remove from queue</source>
        <translation>从队列中移除</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3943"/>
        <location filename="../task_tab.py" line="4178"/>
        <source>Stopped. Your live recording is kept in {folder} (deleted automatically after %n hour(s)) — press Start to transcribe it, or ✕ to discard it.</source>
        <translation>
            <numerusform>已停止。你的实时录音保存在 {folder} 中（%n 小时后自动删除）——点击“开始”即可转录，或点击 ✕ 将其删除。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4196"/>
        <source>Choose a folder to save the result in</source>
        <translation>选择保存结果的文件夹</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4360"/>
        <source>no VAD</source>
        <extracomment>Task tab chip: Settings -&gt; VAD filter is off. Keep &quot;VAD&quot; as is and keep it short.</extracomment>
        <translation>无 VAD</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4366"/>
        <source>beam {size}</source>
        <extracomment>Task tab chip: the beam size setting, e.g. &quot;beam 5&quot;. {size} is the number. Keep it short.</extracomment>
        <translation>束宽 {size}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4375"/>
        <source>Translate → EN</source>
        <extracomment>Task tab chip: Settings -&gt; &quot;Translate to English&quot; is on. &quot;EN&quot; is the target language code; keep the chip short.</extracomment>
        <translation>翻译 → EN</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4379"/>
        <source>Offline</source>
        <extracomment>Task tab chip shown while Settings -&gt; General -&gt; Offline mode is on (no downloads, no network). Keep it one short word.</extracomment>
        <translation>离线</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4425"/>
        <source>⛔ Expected load ~{needed} GB exceeds available VRAM ({vram} GB). Pick a lighter model or a cheaper precision.</source>
        <translation>⛔ 预计占用约 {needed} GB，超出可用 VRAM（{vram} GB）。请选择更轻量的模型或更经济的精度。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4438"/>
        <source>⚠ Expected load ~{needed} GB is close to the VRAM limit ({vram} GB). Keep other heavy apps closed.</source>
        <translation>⚠ 预计占用约 {needed} GB，接近 VRAM 上限（{vram} GB）。请关闭其他占用较大的程序。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4444"/>
        <source>⛔ float16 isn&apos;t supported on CPU — pick int8 (fast) or float32 (slow and very heavy).</source>
        <translation>⛔ CPU 不支持 float16——请选择 int8（速度快）或 float32（速度慢、负载很重）。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4449"/>
        <source>⚠ Model {model} runs very slowly on CPU: an hour of audio can take several hours to process.</source>
        <translation>⚠ 模型 {model} 在 CPU 上运行非常慢：一小时的音频可能需要处理数小时。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4455"/>
        <source>⚠ Expected load ~{needed} GB is large for {ram} GB of RAM — the system may start swapping and hang.</source>
        <translation>⚠ 预计占用约 {needed} GB，对 {ram} GB 内存来说偏大——系统可能开始使用交换空间并卡死。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4466"/>
        <source>⚠ Beam size {beam} will noticeably slow things down.</source>
        <translation>⚠ 束宽（beam size）为 {beam} 会明显拖慢处理速度。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4474"/>
        <source>⛔ Model {model} isn&apos;t downloaded yet, and Offline mode is on — the run will fail. Turn off Offline mode in Settings → General to download it (~{mb} MB).</source>
        <translation>⛔ 模型 {model} 尚未下载，且离线模式已开启——运行将失败。请在“设置 → 常规”中关闭离线模式，以下载该模型（约 {mb} MB）。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4479"/>
        <source>ℹ Model {model} isn&apos;t downloaded yet — needs ~{mb} MB and an internet connection.</source>
        <translation>ℹ 模型 {model} 尚未下载——需要约 {mb} MB 空间及网络连接。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4502"/>
        <source>⚠ Summary model {model} isn&apos;t downloaded yet, and Offline mode is on — no summary will be made. Turn off Offline mode in Settings → General to download it (~{gb} GB).</source>
        <translation>⚠ 摘要模型 {model} 尚未下载，且离线模式已开启——将不会生成摘要。请在“设置 → 常规”中关闭离线模式，以下载该模型（约 {gb} GB）。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4508"/>
        <source>ℹ Summary model {model} isn&apos;t downloaded yet — the first summary downloads ~{gb} GB and needs an internet connection.</source>
        <translation>ℹ 摘要模型 {model} 尚未下载——生成第一份摘要时将下载约 {gb} GB，并需要网络连接。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4530"/>
        <source>⛔ No Hugging Face token found — diarization won&apos;t be able to download its model. Set the HF_TOKEN environment variable or sign in with “hf auth login”.</source>
        <translation>⛔ 未找到 Hugging Face 令牌——说话人分离将无法下载其模型。请设置环境变量 HF_TOKEN，或使用“hf auth login”登录。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5727"/>
        <source>Elapsed: {time}</source>
        <extracomment>Progress timer. {time} is the elapsed time, H:MM:SS or M:SS (Latin digits).</extracomment>
        <translation>已用时间：{time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5731"/>
        <source>Elapsed: {elapsed}   |   Remaining (approx.): {remaining}</source>
        <extracomment>Progress timer with an estimate. {elapsed} and {remaining} are times, H:MM:SS or M:SS (Latin digits); the &quot;|&quot; only separates the two parts.</extracomment>
        <translation>已用时间：{elapsed}   |   预计剩余：{remaining}</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="5931"/>
        <source>Stopped (code {code}). Your live recording is kept in {folder} (deleted automatically after %n hour(s)) — press Start to retry, or ✕ to discard it.</source>
        <translation>
            <numerusform>已停止（代码 {code}）。你的实时录音保存在 {folder} 中（%n 小时后自动删除）——点击“开始”可重试，或点击 ✕ 将其删除。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4639"/>
        <location filename="../task_tab.py" line="4654"/>
        <location filename="../task_tab.py" line="4662"/>
        <location filename="../task_tab.py" line="4669"/>
        <location filename="../task_tab.py" line="4676"/>
        <source>No transcript available yet — finish a run first.</source>
        <translation>暂无可用的转录文本——请先完成一次运行。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4652"/>
        <source>This transcript has no speaker labels — there are no speakers to rename.</source>
        <translation>此转录文本没有说话人标签——没有可重命名的说话人。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4758"/>
        <location filename="../task_tab.py" line="4795"/>
        <location filename="../task_tab.py" line="4846"/>
        <source>Nothing to export</source>
        <translation>没有可导出的内容</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4760"/>
        <location filename="../task_tab.py" line="4797"/>
        <location filename="../task_tab.py" line="4848"/>
        <source>No transcript result available to export — run a transcription first (or check that its _result.json file still exists).</source>
        <translation>没有可用于导出的转录结果——请先运行一次转录（或确认其 _result.json 文件仍然存在）。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4770"/>
        <source>Couldn&apos;t export DOCX</source>
        <translation>无法导出 DOCX</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4772"/>
        <location filename="../task_tab.py" line="4809"/>
        <source>Export failed while writing to disk: {error}

Check that the destination isn&apos;t open in another program and is writable, then try again.</source>
        <translation>导出写入磁盘失败：{error}

请确认目标位置未在其他程序中打开，且可写，然后重试。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4778"/>
        <location filename="../task_tab.py" line="4814"/>
        <location filename="../task_tab.py" line="4871"/>
        <source>Exported {filename}</source>
        <translation>已导出 {filename}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4807"/>
        <source>Couldn&apos;t export PDF</source>
        <translation>无法导出 PDF</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4858"/>
        <source>Redacting…</source>
        <translation>正在脱敏…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4880"/>
        <source>Redaction timed out — nothing exported</source>
        <translation>脱敏超时——未导出任何内容</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4887"/>
        <source>Redaction timed out</source>
        <translation>脱敏超时</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4899"/>
        <source>Redaction failed — see message</source>
        <translation>脱敏失败——请查看消息</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4901"/>
        <source>Couldn&apos;t export redacted transcript</source>
        <translation>无法导出脱敏转录文本</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4903"/>
        <source>Export failed: {error}

Check that the destination isn&apos;t open in another program and is writable, then try again.</source>
        <translation>导出失败：{error}

请确认目标位置未在其他程序中打开，且可写，然后重试。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5039"/>
        <source>Stopping summary…</source>
        <translation>正在停止摘要生成…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="2921"/>
        <location filename="../task_tab.py" line="6366"/>
        <source>Detect automatically or set the count; 1 = no speaker labels</source>
        <translation>自动检测或设置数量；1 = 无说话人标签</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3268"/>
        <source>Couldn&apos;t delete the live recording (it may be in use). Scribby deletes it automatically later.</source>
        <translation>无法删除实时录音（它可能正在使用中）。Scribby 稍后会自动将其删除。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3372"/>
        <location filename="../task_tab.py" line="4097"/>
        <source>Live recording discarded</source>
        <translation>实时录音已删除</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="3506"/>
        <source>Your live recording was deleted: it was kept for %n hour(s) without being transcribed.</source>
        <translation>
            <numerusform>你的实时录音已被删除：它已保留 %n 小时，但始终未被转录。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3538"/>
        <source>Live mode records new audio from your microphone, including the voices of anyone else on the call or in the room -- not just your own. They may not know this is happening, and recording other people without their knowledge or consent may be restricted or illegal where you are (recording-consent laws vary by country and state, and by context -- a casual conversation is often treated differently than a work call). Getting the appropriate consent from everyone being recorded is your responsibility, not something this app verifies for you.</source>
        <extracomment>DRAFT LEGAL WORDING awaiting legal review (recording-consent warning). Translate faithfully and conservatively: do not soften or strengthen any obligation, keep the &quot;may be restricted or illegal&quot; hedge. Any English change after legal review requires re-translating this message in every locale.</extracomment>
        <translation>实时模式会通过你的麦克风录制新的音频，包括通话中或房间里其他任何人的声音，而不仅仅是你自己的声音。他们可能并不知道正在录音，而在未经他人知情或同意的情况下录制他人声音，在你所在的地方可能受到限制或属于违法行为（关于录音同意的法律因国家和州而异，也因情境而异——随意交谈与工作通话往往会被区别对待）。获得所有被录音者的适当同意是你自己的责任，本应用不会替你核实这一点。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4063"/>
        <source>Discard live recording</source>
        <translation>删除实时录音</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4491"/>
        <source>ℹ The summary model {old} is no longer included, for licensing reasons. Summaries now use {new}; you can choose another model in Settings → Summarization.</source>
        <translation>ℹ 摘要模型 {old} 因许可原因不再随附。摘要现在使用 {new}；你可以在“设置 → 摘要生成”中选择其他模型。</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="4889"/>
        <source>Redaction took longer than %n second(s) and was stopped before finishing, so nothing was exported. This usually means one of the custom PII patterns in Settings → Privacy → &quot;PII masking&quot; is pathologically slow on this transcript&apos;s text — try removing or simplifying the most recently added one and export again.</source>
        <translation>
            <numerusform>脱敏耗时超过 %n 秒，在完成前已被停止，因此未导出任何内容。这通常意味着“设置 → 隐私 → 个人信息脱敏”中的某个自定义 PII 模式处理此转录文本时异常缓慢——请尝试删除或简化最近添加的那个模式，然后重新导出。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5023"/>
        <source>Check cancelled. Nothing was started.</source>
        <translation>检查已取消。未启动任何操作。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5055"/>
        <source>Choose an existing audio or video file</source>
        <translation>选择一个已存在的音频或视频文件</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5076"/>
        <source>Possible problems</source>
        <translation>可能存在的问题</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5077"/>
        <source>Serious warnings were found:

{warnings}

Run anyway?</source>
        <translation>发现了严重警告：

{warnings}

仍要运行吗？</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3022"/>
        <location filename="../task_tab.py" line="5132"/>
        <location filename="../task_tab.py" line="5194"/>
        <source>Checking access to the speaker model…</source>
        <translation>正在检查对说话人模型的访问权限…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3039"/>
        <location filename="../task_tab.py" line="6386"/>
        <source>Open transcript</source>
        <translation>打开转录文本</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="3051"/>
        <location filename="../task_tab.py" line="6385"/>
        <source>Open folder</source>
        <translation>打开文件夹</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4409"/>
        <source>⛔ GPU is selected, but no working CUDA was detected — the run will almost certainly fail. Switch Device to CPU in Settings → Recognition.</source>
        <translation>⛔ 已选择 GPU，但未检测到可用的 CUDA——本次运行几乎必定会失败。请在“设置 → 识别”中将“设备”切换为 CPU。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4419"/>
        <source>⛔ {engine} needs ~{needed} GB of video memory, and this graphics card has {vram} GB. Switch Device to CPU in Settings → Recognition.</source>
        <extracomment>{engine} is GigaAM or Parakeet, which have no smaller model to pick, or Whisper when even its smallest does not fit.</extracomment>
        <translation>⛔ {engine} 需要约 {needed} GB 显存，而此显卡只有 {vram} GB。请在“设置 → 识别”中将“设备”切换为 CPU。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4433"/>
        <source>If the recording has one speaker, set Speakers to “Exact” and 1: without speaker detection it needs ~{needed} GB.</source>
        <extracomment>Added after a &quot;not enough video memory&quot; warning. &quot;Speakers&quot; and &quot;Exact&quot; are the control&apos;s label and option on the Task tab.</extracomment>
        <translation>如果录音中只有一位说话人，请将“说话人”设为“精确”= 1：不进行说话人检测时需要约 {needed} GB。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4461"/>
        <source>⚠ Model {model} is weak on Hindi: it makes more mistakes and can skip whole sentences. For Hindi, large-v3 is better.</source>
        <translation>⚠ 模型 {model} 识别印地语的效果较差：错误更多，还可能漏掉整句话。识别印地语时，large-v3 更好。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="4596"/>
        <source>■  Stop</source>
        <translation>■  停止</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5201"/>
        <source>Downloading a model…</source>
        <translation>正在下载模型…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5208"/>
        <source>Downloading the speech recognition model (~{gb} GB). This happens only once.</source>
        <translation>正在下载语音识别模型（约 {gb} GB）。只需下载一次。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5212"/>
        <source>Downloading the speaker identification model. This happens only once.</source>
        <translation>正在下载说话人模型。只需下载一次。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5218"/>
        <source>Couldn&apos;t reach the model download server. Check your internet connection and run again.</source>
        <translation>无法连接到模型下载服务器。请检查网络连接后重新运行。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5221"/>
        <source>The model download didn&apos;t finish. See the details below.</source>
        <translation>模型下载未完成。详情见下方。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5229"/>
        <source>Stopped: the GPU ran out of memory. Switch Device to CPU in Settings → Recognition, or close other GPU-heavy programs. Details are in the log below.</source>
        <extracomment>As the next message, for a run with GigaAM or Parakeet: they have no smaller Model or lighter Precision to choose.</extracomment>
        <translation>已停止：GPU 内存不足。请在“设置 → 识别”中将“设备”切换为 CPU，或关闭其他大量占用 GPU 的程序。详细信息见下方日志。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5236"/>
        <source>Stopped: the GPU ran out of memory. Choose a smaller Model or a lighter Precision in Settings → Recognition, or close other GPU-heavy programs. Details are in the log below.</source>
        <extracomment>Status line after a transcription failed because the graphics card (GPU) ran out of memory. &quot;Settings → Recognition&quot;, &quot;Model&quot; and &quot;Precision&quot; are the names of that settings page and its controls.</extracomment>
        <translation>已停止：GPU 内存不足。请在“设置 → 识别”中选择更小的“模型”或更轻量的“精度”，或关闭其他大量占用 GPU 的程序。详细信息见下方日志。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5244"/>
        <source>Stopped: the GPU (CUDA) isn&apos;t working on this computer. Switch Device to CPU in Settings → Recognition, or update the NVIDIA driver. Details are in the log below.</source>
        <extracomment>Status line after a transcription failed because CUDA (the NVIDIA GPU runtime, keep the name) doesn&apos;t work: no GPU, a driver or library error. &quot;Settings → Recognition&quot; and &quot;Device&quot; are the names of that settings page and its control.</extracomment>
        <translation>已停止：GPU（CUDA）在这台电脑上无法正常工作。请在“设置 → 识别”中将“设备”切换为 CPU，或更新 NVIDIA 驱动程序。详细信息见下方日志。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5314"/>
        <source>Batch paused: speaker identification isn&apos;t set up. Fix it, then press Start.</source>
        <translation>批处理已暂停：说话人识别尚未设置。请解决后点击“开始”。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5338"/>
        <source>Not started: speaker identification isn&apos;t ready.</source>
        <extracomment>TaskTab status line after Start with speaker labels failed the Hugging Face access check (no token, invalid token, no access, or Hugging Face unreachable) and the user closed the setup dialog without starting. &quot;isn&apos;t ready&quot; covers all of these causes, not only &quot;not configured&quot;; keep it that general.</extracomment>
        <translation>未启动：说话人识别尚未就绪。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5401"/>
        <source>Check cancelled, but the pasted token stayed in the Hugging Face token file.</source>
        <extracomment>TaskTab status line, shown after the user closed the speaker setup dialog while a pasted token was being saved and putting the token file back failed. &quot;Hugging Face token file&quot; as elsewhere.</extracomment>
        <translation>检查已取消，但你粘贴的令牌仍保留在 Hugging Face 令牌文件中。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5469"/>
        <source>Replace edited transcript?</source>
        <translation>替换已编辑的转录文本？</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5471"/>
        <source>A transcript of &quot;{filename}&quot; with renamed speakers already exists in:
{folder}

Running it again replaces that transcript, and the speaker names you entered will be lost. Replace it?</source>
        <translation>已存在一份重命名过说话人的“{filename}”转录文本，位于：
{folder}

再次运行会替换该转录文本，你输入的说话人名称将会丢失。要替换吗？</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5498"/>
        <source>Starting (loading the model may take a while)…</source>
        <translation>正在启动（加载模型可能需要一些时间）…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5508"/>
        <source>last file in this batch</source>
        <translation>本批次的最后一个文件</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5509"/>
        <source>▶ Batch: {filename} — {more}</source>
        <translation>▶ 批处理：{filename} — {more}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5577"/>
        <source>No news from the speech engine for {time}. It may still be downloading or loading the model. If this doesn&apos;t change in a few minutes, press Stop and try again.</source>
        <extracomment>Status line, shown (not a dialog) when the speech engine has printed nothing for a while; the run keeps going. {time} is how long, M:SS or H:MM:SS (Latin digits). &quot;Stop&quot; is the Stop button.</extracomment>
        <translation>语音识别引擎已有 {time} 没有新消息。它可能仍在下载或加载模型。如果几分钟后仍无变化，请按“停止”并重试。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5649"/>
        <source>Speech recognition</source>
        <translation>语音识别</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5651"/>
        <source>Speaker detection</source>
        <translation>说话人检测</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5653"/>
        <source>Assembling result</source>
        <translation>正在整理结果</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5668"/>
        <source>{title}{sub_suffix}: {percent:.0f}%</source>
        <translation>{title}{sub_suffix}：{percent:.0f}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5851"/>
        <location filename="../task_tab.py" line="6218"/>
        <source>Done</source>
        <translation>完成</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5852"/>
        <location filename="../task_tab.py" line="6148"/>
        <source>Took: {time}</source>
        <translation>耗时：{time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5944"/>
        <source>Stopped.</source>
        <extracomment>Status line after the user pressed Stop during a transcription.</extracomment>
        <translation>已停止。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5946"/>
        <source>Stopped by you.</source>
        <extracomment>Log line after the user pressed Stop during a transcription.</extracomment>
        <translation>已由你停止。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5957"/>
        <source>Stopped with an error (code {code}) — see the log below</source>
        <translation>因错误而停止（代码 {code}） — 见下方日志</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5958"/>
        <source>Stopped after: {time}</source>
        <translation>停止于：{time}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="5982"/>
        <source>Summarizing — starting…</source>
        <translation>摘要生成 — 开始…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6007"/>
        <source>Downloading model</source>
        <translation>正在下载模型</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6009"/>
        <source>Loading model</source>
        <translation>正在加载模型</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6011"/>
        <source>Generating summary</source>
        <translation>正在生成摘要</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6024"/>
        <source>Summarizing — {title}: {percent:.0f}%</source>
        <translation>摘要生成 — {title}：{percent:.0f}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6033"/>
        <source>one-time download of ~{gb} GB</source>
        <translation>一次性下载约 {gb} GB</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6043"/>
        <source>the first summary after Scribby starts can take up to a minute while the graphics card gets ready; later ones are much faster.</source>
        <translation>Scribby 启动后的第一份摘要最多可能需要一分钟，期间显卡正在准备就绪；之后的摘要会快得多。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6055"/>
        <source>Done — summary ready</source>
        <translation>完成 — 摘要已就绪</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6070"/>
        <source>Done (summary failed — see Details)</source>
        <translation>完成（摘要生成失败 — 见“详细信息”）</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6087"/>
        <source>Done (summary cancelled)</source>
        <translation>完成（摘要生成已取消）</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6154"/>
        <source>Writing the summary… {percent}%</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card while the summary is generated.</extracomment>
        <translation>正在生成摘要… {percent}%</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6157"/>
        <source>Summary saved</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card: the summary file is on disk.</extracomment>
        <translation>摘要已保存</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6161"/>
        <source>No summary — see Details</source>
        <extracomment>Line in the &quot;Transcript ready&quot; card: the summary failed or was stopped. &quot;Details&quot; is the button below that opens the log.</extracomment>
        <translation>没有摘要 — 见“详细信息”</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6224"/>
        <source>Ready to start</source>
        <translation>准备就绪，可以开始</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="6226"/>
        <source>No file selected</source>
        <translation>未选择文件</translation>
    </message>
</context>
<context>
    <name>TranscriptWindow</name>
    <message>
        <location filename="../task_tab.py" line="1475"/>
        <source>Transcript</source>
        <translation>转录文本</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1475"/>
        <source>Summary</source>
        <translation>摘要</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1477"/>
        <source>Search transcript…</source>
        <translation>搜索转录文本…</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1481"/>
        <source>Transcript not available — couldn&apos;t find or read the transcript output files (_result.json or .srt). Check the Log panel for details.</source>
        <extracomment>Shown instead of the transcript when it could not be loaded. &quot;_result.json&quot; and &quot;.srt&quot; are file names/extensions, keep them as is.</extracomment>
        <translation>转录文本不可用 — 找不到或无法读取转录输出文件（_result.json 或 .srt）。详情请查看日志面板。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1483"/>
        <source>No lines match your search.</source>
        <translation>没有与搜索匹配的行。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1492"/>
        <source>Scribby — Transcript — {title_hint}</source>
        <extracomment>Window title. {title_hint} is the transcript&apos;s output file name (e.g. &quot;meeting_transcript_speakers.txt&quot;); keep it verbatim.</extracomment>
        <translation>Scribby — 转录文本 — {title_hint}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1494"/>
        <source>Scribby — Transcript</source>
        <translation>Scribby — 转录文本</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1500"/>
        <source>All</source>
        <extracomment>Speaker filter chip that shows the lines of every speaker (the other chips are the speaker codes S1, S2, ...).</extracomment>
        <translation>全部</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1581"/>
        <source>Summary wasn&apos;t enabled for this run. Turn on &quot;{setting}&quot; in Settings, then run the transcription again.</source>
        <extracomment>{setting} is the name of the &quot;Generate summary&quot; switch in Settings, inserted already translated; keep the quotes around it (use your language&apos;s quotation marks).</extracomment>
        <translation>此次运行未启用摘要。请在设置中开启“{setting}”，然后重新运行转录。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1588"/>
        <source>Generating summary… {percent}%

This can take a while the first time (downloading and loading the model).</source>
        <extracomment>{percent} is a whole number 0-100 (Latin digits). The &quot;%&quot; sign is part of this text: place and space it as your language writes percentages.</extracomment>
        <translation>正在生成摘要… {percent}%

首次可能需要较长时间（下载并加载模型）。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1595"/>
        <source>(empty summary)</source>
        <translation>（空摘要）</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1599"/>
        <source>Summary failed: {error}</source>
        <extracomment>{error} is the reason, already translated (an error text from the system or a library inside it stays English); keep it as is.</extracomment>
        <translation>无法生成摘要：{error}</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1602"/>
        <source>Summary generation was cancelled.</source>
        <translation>摘要生成已取消。</translation>
    </message>
    <message>
        <location filename="../task_tab.py" line="1604"/>
        <source>The summary will be generated after transcription finishes.</source>
        <translation>摘要将在转录完成后生成。</translation>
    </message>
    <message numerus="yes">
        <location filename="../task_tab.py" line="1741"/>
        <source>Showing {shown} of %n line(s)</source>
        <extracomment>Line counter above the transcript. %n is the TOTAL number of lines and picks the plural form (e.g. ru &quot;из %n строки/строк&quot;); {shown} is how many of them match the current search/speaker filter (0 to %n).</extracomment>
        <translation>
            <numerusform>显示 {shown} 行，共 %n 行</numerusform>
        </translation>
    </message>
</context>
<context>
    <name>UpdateNoticeBar</name>
    <message>
        <location filename="../main.py" line="337"/>
        <source>Scribby {version} is available.</source>
        <extracomment>Notice bar at the top of the main window after the weekly check. {version} is the new version, digits and dots like 0.2.0.</extracomment>
        <translation>Scribby {version} 现已可用。</translation>
    </message>
    <message>
        <location filename="../main.py" line="341"/>
        <source>Open release page</source>
        <extracomment>Notice bar button: opens the Scribby releases page on GitHub.</extracomment>
        <translation>打开发布页面</translation>
    </message>
    <message>
        <location filename="../main.py" line="344"/>
        <source>Close</source>
        <extracomment>Notice bar button: hides the notice (it returns after the next weekly check).</extracomment>
        <translation>关闭</translation>
    </message>
    <message>
        <location filename="../main.py" line="346"/>
        <source>Close the update notice</source>
        <extracomment>Screen-reader name of the notice bar&apos;s &quot;Close&quot; button.</extracomment>
        <translation>关闭更新通知</translation>
    </message>
</context>
<context>
    <name>_ScrollableModalDialog</name>
    <message>
        <location filename="../main.py" line="170"/>
        <location filename="../main.py" line="182"/>
        <source>Done</source>
        <translation>完成</translation>
    </message>
</context>
</TS>
