#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""yayin_manifesti_dogrula.py — yayin manifestini public agac ve attestation ile dogrula.

Kontroller:
  - sema ve surum; planda=218; dosya_sayisi=216; haric = iki defter
  - 216 yol tekil, guvenli, mevcut; sha256 eslesir; 216+2=218
  - parite 0/0/0; 3 ATLANDI yolu
  - sir taramasi 218 kapsam; public dosyalarda yeniden 0 bulgu
  - kaynak/kamu HEAD bicimi; kamu HEAD, HEAD'in atasi
  - attestation.json semasi ve kanit_dogrula PASS
"""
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

HARIC = ('docs/DERSLER_v1_2026-08-30.md', 'docs/OLGULAR.md')
SURUM = 'YAYIN-MANIFESTI/v1'
DOSYA = 'docs/YAYIN-MANIFESTI.json'
ATLANDI = sorted(yayinla.YEREL_TEST_DOSYALARI)


def hata(mesaj):
    print('FAIL YAYIN-MANIFESTI: %s' % mesaj, file=sys.stderr)
    return 1


def sha256(yol):
    h = hashlib.sha256()
    with open(yol, 'rb') as f:
        for parca in iter(lambda: f.read(1024 * 1024), b''):
            h.update(parca)
    return h.hexdigest()


def link_sha256(hedef):
    return hashlib.sha256(hedef.encode('utf-8')).hexdigest()


def main():
    yol = os.path.join(KOK, DOSYA)
    if not os.path.isfile(yol):
        return hata('manifest yok: %s' % DOSYA)
    try:
        with open(yol, encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError) as exc:
        return hata('manifest okunamadi: %s' % type(exc).__name__)
    if not isinstance(d, dict):
        return hata('manifest nesne degil')
    for anahtar in ('surum', 'kaynak_head', 'kaynak_profil', 'kamu_head',
                    'planda', 'dosya_sayisi', 'haric', 'dosyalar',
                    'parite', 'sir_taramasi'):
        if anahtar not in d:
            return hata('eksik alan: %s' % anahtar)
    if d['surum'] != SURUM:
        return hata('surum gecersiz: %r' % d['surum'])
    if d['kaynak_profil'] != 'yerel':
        return hata('kaynak_profil gecersiz: %r' % d['kaynak_profil'])
    for anahtar in ('kaynak_head', 'kamu_head'):
        if not isinstance(d[anahtar], str) or not re.fullmatch(r'[0-9a-f]{40}', d[anahtar]):
            return hata('%s 40 hex degil' % anahtar)
    if d['planda'] != 218:
        return hata('planda 218 degil: %r' % d['planda'])
    if d['dosya_sayisi'] != 216:
        return hata('dosya_sayisi 216 degil: %r' % d['dosya_sayisi'])
    if d['haric'] != list(HARIC):
        return hata('haric listesi iki defterle ayni degil')
    if not isinstance(d['dosyalar'], list):
        return hata('dosyalar liste degil')
    if len(d['dosyalar']) != 216:
        return hata('216 dosya bekleniyor, %d var' % len(d['dosyalar']))
    gorulen = set()
    for kayit in d['dosyalar']:
        if not isinstance(kayit, dict) or set(kayit) not in (
                {'yol', 'sha256'}, {'yol', 'sha256', 'tur'}):
            return hata('dosya kaydi semasi gecersiz')
        if 'tur' in kayit and kayit['tur'] != 'link':
            return hata('bilinmeyen dosya turu: %r' % kayit['tur'])
        rel = kayit['yol']
        h = kayit['sha256']
        if (not isinstance(rel, str) or not rel or rel in HARIC
                or rel.startswith('/') or '..' in rel.split('/') or '\\' in rel):
            return hata('guvensiz veya yinelenen yol: %r' % rel)
        if rel in gorulen:
            return hata('yinelenen yol: %s' % rel)
        gorulen.add(rel)
        if not isinstance(h, str) or not re.fullmatch(r'[0-9a-f]{64}', h):
            return hata('sha256 gecersiz: %s' % rel)
        tam = os.path.join(KOK, rel)
        if kayit.get('tur') == 'link':
            if not os.path.islink(tam):
                return hata('link bekleniyordu: %s' % rel)
            if link_sha256(os.readlink(tam)) != h:
                return hata('link sha256 eslesmiyor: %s' % rel)
        else:
            if os.path.islink(tam) or not os.path.isfile(tam):
                return hata('dosya yok veya symlink: %s' % rel)
            if sha256(tam) != h:
                return hata('sha256 eslesmiyor: %s' % rel)
    if len(d['dosyalar']) + len(HARIC) != d['planda']:
        return hata('216 + 2 != planda')
    for rel in HARIC:
        if not os.path.isfile(os.path.join(KOK, rel)):
            return hata('defter dosyasi yok: %s' % rel)

    p = d['parite']
    if not isinstance(p, dict):
        return hata('parite nesne degil')
    if p.get('planda') != d['planda']:
        return hata('parite.planda uyusmuyor')
    if p.get('yeni') != 0 or p.get('degisen') != 0 or p.get('silinen') != 0:
        return hata('parite 0/0/0 degil')
    if p.get('ayni') != d['planda']:
        return hata('parite.ayni planda degil')
    if sorted(p.get('atlandi') or []) != ATLANDI:
        return hata('ATLANDI listesi beklenen 3 dosya degil')
    for rel in ATLANDI:
        if not os.path.isfile(os.path.join(KOK, rel)):
            return hata('ATLANDI dosyasi yok: %s' % rel)

    s = d['sir_taramasi']
    if not isinstance(s, dict):
        return hata('sir_taramasi nesne degil')
    if s.get('sonuc') != 'TEMIZ' or s.get('bulgu') != 0:
        return hata('sir_taramasi TEMIZ/0 degil')
    if s.get('kapsam') != d['planda']:
        return hata('sir_taramasi.kapsam planda degil')
    baglanti = sum(1 for k in d['dosyalar'] if k.get('tur') == 'link')
    if s.get('link') != baglanti:
        return hata('sir_taramasi.link symlink sayisi degil')
    if s.get('duzenli') != d['planda'] - baglanti:
        return hata('sir_taramasi.duzenli kapsam degil')
    # Public agacta KORUNAN dosyalari da bulunur; kaynak plan 218'dir.
    plan = set(yayinla.topla(KOK)) - set(yayinla.KORUNAN)
    # Manifest kendisi plan disidir; plan kumesinden cikarilir.
    if plan - set(HARIC) - {DOSYA} != gorulen:
        return hata('216 dosya, plan - haric kumesiyle ayni degil')
    istenen = {rel: os.path.join(KOK, rel) for rel in sorted(gorulen | set(HARIC))}
    bulgular = yayinla.sir_tara(istenen)
    if bulgular:
        return hata('yeniden sir taramasi %d bulgu verdi' % len(bulgular))

    r = subprocess.run(['git', '-C', KOK, 'merge-base', '--is-ancestor',
                        d['kamu_head'], 'HEAD'], capture_output=True, text=True)
    if r.returncode != 0:
        return hata('kamu_head HEAD\'in atasi degil')

    att_yol = os.path.join(KOK, 'attestation.json')
    if not os.path.isfile(att_yol):
        return hata('attestation.json yok')
    try:
        with open(att_yol, encoding='utf-8') as f:
            att = json.load(f)
    except (OSError, ValueError) as exc:
        return hata('attestation okunamadi: %s' % type(exc).__name__)
    if not isinstance(att, dict):
        return hata('attestation nesne degil')
    for anahtar in ('commit', 'tree', 'file_count', 'tree_sha256'):
        if anahtar not in att:
            return hata('attestation eksik alan: %s' % anahtar)
    if not isinstance(att['file_count'], int) or att['file_count'] < 216:
        return hata('attestation file_count 216 altinda')
    beklenen = {k['yol']: k['sha256'] for k in d['dosyalar']}
    files = att.get('files')
    if not isinstance(files, list):
        return hata('attestation files liste degil')
    att_216 = {f['path']: f['sha256'] for f in files
               if isinstance(f, dict) and f.get('path') in beklenen}
    for rel, h in beklenen.items():
        if att_216.get(rel) != h:
            return hata('attestation files uyusmuyor: %s' % rel)

    r = subprocess.run([sys.executable, os.path.join(TOOLS, 'kanit_dogrula.py')],
                       cwd=KOK, capture_output=True, text=True)
    if r.returncode != 0:
        son = (r.stdout or r.stderr or '').strip().splitlines()
        return hata('attestation dogrulanmadi: %s' % (son[-1] if son else 'rc!=0'))

    print('PASS YAYIN-MANIFESTI: 216 dosya · plan 218 · parite 0/0/0 · '
          'sir TEMIZ · attestation PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
