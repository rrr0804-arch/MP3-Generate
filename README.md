# MP3-Generate

Turns a plain-text presentation script into a narrated MP3, entirely offline.

**The finished audio is [`output/presentation.mp3`](output/presentation.mp3)** — 2 min 20 s,
mono 22.05 kHz, 128 kbps. An earlier draft of the talk is kept as
`output/presentation-v1.mp3`.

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

Edit `script.txt` and re-run to produce new audio. The format is one sentence per
line; a **blank line becomes a longer pause**, so use blank lines to mark slide
or section breaks.

Useful options:

| Option | Default | Effect |
| --- | --- | --- |
| `--length-scale` | `1.05` | Speaking rate; higher is slower |
| `--pause` | `0.45` | Seconds of silence between lines |
| `--paragraph-pause` | `1.0` | Seconds of silence at a blank line |
| `--lead-in` / `--tail` | `0.3` / `0.8` | Silence at the start / end |
| `--bitrate` | `128` | MP3 bitrate in kbps |
| `-o` | `output/presentation.mp3` | Output path |

For example, a slower delivery with longer gaps between slides:

```bash
python3 generate_mp3.py --length-scale 1.15 --pause 0.7 --paragraph-pause 1.5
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
