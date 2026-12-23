import tempfile
import unittest
from pathlib import Path
import json
from knot_local.history import History, clean
from knot_local.voice import local_model, write_wav
import wave
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import sys
from knot_local.voice import transcribe

class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.path=Path(self.directory.name)/"history.db"
        self.h=History(self.path)

    def tearDown(self):
        self.h.close()
        self.directory.cleanup()

    def test_original_and_edit_survive_restart(self):
        raw="  Salut   كيفك  bro?\n  Réunion à 14h."
        idx=self.h.add("voice",raw)
        self.assertEqual(self.h.get(idx)["raw"],raw)
        self.assertEqual(self.h.get(idx)["edited"],"Salut كيفك bro?\nRéunion à 14h.")
        self.h.edit(idx,"Salut, كيفك? Meet at two.")
        self.h.close()
        self.h=History(self.path)
        self.assertEqual(self.h.get(idx)["raw"],raw)
        self.assertEqual(self.h.get(idx)["edited"],"Salut, كيفك? Meet at two.")
        self.assertEqual([r["id"] for r in self.h.search("réunion")],[idx])
        self.assertEqual([r["id"] for r in self.h.search("MEET")],[idx])
        self.assertEqual([r["id"] for r in self.h.search("كيفك")],[idx])

    def test_clipboard_preserves_code_and_whitespace(self):
        raw="def x():\n    return  True\n"
        idx=self.h.add("clipboard",raw)
        self.assertEqual(self.h.get(idx)["edited"],raw)
        self.assertEqual(self.h.search("return","clipboard")[0]["raw"],raw)
        self.assertFalse(self.h.search("return","note"))

    def test_literal_queries_and_quotes(self):
        idx=self.h.add("note","100% _ ' ?")
        self.assertEqual(self.h.search("%")[0]["id"],idx)
        self.assertFalse(self.h.search("'; DROP TABLE entries; --"))

    def test_clear_delete(self):
        a=self.h.add("note","one")
        self.h.add("note","two")
        self.h.delete(a)
        self.assertEqual(len(self.h.search()),1)
        self.h.clear()
        self.assertEqual(self.h.search(),[])

    def test_invalid_data(self):
        for kind, raw in [("unknown","x"),("voice","  "),("note","x"*100001)]:
            with self.assertRaises(ValueError): self.h.add(kind,raw)
        self.assertEqual(self.h.search(),[])

    def test_export_exclusive_unicode(self):
        self.h.add("note","مرحبا! Bonjour!")
        path=Path(self.directory.name)/"export.json"
        self.h.export(path)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["entries"][0]["raw"],"مرحبا! Bonjour!")
        with self.assertRaises(FileExistsError):self.h.export(path)

    def test_cleanup_is_conservative(self):
        self.assertEqual(clean("  hey\tbonjour     سلام  "), "hey bonjour سلام")

class VoiceTests(unittest.TestCase):
    def test_requires_explicit_model_files(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):local_model(directory)
            for name in ("config.json","tokenizer.json","model.bin"):
                (Path(directory)/name).touch()
            self.assertEqual(local_model(directory),directory)

    def test_voice_adapter_contract_with_stub_not_inference(self):
        # Verifies the application's integration contract only. This is not
        # a real speech recognition test, and is reported as such.
        with tempfile.TemporaryDirectory() as directory:
            for name in ("config.json","tokenizer.json","model.bin"):
                (Path(directory)/name).touch()
            model=MagicMock()
            model.return_value.transcribe.return_value=([SimpleNamespace(text=" Bonjour"), SimpleNamespace(text=" كيفك?")], None)
            with patch.dict(sys.modules, {"faster_whisper":SimpleNamespace(WhisperModel=model)}):
                result=transcribe("audio.wav",directory,"fr")
            self.assertEqual(result,"Bonjour كيفك?")
            model.assert_called_once_with(directory,device="cpu",compute_type="int8",local_files_only=True)
            model.return_value.transcribe.assert_called_once_with("audio.wav",language="fr",task="transcribe",vad_filter=True)

    def test_wav_format(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"sample.wav"
            write_wav(path,b"\x00\x00"*160)
            with wave.open(str(path),"rb") as reader:
                self.assertEqual(reader.getnchannels(),1)
                self.assertEqual(reader.getframerate(),16000)
                self.assertEqual(reader.getsampwidth(),2)
                self.assertEqual(reader.getnframes(),160)
