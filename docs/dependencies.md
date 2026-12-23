# Dependencies

The base application uses Python's standard library including SQLite and Tkinter/Tcl-Tk. Python and Tcl/Tk are separately distributed by the user or OS.

Optional voice dependencies:
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (MIT)
- [sounddevice](https://github.com/spatialaudio/python-sounddevice) (MIT)
- Their transitive packages include CTranslate2, PyAV, NumPy, ONNX Runtime, tokenizers and Hugging Face Hub; installers retain their own packaging licenses. Their exact dependency set varies by platform/version.

No library binaries or model weights are bundled. Model files are acquired separately by users. Consult the model repository's specific license and documentation before redistribution. The Knot Local project source is MIT; that does not relicense third-party code, models or audio.
