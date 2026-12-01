r"""Zero-shot voice-clone tester: hear how Chatterbox-Turbo handles a new
reference voice, without touching the live bot or Fable's own voice.

Usage (from E:\git\fable-voice, using its .venv):
    .venv\Scripts\python.exe clone_sample.py <reference-audio> [--text "..."]
        [--takes N] [--out DIR]

Loads its own Chatterbox instance (~3.1 GB VRAM — fits alongside the running
voice bot on the 24 GB card), generates each text in the reference's cloned
voice, and writes WAVs next to a copy of the reference in the output folder.
Fable's production voice (voices/fable_reference.wav) is not read or written.
"""
from __future__ import annotations

import argparse
import shutil
from datetime import datetime
from pathlib import Path

DEFAULT_TEXTS = [
    "Hi there — this is a quick cloning test, nothing more. "
    "If I sound like the reference clip, the zero-shot worked.",
    "Seventy-six trombones led the big parade, and somehow "
    "I'm expected to say that with a straight face.",
    "Okay, serious voice now: the quick brown fox jumps over the lazy dog, "
    "and asks a question at the end — doesn't it?",
]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("reference", help="reference audio (~10s, one voice; wav/mp3/m4a)")
    ap.add_argument("--text", action="append", default=None,
                    help="text to generate (repeatable); default: 3 test lines")
    ap.add_argument("--takes", type=int, default=1,
                    help="takes per text (Chatterbox varies delivery per take)")
    ap.add_argument("--out", default=None,
                    help="output dir; default clone_tests/<ref-stem>-<date>/")
    args = ap.parse_args()

    ref = Path(args.reference).resolve()
    assert ref.exists(), f"missing reference {ref}"
    texts = args.text or DEFAULT_TEXTS

    out_dir = Path(args.out) if args.out else (
        Path(__file__).resolve().parent / "clone_tests"
        / f"{ref.stem}-{datetime.now():%Y%m%d-%H%M}")
    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ref, out_dir / f"reference{ref.suffix}")

    import torch
    import torchaudio
    from chatterbox.tts_turbo import ChatterboxTurboTTS

    assert torch.cuda.is_available(), "CUDA not available"
    print("loading Chatterbox-Turbo...")
    model = ChatterboxTurboTTS.from_pretrained(device="cuda")

    for i, text in enumerate(texts, 1):
        for take in range(1, args.takes + 1):
            wav = model.generate(text, audio_prompt_path=str(ref))
            name = f"{ref.stem}_line{i}_t{take}.wav"
            torchaudio.save(str(out_dir / name), wav.cpu(), model.sr)
            print(f"{name}: {wav.shape[-1] / model.sr:.2f}s  {text[:60]!r}")

    print(f"\ndone -> {out_dir}")


if __name__ == "__main__":
    main()
