#!/usr/bin/env python3
"""
Trim audio files to start and end at strict zero crossings on all channels.

Loads M4A (or other ffmpeg-supported) sound files, checks whether they begin
and end at zero crossings, and if not performs the minimal trim required.
Overwrites the original file unless --dry-run is specified.

Requires: pydub, numpy, and ffmpeg installed on the system.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
from pydub import AudioSegment


def find_zero_crossings(samples: np.ndarray) -> np.ndarray:
    """Return a boolean mask of sample indices that sit at a zero crossing.

    A zero crossing at index *i* means the sign changed between
    ``samples[i-1]`` and ``samples[i]``, or either of them is exactly 0.
    Index 0 is considered a zero crossing only when ``samples[0] == 0``.

    Parameters
    ----------
    samples : np.ndarray
        1-D array of sample values for a single channel.

    Returns
    -------
    np.ndarray
        Boolean array of the same length as *samples*.
    """
    n = len(samples)
    zc = np.zeros(n, dtype=bool)
    zc[0] = samples[0] == 0
    if n > 1:
        sign_prev = np.sign(samples[:-1])
        sign_curr = np.sign(samples[1:])
        zc[1:] = (sign_prev * sign_curr <= 0) & ~((sign_prev == 0) & (sign_curr == 0))
    return zc


def all_channel_zero_crossings(samples: np.ndarray) -> np.ndarray:
    """Return indices where *every* channel has a zero crossing.

    Parameters
    ----------
    samples : np.ndarray
        2-D array of shape ``(num_samples, num_channels)``.
    """
    mask = np.ones(samples.shape[0], dtype=bool)
    for ch in range(samples.shape[1]):
        mask &= find_zero_crossings(samples[:, ch])
    return np.nonzero(mask)[0]


def process_file(path: Path, dry_run: bool) -> None:
    audio = AudioSegment.from_file(path)
    raw = np.array(audio.get_array_of_samples())
    samples = raw.reshape(-1, audio.channels)
    num_samples = samples.shape[0]
    sample_rate = audio.frame_rate

    zc_indices = all_channel_zero_crossings(samples)

    if len(zc_indices) == 0:
        print(f"ERROR: {path} (no simultaneous zero crossings found on all channels – file not modified)")
        return

    front_idx = zc_indices[0]
    back_idx = zc_indices[-1]

    front_already = front_idx == 0
    back_already = back_idx == num_samples - 1

    if front_already and back_already:
        print(f"OK: {path} (already at zero crossings)")
        return

    front_trimmed = front_idx
    back_trimmed = num_samples - 1 - back_idx

    def samples_to_ms(n: int) -> float:
        return n / sample_rate * 1000.0

    parts = []
    if not front_already:
        parts.append(f"front: {front_trimmed} samples / {samples_to_ms(front_trimmed):.2f}ms")
    if not back_already:
        parts.append(f"back: {back_trimmed} samples / {samples_to_ms(back_trimmed):.2f}ms")
    detail = ", ".join(parts)

    if dry_run:
        print(f"WOULD TRIM: {path} ({detail})")
        return

    trimmed = samples[front_idx : back_idx + 1]

    trimmed_flat = trimmed.flatten()
    trimmed_audio = AudioSegment(
        data=trimmed_flat.astype(raw.dtype).tobytes(),
        sample_width=audio.sample_width,
        frame_rate=sample_rate,
        channels=audio.channels,
    )

    fmt = path.suffix.lstrip(".").lower()
    codec_map = {"m4a": "aac", "mp4": "aac"}
    fmt_map = {"m4a": "ipod", "mp4": "ipod"}
    codec = codec_map.get(fmt)
    export_format = fmt_map.get(fmt, fmt)

    export_kwargs: dict = {"format": export_format}
    if codec:
        export_kwargs["codec"] = codec
    export_kwargs["bitrate"] = f"{audio.frame_rate // 1000 * 64}k"

    trimmed_audio.export(str(path), **export_kwargs)
    print(f"TRIMMED: {path} ({detail})")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Trim audio files to start and end at strict zero crossings on all channels.",
    )
    parser.add_argument(
        "files",
        nargs="+",
        type=Path,
        help="Audio file paths to process (e.g. assets/sounds/*.m4a)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Report what would be trimmed without modifying any files.",
    )
    args = parser.parse_args()

    for file_path in args.files:
        if not file_path.is_file():
            print(f"SKIP: {file_path} (file not found)", file=sys.stderr)
            continue
        try:
            process_file(file_path, args.dry_run)
        except Exception as e:
            print(f"ERROR: {file_path} ({e})", file=sys.stderr)


if __name__ == "__main__":
    main()
