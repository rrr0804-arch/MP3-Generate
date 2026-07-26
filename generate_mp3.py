#!/usr/bin/env python3
"""Turn a plain-text presentation script into a narrated MP3.

Speech is synthesised offline with Piper (a neural TTS model) one line at a
time, so a pause can be inserted between lines. A blank line in the script
becomes a longer pause, which is how slide or section breaks are marked. The
resulting audio is concatenated and encoded to MP3 with LAME.

    python3 generate_mp3.py script.txt -o output/presentation.mp3
"""

import argparse
import io
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

from piper import PiperVoice, SynthesisConfig

# Piper phonemises through eSpeak, which mangles non-English names. These are
# respellings that eSpeak turns into the intended sounds; they only affect what
# is spoken, never the script file itself.
PRONUNCIATIONS = {
    "Ryu": "ryue",          # RYOO, not "rye-oo"
    "Hiroi": "Hee-rowee",   # HEE-roh-ee, not "hirr-oy"
    "TP": "T P",            # spelled out, not "tip"
}


def apply_pronunciations(text):
    for word, respelling in PRONUNCIATIONS.items():
        text = re.sub(rf"\b{re.escape(word)}\b", respelling, text)
    return text


def silence(seconds, sample_rate):
    return b"\x00\x00" * int(seconds * sample_rate)


def read_script(script_path):
    """Return [(line, followed_by_blank_line)] for every non-empty line."""
    lines = [line.strip() for line in Path(script_path).read_text(encoding="utf-8").splitlines()]
    spoken = []
    for index, line in enumerate(lines):
        if not line:
            continue
        next_line = lines[index + 1] if index + 1 < len(lines) else None
        spoken.append((line, next_line == ""))
    return spoken


def synthesize(script_path, voice_path, config_path, length_scale,
               sentence_pause, paragraph_pause, lead_in, tail):
    voice = PiperVoice.load(voice_path, config_path=config_path)
    sample_rate = voice.config.sample_rate
    syn_config = SynthesisConfig(length_scale=length_scale, normalize_audio=True)

    spoken = read_script(script_path)
    if not spoken:
        sys.exit(f"{script_path} contains no text to speak.")

    pcm = [silence(lead_in, sample_rate)]
    for index, (line, ends_paragraph) in enumerate(spoken, start=1):
        marker = " ¶" if ends_paragraph else ""
        print(f"  [{index}/{len(spoken)}] {line[:70]}{'...' if len(line) > 70 else ''}{marker}")
        for chunk in voice.synthesize(apply_pronunciations(line), syn_config=syn_config):
            pcm.append(chunk.audio_int16_bytes)
        if index == len(spoken):
            gap = tail
        else:
            gap = paragraph_pause if ends_paragraph else sentence_pause
        pcm.append(silence(gap, sample_rate))

    return b"".join(pcm), sample_rate


def write_wav(path, pcm, sample_rate):
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm)


def encode_mp3(wav_path, mp3_path, bitrate, title, artist):
    encoder = shutil.which("lame")
    if encoder:
        cmd = [encoder, "-b", str(bitrate), "-h", "--quiet"]
        if title:
            cmd += ["--tt", title]
        if artist:
            cmd += ["--ta", artist]
        cmd += [str(wav_path), str(mp3_path)]
    elif shutil.which("ffmpeg"):
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path),
               "-codec:a", "libmp3lame", "-b:a", f"{bitrate}k", str(mp3_path)]
    else:
        sys.exit("Neither lame nor ffmpeg is installed; cannot encode MP3.")
    subprocess.run(cmd, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("script", nargs="?", default="script.txt",
                        help="text file to narrate, one sentence per line (default: script.txt)")
    parser.add_argument("-o", "--output", default="output/presentation.mp3",
                        help="MP3 to write (default: output/presentation.mp3)")
    parser.add_argument("-m", "--model", default="voices/en-us-ryan-high.onnx",
                        help="Piper .onnx voice model")
    parser.add_argument("-c", "--config", default=None,
                        help="voice config JSON (default: <model>.json)")
    parser.add_argument("--length-scale", type=float, default=1.05,
                        help="speaking rate; >1 is slower (default: 1.05)")
    parser.add_argument("--pause", type=float, default=0.45,
                        help="seconds of silence between lines (default: 0.45)")
    parser.add_argument("--paragraph-pause", type=float, default=1.0,
                        help="seconds of silence at a blank line (default: 1.0)")
    parser.add_argument("--lead-in", type=float, default=0.3,
                        help="seconds of silence before the first line (default: 0.3)")
    parser.add_argument("--tail", type=float, default=0.8,
                        help="seconds of silence after the last line (default: 0.8)")
    parser.add_argument("--bitrate", type=int, default=128, help="MP3 bitrate in kbps (default: 128)")
    parser.add_argument("--title", default="Throughfall measurement — how many rain gauges?")
    parser.add_argument("--artist", default="Ryu Hiroi")
    parser.add_argument("--keep-wav", action="store_true", help="also keep the intermediate WAV")
    args = parser.parse_args()

    model = Path(args.model)
    if not model.exists():
        sys.exit(f"Voice model not found: {model}\nRun ./fetch_voice.sh to download it.")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    wav_path = output.with_suffix(".wav")

    print(f"Synthesising {args.script} with {model.name}...")
    pcm, sample_rate = synthesize(args.script, model, args.config, args.length_scale,
                                  args.pause, args.paragraph_pause, args.lead_in, args.tail)
    write_wav(wav_path, pcm, sample_rate)
    encode_mp3(wav_path, output, args.bitrate, args.title, args.artist)
    if not args.keep_wav:
        wav_path.unlink()

    duration = len(pcm) / 2 / sample_rate
    print(f"\nWrote {output} — {int(duration // 60)}:{int(duration % 60):02d}, "
          f"{output.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
