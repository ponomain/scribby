# Benchmarks

How fast Scribby's recognition models are on a GPU and on a CPU, how much GPU
memory they need, and how many mistakes they make.

<!-- generated:machine -->

Measured on 2026-12-30 and 2026-12-31 on a laptop with an NVIDIA GeForce RTX 5070 Ti Laptop GPU (12 GB), an Intel(R) Core(TM) Ultra 9 275HX (24 cores), 31 GB of RAM and Windows 11.

<!-- /generated -->

These are results from one machine with a fast processor. A slower computer
will give different times, above all on the CPU.

## Choosing a model

Whisper runs here at `float16` on the GPU and `int8` on the CPU. Times are
seconds of recognition per minute of audio, so lower is faster.

<!-- generated:summary -->

| Model | GPU, s/min | CPU, s/min | GPU memory, GB | With speaker labels, GB | Errors ru, % | Errors en, % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Whisper large-v3 | 3.4 | 26.6 | 4.2 | 7.8 | 5.1 | 5.3 |
| Whisper large-v3-turbo | 1.3 | 12.0 | 2.3 | 6.1 | 4.4 | 7.9 |
| Whisper small | 1.7 | 5.6 | 0.8 | – | 10.6 | 8.6 |
| Parakeet v3 | 1.1 | 1.3 | 2.6 | 4.0 | 6.5 | 6.5 |
| GigaAM v4 | 0.9 | 0.8 | 1.3 | 4.0 | 2.7 | 5.1 |

<!-- /generated -->

A dash means not measured.

- Language comes first: GigaAM recognizes only Russian and English, Parakeet
  [25 languages](using.md#gigaam-and-parakeet).
- In Bengali no Whisper model gave a usable transcript: about 80 to 100% of the
  words were wrong. In Urdu `large-v3` and `large-v3-turbo` got about one word
  in five wrong, `small` one in three ([recognition errors](#recognition-errors)).
- On the CPU, GigaAM and Parakeet were much faster than Whisper. Running
  without a GPU is [not a supported setup](install.md#requirements).
- Whisper `large-v3` and `large-v3-turbo` gain the most from a GPU.
- If GPU memory is short, `int8_float16` lowers Whisper's use of it
  ([all settings](#all-settings)).

Whisper `tiny`, `base` and `medium` were not measured.

## Speed

![Bar chart of recognition time per minute of audio for five models on the GPU and on the CPU](images/bench-speed.svg)

The times cover recognition only. Loading the model and detecting speakers are
not included. GPU times include the warm-up of the first GPU computation, which
weighs more in a short recording like these than in a long one.

Speed is compared on Russian and English because every model was measured on
both. Whisper can be much slower in other languages: `large-v3` on the GPU at
`float16` took 3.1 s per minute in English, 9.3 in Bengali and 18.5 in Hindi.

## GPU memory

![Bar chart of peak GPU memory for five models, for recognition only and with speaker labels](images/bench-memory.svg)

This is the peak for the whole GPU minus what was in use before the start.
"Recognition only" is the higher of the Russian and English runs. In some other
languages Whisper used more, most of all in Hindi. "With speaker labels" comes
from the [meeting recordings](#wrong-speaker) and was measured for Whisper at
`float16` only.

PyTorch, which detects the speakers, takes more memory when more is free, so
the "With speaker labels" figures are not the least a card needs.

## All settings

Speed and GPU memory are for Russian and English; the other columns cover all
languages the model was measured on. On the CPU Whisper kept only about 4 of the
24 cores busy.

<!-- generated:settings -->

| Model | Device | Precision | Recognition, s/min | Model load, s | GPU memory, GB | RAM, GB | CPU cores busy |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Whisper large-v3 | GPU | `float16` | 3.4 | 3.0 | 4.2 | 3.8 | 2 |
| Whisper large-v3 | GPU | `int8_float16` | 4.2 | 4.9 | 2.3 | 4.0 | 2 |
| Whisper large-v3 | CPU | `int8` | 26.6 | 4.6 | – | 5.0 | 4 |
| Whisper large-v3-turbo | GPU | `float16` | 1.3 | 1.6 | 2.3 | 2.4 | 2 |
| Whisper large-v3-turbo | GPU | `int8_float16` | 1.4 | 2.6 | 1.3 | 2.7 | 2 |
| Whisper large-v3-turbo | CPU | `int8` | 12.0 | 2.5 | – | 2.6 | 4 |
| Whisper small | GPU | `float16` | 1.7 | 0.6 | 0.8 | 1.5 | 2 |
| Whisper small | GPU | `int8_float16` | 1.9 | 0.9 | 0.6 | 1.5 | 2 |
| Whisper small | CPU | `int8` | 5.6 | 0.9 | – | 1.7 | 4 |
| Parakeet v3 | GPU | `fp16` | 1.1 | 1.8 | 2.6 | 2.3 | 1 |
| Parakeet v3 | CPU | `fp16` | 1.3 | 3.2 | – | 4.1 | 11 |
| GigaAM v4 | GPU | `fp32` | 0.9 | 1.6 | 1.3 | 1.8 | 1 |
| GigaAM v4 | CPU | `int8` | 0.8 | 0.8 | – | 1.2 | 5 |

<!-- /generated -->

## Recognition errors

![Table chart of the percentage of errors in 13 languages for five models on the GPU, with 95% intervals](images/bench-errors.svg)

The error rate is the number of wrong, missing and extra words as a percentage
of the words in the reference text. For Hindi (`hi`), Japanese (`ja`) and
Chinese (`zh`) it counts characters, so those columns cannot be compared with
the others. Upper and lower case, punctuation and numbers are left out. A word
written another way than in the reference, for example in kana instead of
kanji, counts as an error.

<!-- generated:errors -->

| Model | Device | Precision | en | ru | de | es | fr | pt | id | ar | bn | ur | hi | ja | zh |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whisper large-v3 | GPU | `float16` | 5.3 | 5.1 | 6.2 | 2.8 | 7.1 | 3.8 | 7.0 | 7.5 | 85.7 | 20.6 | 16.7 | 4.2 | 11.5 |
| Whisper large-v3 | GPU | `int8_float16` | 8.6 | 4.1 | 2.4 | 2.8 | 7.1 | 3.8 | 7.3 | 7.8 | 79.6 | 20.8 | 8.6 | 5.8 | 10.8 |
| Whisper large-v3 | CPU | `int8` | 8.6 | 4.4 | 6.5 | 2.8 | 7.5 | 3.8 | 6.7 | 6.0 | 85.4 | 20.5 | 8.1 | 5.0 | 11.2 |
| Whisper large-v3-turbo | GPU | `float16` | 7.9 | 4.4 | 3.4 | 2.8 | 6.8 | 4.1 | 8.5 | 7.2 | 86.4 | 21.6 | 16.8 | 5.4 | 8.4 |
| Whisper large-v3-turbo | GPU | `int8_float16` | 5.8 | 4.8 | 3.8 | 2.3 | 7.3 | 4.1 | 8.2 | 7.2 | 84.8 | 21.7 | 17.0 | 5.7 | 8.6 |
| Whisper large-v3-turbo | CPU | `int8` | 5.3 | 4.1 | 4.1 | 2.3 | 6.8 | 4.4 | 8.8 | 7.2 | 88.6 | 21.6 | 9.6 | 5.4 | 8.8 |
| Whisper small | GPU | `float16` | 8.6 | 10.6 | 7.2 | 4.1 | 15.2 | 7.0 | 15.5 | 20.4 | 100.0 | 35.3 | 36.8 | 11.2 | 13.7 |
| Whisper small | GPU | `int8_float16` | 7.9 | 11.3 | 6.5 | 6.2 | 14.8 | 15.5 | 16.4 | 21.6 | 100.0 | 35.9 | 36.8 | 10.8 | 12.1 |
| Whisper small | CPU | `int8` | 8.1 | 11.6 | 6.9 | 4.4 | 16.0 | 15.0 | 14.6 | 19.5 | 100.0 | 35.2 | 34.0 | 10.7 | 14.8 |
| Parakeet v3 | GPU | `fp16` | 6.5 | 6.5 | 3.4 | 2.1 | 6.4 | 7.0 | – | – | – | – | – | – | – |
| Parakeet v3 | CPU | `fp16` | 6.5 | 6.5 | 3.4 | 2.1 | 6.6 | 7.0 | – | – | – | – | – | – | – |
| GigaAM v4 | GPU | `fp32` | 5.1 | 2.7 | – | – | – | – | – | – | – | – | – | – | – |
| GigaAM v4 | CPU | `int8` | 5.8 | 3.1 | – | – | – | – | – | – | – | – | – | – | – |

<!-- /generated -->

A dash means the model was not measured on that language.

Each language has only about 3 minutes of speech. One skipped sentence moves
the rate by several points, so do not rank models or precisions whose values
are close. The 95% intervals for every value are in
[results.json](../benchmarks/results.json) (`ci95`).

## Wrong speaker

![Bar chart of the percentage of words given to the wrong speaker for four models](images/bench-speakers.svg)

The recordings are four English meetings with four people each. Scribby was not
told the number of speakers.

<!-- generated:speakers -->

| Model | Wrong speaker, % | Per meeting, % | Words compared | Recognition, s/min | Whole run, s/min |
| --- | ---: | ---: | ---: | ---: | ---: |
| Whisper large-v3 | 3.3 | 2.3 to 6.6 | 74% | 2.51 | 4.5 |
| Whisper large-v3-turbo | 2.8 | 1.9 to 6.0 | 75% | 0.95 | 2.8 |
| Parakeet v3 | 3.5 | 2.9 to 6.5 | 82% | 0.78 | 2.9 |
| GigaAM v4 | 2.1 | 1.5 to 4.2 | 74% | 0.65 | 2.7 |

<!-- /generated -->

Only words that Scribby recognized and that also appear in the manual
transcript at about the same time are compared. "Words compared" is their share
of the manual transcript, so words the model missed or got wrong do not count
as speaker mistakes. "Whole run" is the time from starting the program to its
end, including model loading and speaker detection. Each meeting was run once,
and four meetings are too few to rank models whose values are close.

## Test data

The recordings are not in the repository.

**[FLEURS](https://huggingface.co/datasets/google/fleurs)** (`google/fleurs`,
test split) is used for speed and recognition errors: sentences read aloud.
Conneau et al., [arXiv 2205.12446](https://arxiv.org/abs/2205.12446), licence
CC BY 4.0.

<!-- generated:fleurs -->

| Code | Language | FLEURS folder | Clips | Speech, min | Compared text |
| --- | --- | --- | ---: | ---: | ---: |
| `en` | English | `en_us` | 20 | 3.1 | 430 words |
| `ru` | Russian | `ru_ru` | 15 | 3.1 | 293 words |
| `de` | German | `de_de` | 12 | 3.0 | 291 words |
| `es` | Spanish | `es_419` | 17 | 3.1 | 389 words |
| `fr` | French | `fr_fr` | 17 | 3.4 | 532 words |
| `pt` | Portuguese | `pt_br` | 13 | 3.0 | 341 words |
| `id` | Indonesian | `id_id` | 16 | 3.3 | 329 words |
| `ar` | Arabic | `ar_eg` | 16 | 3.3 | 334 words |
| `bn` | Bengali | `bn_in` | 14 | 3.2 | 280 words |
| `ur` | Urdu | `ur_pk` | 19 | 3.2 | 529 words |
| `hi` | Hindi | `hi_in` | 15 | 3.0 | 1626 characters |
| `ja` | Japanese | `ja_jp` | 16 | 3.2 | 739 characters |
| `zh` | Chinese | `cmn_hans_cn` | 17 | 3.1 | 547 characters |

<!-- /generated -->

The clips of a language were brought to the same volume and joined into one
recording with 3 seconds of silence after each. Without the same volume,
Whisper skipped quiet sentences that followed loud ones. The added silence is
not counted in the seconds per minute.

**[AMI Meeting Corpus](https://groups.inf.ed.ac.uk/ami/corpus/)** is used for
wrong speakers: the headset microphones mixed into one track, and the manual
annotations 1.7. Licence CC BY 4.0. Meetings:

<!-- generated:ami -->

ES2004a (18 min), ES2004b (39 min), IS1009a (14 min), TS3003a (25 min).

<!-- /generated -->

## Method

Every measurement is a separate start of `transcribe_with_speakers.py`, the
program the GUI runs, with its default beam size and voice activity detection.
The language was given and no glossary was used. The FLEURS recordings were run
twice: times and memory are medians, error rates are averages. Package versions,
the driver version and the commit of every measurement are in
[results.json](../benchmarks/results.json).

## Repeating the measurements

You need Scribby [installed from source](install.md), an NVIDIA GPU and all the
models already downloaded, because the runs are offline. For the wrong-speaker
part that includes the [speaker model](speaker-labels.md). Run the commands in
the project folder.

1. Download the FLEURS clips, the first 3 minutes of each language:

   ```powershell
   venv312\Scripts\python.exe benchmarks\fetch_fleurs.py --out C:\bench\fleurs
   ```

2. Measure speed, memory and errors. The work folder receives transcripts and
   must be outside the project folder. If the run is interrupted, repeat the
   command: finished measurements are skipped. Both this command and the
   download take `--languages`, for example `--languages bn ja`.

   ```powershell
   venv312\Scripts\python.exe benchmarks\run.py speech --fleurs C:\bench\fleurs --work C:\bench\work
   ```

3. For wrong speakers, get the meetings listed above and the manual annotations
   1.7 from the AMI site. Put the `<meeting>.Mix-Headset.wav` files in one
   folder and point `--ami-words` at the `words` folder of the annotations:

   ```powershell
   venv312\Scripts\python.exe benchmarks\run.py speakers --ami-audio C:\bench\ami --ami-words C:\bench\annotations\words --work C:\bench\work --repeats 1
   ```

4. Count the errors. Without `--out` this overwrites `benchmarks\results.json`:

   ```powershell
   venv312\Scripts\python.exe benchmarks\score.py --work C:\bench\work --out C:\bench\results.json
   ```

To check that you have the same clips, compare `clips_sha256` in your file with
the one in the repository. The tables and charts on this page are made from
`benchmarks\results.json`:

```powershell
venv312\Scripts\python.exe benchmarks\make_report.py
```
