#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""yayin_manifesti.py — public yayin manifestini uret.

Manifest plan disidir: `yayinla` onu kopyalamaz, `KORUNAN` silmesini engeller.
216 = plan 219 - uc haric dosya:
  docs/DERSLER_v1_2026-08-30.md     (yayin DERSLER'i)
  docs/OLGULAR.md                   (makine olgu defteri)
  docs/DEVIR-2026-11-22-1923.md     (DEVIR kaydi; KORUNAN'da)
Bu uc dosya planda kalir; olgu_lint ve attestation onlari ayrica dogrular.

Yalniz parity 0/0/0 ve sir taramasi temizken yazar.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import yayinla  # noqa: E402

HARIC = ('docs/DERSLER_v1_2026-08-30.md', 'docs/OLGULAR.md',
         'docs/DEVIR-2026-11-22-1923.md')
SURUM = 'YAYIN-MANIFESTI/v1'
DOSYA = 'docs/YAYIN-MANIFESTI.json'


def git_head(kok, etiket):
    try:
        r = subprocess.run(['git', '-C', kok, 'rev-parse', 'HEAD'],
                           capture_output=True, text=True, timeout=30)
    except OSError as exc:
        raise SystemExit('HATA: git calismadi (%s): %s' % (etiket, exc))
    h = (r.stdout or '').strip()
    if r.returncode != 0 or not re.fullmatch(r'[0-9a-f]{40}', h):
        raise SystemExit('HATA: %s HEAD okunamadi' % etiket)
    return h


def sha256(yol):
    h = hashlib.sha256()
    with open(yol, 'rb') as f:
        for parca in iter(lambda: f.read(1024 * 1024), b''):
            h.update(parca)
    return h.hexdigest()


def link_sha256(hedef):
    return hashlib.sha256(hedef.encode('utf-8')).hexdigest()


def main():
    ap = argparse.ArgumentParser(description='Public yayin manifesti uret.')
    ap.add_argument('--lab', default=os.environ.get('ATLAS_LAB'),
                    help='yerel kaynak agacinin koku (veya ATLAS_LAB)')
    ap.add_argument('--cikti', default=os.path.join(KOK, DOSYA),
                    help='manifest yolu (varsayilan: %s)' % DOSYA)
    a = ap.parse_args()
    if not a.lab:
        print('HATA: --lab <yol> gerekli (veya ATLAS_LAB).', file=sys.stderr)
        return 2
    lab = os.path.abspath(os.path.expanduser(a.lab))
    if not os.path.isdir(lab):
        print('HATA: kaynak dizin yok: %s' % lab, file=sys.stderr)
        return 2

    istenen = yayinla.topla(lab)
    yeni, degisen, ayni, atlanan = yayinla.plan(istenen, lab)
    silinecek = yayinla.fazlalik(istenen)
    bulgular = yayinla.sir_tara(istenen)
    if bulgular:
        print('HATA: sir taramasi %d bulgu verdi; manifest yazilmadi.'
              % len(bulgular), file=sys.stderr)
        return 1
    if yeni or degisen or silinecek:
        print('HATA: parity temiz degil (yeni=%d degisen=%d silinecek=%d); '
              'manifest yazilmadi.' % (len(yeni), len(degisen), len(silinecek)),
              file=sys.stderr)
        return 1

    eksik = [h for h in HARIC if h not in istenen]
    if eksik:
        print('HATA: defter dosyasi planda yok: %s' % ', '.join(eksik),
              file=sys.stderr)
        return 1
    hedef = [rel for rel in sorted(istenen) if rel not in HARIC]
    if len(hedef) != 216:
        print('HATA: manifest 216 dosya bekliyor, %d bulundu.' % len(hedef),
              file=sys.stderr)
        return 1

    dosyalar = []
    for rel in hedef:
        tam = os.path.join(KOK, rel)
        if os.path.islink(tam):
            # Symlink'in kendisi yayin nesnesidir; hedef metni hash'lenir.
            dosyalar.append({'yol': rel, 'sha256': link_sha256(os.readlink(tam)),
                             'tur': 'link'})
        elif not os.path.isfile(tam):
            print('HATA: hedef dosya yok: %s' % rel, file=sys.stderr)
            return 1
        else:
            dosyalar.append({'yol': rel, 'sha256': sha256(tam)})
    for rel in HARIC:
        if not os.path.isfile(os.path.join(KOK, rel)):
            print('HATA: defter dosyasi hedefte yok: %s' % rel, file=sys.stderr)
            return 1

    cikti = os.path.abspath(os.path.expanduser(a.cikti))
    rel_cikti = os.path.relpath(cikti, KOK).replace(os.sep, '/')
    if rel_cikti in istenen:
        print('HATA: manifest plan dosyasi olamaz: %s' % rel_cikti, file=sys.stderr)
        return 1

    manifest = {
        'surum': SURUM,
        'kaynak_head': git_head(lab, 'kaynak'),
        'kaynak_profil': 'yerel',
        'kamu_head': git_head(KOK, 'kamu'),
        'planda': len(istenen),
        'dosya_sayisi': len(dosyalar),
        'haric': list(HARIC),
        'dosyalar': dosyalar,
        'parite': {
            'planda': len(istenen),
            'yeni': len(yeni),
            'degisen': len(degisen),
            'silinen': len(silinecek),
            'ayni': len(ayni),
            'atlandi': sorted(atlanan),
        },
        'sir_taramasi': {
            'sonuc': 'TEMIZ',
            'bulgu': 0,
            'kapsam': len(istenen),
            'link': sum(1 for x in dosyalar if x.get('tur') == 'link'),
            'duzenli': len(istenen) - sum(
                1 for x in dosyalar if x.get('tur') == 'link'),
        },
    }
    gecici = cikti + '.tmp'
    with open(gecici, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write('\n')
    os.replace(gecici, cikti)
    print('YAYIN-MANIFESTI: YAZILDI %s · dosya=%d · plan=%d · '
          'parite=0/0/0 · sir=TEMIZ'
          % (rel_cikti, len(dosyalar), len(istenen)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
