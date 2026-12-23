# Release verification

## Verified in a clean Linux QA workspace (Python 3.12)

- 11 automated tests passed, including real subprocess CLI add, edit, search, export and delete.
- An offline package installation from source succeeded. The installed package (outside its source directory) created and found a local note.
- Unicode raw/edited search persists across processes. Clipboard code whitespace is preserved. Deletion, exclusive JSON export, WAV format, and explicit local-model path validation are tested.
- Desktop module imports successfully. Native rendering and interaction were not tested: the isolated virtual display could not open its listener.
- Optional faster-whisper 1.2.1 and sounddevice 0.5.6 installed in an isolated QA directory.
- Voice adapter contract test uses a stub to check explicit local-only model loading, transcription (not translation), language selection and segment handling. This test does **not** run acoustic inference.

## Unverified

A real tiny-model transcription run was attempted. The public model configuration/tokenizer downloaded, but its model.bin download repeatedly timed out. No speech recognition result is claimed. Physical microphone recording, native desktop clipboard behavior, cross-platform GUI rendering, and code-switching accuracy require real device and model tests. Cross-platform CI is provided; status is only known once that CI runs.

No global hotkey, automatic typing or installer binary is included.
