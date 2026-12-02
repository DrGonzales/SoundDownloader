import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import soundsdownloader as sd


def podcast(pid: str, title: str = "Titel") -> sd.Podcast:
    return sd.Podcast(id=pid, title=title, episode_count=1, path=None, publisher=None)


class FilenameTests(unittest.TestCase):
    def test_safe_filename_replaces_invalid_characters(self):
        self.assertEqual(sd.safe_filename('a/b:c?'), "a_b_c_")

    def test_safe_filename_empty(self):
        self.assertEqual(sd.safe_filename(" . "), "podcast")

    def test_episode_filename_with_date(self):
        episode = sd.Episode("1", "Folge", "2026-11-09T10:00:00Z", "u")
        self.assertEqual(sd.episode_filename(episode), "2026-11-09 - Folge.mp3")

    def test_episode_filename_without_date(self):
        episode = sd.Episode("1", "Folge", None, "u")
        self.assertEqual(sd.episode_filename(episode), "Folge.mp3")

    def test_episode_filename_uses_mime_extension(self):
        episode = sd.Episode("1", "Folge", None, "u", "audio/mp4")
        self.assertEqual(sd.episode_filename(episode), "Folge.m4a")

    def test_extension_defaults_to_mp3(self):
        self.assertEqual(sd.extension_for_mime(None), ".mp3")
        self.assertEqual(sd.extension_for_mime("video/x-unknown"), ".mp3")
        self.assertEqual(sd.extension_for_mime("audio/mpeg; charset=x"), ".mp3")

    def test_unique_destination_adds_id_for_duplicates(self):
        used: set[Path] = set()
        path = Path("x/2026-01-01 - T.mp3")
        first = sd.unique_destination(path, sd.Episode("a", "T", None, "u"), used)
        second = sd.unique_destination(path, sd.Episode("b", "T", None, "u"), used)
        self.assertEqual(first, path)
        self.assertEqual(second.name, "2026-01-01 - T [b].mp3")


class EpisodeTests(unittest.TestCase):
    def test_prefers_download_url(self):
        node = {
            "id": 1,
            "title": "T",
            "audios": [{"url": "u", "downloadUrl": "d", "mimeType": "audio/mpeg"}],
        }
        episode = sd.Episode.from_node(node)
        self.assertEqual(episode.audio_url, "d")
        self.assertEqual(episode.mime_type, "audio/mpeg")

    def test_download_not_allowed(self):
        node = {"id": 1, "title": "T", "audios": [{"url": "u", "allowDownload": False}]}
        self.assertIsNone(sd.Episode.from_node(node).audio_url)


class SearchTests(unittest.TestCase):
    def test_title_matches_ignores_case_umlauts_and_stopwords(self):
        tokens = sd.search_tokens("Kalk und Welk")
        self.assertTrue(sd.title_matches(podcast("1", "KALK & WELK"), tokens))
        self.assertTrue(sd.title_matches(podcast("1", "Größe"), sd.search_tokens("groesse")))
        self.assertFalse(sd.title_matches(podcast("1", "Tatort"), tokens))


class SubscriptionTests(unittest.TestCase):
    def test_add_skips_duplicates_but_adds_new(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "abo.json"
            added, dups = sd.add_subscriptions([podcast("1")], path)
            self.assertEqual((len(added), len(dups)), (1, 0))
            added, dups = sd.add_subscriptions([podcast("1"), podcast("2")], path)
            self.assertEqual([p.id for p in added], ["2"])
            self.assertEqual([p.id for p in dups], ["1"])
            self.assertEqual(len(json.loads(path.read_text(encoding="utf-8"))), 2)

    def test_add_only_existing_leaves_file_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "abo.json"
            sd.add_subscriptions([podcast("1")], path)
            before = path.read_text(encoding="utf-8")
            added, dups = sd.add_subscriptions([podcast("1")], path)
            self.assertEqual((added, len(dups)), ([], 1))
            self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_invalid_json_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "abo.json"
            path.write_text("{", encoding="utf-8")
            with self.assertRaises(sd.SubscriptionError):
                sd.load_subscriptions(path)

    def test_podcast_from_dict_roundtrip(self):
        original = podcast("7", "Name")
        self.assertEqual(sd.Podcast.from_dict(original.to_dict()), original)


class StatsTests(unittest.TestCase):
    def test_summary_splits_skipped(self):
        stats = sd.DownloadStats(downloaded=2, skipped_existing=3, skipped_unavailable=1)
        self.assertEqual(stats.skipped, 4)
        self.assertEqual(
            stats.summary(),
            "2 geladen, 4 übersprungen (3 vorhanden, 1 ohne Download), 0 Fehler",
        )

    def test_merge(self):
        total = sd.DownloadStats(downloaded=1)
        total.merge(sd.DownloadStats(downloaded=1, failed=2, skipped_existing=1))
        self.assertEqual((total.downloaded, total.failed, total.skipped_existing), (2, 2, 1))


class CopyStreamTests(unittest.TestCase):
    def tearDown(self):
        sd.CANCEL_EVENT.clear()

    def test_copies_all_data(self):
        import io
        target = io.BytesIO()
        sd.copy_stream(io.BytesIO(b"abc" * 100), target, chunk_size=10)
        self.assertEqual(target.getvalue(), b"abc" * 100)

    def test_cancel_raises(self):
        import io
        sd.CANCEL_EVENT.set()
        with self.assertRaises(sd.DownloadCancelled):
            sd.copy_stream(io.BytesIO(b"abc"), io.BytesIO())


class CliTests(unittest.TestCase):
    def test_no_args_prints_help(self):
        self.assertEqual(sd.main([]), 0)

    def test_version(self):
        with self.assertRaises(SystemExit) as ctx:
            sd.main(["--version"])
        self.assertEqual(ctx.exception.code, 0)

    def test_conflicting_modes_exit_2(self):
        with self.assertRaises(SystemExit) as ctx:
            sd.main(["--remove", "1", "--list"])
        self.assertEqual(ctx.exception.code, 2)

    def test_keyboard_interrupt_returns_130(self):
        original = sd._main
        sd._main = lambda argv=None: (_ for _ in ()).throw(KeyboardInterrupt())
        try:
            self.assertEqual(sd.main(["x"]), 130)
        finally:
            sd._main = original


if __name__ == "__main__":
    unittest.main()
