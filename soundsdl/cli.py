"""Argumente und Einstiegspunkt der Kommandozeile."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .commands import list_subscriptions, remove_subscription, run_search
from .config import DEFAULT_LIMIT, DEFAULT_SUBSCRIPTIONS_FILE, MAX_DOWNLOAD_WORKERS
from .download import run_downloads
from .version import __version__


class SoundsdownloaderHelpFormatter(argparse.RawDescriptionHelpFormatter):
    """Formatiert die Hilfe mit erhaltenen Absätzen und mehr Platz."""

    def __init__(self, prog: str) -> None:
        super().__init__(prog, max_help_position=30)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="soundsdownloader",
        add_help=False,
        formatter_class=SoundsdownloaderHelpFormatter,
        usage=(
            "soundsdownloader [SUCHBEGRIFF] [OPTIONEN]\n"
            "       soundsdownloader --download [DATEI] [OPTIONEN]\n"
            "       soundsdownloader --list [DATEI]\n"
            "       soundsdownloader --remove NUMMER [--abo DATEI]"
        ),
        description=(
            "Podcasts aus der ARD Audiothek suchen, merken und herunterladen.\n"
            "\n"
            "soundsdownloader durchsucht die ARD Audiothek, verwaltet eine Abo-Liste\n"
            "(Standard: abo.json) und lädt alle Folgen der abonnierten\n"
            "Sendungen nach downloads/ im aktuellen Verzeichnis."
        ),
        epilog=(
            "Beispiele:\n"
            "  soundsdownloader \"Tatort\"         Podcasts suchen\n"
            "  soundsdownloader \"Tatort\" --add   Treffer zur Abo-Liste hinzufügen\n"
            "  soundsdownloader --list           Abo-Liste nummeriert anzeigen\n"
            "  soundsdownloader --remove 3       Eintrag 3 nach Rückfrage entfernen\n"
            "  soundsdownloader --download       alle Abos herunterladen\n"
            "  soundsdownloader --download -j 4  mit maximal 4 parallelen Downloads\n"
            "\n"
            "Hinweis:\n"
            "  Der Suchbegriff muss bei --add vor der Option stehen.\n"
            "  Ohne Parameter wird diese Hilfe angezeigt."
        ),
    )

    search = parser.add_argument_group("Suchen")
    search.add_argument(
        "term",
        nargs="?",
        metavar="SUCHBEGRIFF",
        help=(
            "Suchbegriff, z. B. \"Tatort\" oder \"Kein Mucks\". "
            "Entfällt bei --download, --list und --remove."
        ),
    )
    search.add_argument(
        "-n", "--limit",
        type=int,
        default=DEFAULT_LIMIT,
        metavar="ANZAHL",
        help=f"maximale Trefferzahl (Standard: {DEFAULT_LIMIT}).",
    )
    search.add_argument(
        "--fuzzy",
        action="store_true",
        help="auch unscharfe Treffer der API anzeigen.",
    )
    search.add_argument(
        "--json",
        action="store_true",
        help="Treffer als JSON ausgeben.",
    )

    subscriptions = parser.add_argument_group("Abo-Liste")
    subscriptions.add_argument(
        "--add",
        nargs="?",
        const=DEFAULT_SUBSCRIPTIONS_FILE,
        default=None,
        metavar="DATEI",
        help=(
            "Suchtreffer zur Abo-Liste hinzufügen. Der Suchbegriff muss "
            f"davor stehen (Standard: {DEFAULT_SUBSCRIPTIONS_FILE})."
        ),
    )
    subscriptions.add_argument(
        "-l", "--list",
        nargs="?",
        const=DEFAULT_SUBSCRIPTIONS_FILE,
        default=None,
        metavar="DATEI",
        help=(
            "Abo-Liste durchnummeriert anzeigen "
            f"(Standard: {DEFAULT_SUBSCRIPTIONS_FILE})."
        ),
    )
    subscriptions.add_argument(
        "-r", "--remove",
        type=int,
        default=None,
        metavar="NUMMER",
        help="Eintrag mit NUMMER nach Rückfrage entfernen.",
    )
    subscriptions.add_argument(
        "--abo",
        default=None,
        metavar="DATEI",
        help=(
            "Abo-Datei für --list und --remove "
            f"(Standard: {DEFAULT_SUBSCRIPTIONS_FILE})."
        ),
    )

    download = parser.add_argument_group("Download")
    download.add_argument(
        "--download",
        nargs="?",
        const=DEFAULT_SUBSCRIPTIONS_FILE,
        default=None,
        metavar="DATEI",
        help=(
            "alle Folgen der Abo-Liste nach downloads/ herunterladen "
            f"(Standard: {DEFAULT_SUBSCRIPTIONS_FILE})."
        ),
    )
    download.add_argument(
        "-j", "--jobs",
        type=int,
        default=0,
        metavar="N",
        help=(
            "parallele Downloads; Standard: CPU-Threads/2, maximal "
            f"{MAX_DOWNLOAD_WORKERS}."
        ),
    )

    general = parser.add_argument_group("Allgemein")
    general.add_argument(
        "--version",
        action="version",
        version=f"soundsdownloader {__version__}",
        help="Version anzeigen und beenden.",
    )
    general.add_argument(
        "-h", "--help",
        action="help",
        help="diese Hilfe anzeigen und beenden.",
    )

    return parser


def _check_remove(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.term:
        parser.error("--remove kann nicht mit einem Suchbegriff kombiniert werden.")
    if args.list is not None:
        parser.error("--remove und --list können nicht kombiniert werden.")
    if args.add is not None or args.download is not None:
        parser.error("--remove kann nicht mit --add oder --download kombiniert werden.")
    if args.json or args.fuzzy:
        parser.error("--remove kann nicht mit --json oder --fuzzy kombiniert werden.")
    if args.jobs:
        parser.error("--jobs ist nur mit --download erlaubt.")


def _check_list(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.term:
        parser.error("--list kann nicht mit einem Suchbegriff kombiniert werden.")
    if args.add is not None or args.download is not None:
        parser.error("--list kann nicht mit --add oder --download kombiniert werden.")
    if args.json or args.fuzzy:
        parser.error("--list kann nicht mit --json oder --fuzzy kombiniert werden.")
    if args.jobs:
        parser.error("--jobs ist nur mit --download erlaubt.")


def _check_download(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.term:
        parser.error("--download kann nicht mit einem Suchbegriff kombiniert werden.")
    if args.add is not None:
        parser.error("--download und --add können nicht kombiniert werden.")
    if args.json:
        parser.error("--download kann nicht mit --json kombiniert werden.")
    if args.jobs < 0:
        parser.error("--jobs darf nicht negativ sein.")


def _main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    if argv is None:
        argv = sys.argv[1:]
    if not argv:
        parser.print_help()
        return 0
    args = parser.parse_args(argv)

    if args.remove is not None:
        _check_remove(parser, args)
        return remove_subscription(Path(args.abo or DEFAULT_SUBSCRIPTIONS_FILE), args.remove)

    if args.list is not None:
        _check_list(parser, args)
        return list_subscriptions(Path(args.abo or args.list))

    if args.download is not None:
        _check_download(parser, args)
        return run_downloads(Path(args.download), workers=args.jobs or None)

    if not args.term:
        parser.error("Suchbegriff fehlt (oder --download/--list/--remove verwenden).")
    return run_search(args)


def main(argv: list[str] | None = None) -> int:
    try:
        return _main(argv)
    except KeyboardInterrupt:
        print("\nAbgebrochen.", file=sys.stderr)
        return 130
