# trim-zero-crossings

Trim audio files so they start and end at exact zero crossings on all channels. This eliminates clicks and pops caused by non-zero sample values at file boundaries.

The script finds the nearest zero crossing from the start and end of each file and removes the samples outside that range. Original files are overwritten unless `--dry-run` is specified.

## Requirements

- Python 3.8+
- [ffmpeg](https://ffmpeg.org/) installed and available on `PATH`

## Setup

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Trim a single file in place
python trim_zero_crossings.py audio.m4a

# Trim multiple files
python trim_zero_crossings.py assets/sounds/*.m4a

# Preview what would be trimmed without modifying files
python trim_zero_crossings.py --dry-run assets/sounds/*.m4a
```

## Output

The script prints one line per file:

| Prefix | Meaning |
|---|---|
| `OK` | File already starts and ends at zero crossings |
| `TRIMMED` | File was trimmed (shows samples/ms removed from front/back) |
| `WOULD TRIM` | Dry-run mode — shows what would be trimmed |
| `ERROR` | Something went wrong (file not modified) |
| `SKIP` | File not found |

## How it works

1. Loads the audio file via pydub/ffmpeg.
2. Finds all sample indices where every channel has a zero crossing (sign change or exact zero).
3. Trims to the first and last such index.
4. Re-encodes and overwrites the original file.

## Supported formats

Any format ffmpeg can decode and encode — M4A/AAC, MP3, WAV, FLAC, OGG, etc.

## License

MIT
