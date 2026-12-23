# Contributions

Help with a real user problem. Start with a minimal reproducible bug report or a proposed change.

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

The core has no third-party runtime dependencies. Voice extras are optional; keep any new network access opt-in and documented. Preserve the user's original transcript and clipboard formatting.

Useful first contributions:
- Test Tkinter layout and keyboard navigation at different DPI settings.
- Test local microphone capture and report OS/CPU/model/version without private audio.
- Add synthetic multilingual test phrases with expected text and a documented scoring method.
- Improve accessible labels and screen reader support.
- Add local-model management with clear storage and license information.

Do not upload personal clipboard contents, account information, API keys, or other people's recordings. Use synthetic examples. All submitted changes are expected to be licensed under MIT.
