# MP3-Generate

Turns a plain-text presentation script into a narrated MP3, entirely offline.

**The finished audio is [`output/presentation.mp3`](output/presentation.mp3)** — 2 min 11 s,
mono 22.05 kHz, 128 kbps.

## How it works

[Piper](https://github.com/rhasspy/piper) synthesises each line of `script.txt`
separately with a neural voice model, a short silence is inserted between lines,
and the result is encoded to MP3 with LAME. Nothing is sent to a cloud service.

Voice: `en-us-ryan-high` (US English, male, 22.05 kHz).

## Setup

```bash
pip install -r requirements.txt
sudo apt-get install -y lame     # or ffmpeg
./fetch_voice.sh                 # downloads voices/en-us-ryan-high.onnx (~120 MB)
```

The voice model is not committed — it is too large for git, so `fetch_voice.sh`
pulls it on demand.

## Regenerating the audio

```bash
python3 generate_mp3.py
```

Edit `script.txt` (one sentence per line) and re-run to produce new audio.
Blank lines are ignored.

Useful options:

| Option | Default | Effect |
| --- | --- | --- |
| `--length-scale` | `1.05` | Speaking rate; higher is slower |
| `--pause` | `0.45` | Seconds of silence between lines |
| `--lead-in` / `--tail` | `0.3` / `0.8` | Silence at the start / end |
| `--bitrate` | `128` | MP3 bitrate in kbps |
| `-o` | `output/presentation.mp3` | Output path |

For example, a slower delivery with longer gaps between slides:

```bash
python3 generate_mp3.py --length-scale 1.15 --pause 0.7
```

## Pronunciation fixes

Piper phonemises through eSpeak, which mispronounces some names — it reads
"Ryu Hiroi" as *rye-oo hirr-oy*. `PRONUNCIATIONS` in `generate_mp3.py` maps such
words to respellings that eSpeak renders correctly:

```python
PRONUNCIATIONS = {
    "Ryu": "ryue",          # RYOO
    "Hiroi": "Hee-rowee",   # HEE-roh-ee
    "TP": "T P",            # spelled out, not "tip"
}
```

Only the audio is affected; `script.txt` keeps the original spelling. To check a
candidate respelling before adding it:

```bash
espeak-ng -v en-us -q -x "Hee-rowee"
```
