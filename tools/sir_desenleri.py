#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sir_desenleri — sır kapılarının TEK desen kaynağı.

NEDEN VAR
  `sir_kapisi` yalnız iki desen tanıyordu; `dogrula` ve `yayinla` yedi desen
  ile PEM anahtarını tarıyordu. Aynı commit için kapılar farklı sırları
  görüyordu. Bu modül listeyi tek yerde tutar; üç çağrı yeri ve pre-commit
  kapsam kapısı aynı listeyi kullanır.

KURALLAR
  postgres-dsn  : postgres(ql)://<kullanici>:<parola>@<host>   (iki grubu var)
  neon          : npg_<8+ karakter>
  openai        : sk- veya sk-proj-<24+ alfanumerik>
  github        : ghp_<30+ alfanumerik>
  aws           : AKIA<16 büyük harf/rakam>
  slack         : xox[bap]-<10+ karakter>
  google        : AIza<35 karakter>
  private-key   : -----BEGIN ... PRIVATE KEY----- + 64+ base64 satırı
"""
import re

# DSN deseni kullanıcı ve parola gruplarını taşır: `sir_kapisi` yer tutucu
# kararını bu gruplarla verir. Diğer çağrı yerleri yalnız `search` kullanır.
SIR_KALIPLARI = [
    ('postgres-dsn', re.compile(r'postgres(?:ql)?://([^\s:/]+):([^\s@]+)@')),
    ('neon', re.compile(r'npg_[A-Za-z0-9]{8,}')),
    ('openai', re.compile(r'sk-(?:proj-)?[A-Za-z0-9]{24,}')),
    ('github', re.compile(r'ghp_[A-Za-z0-9]{30,}')),
    ('aws', re.compile(r'AKIA[0-9A-Z]{16}')),
    ('slack', re.compile(r'xox[bap]-[A-Za-z0-9-]{10,}')),
    ('google', re.compile(r'AIza[0-9A-Za-z_-]{35}')),
]

# Gerçek PEM anahtarının başlığın ALTINDA uzun base64 gövdesi vardır. Örnek
# komutlarda geçen `-----BEGIN ... KEY-----` bu desene uymaz.
ANAHTAR = re.compile(
    r'-----BEGIN [A-Z ]*PRIVATE KEY-----\r?\n[A-Za-z0-9+/=]{64,}')
