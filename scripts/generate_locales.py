#!/usr/bin/env python3
"""Build data/{locale}/verses from English + translated names/home."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EN = ROOT / "data" / "en" / "verses"

CAT_NAMES = {
    "peace": {"es": "Paz", "pt": "Paz", "fr": "Paix", "de": "Frieden", "it": "Pace", "pl": "Pokój", "nl": "Vrede", "ro": "Pace", "sv": "Fred", "nb": "Fred", "da": "Fred", "cs": "Pokoj", "hu": "Béke", "el": "Ειρήνη"},
    "love": {"es": "Amor", "pt": "Amor", "fr": "Amour", "de": "Liebe", "it": "Amore", "pl": "Miłość", "nl": "Liefde", "ro": "Dragoste", "sv": "Kärlek", "nb": "Kjærlighet", "da": "Kærlighed", "cs": "Láska", "hu": "Szeretet", "el": "Αγάπη"},
    "hope": {"es": "Esperanza", "pt": "Esperança", "fr": "Espérance", "de": "Hoffnung", "it": "Speranza", "pl": "Nadzieja", "nl": "Hoop", "ro": "Speranță", "sv": "Hoppet", "nb": "Håp", "da": "Håb", "cs": "Naděje", "hu": "Remény", "el": "Ελπίδα"},
    "faith": {"es": "Fe", "pt": "Fé", "fr": "Foi", "de": "Glaube", "it": "Fede", "pl": "Wiara", "nl": "Geloof", "ro": "Credință", "sv": "Tro", "nb": "Tro", "da": "Tro", "cs": "Víra", "hu": "Hit", "el": "Πίστη"},
    "healing": {"es": "Sanidad", "pt": "Cura", "fr": "Guérison", "de": "Heilung", "it": "Guarigione", "pl": "Uzdrawianie", "nl": "Genezing", "ro": "Vindecare", "sv": "Helande", "nb": "Helbredelse", "da": "Helbredelse", "cs": "Uzdravení", "hu": "Gyógyulás", "el": "Θεραπεία"},
    "psalm": {"es": "Salmos", "pt": "Salmos", "fr": "Psaumes", "de": "Psalmen", "it": "Salmi", "pl": "Psalmy", "nl": "Psalmen", "ro": "Psalmi", "sv": "Psaltaren", "nb": "Salmene", "da": "Salmerne", "cs": "Žalmy", "hu": "Zsoltárok", "el": "Ψαλμοί"},
    "proverbs": {"es": "Proverbios", "pt": "Provérbios", "fr": "Proverbes", "de": "Sprüche", "it": "Proverbi", "pl": "Przysłowia", "nl": "Spreuken", "ro": "Proverbe", "sv": "Ordspråksboken", "nb": "Ordspråkene", "da": "Ordsprogene", "cs": "Přísloví", "hu": "Példabeszédek", "el": "Παροιμίες"},
    "morning": {"es": "Mañana", "pt": "Manhã", "fr": "Matin", "de": "Morgen", "it": "Mattina", "pl": "Poranek", "nl": "Ochtend", "ro": "Dimineață", "sv": "Morgon", "nb": "Morgen", "da": "Morgen", "cs": "Ráno", "hu": "Reggel", "el": "Πρωί"},
    "evening": {"es": "Noche", "pt": "Noite", "fr": "Soir", "de": "Abend", "it": "Sera", "pl": "Wieczór", "nl": "Avond", "ro": "Seară", "sv": "Kväll", "nb": "Kveld", "da": "Aften", "cs": "Večer", "hu": "Este", "el": "Βράδυ"},
    "strength": {"es": "Fuerza", "pt": "Força", "fr": "Force", "de": "Stärke", "it": "Forza", "pl": "Siła", "nl": "Kracht", "ro": "Putere", "sv": "Styrka", "nb": "Styrke", "da": "Styrke", "cs": "Síla", "hu": "Erő", "el": "Δύναμη"},
    "wisdom": {"es": "Sabiduría", "pt": "Sabedoria", "fr": "Sagesse", "de": "Weisheit", "it": "Saggezza", "pl": "Mądrość", "nl": "Wijsheid", "ro": "Înțelepciune", "sv": "Vishet", "nb": "Visdom", "da": "Visdom", "cs": "Moudrost", "hu": "Bölcsesség", "el": "Σοφία"},
    "gratitude": {"es": "Gratitud", "pt": "Gratidão", "fr": "Gratitude", "de": "Dankbarkeit", "it": "Gratitudine", "pl": "Wdzięczność", "nl": "Dankbaarheid", "ro": "Recunoștință", "sv": "Tacksamhet", "nb": "Takknemlighet", "da": "Taknemmelighed", "cs": "Vděčnost", "hu": "Háláság", "el": "Ευγνωμοσύνη"},
    "christmas": {"es": "Navidad", "pt": "Natal", "fr": "Noël", "de": "Weihnachten", "it": "Natale", "pl": "Boże Narodzenie", "nl": "Kerst", "ro": "Crăciun", "sv": "Jul", "nb": "Jul", "da": "Jul", "cs": "Vánoce", "hu": "Karácsony", "el": "Χριστούγεννα"},
    "easter": {"es": "Pascua", "pt": "Páscoa", "fr": "Pâques", "de": "Ostern", "it": "Pasqua", "pl": "Wielkanoc", "nl": "Pasen", "ro": "Paște", "sv": "Påsk", "nb": "Påske", "da": "Påske", "cs": "Velikonoce", "hu": "Húsvét", "el": "Πάσχα"},
    "birthday": {"es": "Cumpleaños", "pt": "Aniversário", "fr": "Anniversaire", "de": "Geburtstag", "it": "Compleanno", "pl": "Urodziny", "nl": "Verjaardag", "ro": "Zi de naștere", "sv": "Födelsedag", "nb": "Bursdag", "da": "Fødselsdag", "cs": "Narozeniny", "hu": "Születésnap", "el": "Γενέθλια"},
    "new-year": {"es": "Año nuevo", "pt": "Ano novo", "fr": "Nouvel an", "de": "Neujahr", "it": "Capodanno", "pl": "Nowy Rok", "nl": "Nieuwjaar", "ro": "Anul nou", "sv": "Nyår", "nb": "Nyttår", "da": "Nytår", "cs": "Nový rok", "hu": "Újév", "el": "Πρωτοχρονιά"},
}

HOME = {
    "es": {
        "daily": ("Sé fuerte y valiente. No temas ni desmayes, porque Jehová tu Dios estará contigo.", "Josué 1:9"),
        "weekly": ("Jehová peleará por vosotros, y vosotros estaréis tranquilos.", "Éxodo 14:14"),
        "attr": "Reina-Valera (dominio público).",
    },
    "pt": {
        "daily": ("Sê forte e corajoso. Não temas, porque o Senhor teu Deus é contigo.", "Josué 1:9"),
        "weekly": ("O Senhor pelejará por vós, e vos calareis.", "Êxodo 14:14"),
        "attr": "Almeida (edição de domínio público).",
    },
    "fr": {
        "daily": ("Fortifie-toi et prends courage. Ne crains point, car l’Éternel ton Dieu est avec toi.", "Josué 1:9"),
        "weekly": ("L’Éternel combattra pour vous; et vous, demeurez tranquilles.", "Exode 14:14"),
        "attr": "Louis Segond 1910.",
    },
    "de": {
        "daily": ("Sei getrost und unverzagt. Fürchte dich nicht; der HERR, dein Gott, ist mit dir.", "Josua 1:9"),
        "weekly": ("Der HERR wird für euch streiten, und ihr werdet stille sein.", "2. Mose 14:14"),
        "attr": "Luther 1912.",
    },
    "it": {
        "daily": ("Sii forte e coraggioso. Non temere, perché il Signore tuo Dio è con te.", "Giosuè 1:9"),
        "weekly": ("Il Signore combatterà per voi, e voi ve ne starete quieti.", "Esodo 14:14"),
        "attr": "Diodati (dominio pubblico).",
    },
    "pl": {
        "daily": ("Bądź mężnym i mocnym. Nie bój się, bo Pan, Bóg twój, jest z tobą.", "Jozuego 1:9"),
        "weekly": ("Pan będzie walczył za was, a wy milczeć będziecie.", "Wj 14:14"),
        "attr": "Biblia Gdańska (domena publiczna).",
    },
    "nl": {
        "daily": ("Wees sterk en moedig. Vrees niet, want de HEERE uw God is met u.", "Jozua 1:9"),
        "weekly": ("De HEERE zal voor u strijden, en gij zult stil zijn.", "Exodus 14:14"),
        "attr": "Statenvertaling.",
    },
    "ro": {
        "daily": ("Fii tare și curajos. Nu te teme, căci Domnul Dumnezeul tău este cu tine.", "Iosua 1:9"),
        "weekly": ("Domnul se va lupta pentru voi, iar voi veți sta liniștiți.", "Exod 14:14"),
        "attr": "Cornilescu (verificați licența).",
    },
    "sv": {
        "daily": ("Var frimodig och oförfärad. Frukta inte, ty HERREN din Gud är med dig.", "Josua 1:9"),
        "weekly": ("HERREN skall strida för eder, och I skolen vara stilla.", "2 Mos 14:14"),
        "attr": "1917 års kyrkobibel.",
    },
    "nb": {
        "daily": ("Vær frimodig og sterk. Frykt ikke, for Herren din Gud er med deg.", "Josva 1:9"),
        "weekly": ("Herren skal stride for dere, og dere skal være stille.", "2 Mos 14:14"),
        "attr": "Offentlig domene, bokmål.",
    },
    "da": {
        "daily": ("Vær frimodig og stærk. Frygt ikke, thi HERREN din Gud er med dig.", "Josva 1:9"),
        "weekly": ("HERREN skal stride for eder, og I skulle tie stille.", "2 Mos 14:14"),
        "attr": "Ældre dansk offentlig-domæne tekst.",
    },
    "cs": {
        "daily": ("Posilň se a měj se směle. Neboj se, neboť Hospodin Bůh tvůj jest s tebou.", "Jozue 1:9"),
        "weekly": ("Hospodin bude bojovati za vás, a vy mlčeti budete.", "Exodus 14:14"),
        "attr": "Bible kralická.",
    },
    "hu": {
        "daily": ("Légy bátor és erős. Ne félj, mert veled van az Úr, a te Istened.", "Józsué 1:9"),
        "weekly": ("Az Úr megvív érettetek, ti pedig veszteg maradjatok.", "2Móz 14:14"),
        "attr": "Károli.",
    },
    "el": {
        "daily": ("Ίσχυε και ανδρίζου. Μη φοβού, διότι Κύριος ο Θεός σου είναι μετά σου.", "Ιησούς του Ναυή 1:9"),
        "weekly": ("Κύριος θέλει πολεμήσει υπέρ υμών, και σεις θέλετε ησυχάσει.", "Έξοδος 14:14"),
        "attr": "Κείμενο δημόσιου τομέα.",
    },
}

LOCALES = list(HOME.keys())


def envelope(message, data):
    return {"status": "success", "message": message, "meta": {}, "data": data, "error": []}


def write(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    en_home = json.loads((EN / "home.json").read_text(encoding="utf-8"))
    en_cats = json.loads((EN / "categories.json").read_text(encoding="utf-8"))
    slugs = [p.stem for p in EN.glob("*.json") if p.stem not in {"home", "categories"}]

    for loc in LOCALES:
        dest = ROOT / "data" / loc / "verses"
        dest.mkdir(parents=True, exist_ok=True)
        h = HOME[loc]
        pool = [{"verse": h["daily"][0], "reference": h["daily"][1]}, {"verse": h["weekly"][0], "reference": h["weekly"][1]}]
        # keep extra English pool entries as fallback variety
        for item in en_home["data"].get("daily_pool", [])[2:]:
            pool.append(item)
        write(dest / "home.json", envelope("homepage data", {
            "attribution": h["attr"],
            "daily_verse": {"verse": h["daily"][0], "reference": h["daily"][1]},
            "weekly_verse": {"verse": h["weekly"][0], "reference": h["weekly"][1]},
            "daily_pool": pool,
        }))

        cats = []
        for c in en_cats["data"]["categories"]:
            row = dict(c)
            row["name"] = CAT_NAMES.get(c["slug"], {}).get(loc, c["name"])
            cats.append(row)
        write(dest / "categories.json", envelope("categories", {"categories": cats}))

        for slug in slugs:
            src = json.loads((EN / f"{slug}.json").read_text(encoding="utf-8"))
            name = CAT_NAMES.get(slug, {}).get(loc, src["data"].get("category", slug))
            src["data"]["category"] = name
            src["message"] = f"{name} verses"
            write(dest / f"{slug}.json", src)

    print("Wrote locales:", ", ".join(LOCALES))


if __name__ == "__main__":
    main()
