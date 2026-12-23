# Knot Local

**Your words stay yours.** A small, open-source desktop workspace for local dictation, clipboard history, and reversible text edits.

Have you ever dictated a message, edited it, and lost what you originally said? Knot Local keeps the original and edited text side by side. Find either version tomorrow. The clipboard is opt-in; audio transcription uses a model you download and run locally.

> Early public preview (0.1.0). This is a new independent Python implementation inspired by the author's earlier Knot Desk workflow, not a port or release of that Windows application. See [verification](docs/verification.md) for tested and untested features.

[See the actual CLI demonstration](docs/demo.md).

## What it does

- Save notes and capture the current text clipboard manually.
- Optionally watch changed clipboard text while the window is open (off on every start).
- Record speech or import an audio file using a local multilingual faster-whisper model.
- Keep original and edited versions independently, with conservative whitespace-only cleanup for voice. Clipboard formatting is untouched.
- Search both versions, copy either, delete individual entries or clear history, and export JSON.

No sign-in. No subscription. No analytics. No automatic paste into another app; copy and paste yourself so text goes to the right place.

## Try the starter app

Python 3.10–3.13 with Tkinter is recommended. Use a terminal in the extracted repository.

```sh
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
python -m pip install .
knot-local
```

If Tkinter is missing, install the Tcl/Tk option from your official Python installer or your OS package manager (e.g. `python3-tk` on Debian/Ubuntu). A Linux graphical session is required for the desktop UI.

### Add local voice

```sh
python -m pip install ".[voice]"
```

Model downloads are deliberate, separate from transcription. For example, visit the [official faster-whisper base model repository](https://huggingface.co/Systran/faster-whisper-base), and download its files into a dedicated directory. Alternatively, after installing the optional dependencies:

```sh
python -c "from faster_whisper.utils import download_model; download_model('base', output_dir='models/base')"
```

The model folder must contain `model.bin`, `config.json`, and `tokenizer.json`. Choose that folder in the desktop app. Choose Auto, Arabic, French, or English, then Record voice or Import audio. Models can misrecognize languages that are mixed within one sentence. Auto is not a promise of accurate code-switching; verify the actual transcript. Inference runs on CPU; small models need less memory than larger ones. Microphone support needs a working system audio input and microphone permission. On Linux, PortAudio may need installing through your OS package manager.

## CLI (no desktop required)

```sh
echo "Bonjour, كيفك?" | knot-local add --kind note
knot-local search "كيفك"
knot-local edit 1
# Type the edited text, then end stdin (Ctrl+D on Unix; Ctrl+Z then Enter on Windows).
knot-local transcribe voice.wav --model models/base --language fr
knot-local export my-history.json
knot-local delete 1
```

Use `knot-local --db /path/to/test.db` to work with an isolated database. Each command accepts `--help`. On Windows, arguments passed directly to commands may be visible in shell history; prefer stdin for sensitive text (but see privacy below).

## Privacy: read before enabling clipboard watch

The database contains **plaintext**, not encrypted text. It lives in your OS-specific user data directory, or the path specified by `--db` or `KNOT_LOCAL_DATA`. Other people or software with access to your operating system account may read it. Exports are plaintext as well.

Clipboard watch is disabled on every app startup. If you explicitly turn it on, passwords or payment details may be recorded. Knot does not claim to reliably detect secrets. Turn it off before copying sensitive information. Manual copying into the system clipboard is subject to your OS/clipboard manager's own history and sync settings. Delete/clear removes database records but cannot erase operating-system backups, clipboard history, exports, or storage snapshots.

Recordings are captured after pressing Record, up to ten minutes; a temporary WAV file is created during transcription and normally deleted afterward. Unexpected termination can leave temporary files. Imported audio stays where you chose it; the app never deletes the source. Model files are external and may use different licenses. Review model provenance before use.

## Contribute

See [CONTRIBUTING.md](CONTRIBUTING.md). Honest testing on physical Windows, Linux, and macOS systems is particularly useful. We'd like to improve mixed Lebanese Arabic/French/English speech recognition with consented, non-sensitive sample phrases and reproducible tests, not private recordings or artificial metrics.

[MIT license](LICENSE). See [third-party notes](docs/dependencies.md).
