; Scribby installer texts (zh_CN). scribby.iss loads this file after Inno's own
; language file (MessagesFile in [Languages]); build.ps1 passes the folder as LangDir.
; %n = line break, %1..%3 = FmtMessage arguments.

[Messages]
; Inno's own question when unins000.exe is started directly (no /SILENT); its
; Yes/No buttons follow the Windows language. Texts: T16 UX triage, finding 33.
ConfirmUninstall=现在开始卸载 %1 吗？%n%n这是最后一次确认：卸载一旦开始，就无法取消。

[CustomMessages]
; Texts: local-ai-app-ux-designer, installer plan "Тексты задачи 10".
MsgBtnRetry=重试
MsgBtnClose=关闭
MsgBtnInstallAnyway=仍然安装(&I)
MsgBtnOpenLog=打开日志
MsgBtnShowDetails=显示详细信息
MsgBtnHideDetails=隐藏详细信息
MsgLogLocation=安装日志位于：%n%1
MsgWelcomeTitle=安装 Scribby %1
MsgWelcomeBody=Scribby 在你自己的电脑上转录音频，并标注说话人。你的音频不会离开这台电脑。%n%n此安装程序将：%n• 仅为你的 Windows 帐户安装 Scribby，安装位置为 %2——无需管理员权限；%n• 下载 Python 和程序所需的包：共几 GB，大约需要 15–30 分钟。%n%n你需要连接互联网，并准备约 13 GB 可用空间（之后模型最多还会再占用 14 GB）。建议使用 NVIDIA 显卡。
MsgUpdateTitle=将 Scribby 更新到 %2
MsgUpdateBody=这台电脑上已安装 Scribby %1。此安装程序会将其更新到 %2 版本。%n%n你的设置、已保存的转录文本和已下载的模型都保持不变，只更新程序文件和包。继续之前，请关闭 Scribby。
MsgRepairTitle=修复 Scribby %1
MsgRepairBody=Scribby %1 已安装。继续后，安装程序会检查它，并恢复缺失或损坏的部分。%n%n你的设置、已保存的转录文本和已下载的模型都保持不变。继续之前，请关闭 Scribby。
MsgLangPageTitle=Scribby 界面语言
MsgLangPageDesc=安装程序和 Scribby 使用的语言不同。之后你可以在 Scribby 的设置中更改。
MsgLangPageQuestion=Scribby 应使用哪种语言？
MsgLangKeep=保留 %1
MsgLangSwitch=切换到 %1
MsgLicenseNote=安装过程中会从互联网下载以下内容：Python（python-build-standalone）、来自 PyPI 的 Python 包、PyTorch，以及 NVIDIA cuBLAS（NVIDIA 许可证）。模型稍后在你首次使用时由 Scribby 自行下载。
MsgReadyBody=Scribby 将安装到：%n%1%n%n需要下载几 GB，大约需要 15–30 分钟。请保持电脑联网，并且不要让它进入睡眠状态。
MsgDowngradeTitle=已安装较新版本的 Scribby
MsgDowngradeBody=这台电脑上已安装 Scribby %1。此安装程序包含的是较旧的版本 %2，无法用旧版本替换新版本。%n%n未做任何更改。要继续使用 Scribby，像平常一样打开它即可。%n%n如果你确实需要 %2 版本：请先卸载 Scribby（设置 → 应用 → 已安装的应用 → Scribby → 卸载），然后再次运行此安装程序。
MsgPreflightTitle=正在检查你的电脑
MsgPreflightRunning=正在检查你的电脑：可用空间、显卡、网络连接，以及 Scribby 是否已打开…
MsgPreflightOk=一切就绪。点击“下一步”继续。
MsgPreflightBlockedTitle=暂时无法安装 Scribby。请解决下面的问题，然后点击“重试”。
MsgPreflightWarnTitle=可以安装 Scribby，但请先阅读以下内容：
MsgPreflightHelperFailed=安装程序未能完成对电脑的检查。请点击“重试”。如果再次出现此问题，请查看日志中的详细信息：%n%1
MsgBlockNoVcruntime=Windows 中缺少 Scribby 运行所需的 Microsoft Visual C++ Redistributable (x64)。此安装程序无法自行添加它，因为这需要管理员权限。%n%n1. 下载并运行此文件（或请这台电脑的管理员代为操作）：%nhttps://aka.ms/vs/17/release/vc_redist.x64.exe%n2. 运行完成后，回到这里并点击“重试”。%n%n缺少的文件：%1
MsgBlockDiskApp=驱动器 %3 上的可用空间不足。Scribby 在该驱动器上需要约 %2 GB，目前可用 %1 GB。%n%n请释放一些空间（例如清空回收站，或删除不需要的大文件），然后点击“重试”。
MsgWarnDiskProfile=驱动器 %2 上有 %1 GB 可用空间。之后 Scribby 会在这里存放语音识别模型和摘要模型（最多 14 GB），下载时空间可能不够。你可以现在安装，并在首次转录前释放空间。
MsgBlockPathLong=Scribby 安装文件夹的路径太长，Windows 无法处理（%1 个字符）。这通常是因为 Windows 用户名非常长。%n%n请让这台电脑的管理员在 Windows 中开启长路径支持，或使用名称较短的 Windows 帐户安装 Scribby。然后点击“重试”。
MsgBlockRunning=Scribby 已打开。请关闭所有 Scribby 窗口（包括实时模式），然后点击“重试”。
MsgWarnNoNvidia=未找到 NVIDIA 显卡。Scribby 是针对 NVIDIA 显卡开发和测试的。没有这类显卡时，程序会自动改用处理器转录——速度会慢很多，而且尚未经过充分测试。摘要也会在处理器上运行，只是更慢。
MsgBlockNoNvidia=未找到 NVIDIA 显卡。此版本的 Scribby 需要 NVIDIA 显卡，因此无法安装在这台电脑上。
MsgWarnDriverOld=你的 NVIDIA 驱动程序版本为 %1；Scribby 已在 %2 及更高版本上测试。Scribby 可能无法使用显卡。请从 nvidia.com 更新驱动程序（也可以在安装后再更新）。
MsgBlockNoNetwork=无法连接到 %1。安装过程中，Scribby 要从那里下载文件。%n%n请检查网络是否正常。如果你使用代理、VPN 或公司网络，请确认 %1 没有被屏蔽。然后点击“重试”。
MsgWarnNoTorchFiles=无法连接到 %1。安装过程中，语音识别引擎要从那里下载；如果防火墙、代理或公司网络屏蔽了 %1，这次下载可能会失败。你仍然可以安装；如果安装在这一步失败，请允许访问 %1，然后重新运行安装程序。
MsgWarnUiLanguageNotSaved=无法保存界面语言。Scribby 将以之前的语言启动。
MsgPyDownloadCaption=正在下载 Python（22 MB）
MsgPyDownloadDesc=Scribby 使用自带的 Python，放在它自己的文件夹中。电脑上的其他内容都不会改变。
MsgPyUnpacking=正在解压 Python…
MsgErrPyHash=下载的 Python 文件未通过安全检查（它与 Scribby 预期的文件不完全一致），可能在下载过程中损坏了。未安装任何内容。%n%n点击“重试”重新下载。如果反复出现此问题，可能是你的网络篡改了下载内容；请换一个网络试试。%n%n%1
MsgErrPyNetwork=无法下载 Python：连接失败。未安装任何内容。%n%n请检查网络连接，然后点击“重试”。%n%n%1
MsgErrPyInstall=Python 已下载，但无法解压到 Scribby 文件夹。之前的副本（如果有）已保留。%n%n请点击“重试”。如果仍然失败，请查看日志中的详细信息。%n%n%1
MsgInstallNote=这是耗时最长的部分：需要下载几 GB，可能要 15–30 分钟。即使下面这一行很久没有变化，安装程序也仍在工作——点击“显示详细信息”可以查看进度。此步骤无法取消。
MsgStageStarting=正在开始安装…
MsgStageCheck=正在检查这台电脑…
MsgStageShortcuts=正在检查快捷方式…
MsgStageEngine=正在安装语音识别引擎——这是最耗时的一步…
MsgStageGui=正在安装程序窗口——需要几分钟…
MsgStageVerify=正在检查已安装的包…
MsgStageShortcutsFinal=正在“开始”菜单和桌面上创建快捷方式…
MsgStageSummary=即将完成…
MsgErrTitle=Scribby 未完整安装
MsgErrTitleNotStarted=安装未完成
MsgErrExit2=安装已停止，因为这台电脑缺少一项必需的条件：%n%2%n%n请解决该问题，然后点击“重试”。%n%n%1
MsgErrExit3=Scribby 无法在程序文件夹中创建运行环境。请点击“重试”——安装程序会重新创建它。如果仍然失败，请重启电脑后再试一次。%n%n%1
MsgErrExit4=无法下载 Scribby 所需的包。请检查网络连接（如果使用代理或 VPN，也请一并检查），然后点击“重试”。%n%n%1
MsgErrExit5=Scribby 的文件已就位，但最终自检未通过，因此 Scribby 可能无法启动。%n%n请点击一次“重试”。如果再次出现此消息，说明部分程序文件已损坏：请点击“彻底重新安装”。它会删除 Scribby 的 Python 包并重新下载（最多约 2.5 GB，耗时与首次安装差不多）。你的设置、转录文本和语音识别模型都会保留。%n%n%1
MsgErrExit5Damaged=Scribby 的文件已就位，但部分 Python 包已损坏，因此 Scribby 可能无法启动。“重试”无法解决这个问题。%n%n请点击“彻底重新安装”。它会删除 Scribby 的 Python 包并重新下载（最多约 2.5 GB，耗时与首次安装差不多）。你的设置、转录文本和语音识别模型都会保留。%n%n%1
MsgBtnReinstallClean=彻底重新安装(&C)
MsgErrDetails=技术详细信息：%n%1
MsgFinishFailBody=Scribby 未完整安装。%n%n要再试一次，请重新运行此安装程序——它会从中断的地方继续。%n%n%1
MsgFinishFailBodyDamaged=Scribby 未完整安装：部分程序文件未通过最终检查。%n%n请重新运行此安装程序。如果它在同一项检查处停止，请在其窗口中点击“彻底重新安装”。%n%n%1
MsgPreflightHelperFailedNoLog=安装程序未能完成对电脑的检查。请点击“重试”。如果再次出现此问题，请重启电脑，然后重新运行安装程序。
MsgErrExitOther=安装过程中出现意外错误（代码 %2）。请点击“重试”。如果再次出现，请查看日志中的详细信息。%n%n%1
MsgErrElevated=请以普通用户身份运行 Scribby 安装程序，不要以管理员身份运行。关闭此窗口，然后重新双击安装程序。
MsgErrCustomDir=此安装程序始终将 Scribby 安装到以下文件夹：%n%1%n%n不支持其他文件夹（例如通过 /DIR= 命令行选项指定的文件夹）。未安装任何内容。请去掉该选项后重新运行安装程序。
MsgFinishTitle=Scribby 已安装
MsgFinishUpdatedTitle=Scribby 已更新到 %1
MsgFinishLaunch=启动 Scribby
MsgFinishModels=首次转录时，Scribby 会下载语音识别模型（最多 3 GB），这需要联网。摘要模型（最多 6.2 GB）会在你第一次请求生成摘要时下载。%n%n要标注说话人，Scribby 需要一个免费的 Hugging Face 令牌。安装程序不会向你索要它；需要时，Scribby 会告诉你如何获取。
MsgFinishUpdatedModels=已下载的模型会保留，不会重新下载。
MsgFinishWarnings=安装完成，但有警告：%n%1%n%n详细信息请查看日志。
; Uninstaller (windowed uninstall design, screen texts; UnErr*, UnLogLocation, UnBtnCancel
; and the size units are additions of the implementation).
UnTitle=卸载 Scribby
UnRunningBody=Scribby 已打开。请关闭所有 Scribby 窗口（包括实时模式），然后点击“重试”。未删除任何内容。
UnConfirmHead=将删除 Scribby 及其创建的所有内容：
UnItemProgram=程序及其 Python——%1
UnItemData=你的 Scribby 数据：设置、术语预设、自定义 PII 模式、摘要模板、声纹档案——%1
UnItemTemp=临时文件和安装日志——%1
UnItemShortcuts=“开始”菜单和桌面上的快捷方式
UnItemRecords=Windows 中关于 Scribby 的记录
UnItemEntry=“已安装的应用”中的 Scribby 条目
UnKept=已保存的转录文本和导出文件会保留。
UnLiveMove=实时录音将移动到 %1。
UnLiveStay=实时录音无法移动到“文档”（那里没有安全的文件夹），因此会留在 %1，Scribby 也只能部分卸载。请自行复制或删除该文件夹。
UnModelsCheck=同时删除 Scribby 的语音识别模型（%1）
UnModelsWarn=它们位于其他程序也可以共用的文件夹中。使用这些模型的程序会重新下载它们。
UnNoCancel=删除一旦开始，就无法取消。
UnBtnUninstall=卸载
UnBtnCancel=取消
UnStLive=正在将实时录音移动到“文档”…
UnStData=正在删除你的 Scribby 数据和临时文件…
UnStModels=正在删除语音识别模型（%1）…
UnStProgram=正在删除程序文件（%1）。这可能需要几分钟…
UnStFinish=正在删除快捷方式和 Windows 记录…
UnPreparing=正在准备卸载 Scribby…%n正在统计要删除的文件，通常只需几秒钟。
UnStStart=正在开始卸载…
UnDoneTitle=Scribby 已卸载
UnLeftHead=以下内容有意保留——如果不再需要，请自行删除：
UnLeftToken=如果你添加过 Hugging Face 令牌，请在 Hugging Face 网站上撤销它。
UnBtnToken=打开令牌页面
UnLeftCaches=pip 的下载缓存和 NVIDIA 驱动程序的缓存——其他程序也会使用它们。
UnLeftMic=麦克风权限：设置 → 隐私和安全性 → 麦克风。
UnLeftModels=共享 Hugging Face 文件夹中的语音识别模型（%1）。
UnLeftPin=Scribby 仍固定在任务栏上：右键单击它的图标，然后选择“从任务栏取消固定”。
UnKeptHead=未删除——Scribby 无法确认这些是它自己的文件，因此没有动它们：
UnKeptModelsNotTouched=未改动语音识别模型：Hugging Face 文件夹设置不是完整路径。
UnKeptMore=…以及另外 %1 项。完整列表请查看日志。
UnPartTitle=Scribby 仅部分卸载
UnPartBody=部分项目无法删除（例如某个文件正在使用中）。请关闭可能正在使用它们的程序，然后点击“重试”。你也可以稍后再完成：设置 → 应用 → 已安装的应用 → Scribby → 卸载。你的转录文本不受影响。
UnFailTitle=Scribby 未卸载
UnFailBody=无法卸载 Scribby。未删除任何内容。详细信息请查看日志。
UnErrElevated=请以普通用户身份运行 Scribby 卸载程序，不要以管理员身份运行。未删除任何内容。%n%n关闭此窗口，然后通过“设置 → 应用 → 已安装的应用”卸载 Scribby。
UnErrBroken=无法卸载 Scribby：缺少卸载所需的文件。未删除任何内容。%n%n请重新运行 Scribby 安装程序进行修复，然后再卸载 Scribby。
UnLogLocation=卸载日志位于：%n%1
UnDecimalSep=.
UnSizeGB=%1 GB
UnSizeMB=%1 MB
UnSizeKB=%1 KB
