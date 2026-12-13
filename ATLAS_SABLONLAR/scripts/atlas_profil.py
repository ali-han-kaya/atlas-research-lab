#!/usr/bin/env python3
"""Atlas agac profili — kamu/ozel ayriminin TEK kaynagi.

Kamu agaci public-only isaretlerden birini tasir. Kamu kaniti veya dogrulama
araci da isaret sayilir; boylece bir belge kayboldugunda kapi sessizce ozel
moda dusmez. Bu isaretlerin hicbiri yoksa agac ozeldir.
"""
import pathlib


KAMU_ISARETLERI = (
    pathlib.Path("docs") / "CALISTIRMA-MAKBUZU.md",
    pathlib.Path("docs") / "VAKA-CALISMASI.md",
    pathlib.Path("docs") / "YAYIN-PLANI.md",
    pathlib.Path("docs") / "YAYIN-SOZLESMESI.md",
    pathlib.Path("docs") / "ATLAS-KISA-TUR.md",
    pathlib.Path("docs") / "BACKPORT-SOZLESMESI.md",
    pathlib.Path("docs") / "BORC.md",
    pathlib.Path("scripts") / "kur_hooks.sh",
    pathlib.Path("tools") / "yayin_manifest.json",
    pathlib.Path("attestation.json"),
    pathlib.Path("tools") / "kanit_dogrula.py",
)


def profil(kok):
    """Agacin kamu/ozel profilini dondur."""
    kok = pathlib.Path(kok)
    if any((kok / isaret).is_file() for isaret in KAMU_ISARETLERI):
        return "kamu"
    return "ozel"


def kamu_agaci(kok):
    """Kamu agaci ise True; yerel profil ise False."""
    return profil(kok) == "kamu"
