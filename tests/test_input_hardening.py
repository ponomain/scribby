"""Regression tests for the input-file hardening added on 2026-09-20
(SECURITY-TRUST-BOUNDARY.md section 12, security audit of roadmap item C5).

What is pinned here:
  1. Only real audio/video *container* demuxers may be selected by libav's
     content probe (format_whitelist) -- a text script/manifest renamed to
     .mp4 must NOT be demuxed. Includes the concrete reproduction that led to
     the control: an ffconcat script makes plain decode_audio() read a
     sibling file the user never chose.
  2. Every format the app advertises still decodes with the whitelist on
     (mp4/mov/mkv/webm/avi are covered by test_video_input.py; the audio
     containers are covered here), regardless of what the file is *named*.
  3. Demuxers may only read local files (protocol_whitelist=file): a
     playlist/manifest pointing at a loopback URL never causes a connection,
     and pseudo-protocol "paths" (concat:, http://, data:, ...) are refused.
  4. A hard cap on decoded audio length (SCRIBBY_MAX_INPUT_HOURS) enforced on
     frames actually decoded, its exact boundary, and its env-var parsing
     failing SAFE.
  5. The restriction fails CLOSED if faster-whisper stops routing through a
     module-level `av`, and is always undone afterwards.
  6. Unusual-but-legal file names keep working with the restricted options.

Everything is generated in-process, harmless, and tiny. The "hostile" inputs
are plain-text scripts pointing at a benign local file or at a loopback
listener owned by the test -- not malformed media.

QA notes (2026-09-20 review):
  - The network tests use a loopback listener whose accept thread records a
    connection and closes it immediately (see _LoopbackProbe): no
    time.sleep() race, and -- important -- no hang if the whitelists are
    ever removed (an earlier draft that never answered made libav wait
    forever, turning a regression into a stuck suite). Each negative test has a positive control (a plain connect, and an
    UNrestricted libav open) proving the probe can actually see a connection.
  - Refusals assert `av.error.FFmpegError` (libav's own refusal), not bare
    `Exception`, so an unrelated TypeError/AttributeError from a broken
    wrapper cannot masquerade as "correctly refused".
"""
import gc
import os
import socket
import sys
import threading

import numpy as np
import pytest

from fixtures.audio import write_tone_wav
from fixtures.video import first_available_encoder, require_encoder, write_video_file

SR = 16000
BS = chr(92)  # a literal backslash, spelled out so no tool/editor can mangle it


def _ffmpeg_error():
    import av.error

    return av.error.FFmpegError


# --------------------------------------------------------------- helpers


def _write_audio_container(path, encoder, rate=48000, layout="mono", seconds=1.0, fmt=None, bit_rate=None):
    """Encodes a low-entropy tone into `path` with PyAV (container by
    extension, or `fmt` to force one). Returns path, or skips when this
    PyAV build lacks the encoder."""
    import av

    if first_available_encoder(encoder) is None:
        pytest.skip(f"no {encoder} encoder in this PyAV build")
    container = av.open(str(path), "w", format=fmt)
    try:
        stream = container.add_stream(encoder, rate=rate)
        stream.layout = layout
        if bit_rate:
            stream.bit_rate = bit_rate
        channels = len(av.AudioLayout(layout).channels)
        frame_size = 1152  # a size every encoder used below accepts
        total = int(seconds * rate)
        pts = 0
        while pts < total:
            n = min(frame_size, total - pts)
            t = np.arange(pts, pts + n) / rate
            tone = (np.sin(2 * np.pi * 440 * t) * 8000).astype(np.int16)
            data = np.repeat(tone[:, None], channels, axis=1).reshape(1, -1)
            frame = av.AudioFrame.from_ndarray(data, format="s16", layout=layout)
            frame.sample_rate = rate
            frame.pts = pts
            for packet in stream.encode(frame):
                container.mux(packet)
            pts += n
        for packet in stream.encode():
            container.mux(packet)
    finally:
        container.close()
    return path


def _write_concat_script(path, referenced):
    path.write_text(f"ffconcat version 1.0\nfile '{referenced}'\n", encoding="utf-8")
    return path


class _Frame:
    """Minimal stand-in for an av.AudioFrame as the duration cap sees it."""

    def __init__(self, samples, sample_rate):
        self.samples, self.sample_rate = samples, sample_rate


def _fake_container(frames, pulled=None):
    class Container:
        def decode(self, *a, **k):
            for frame in frames:
                if pulled is not None:
                    pulled.append(frame)
                yield frame

    return Container()


# ------------------------------------------- 1. probe cannot pick exotic demuxers


def test_control_unrestricted_decode_follows_an_ffconcat_reference(engine, tmp_path):
    """CONTROL for the two tests below: plain faster-whisper decode_audio()
    on a text file named .mp4 whose content is an ffconcat script decodes the
    SIBLING wav it references -- audio the user never picked. If a library
    upgrade ever stops this, the hardening tests below stop proving anything
    for ffconcat: SKIP (visible with -rs) so someone re-audits, rather than
    failing the suite on what is actually good news."""
    write_tone_wav(tmp_path / "victim.wav", duration_s=1.0)
    script = _write_concat_script(tmp_path / "innocent.mp4", "victim.wav")

    if len(engine.decode_audio(str(script), sampling_rate=SR)) == 0:
        pytest.skip("unrestricted libav no longer follows ffconcat scripts; re-audit the whitelist tests")


def test_ffconcat_script_is_refused(engine, tmp_path, capsys):
    write_tone_wav(tmp_path / "victim.wav", duration_s=1.0)
    script = _write_concat_script(tmp_path / "innocent.mp4", "victim.wav")

    with pytest.raises(_ffmpeg_error()):
        engine.decode_audio_or_explain(str(script), SR)

    assert "couldn't read" in capsys.readouterr().out


def test_ffconcat_script_referencing_subdir_is_refused(engine, tmp_path):
    (tmp_path / "sub").mkdir()
    write_tone_wav(tmp_path / "sub" / "a.wav", duration_s=0.5)
    script = _write_concat_script(tmp_path / "c.mp4", "sub/a.wav")

    with pytest.raises(_ffmpeg_error()):
        engine.decode_audio_or_explain(str(script), SR)


def test_ffconcat_script_referencing_absolute_path_is_refused(engine, tmp_path):
    """NOTE: ffconcat's own "safe" mode already rejects absolute paths, so
    this case would pass even without the whitelist -- it is kept as a cheap
    belt-and-braces case, the subdir test above is the discriminating one."""
    write_tone_wav(tmp_path / "a.wav", duration_s=0.5)
    script = _write_concat_script(tmp_path / "c.mp4", str(tmp_path / "a.wav").replace(BS, "/"))

    with pytest.raises(_ffmpeg_error()):
        engine.decode_audio_or_explain(str(script), SR)


def test_video_only_probe_does_not_demux_a_concat_script(engine, tmp_path):
    """The failure-path probe (_is_video_without_audio_track) re-opens the
    file after a decode error; it must be restricted too, or it would run
    the very demuxer the decode path just refused. `wrapper.mp4` references
    a real muted video: unrestricted, the probe would demux it and (wrongly)
    report "muted video"."""
    vcodec = require_encoder("libx264", "mpeg4")
    write_video_file(tmp_path / "silent.mp4", vcodec, require_encoder("aac"), audio_freqs=())
    script = _write_concat_script(tmp_path / "wrapper.mp4", "silent.mp4")

    assert engine._is_video_without_audio_track(str(script)) is False
    # ...while the same probe still recognises the real muted video.
    assert engine._is_video_without_audio_track(str(tmp_path / "silent.mp4")) is True


# --------------------------------- 2. legitimate audio containers still decode


AUDIO_CONTAINER_CASES = [
    (".flac", "flac", None, 48000, "mono", None),
    (".ogg", "libopus", None, 48000, "mono", None),
    (".mp3", "libmp3lame", None, 44100, "mono", None),
    (".m4a", "aac", "ipod", 48000, "mono", None),
    (".aac", "aac", "adts", 48000, "mono", None),
    (".wma", "wmav2", "asf", 44100, "stereo", 128000),
    (".aiff", "pcm_s16be", None, 44100, "mono", None),
    (".mka", "flac", "matroska", 48000, "mono", None),
    (".ac3", "ac3", None, 48000, "mono", None),
    # container families the allowlist names but no advertised extension
    # exercises directly (each was verified to decode on 2026-09-20)
    (".caf", "pcm_s16le", None, 48000, "mono", None),
    (".au", "pcm_s16be", None, 48000, "mono", None),
    (".w64", "pcm_s16le", None, 48000, "mono", None),
    (".voc", "pcm_u8", None, 48000, "mono", None),
    (".flv", "libmp3lame", None, 44100, "mono", None),
    (".ts", "aac", None, 48000, "mono", None),      # mpegts
    (".mp2", "mp2", "mpeg", 48000, "mono", None),   # mpeg program stream
    (".3gp", "aac", None, 48000, "mono", None),
    (".wv", "wavpack", None, 48000, "mono", None),
]


@pytest.mark.parametrize(
    "ext,encoder,fmt,rate,layout,bit_rate",
    AUDIO_CONTAINER_CASES,
    ids=[c[0].lstrip(".") for c in AUDIO_CONTAINER_CASES],
)
def test_audio_containers_still_decode_with_whitelist_on(engine, tmp_path, ext, encoder, fmt, rate, layout, bit_rate):
    import av

    path = _write_audio_container(
        tmp_path / f"clip{ext}", encoder, rate=rate, layout=layout, seconds=1.0, fmt=fmt, bit_rate=bit_rate
    )
    with av.open(str(path)) as probe:
        reported = probe.format.name
    assert set(reported.split(",")) & set(engine.ALLOWED_INPUT_FORMATS.split(",")), (
        f"libav reports this file as {reported!r}, which the allowlist would refuse"
    )

    waveform = engine.decode_audio_or_explain(str(path), SR)

    assert len(waveform) / SR == pytest.approx(1.0, abs=0.25)
    assert abs(float(np.abs(waveform).max())) > 0.05, "decoded silence instead of the tone"


def test_wav_still_decodes_with_whitelist_on(engine, tmp_path):
    write_tone_wav(tmp_path / "t.wav", duration_s=1.0)
    assert len(engine.decode_audio_or_explain(str(tmp_path / "t.wav"), SR)) == pytest.approx(SR, abs=SR // 10)


def test_allowlist_tokens_are_real_libav_format_names(engine):
    """A typo in ALLOWED_INPUT_FORMATS ("matroksa") silently allows nothing
    for that family and only shows up when a user's file is refused. Every
    token must be a libav format name. `m4a`/`mj2` are aliases inside the
    combined "mov,mp4,m4a,3gp,3g2,mj2" demuxer name that PyAV does not list
    on their own."""
    import av

    tokens = engine.ALLOWED_INPUT_FORMATS.split(",")
    assert all(tokens), "empty token (stray comma) in ALLOWED_INPUT_FORMATS"
    assert len(tokens) == len(set(tokens)), "duplicate token in ALLOWED_INPUT_FORMATS"
    unknown = [t for t in tokens if t not in av.formats_available and t not in {"m4a", "mj2"}]
    assert not unknown, f"not libav format names: {unknown}"


# -------------- 2b. extension/content mismatch, both directions: content wins


@pytest.fixture(scope="module")
def real_sources(tmp_path_factory, engine):
    """One genuine file of each family, written once; tests copy them under
    misleading names."""
    d = tmp_path_factory.mktemp("real_sources")
    write_tone_wav(d / "src.wav", duration_s=1.0)
    sources = {"wav": d / "src.wav"}
    vcodec, acodec = first_available_encoder("libx264", "mpeg4"), first_available_encoder("aac")
    if vcodec and acodec:
        sources["mp4"] = write_video_file(d / "src.mp4", vcodec, acodec, audio_freqs=(440.0,))
    if first_available_encoder("libmp3lame"):
        sources["mp3"] = _write_audio_container(d / "src.mp3", "libmp3lame", rate=44100, seconds=1.0)
    return sources


MISMATCH_CASES = [
    ("wav", ".mp4"), ("wav", ".mkv"), ("wav", ".ogg"), ("wav", ".txt"), ("wav", ""),
    ("mp4", ".wav"), ("mp4", ".mp3"), ("mp4", ".flac"), ("mp4", ".txt"), ("mp4", ""),
    ("mp3", ".m4a"), ("mp3", ".wav"), ("mp3", ".mp4"),
]


@pytest.mark.parametrize("content,fake_ext", MISMATCH_CASES, ids=[f"{c}-as-{e or 'noext'}" for c, e in MISMATCH_CASES])
def test_decoding_follows_content_not_the_extension(engine, tmp_path, real_sources, content, fake_ext):
    """libav sniffs the container by content, and so must our allowlist
    logic: real audio under a lying (or missing) extension still decodes --
    in BOTH directions (audio named like video and video named like audio)."""
    if content not in real_sources:
        pytest.skip(f"no encoder to build a real {content} source in this PyAV build")
    target = tmp_path / f"renamed{fake_ext}"
    target.write_bytes(real_sources[content].read_bytes())

    waveform = engine.decode_audio_or_explain(str(target), SR)

    assert len(waveform) / SR == pytest.approx(1.0, abs=0.25)
    assert abs(float(np.abs(waveform).max())) > 0.05


TEXT_BODY = "just some words, definitely not media" + chr(10)
TEXT_BODY = TEXT_BODY * 50
TEXT_EXTENSIONS = [".wav", ".mp3", ".m4a", ".ogg", ".aac", ".wma", ".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"]


@pytest.mark.parametrize("ext", TEXT_EXTENSIONS)
def test_non_media_text_under_an_advertised_extension_is_refused_cleanly(engine, tmp_path, capsys, ext):
    """The other direction of the mismatch: text posing as audio/video must
    end in a decoder error plus the explained message, never a decode. The
    exception type is libav's (FFmpegError) or, for the raw ogg/adts
    demuxers, a plain EOFError -- both are "the decoder gave up", anything
    else (TypeError, AttributeError...) would be a bug in our wrapper.
    (`.flac` is deliberately NOT here: libav "decodes" text under it to zero
    samples with no error, see the zero-sample test below.)"""
    path = tmp_path / f"notes{ext}"
    path.write_text(TEXT_BODY, encoding="utf-8")

    with pytest.raises((_ffmpeg_error(), EOFError)):
        engine.decode_audio_or_explain(str(path), SR)

    assert "couldn't read" in capsys.readouterr().out


def test_text_file_named_flac_is_not_reported_as_a_successful_empty_transcription(
    engine, monkeypatch, patch_engine, tmp_path, capsys
):
    """Found 2026-09-20 by QA (P1, silent wrong output): libav accepts a
    plain-text file named .flac and decodes it to ZERO samples without an
    error -- before and after the C5 hardening. main() used to finish with an
    empty transcript and exit 0. Now zero decoded samples is "nothing to
    transcribe": exit 1 with an explanatory message, before any model loads."""
    from conftest import run_main

    path = tmp_path / "notes.flac"
    path.write_text(TEXT_BODY, encoding="utf-8")
    patch_engine(segments=[], decode_audio_fn=engine.decode_audio)

    code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(path), "--output-dir", str(tmp_path / "out")])

    assert code == 1
    assert "decoded to no audio data" in capsys.readouterr().out


def test_text_file_named_m4v_is_not_mislabelled_as_a_muted_video(engine, tmp_path, capsys):
    """Unrestricted, libav probes text under .m4v as the RAW MPEG-4 video
    demuxer (one video stream, no audio) and the engine would announce
    "no audio track" for a file that isn't a video at all. The allowlist
    keeps it on the generic path."""
    path = tmp_path / "notes.m4v"
    path.write_text(TEXT_BODY, encoding="utf-8")

    with pytest.raises(_ffmpeg_error()):
        engine.decode_audio_or_explain(str(path), SR)

    out = capsys.readouterr().out
    assert "no audio track" not in out
    assert "couldn't read" in out


# --------------------------------------------- 3. no network via a local file


class _LoopbackProbe:
    """A listening loopback socket that records whether ANYONE connected to
    it. A daemon thread accepts each connection, records it, and closes it
    at once -- closing matters: if the whitelists were ever removed, libav
    would connect and wait for an HTTP reply, and a listener that never
    answered would HANG the suite instead of failing it. The hit is recorded
    BEFORE the connection is closed, and libav cannot finish (or fail) that
    read before the close, so by the time decode returns every connection it
    made is already counted: no sleep, no timing window."""

    def __init__(self):
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(16)
        self.port = self.sock.getsockname()[1]
        self.hits = 0
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self):
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:  # listening socket closed
                return
            self.hits += 1
            conn.close()

    def contacted(self):
        return self.hits > 0

    def close(self):
        self.sock.close()
        self._thread.join(timeout=2)


@pytest.fixture
def loopback_probe():
    probe = _LoopbackProbe()
    yield probe
    probe.close()


def test_control_probe_sees_a_plain_connection(loopback_probe):
    """Positive control for every "no connection" assertion below."""
    assert loopback_probe.contacted() is False
    with socket.create_connection(("127.0.0.1", loopback_probe.port), timeout=5) as conn:
        conn.settimeout(5)
        assert conn.recv(1) == b""  # the probe closed it, after counting it
    assert loopback_probe.contacted() is True


def test_control_unrestricted_libav_does_contact_a_url_input(loopback_probe):
    """Positive control with the real library: WITHOUT the whitelists, libav
    opens an http:// input and connects. If this stops reproducing the
    protocol tests below prove nothing -> skip visibly instead of passing."""
    import av

    try:
        av.open(f"http://127.0.0.1:{loopback_probe.port}/a.wav", timeout=3)
    except Exception:
        pass
    if not loopback_probe.contacted():
        pytest.skip("unrestricted libav did not connect to the loopback listener; cannot validate the no-network tests")


def test_protocol_whitelist_alone_blocks_a_url_input(engine, loopback_probe):
    """Isolates protocol_whitelist from format_whitelist (the http URL has no
    container to probe: only the protocol layer can stop it)."""
    import av

    only_protocols = {"protocol_whitelist": engine._restricted_container_options()["protocol_whitelist"]}
    with pytest.raises(_ffmpeg_error()):
        av.open(f"http://127.0.0.1:{loopback_probe.port}/a.wav", container_options=only_protocols, timeout=3)

    assert loopback_probe.contacted() is False


def test_url_passed_as_the_audio_path_is_refused_without_connecting(engine, loopback_probe):
    with pytest.raises(_ffmpeg_error()):
        engine.decode_audio_or_explain(f"http://127.0.0.1:{loopback_probe.port}/a.wav", SR)

    assert loopback_probe.contacted() is False


@pytest.mark.parametrize("pseudo_path", [
    "concat:victim.wav|victim.wav",
    "data:audio/wav;base64,AAAA",
    "subfile,,start,0,end,0,,:victim.wav",
    "pipe:0",
])
def test_pseudo_protocol_paths_are_refused(engine, tmp_path, monkeypatch, pseudo_path):
    """libav accepts "paths" that are really protocol chains. Only the plain
    file protocol may be used. (main() rejects a non-existent path before
    this is ever reached; this is defence in depth for direct callers.)"""
    write_tone_wav(tmp_path / "victim.wav", duration_s=1.0)
    monkeypatch.chdir(tmp_path)

    with pytest.raises(_ffmpeg_error()):
        engine.decode_audio_or_explain(pseudo_path, SR)


def test_control_unrestricted_concat_protocol_decodes(engine, tmp_path, monkeypatch):
    write_tone_wav(tmp_path / "victim.wav", duration_s=1.0)
    monkeypatch.chdir(tmp_path)
    if len(engine.decode_audio("concat:victim.wav|victim.wav", sampling_rate=SR)) == 0:
        pytest.skip("unrestricted libav no longer honours the concat: protocol; re-audit")


def _playlist_body(kind, port):
    url = f"http://127.0.0.1:{port}"
    if kind == "hls":
        return (
            "#EXTM3U\n#EXT-X-TARGETDURATION:10\n#EXT-X-MEDIA-SEQUENCE:0\n#EXTINF:10,\n"
            f"{url}/seg0.ts\n#EXT-X-ENDLIST\n"
        )
    if kind == "sdp":
        return (
            "v=0\r\no=- 0 0 IN IP4 127.0.0.1\r\ns=x\r\nc=IN IP4 127.0.0.1\r\nt=0 0\r\n"
            "m=audio 5004 RTP/AVP 0\r\na=rtpmap:0 PCMU/8000\r\n"
        )
    if kind == "dash":
        return (
            '<?xml version="1.0"?>\n<MPD xmlns="urn:mpeg:dash:schema:mpd:2011" type="static" '
            'mediaPresentationDuration="PT10S"><Period><AdaptationSet><Representation id="a" '
            f'bandwidth="1"><BaseURL>{url}/a.m4a</BaseURL></Representation>'
            "</AdaptationSet></Period></MPD>\n"
        )
    if kind == "ffconcat":
        return f"ffconcat version 1.0\nfile '{url}/a.wav'\n"
    raise AssertionError(kind)


@pytest.mark.parametrize("name,kind", [
    ("playlist.m3u8", "hls"),
    ("playlist.mp4", "hls"),
    ("stream.sdp", "sdp"),
    ("manifest.mpd", "dash"),
    ("remote.mp4", "ffconcat"),
])
def test_playlist_or_manifest_files_never_open_a_network_connection(engine, tmp_path, loopback_probe, name, kind):
    """END-TO-END guard, NOT a mutation-killer (QA mutation check, 2026-09-20):
    with BOTH whitelists removed these still pass (observed; the likely
    reason -- [VERIFY] -- is libav's own hls/dash/concat demuxers applying a
    built-in "file,crypto,data" protocol default to playlists read from a
    local file). They pin the observable
    outcome ("a local manifest never makes a connection") across libav
    upgrades; the tests that actually prove OUR protocol_whitelist works are
    test_protocol_whitelist_alone_blocks_a_url_input and
    test_url_passed_as_the_audio_path_is_refused_without_connecting."""
    path = tmp_path / name
    path.write_text(_playlist_body(kind, loopback_probe.port), encoding="utf-8")

    with pytest.raises(_ffmpeg_error()):
        engine.decode_audio_or_explain(str(path), SR)

    assert loopback_probe.contacted() is False, "a local playlist/manifest file made libav open a network connection"


# ------------------------------------------------------- 4. length cap


JUNK_HOURS = ["abc", "0", "-3", "nan", "inf", "-inf", "1e999", "0x10", "1e6", "2.5h", "0.0", "2,5,3", "2,5h", ",", "1,e2,3", ",5,"]


@pytest.mark.parametrize("junk", JUNK_HOURS)
def test_max_input_hours_env_junk_falls_back_to_default_with_a_warning(engine, monkeypatch, capsys, junk):
    """Anything that is not a positive finite number falls back to the
    default (the safe direction: a typo must never lift the limit) -- and
    says so on stderr in one line naming the ignored value and the limit in
    effect, so the user is not left believing their setting took effect."""
    monkeypatch.setenv(engine.MAX_INPUT_HOURS_ENV, junk)

    assert engine._max_input_hours() == engine.DEFAULT_MAX_INPUT_HOURS

    captured = capsys.readouterr()
    assert captured.out == ""
    lines = captured.err.strip().splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("WARNING:")
    assert engine.MAX_INPUT_HOURS_ENV in lines[0]
    assert repr(junk) in lines[0]
    assert f"{engine.DEFAULT_MAX_INPUT_HOURS:g} hours" in lines[0]


@pytest.mark.parametrize("blank", ["", "  ", "\t\n"])
def test_max_input_hours_env_blank_is_treated_as_unset_without_a_warning(engine, monkeypatch, capsys, blank):
    monkeypatch.setenv(engine.MAX_INPUT_HOURS_ENV, blank)

    assert engine._max_input_hours() == engine.DEFAULT_MAX_INPUT_HOURS
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("raw,expected", [("2,5", 2.5), (" 2,5 ", 2.5), ("0,5", 0.5), ("3,", 3.0), (",5", 0.5), ("12,0", 12.0)])
def test_max_input_hours_env_accepts_a_single_comma_as_the_decimal_separator(
    engine, monkeypatch, capsys, raw, expected
):
    """`2,5` is how a Russian-locale user naturally writes two and a half
    hours; it used to be silently ignored (P3/P4, QA 2026-09-20). Only ONE
    comma is a decimal separator -- `2,5,3` stays junk (see JUNK_HOURS)."""
    monkeypatch.setenv(engine.MAX_INPUT_HOURS_ENV, raw)

    assert engine._max_input_hours() == expected
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("raw,expected", [("2.5", 2.5), (" 2.5 ", 2.5), ("\t3\n", 3.0), ("1e-3", 0.001), ("12", 12.0)])
def test_max_input_hours_env_accepts_positive_numbers_and_strips_whitespace(engine, monkeypatch, capsys, raw, expected):
    monkeypatch.setenv(engine.MAX_INPUT_HOURS_ENV, raw)
    assert engine._max_input_hours() == expected
    assert capsys.readouterr().err == ""


def test_max_input_hours_unset_is_the_default_without_a_warning(engine, monkeypatch, capsys):
    monkeypatch.delenv(engine.MAX_INPUT_HOURS_ENV, raising=False)
    assert engine._max_input_hours() == engine.DEFAULT_MAX_INPUT_HOURS
    assert capsys.readouterr().err == ""


def test_default_limit_is_a_sane_finite_number(engine):
    assert 1 <= engine.DEFAULT_MAX_INPUT_HOURS <= 24


def test_audio_longer_than_the_cap_is_refused(engine, monkeypatch, tmp_path, capsys):
    write_tone_wav(tmp_path / "five_seconds.wav", duration_s=5.0)
    monkeypatch.setenv(engine.MAX_INPUT_HOURS_ENV, str(2.0 / 3600))  # a 2-second limit

    with pytest.raises(SystemExit) as exc:
        engine.decode_audio_or_explain(str(tmp_path / "five_seconds.wav"), SR)

    assert exc.value.code == 1
    out = capsys.readouterr().out
    assert "more than" in out and engine.MAX_INPUT_HOURS_ENV in out
    assert "corrupted" not in out


def test_audio_within_the_cap_still_decodes(engine, monkeypatch, tmp_path):
    write_tone_wav(tmp_path / "one_second.wav", duration_s=1.0)
    monkeypatch.setenv(engine.MAX_INPUT_HOURS_ENV, str(2.0 / 3600))

    assert len(engine.decode_audio_or_explain(str(tmp_path / "one_second.wav"), SR)) == pytest.approx(SR, abs=SR // 10)


def test_cap_counts_decoded_frames_not_a_header_claim(engine, tmp_path):
    """The cap wraps decode(): a container whose *header* would say nothing
    useful (here: a raw ADTS AAC stream, which carries no duration at all)
    is still stopped once too much audio has actually come out."""
    path = _write_audio_container(tmp_path / "raw.aac", "aac", rate=48000, seconds=4.0, fmt="adts")

    with pytest.raises(engine.InputTooLongError):
        with engine._restricted_faster_whisper_av(max_hours=1.0 / 3600):  # 1 s
            from faster_whisper.audio import decode_audio
            decode_audio(str(path), sampling_rate=SR)


def test_cap_applies_to_the_audio_of_a_video_container(engine, monkeypatch, tmp_path, capsys):
    """The wrapper sits in front of container.decode(audio=0) for every
    container type, not just audio-only files."""
    vcodec, acodec = require_encoder("libx264", "mpeg4"), require_encoder("aac")
    write_video_file(tmp_path / "long.mp4", vcodec, acodec, audio_freqs=(440.0,), duration_s=3.0)
    monkeypatch.setenv(engine.MAX_INPUT_HOURS_ENV, str(1.0 / 3600))  # 1 s

    with pytest.raises(SystemExit) as exc:
        engine.decode_audio_or_explain(str(tmp_path / "long.mp4"), SR)

    assert exc.value.code == 1
    assert "more than" in capsys.readouterr().out


def test_cap_boundary_exactly_at_the_limit_passes_one_sample_over_fails(engine):
    """`seconds > max_seconds`: an input of exactly the limit is accepted, a
    single extra sample is not. 1.0 h = 3600 s = 57_600_000 samples at 16 kHz
    (every step below is exactly representable in binary floating point)."""
    limit_samples = 3600 * 16000

    at_limit = engine._DurationCappedContainer(_fake_container([_Frame(limit_samples, 16000)]), max_hours=1.0)
    assert len(list(at_limit.decode(audio=0))) == 1

    one_over = engine._DurationCappedContainer(
        _fake_container([_Frame(limit_samples, 16000), _Frame(1, 16000)]), max_hours=1.0
    )
    with pytest.raises(engine.InputTooLongError) as exc:
        list(one_over.decode(audio=0))
    assert exc.value.max_hours == 1.0


def test_cap_accumulates_across_many_frames_and_mixed_sample_rates(engine):
    half = 1800
    frames = [_Frame(48000 * half, 48000), _Frame(16000 * half, 16000)]  # 1800 s + 1800 s == the limit
    assert len(list(engine._DurationCappedContainer(_fake_container(frames), 1.0).decode(audio=0))) == 2

    with pytest.raises(engine.InputTooLongError):
        list(engine._DurationCappedContainer(_fake_container(frames + [_Frame(1, 44100)]), 1.0).decode(audio=0))


def test_cap_stops_pulling_frames_the_moment_it_trips(engine):
    """"Refused before it is fully loaded": once the limit is crossed the
    wrapper must not read further frames (that is what bounds memory)."""
    pulled = []
    frames = [_Frame(16000, 16000) for _ in range(3700)]  # 1 s each, limit 1 h
    wrapped = engine._DurationCappedContainer(_fake_container(frames, pulled), max_hours=1.0)

    with pytest.raises(engine.InputTooLongError):
        list(wrapped.decode(audio=0))

    assert len(pulled) == 3601


def test_capped_container_ignores_frames_without_a_sample_rate(engine):
    frames = [_Frame(10**9, 0), _Frame(10**9, None), _Frame(16000, 16000)]
    wrapped = engine._DurationCappedContainer(_fake_container(frames), max_hours=1.0)
    assert len(list(wrapped.decode(audio=0))) == 3  # nothing raised, nothing dropped


def _write_zero_sample_wav(path):
    import wave

    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"")
    return path


def test_cap_wrapper_copes_with_a_zero_sample_wav(engine, tmp_path):
    """A structurally valid WAV with a header and zero frames: the decoder
    yields no frames at all, so the cap wrapper must neither raise nor
    misbehave on an empty stream. Exercised on the raw restricted decode,
    UNDER decode_audio_or_explain, because that function now (correctly)
    refuses an empty result -- see the next two tests."""
    from faster_whisper.audio import decode_audio

    path = _write_zero_sample_wav(tmp_path / "empty.wav")

    with engine._restricted_faster_whisper_av():
        waveform = decode_audio(str(path), sampling_rate=SR)

    assert waveform.shape == (0,)
    assert waveform.dtype == np.float32


def test_zero_sample_wav_is_refused_as_nothing_to_transcribe(engine, tmp_path, capsys):
    """Changed 2026-09-20 (was: returns an empty waveform). A file that
    decodes to ZERO samples has nothing to transcribe; passing the empty
    waveform on used to end in a "successful" empty transcript (P1). Now
    decode_audio_or_explain exits 1 with an explanatory message."""
    path = _write_zero_sample_wav(tmp_path / "empty.wav")

    with pytest.raises(SystemExit) as exc:
        engine.decode_audio_or_explain(str(path), SR)

    assert exc.value.code == 1
    assert "decoded to no audio data" in capsys.readouterr().out


def test_silent_but_non_empty_audio_is_not_an_error(engine, tmp_path):
    """The guard is on SAMPLE COUNT, not loudness: real silence (non-zero
    samples, all zero-valued) must still decode and go on to Whisper."""
    import wave

    path = tmp_path / "silence.wav"
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(bytes(2 * SR))

    waveform = engine.decode_audio_or_explain(str(path), SR)

    assert len(waveform) == pytest.approx(SR, abs=SR // 10)
    assert float(np.abs(waveform).max()) == 0.0


def test_main_on_zero_sample_wav_exits_1_before_loading_any_model(
    engine, monkeypatch, patch_engine, tmp_path, capsys
):
    """Changed 2026-09-20 (was: exit code None, i.e. a "successful" run with
    an empty transcript). A zero-sample audio file is "nothing to
    transcribe" -> exit 1, consistent with the no-audio-track and too-long
    paths, and no model is constructed."""
    from conftest import FakeWhisperModel, run_main

    path = _write_zero_sample_wav(tmp_path / "empty.wav")
    patch_engine(segments=[], decode_audio_fn=engine.decode_audio)
    constructed = []
    real_init = FakeWhisperModel.__init__

    def tracking_init(self, *a, **kw):
        constructed.append(True)
        return real_init(self, *a, **kw)

    monkeypatch.setattr(FakeWhisperModel, "__init__", tracking_init)

    code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(path), "--output-dir", str(tmp_path / "out")])

    assert code == 1
    assert "decoded to no audio data" in capsys.readouterr().out
    assert not constructed


def test_main_exits_1_on_too_long_input_before_loading_any_model(
    engine, monkeypatch, patch_engine, tmp_path, capsys
):
    from conftest import FakeWhisperModel, run_main

    write_tone_wav(tmp_path / "long.wav", duration_s=5.0)
    patch_engine(segments=[], decode_audio_fn=engine.decode_audio)
    monkeypatch.setenv(engine.MAX_INPUT_HOURS_ENV, str(2.0 / 3600))
    constructed = []
    real_init = FakeWhisperModel.__init__

    def tracking_init(self, *a, **kw):
        constructed.append(True)
        return real_init(self, *a, **kw)

    monkeypatch.setattr(FakeWhisperModel, "__init__", tracking_init)

    code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(tmp_path / "long.wav")])

    assert code == 1
    assert "more than" in capsys.readouterr().out
    assert not constructed


# --------------------------------------------------- 5. fails closed


def test_restriction_fails_closed_if_faster_whisper_drops_module_level_av(engine, monkeypatch, tmp_path):
    import faster_whisper.audio as fw_audio

    write_tone_wav(tmp_path / "t.wav", duration_s=0.5)
    monkeypatch.delattr(fw_audio, "av")

    with pytest.raises(RuntimeError, match="module-level `av`"):
        engine.decode_audio_or_explain(str(tmp_path / "t.wav"), SR)


def test_restriction_fails_closed_if_module_level_av_has_no_open(engine, monkeypatch, tmp_path):
    import faster_whisper.audio as fw_audio

    write_tone_wav(tmp_path / "t.wav", duration_s=0.5)
    monkeypatch.setattr(fw_audio, "av", object())

    with pytest.raises(RuntimeError, match="module-level `av`"):
        engine.decode_audio_or_explain(str(tmp_path / "t.wav"), SR)


def test_faster_whisper_av_is_restored_after_decode_even_on_error(engine, tmp_path):
    import faster_whisper.audio as fw_audio

    original = fw_audio.av
    with pytest.raises(Exception):
        engine.decode_audio_or_explain(str(tmp_path / "does_not_exist.wav"), SR)
    assert fw_audio.av is original

    write_tone_wav(tmp_path / "t.wav", duration_s=0.3)
    engine.decode_audio_or_explain(str(tmp_path / "t.wav"), SR)
    assert fw_audio.av is original


def test_faster_whisper_av_is_restored_after_the_length_cap_trips(engine, monkeypatch, tmp_path):
    """The too-long path leaves via sys.exit() (SystemExit), a different
    exit than an ordinary exception."""
    import faster_whisper.audio as fw_audio

    original = fw_audio.av
    write_tone_wav(tmp_path / "long.wav", duration_s=3.0)
    monkeypatch.setenv(engine.MAX_INPUT_HOURS_ENV, str(1.0 / 3600))

    with pytest.raises(SystemExit):
        engine.decode_audio_or_explain(str(tmp_path / "long.wav"), SR)

    assert fw_audio.av is original


# ------------------------------------------ 6. unusual (legal) file names


ODD_NAMES = [
    "with space", "ünï-cödé", "привет мир", "😀 emoji", "%TEMP%", "%PATH%%HOMEPATH%", "a'b", "q'uote's",
    "a;b&c", "a^b", "(paren)", "file#1", "[br]", "a,b", "100%", "!bang!", "x" * 100, "..dots", "1.2.3",
]


@pytest.mark.parametrize("stem", ODD_NAMES, ids=[f"name{i}" for i in range(len(ODD_NAMES))])
def test_unusual_file_names_still_decode(engine, tmp_path, stem):
    """A file name is data, never syntax: shell/env/libav-special characters
    in a NAME (not the directory) must round-trip through the restricted
    open. Note "%TEMP%"-shaped names are NOT expanded (no shell involved)."""
    path = tmp_path / f"{stem}.wav"
    write_tone_wav(path, duration_s=0.3)

    assert len(engine.decode_audio_or_explain(str(path), SR)) == pytest.approx(0.3 * SR, abs=SR // 10)


def test_nul_in_path_is_an_ordinary_error_not_a_hang_or_exit(engine):
    with pytest.raises((ValueError, OSError)):
        engine.decode_audio_or_explain("a\0b.wav", SR)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows extended-length path syntax")
def test_extended_length_and_over_max_path_paths_decode(engine, tmp_path):
    """`\\\\?\\C:\\...` prefix and a > 260 char path (the Windows MAX_PATH
    limit) -- both worked unrestricted, so the whitelists must not break
    them. Created and removed via the extended prefix (a plain rmtree would
    fail on the long tree)."""
    import shutil

    ext = BS * 2 + "?" + BS
    src = tmp_path / "src.wav"
    write_tone_wav(src, duration_s=0.3)
    prefixed = ext + str(src)
    assert engine.decode_audio_or_explain(prefixed, SR).shape[0] > 0

    long_dir = tmp_path / "long"
    while len(str(long_dir)) < 300:
        long_dir = long_dir / ("d" * 50)
    try:
        os.makedirs(ext + str(long_dir))
        long_file = long_dir / "a.wav"
        shutil.copy(prefixed, ext + str(long_file))
        assert len(str(long_file)) > 260
        assert engine.decode_audio_or_explain(str(long_file), SR).shape[0] > 0
    finally:
        shutil.rmtree(ext + str(tmp_path / "long"), ignore_errors=True)
        gc.collect()
