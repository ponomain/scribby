"""Faster voice embeddings on the CPU: one network pass over the recording.

pyannote runs the network for every speaker of every 10 s window, although the
windows overlap by 9 s. Here each block of the recording goes through once and
the windows pool their own part of the result. The embeddings are close to
pyannote's, not equal: features are centred per block instead of per window.
"""
import math
import types
from importlib.metadata import version

SUPPORTED_PYANNOTE = "4.0.7"

SAMPLE_RATE = 16000
FRAME_S = 0.08  # the network's output step: 10 ms features, stride 8
FRAME_SAMPLES = 1280
FEATURE_SAMPLES = 160
BLOCK_FRAMES = 100
# Whole frames, so that every block lies on the same frame grid.
CONTEXT_FRAMES = 12
REPORT_EVERY = 32  # windows
# The last feature needs a full 25 ms analysis window.
TAIL_SAMPLES = 240


def use_fast_cpu_embeddings(pipeline, device: str) -> bool:
    """Replaces pipeline.get_embeddings; False means pyannote's own code stays."""
    if device != "cpu" or version("pyannote-audio") != SUPPORTED_PYANNOTE:
        return False
    model = getattr(getattr(pipeline, "_embedding", None), "model_", None)
    resnet = getattr(model, "resnet", None)
    if not (hasattr(pipeline, "get_embeddings") and hasattr(model, "compute_fbank")
            and hasattr(resnet, "forward_frames") and hasattr(resnet, "forward_embedding")
            and hasattr(resnet, "seg_1") and hasattr(getattr(resnet, "pool", None), "stats_pool")):
        return False
    pipeline.get_embeddings = types.MethodType(_get_embeddings, pipeline)
    return True


def _used_masks(pipeline, segmentations, exclude_overlap):
    """pyannote's choice: overlapped speech is dropped unless too little is left without it."""
    import numpy as np
    masks = np.nan_to_num(segmentations.data, nan=0.0).astype(np.float32)  # windows, frames, speakers
    if not exclude_overlap:
        return masks
    window_samples = segmentations.sliding_window.duration * SAMPLE_RATE
    min_frames = math.ceil(masks.shape[1] * pipeline._embedding.min_num_samples / window_samples)
    clean = masks * (masks.sum(axis=2, keepdims=True) < 2)
    return np.where(clean.sum(axis=1, keepdims=True) > min_frames, clean, masks)


def _block_frames(model, waveform, block, total):
    """The network's output for one block of a recording that is total frames long."""
    import torch
    length = BLOCK_FRAMES + 2 * CONTEXT_FRAMES
    first = block * BLOCK_FRAMES
    # At the edges the input shifts inwards: padded silence would skew the feature mean of real speech.
    start = max(min(first - CONTEXT_FRAMES, total - length), 0)
    audio = waveform[:, start * FRAME_SAMPLES:(start + length) * FRAME_SAMPLES + TAIL_SAMPLES].mean(0, keepdim=True)
    frames = model.resnet.forward_frames(model.compute_fbank(audio[None]))
    # clone: a slice would keep the context frames in memory too
    return frames[..., first - start:first - start + BLOCK_FRAMES].clone()


def _get_embeddings(self, file, binary_segmentations, exclude_overlap=False, hook=None):
    """Stands in for SpeakerDiarization.get_embeddings; file holds a 16 kHz waveform in memory."""
    import numpy as np
    import torch
    masks = _used_masks(self, binary_segmentations, exclude_overlap)
    windows, mask_frames, speakers = masks.shape
    window = binary_segmentations.sliding_window
    model = self._embedding.model_
    # Pooling with zero weights gives exactly the bias, so silent windows skip the network.
    out = np.tile(model.resnet.seg_1.bias.detach().numpy(), (windows, speakers, 1))
    waveform = file["waveform"]
    # pyannote pads a recording shorter than one window; without this its embeddings differ a lot.
    missing = round(window.duration * SAMPLE_RATE) - waveform.shape[1]
    if missing > 0:
        waveform = torch.nn.functional.pad(waveform, (0, missing))
    features = (waveform.shape[1] - TAIL_SAMPLES) // FEATURE_SAMPLES
    total = math.ceil(features * FEATURE_SAMPLES / FRAME_SAMPLES)
    blocks = {}  # only those the current and later windows need
    if hook is not None:
        hook("embeddings", None, total=windows, completed=0)
    with torch.inference_mode():
        for index in range(windows):
            start = window[index].start
            first = math.ceil(start / FRAME_S - 1e-6)
            last = min(math.floor((start + window.duration) / FRAME_S - 1e-6), total - 1)
            if masks[index].any() and first <= last:
                needed = range(first // BLOCK_FRAMES, last // BLOCK_FRAMES + 1)
                blocks = {b: blocks[b] if b in blocks else _block_frames(model, waveform, b, total)
                          for b in needed}
                offset = needed[0] * BLOCK_FRAMES
                frames = torch.cat(list(blocks.values()), dim=-1)[..., first - offset:last + 1 - offset]
                position = (np.arange(first, last + 1) * FRAME_S - start) / window.duration
                nearest = np.clip((position * mask_frames).astype(int), 0, mask_frames - 1)
                weights = torch.from_numpy(masks[index][nearest].T.copy())[None]
                out[index] = model.resnet.forward_embedding(frames, weights=weights)[1][0].numpy()
            done = index + 1
            if hook is not None and (done % REPORT_EVERY == 0 or done == windows):
                hook("embeddings", None, total=windows, completed=done)
    return out
