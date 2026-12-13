#!/usr/bin/env python3
"""Texte parlé ≠ texte affiché — normalisation prosodique française pour TTS.

Pourquoi : Kokoro (et Piper/Edge) lit la ponctuation, pas le sens affiché.
Un titre « 41 STYLES — v0.3.0, 490 €/mois, API TTS » lu littéralement sonne
robotique et déchiffré. Cette couche produit la version à prononcer pendant
que l'écran et les sous-titres gardent le texte d'origine. Un plan peut
forcer la prononciation scène par scène avec le champ ``narration_spoken``.

Réglages sourcés (forums/guides spécialisés, 2026-12-13) :
- Kokoro ignore SSML, marqueurs d'émotion et MAJUSCULES ; sa prosodie vient
  de la ponctuation : virgule = respiration, point = reset, « ... » = pause
  dramatique, « ! » = énergie, double saut de ligne = frontière forte.
- Écrire nombres et abréviations comme ils doivent sonner ; dictionnaire de
  substitution parlé, séparé du texte affiché.
- Phrases courtes (< ~30 mots), chunks < 500 caractères ; insérer soi-même
  des silences exacts entre phrases plutôt que subir les pauses synthétisées.
- Vitesse : 1.0 est vif (~195 mots/min) ; 0.90–0.95 plus naturel, ~1.05
  pour une pub. Défaut AB Motion : 0.96 (dynamique sans déchiffrement).
"""
from __future__ import annotations

import re

DEFAULT_SPEED = 0.96          # dynamique mais intelligible (était 1.08)
GAP_SENTENCE_S = 0.28         # silence exact inséré entre phrases
GAP_PARAGRAPH_S = 0.55

_UNITS = ["zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept",
          "huit", "neuf", "dix", "onze", "douze", "treize", "quatorze",
          "quinze", "seize", "dix-sept", "dix-huit", "dix-neuf"]
_TENS = {20: "vingt", 30: "trente", 40: "quarante", 50: "cinquante",
         60: "soixante", 80: "quatre-vingt"}


def _under_100(n: int) -> str:
    if n < 20:
        return _UNITS[n]
    if 70 <= n < 80:
        return "soixante-" + ("et-onze" if n == 71 else _UNITS[n - 60])
    if 90 <= n < 100:
        return "quatre-vingt-" + _UNITS[n - 80]
    tens, unit = (n // 10) * 10, n % 10
    base = _TENS[tens] + ("s" if tens == 80 and unit == 0 else "")
    if unit == 0:
        return base
    if unit == 1 and tens != 80:
        return f"{base} et un"
    return f"{base}-{_UNITS[unit]}"


def number_fr(n: int) -> str:
    """Entier -> lettres françaises (0 .. 999 999 999)."""
    if n < 0:
        return "moins " + number_fr(-n)
    if n < 100:
        return _under_100(n)
    if n < 1000:
        hundreds, rest = n // 100, n % 100
        head = "cent" if hundreds == 1 else f"{_UNITS[hundreds]} cent"
        if rest == 0:
            return head + ("s" if hundreds > 1 else "")
        return f"{head} {_under_100(rest)}"
    for value, singular, plural in ((1_000_000, "million", "millions"),
                                    (1000, "mille", "mille")):
        if n >= value:
            count, rest = n // value, n % value
            head = singular if count == 1 and value == 1000 else \
                f"{number_fr(count)} {plural if count > 1 else singular}"
            return head if rest == 0 else f"{head} {number_fr(rest)}"
    return str(n)  # pragma: no cover


# Sigles et marques : forme parlée (le texte affiché reste intact).
SPOKEN_LEXICON = {
    "AB": "A B", "IA": "I A", "TTS": "T T S", "API": "A P I",
    "SEO": "S E O", "CI": "C I", "SRT": "S R T", "VTT": "V T T",
    "MP4": "M P quatre", "HTML": "H T M L", "CSS": "C S S",
    "B-roll": "bi-roll", "B-rolls": "bi-rolls", "b-roll": "bi-roll",
    "Kokoro": "Kokoro", "GitHub": "Guite-Hub", "YouTube": "You-Tube",
    "TikTok": "Tik-Tok", "OpenAI": "Openne A I", "FFmpeg": "F F mpeg",
    "WebGL": "Web G L", "GSAP": "G Sap", "Docker": "Docker",
    "Edge-TTS": "Edge T T S", "absolutionsweb.fr": "ab solutions web point fr",
    "absolutionsweb": "ab solutions web",
}

_SYMBOLS = {"€": "euros", "$": "dollars", "%": "pour cent", "&": "et",
            "+": "plus", "=": "égale", "→": ", ", "•": ", ", "·": ", ",
            "|": ", ", "_": " ", "#": "", "*": "", "«": "", "»": ""}


def _decimal_fr(text: str) -> str:
    whole, _, frac = text.replace(",", ".").partition(".")
    return f"{number_fr(int(whole))} virgule " + \
        " ".join(_UNITS[int(d)] for d in frac)


def to_spoken(text: str) -> str:
    """Convertit un texte affiché en texte à prononcer, naturel et dynamique."""
    t = (text or "").strip()
    if not t:
        return ""
    t = re.sub(r"\[pause:(?:short|medium|long)\]", "... ", t)  # syntaxe OpenTTS
    t = re.sub(r"https?://\S+|www\.\S+", "le site", t)
    t = re.sub(r"\S+@\S+\.\S+", "l'adresse e-mail", t)
    for written, spoken in sorted(SPOKEN_LEXICON.items(),
                                  key=lambda kv: -len(kv[0])):
        t = re.sub(rf"(?<![\w-]){re.escape(written)}(?![\w-])", spoken, t)
    # Versions : v0.3.0 -> version zéro point trois ; 0.3.0 idem sans le v
    t = re.sub(r"\bv(\d+(?:\.\d+)+)\b",
               lambda m: "version " + " point ".join(
                   number_fr(int(p)) for p in m.group(1).split(".")), t)
    # Prix et montants : 490 € -> quatre cent quatre-vingt-dix euros
    _ws = re.compile(r"\s")
    t = re.sub(r"(\d[\d\s\u202f]*)\s*€",
               lambda m: number_fr(int(_ws.sub("", m.group(1)))) + " euros", t)
    t = re.sub(r"(\d+)\s*%", lambda m: f"{number_fr(int(m.group(1)))} pour cent", t)
    t = re.sub(r"\b\d+[.,]\d+\b", lambda m: _decimal_fr(m.group(0)), t)
    t = re.sub(r"\b\d{1,9}\b", lambda m: number_fr(int(m.group(0))), t)
    for symbol, spoken in _SYMBOLS.items():
        t = t.replace(symbol, f" {spoken} " if spoken else " ")
    t = re.sub(r"/(mois|an|jour|semaine)\b", r" par \1", t)
    t = t.replace("—", ", ").replace("–", ", ").replace("/", " sur ")
    t = re.sub(r"\(([^)]*)\)", r", \1, ", t)          # parenthèse = respiration
    t = re.sub(r"\b([A-ZÀ-Þ]{2,})\b", lambda m: m.group(1).capitalize(), t)
    t = re.sub(r"[!]{2,}", "!", t)
    t = re.sub(r"\.{4,}", "...", t)
    t = re.sub(r"\s*([,;:])\s*", r"\1 ", t)
    t = re.sub(r"\s+([.!?…])", r"\1", t)
    t = re.sub(r",\s*([;:])", r"\1", t)
    t = re.sub(r"(,\s*){2,}", ", ", t)
    t = re.sub(r"[ \t]+", " ", t).strip(" ,;:")
    if t and t[-1] not in ".!?…":
        t += "."
    t = t[0].upper() + t[1:] if t else t
    return _split_long_sentences(t)


def _split_long_sentences(t: str, max_words: int = 24) -> str:
    """Coupe les phrases longues au premier connecteur venu (respiration)."""
    out = []
    for sentence in re.split(r"(?<=[.!?…])\s+", t):
        while len(sentence.split()) > max_words:
            cut = None
            words = sentence.split()
            for i in range(10, min(len(words), max_words + 8)):
                if words[i].strip(",").lower() in (
                        "mais", "car", "donc", "puis", "alors", "ensuite",
                        "pendant", "avec", "pour", "sans", "qui", "que"):
                    cut = i
                    break
            if cut is None:
                break
            head = " ".join(words[:cut]).rstrip(",;:") + "."
            sentence = " ".join(words[cut:])
            sentence = sentence[0].upper() + sentence[1:]
            out.append(head)
        out.append(sentence)
    return " ".join(out)


def split_sentences(spoken: str) -> list[str]:
    """Phrases à synthétiser une à une (pauses exactes insérées ensuite)."""
    parts = [p.strip() for p in re.split(r"(?<=[.!?…])\s+", spoken) if p.strip()]
    chunks: list[str] = []
    for part in parts:  # chunks < 500 caractères, prosodie stable
        while len(part) > 480:
            cut = part.rfind(", ", 0, 480)
            cut = cut if cut > 120 else 480
            chunks.append(part[:cut].rstrip(",") + ".")
            part = part[cut:].lstrip(", ")
        chunks.append(part)
    return chunks
