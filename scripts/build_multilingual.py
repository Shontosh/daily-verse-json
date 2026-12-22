#!/usr/bin/env python3
"""Build production verse JSON from public-domain Bible texts.

English files are rewritten with World English Bible wording (the previous
copy was modern/NIV-like and not safe to ship). Every other locale is filled
from a public-domain translation of the same references.
"""
from __future__ import annotations

import json
import re
import ssl
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EN_DIR = ROOT / "data" / "en" / "verses"
CACHE = Path(__file__).resolve().parent / ".cache"
CACHE.mkdir(exist_ok=True)

CTX = ssl.create_default_context()

# Protestant book order 1–66 → OSIS used by midvash
BOOKS = [
    ("Genesis", "Gen"),
    ("Exodus", "Exod"),
    ("Leviticus", "Lev"),
    ("Numbers", "Num"),
    ("Deuteronomy", "Deut"),
    ("Joshua", "Josh"),
    ("Judges", "Judg"),
    ("Ruth", "Ruth"),
    ("1 Samuel", "1Sam"),
    ("2 Samuel", "2Sam"),
    ("1 Kings", "1Kgs"),
    ("2 Kings", "2Kgs"),
    ("1 Chronicles", "1Chr"),
    ("2 Chronicles", "2Chr"),
    ("Ezra", "Ezra"),
    ("Nehemiah", "Neh"),
    ("Esther", "Esth"),
    ("Job", "Job"),
    ("Psalm", "Ps"),
    ("Proverbs", "Prov"),
    ("Ecclesiastes", "Eccl"),
    ("Song of Solomon", "Song"),
    ("Isaiah", "Isa"),
    ("Jeremiah", "Jer"),
    ("Lamentations", "Lam"),
    ("Ezekiel", "Ezek"),
    ("Daniel", "Dan"),
    ("Hosea", "Hos"),
    ("Joel", "Joel"),
    ("Amos", "Amos"),
    ("Obadiah", "Obad"),
    ("Jonah", "Jonah"),
    ("Micah", "Mic"),
    ("Nahum", "Nah"),
    ("Habakkuk", "Hab"),
    ("Zephaniah", "Zeph"),
    ("Haggai", "Hag"),
    ("Zechariah", "Zech"),
    ("Malachi", "Mal"),
    ("Matthew", "Matt"),
    ("Mark", "Mark"),
    ("Luke", "Luke"),
    ("John", "John"),
    ("Acts", "Acts"),
    ("Romans", "Rom"),
    ("1 Corinthians", "1Cor"),
    ("2 Corinthians", "2Cor"),
    ("Galatians", "Gal"),
    ("Ephesians", "Eph"),
    ("Philippians", "Phil"),
    ("Colossians", "Col"),
    ("1 Thessalonians", "1Thess"),
    ("2 Thessalonians", "2Thess"),
    ("1 Timothy", "1Tim"),
    ("2 Timothy", "2Tim"),
    ("Titus", "Titus"),
    ("Philemon", "Phlm"),
    ("Hebrews", "Heb"),
    ("James", "Jas"),
    ("1 Peter", "1Pet"),
    ("2 Peter", "2Pet"),
    ("1 John", "1John"),
    ("2 John", "2John"),
    ("3 John", "3John"),
    ("Jude", "Jude"),
    ("Revelation", "Rev"),
]
NAME_TO_ID = {name: i + 1 for i, (name, _) in enumerate(BOOKS)}
NAME_TO_OSIS = {name: osis for name, osis in BOOKS}
ID_TO_OSIS = {i + 1: osis for i, (_, osis) in enumerate(BOOKS)}
ALIASES = {
    "Psalms": "Psalm",
    "Song of Songs": "Song of Solomon",
    "Canticles": "Song of Solomon",
    "Eccles": "Ecclesiastes",
    "Ecc": "Ecclesiastes",
    "Phil": "Philippians",
    "Jn": "John",
    "Mt": "Matthew",
    "Lk": "Luke",
    "Mk": "Mark",
    "Rom": "Romans",
    "Isa": "Isaiah",
    "Jer": "Jeremiah",
    "Prov": "Proverbs",
    "Ps": "Psalm",
}

# Display book names per locale (same Protestant order)
BOOK_NAMES = {
    "en": [n for n, _ in BOOKS],
    "es": [
        "Génesis", "Éxodo", "Levítico", "Números", "Deuteronomio", "Josué", "Jueces", "Rut",
        "1 Samuel", "2 Samuel", "1 Reyes", "2 Reyes", "1 Crónicas", "2 Crónicas", "Esdras",
        "Nehemías", "Ester", "Job", "Salmos", "Proverbios", "Eclesiastés", "Cantares",
        "Isaías", "Jeremías", "Lamentaciones", "Ezequiel", "Daniel", "Oseas", "Joel", "Amós",
        "Abdías", "Jonás", "Miqueas", "Nahúm", "Habacuc", "Sofonías", "Hageo", "Zacarías",
        "Malaquías", "Mateo", "Marcos", "Lucas", "Juan", "Hechos", "Romanos", "1 Corintios",
        "2 Corintios", "Gálatas", "Efesios", "Filipenses", "Colosenses", "1 Tesalonicenses",
        "2 Tesalonicenses", "1 Timoteo", "2 Timoteo", "Tito", "Filemón", "Hebreos", "Santiago",
        "1 Pedro", "2 Pedro", "1 Juan", "2 Juan", "3 Juan", "Judas", "Apocalipsis",
    ],
    "pt": [
        "Gênesis", "Êxodo", "Levítico", "Números", "Deuteronômio", "Josué", "Juízes", "Rute",
        "1 Samuel", "2 Samuel", "1 Reis", "2 Reis", "1 Crônicas", "2 Crônicas", "Esdras",
        "Neemias", "Ester", "Jó", "Salmos", "Provérbios", "Eclesiastes", "Cânticos",
        "Isaías", "Jeremias", "Lamentações", "Ezequiel", "Daniel", "Oseias", "Joel", "Amós",
        "Obadias", "Jonas", "Miqueias", "Naum", "Habacuque", "Sofonias", "Ageu", "Zacarias",
        "Malaquias", "Mateus", "Marcos", "Lucas", "João", "Atos", "Romanos", "1 Coríntios",
        "2 Coríntios", "Gálatas", "Efésios", "Filipenses", "Colossenses", "1 Tessalonicenses",
        "2 Tessalonicenses", "1 Timóteo", "2 Timóteo", "Tito", "Filemom", "Hebreus", "Tiago",
        "1 Pedro", "2 Pedro", "1 João", "2 João", "3 João", "Judas", "Apocalipse",
    ],
    "fr": [
        "Genèse", "Exode", "Lévitique", "Nombres", "Deutéronome", "Josué", "Juges", "Ruth",
        "1 Samuel", "2 Samuel", "1 Rois", "2 Rois", "1 Chroniques", "2 Chroniques", "Esdras",
        "Néhémie", "Esther", "Job", "Psaumes", "Proverbes", "Ecclésiaste", "Cantique",
        "Ésaïe", "Jérémie", "Lamentations", "Ézéchiel", "Daniel", "Osée", "Joël", "Amos",
        "Abdias", "Jonas", "Michée", "Nahum", "Habacuc", "Sophonie", "Aggée", "Zacharie",
        "Malachie", "Matthieu", "Marc", "Luc", "Jean", "Actes", "Romains", "1 Corinthiens",
        "2 Corinthiens", "Galates", "Éphésiens", "Philippiens", "Colossiens", "1 Thessaloniciens",
        "2 Thessaloniciens", "1 Timothée", "2 Timothée", "Tite", "Philémon", "Hébreux", "Jacques",
        "1 Pierre", "2 Pierre", "1 Jean", "2 Jean", "3 Jean", "Jude", "Apocalypse",
    ],
    "de": [
        "1. Mose", "2. Mose", "3. Mose", "4. Mose", "5. Mose", "Josua", "Richter", "Ruth",
        "1. Samuel", "2. Samuel", "1. Könige", "2. Könige", "1. Chronik", "2. Chronik", "Esra",
        "Nehemia", "Esther", "Hiob", "Psalm", "Sprüche", "Prediger", "Hohelied",
        "Jesaja", "Jeremia", "Klagelieder", "Hesekiel", "Daniel", "Hosea", "Joel", "Amos",
        "Obadja", "Jona", "Micha", "Nahum", "Habakuk", "Zephanja", "Haggai", "Sacharja",
        "Maleachi", "Matthäus", "Markus", "Lukas", "Johannes", "Apostelgeschichte", "Römer",
        "1. Korinther", "2. Korinther", "Galater", "Epheser", "Philipper", "Kolosser",
        "1. Thessalonicher", "2. Thessalonicher", "1. Timotheus", "2. Timotheus", "Titus",
        "Philemon", "Hebräer", "Jakobus", "1. Petrus", "2. Petrus", "1. Johannes",
        "2. Johannes", "3. Johannes", "Judas", "Offenbarung",
    ],
    "it": [
        "Genesi", "Esodo", "Levitico", "Numeri", "Deuteronomio", "Giosuè", "Giudici", "Rut",
        "1 Samuele", "2 Samuele", "1 Re", "2 Re", "1 Cronache", "2 Cronache", "Esdra",
        "Neemia", "Ester", "Giobbe", "Salmi", "Proverbi", "Ecclesiaste", "Cantico",
        "Isaia", "Geremia", "Lamentazioni", "Ezechiele", "Daniele", "Osea", "Gioele", "Amos",
        "Abdia", "Giona", "Michea", "Naum", "Abacuc", "Sofonia", "Aggeo", "Zaccaria",
        "Malachia", "Matteo", "Marco", "Luca", "Giovanni", "Atti", "Romani", "1 Corinzi",
        "2 Corinzi", "Galati", "Efesini", "Filippesi", "Colossesi", "1 Tessalonicesi",
        "2 Tessalonicesi", "1 Timoteo", "2 Timoteo", "Tito", "Filemone", "Ebrei", "Giacomo",
        "1 Pietro", "2 Pietro", "1 Giovanni", "2 Giovanni", "3 Giovanni", "Giuda", "Apocalisse",
    ],
    "pl": [
        "Rodzaju", "Wyjścia", "Kapłańska", "Liczb", "Powtórzonego Prawa", "Jozuego", "Sędziów",
        "Rut", "1 Samuela", "2 Samuela", "1 Królewska", "2 Królewska", "1 Kronik", "2 Kronik",
        "Ezdrasza", "Nehemiasza", "Estery", "Hioba", "Psalmów", "Przypowieści", "Kaznodziei",
        "Pieśń nad Pieśniami", "Izajasza", "Jeremiasza", "Lamentacje", "Ezechiela", "Daniela",
        "Ozeasza", "Joela", "Amosa", "Abdiasza", "Jonasza", "Micheasza", "Nahuma", "Habakuka",
        "Sofoniasza", "Aggeusza", "Zachariasza", "Malachiasza", "Mateusza", "Marka", "Łukasza",
        "Jana", "Dzieje", "Rzymian", "1 Korintian", "2 Korintian", "Galatów", "Efezjan",
        "Filipian", "Kolosan", "1 Tesaloniczan", "2 Tesaloniczan", "1 Tymoteusza", "2 Tymoteusza",
        "Tytusa", "Filemona", "Hebrajczyków", "Jakuba", "1 Piotra", "2 Piotra", "1 Jana",
        "2 Jana", "3 Jana", "Judy", "Objawienie",
    ],
    "nl": [
        "Genesis", "Exodus", "Leviticus", "Numeri", "Deuteronomium", "Jozua", "Richters", "Ruth",
        "1 Samuël", "2 Samuël", "1 Koningen", "2 Koningen", "1 Kronieken", "2 Kronieken", "Ezra",
        "Nehemia", "Esther", "Job", "Psalmen", "Spreuken", "Prediker", "Hooglied",
        "Jesaja", "Jeremia", "Klaagliederen", "Ezechiël", "Daniël", "Hosea", "Joël", "Amos",
        "Obadja", "Jona", "Micha", "Nahum", "Habakuk", "Zefanja", "Haggai", "Zacharia",
        "Maleachi", "Mattheüs", "Markus", "Lukas", "Johannes", "Handelingen", "Romeinen",
        "1 Korinthe", "2 Korinthe", "Galaten", "Efeze", "Filippenzen", "Kolossenzen",
        "1 Thessalonicenzen", "2 Thessalonicenzen", "1 Timotheüs", "2 Timotheüs", "Titus",
        "Filémon", "Hebreeën", "Jakobus", "1 Petrus", "2 Petrus", "1 Johannes", "2 Johannes",
        "3 Johannes", "Judas", "Openbaring",
    ],
    "ro": [
        "Geneza", "Exodul", "Leviticul", "Numeri", "Deuteronomul", "Iosua", "Judecători", "Rut",
        "1 Samuel", "2 Samuel", "1 Împărați", "2 Împărați", "1 Cronici", "2 Cronici", "Ezra",
        "Neemia", "Estera", "Iov", "Psalmi", "Proverbe", "Eclesiastul", "Cântarea Cântărilor",
        "Isaia", "Ieremia", "Plângeri", "Ezechiel", "Daniel", "Osea", "Ioel", "Amos",
        "Obadia", "Iona", "Mica", "Naum", "Habacuc", "Țefania", "Hagai", "Zaharia",
        "Maleahi", "Matei", "Marcu", "Luca", "Ioan", "Fapte", "Romani", "1 Corinteni",
        "2 Corinteni", "Galateni", "Efeseni", "Filipeni", "Coloseni", "1 Tesaloniceni",
        "2 Tesaloniceni", "1 Timotei", "2 Timotei", "Tit", "Filimon", "Evrei", "Iacov",
        "1 Petru", "2 Petru", "1 Ioan", "2 Ioan", "3 Ioan", "Iuda", "Apocalipsa",
    ],
    "sv": [
        "1 Mosebok", "2 Mosebok", "3 Mosebok", "4 Mosebok", "5 Mosebok", "Josua", "Domarboken",
        "Rut", "1 Samuelsboken", "2 Samuelsboken", "1 Kungaboken", "2 Kungaboken", "1 Krönikeboken",
        "2 Krönikeboken", "Esra", "Nehemja", "Ester", "Job", "Psaltaren", "Ordspråksboken",
        "Predikaren", "Höga Visan", "Jesaja", "Jeremia", "Klagovisorna", "Hesekiel", "Daniel",
        "Hosea", "Joel", "Amos", "Obadja", "Jona", "Mika", "Nahum", "Habackuk", "Sefanja",
        "Haggai", "Sakarja", "Malaki", "Matteus", "Markus", "Lukas", "Johannes", "Apostlagärningarna",
        "Romarbrevet", "1 Korintierbrevet", "2 Korintierbrevet", "Galaterbrevet", "Efesierbrevet",
        "Filipperbrevet", "Kolosserbrevet", "1 Tessalonikerbrevet", "2 Tessalonikerbrevet",
        "1 Timoteusbrevet", "2 Timoteusbrevet", "Titusbrevet", "Filemonbrevet", "Hebreerbrevet",
        "Jakobsbrevet", "1 Petrusbrevet", "2 Petrusbrevet", "1 Johannesbrevet", "2 Johannesbrevet",
        "3 Johannesbrevet", "Judasbrevet", "Uppenbarelseboken",
    ],
    "nb": [
        "1 Mosebok", "2 Mosebok", "3 Mosebok", "4 Mosebok", "5 Mosebok", "Josva", "Dommerne",
        "Rut", "1 Samuel", "2 Samuel", "1 Kongebok", "2 Kongebok", "1 Krønikebok", "2 Krønikebok",
        "Esra", "Nehemja", "Ester", "Job", "Salmene", "Ordspråkene", "Predikeren", "Høysangen",
        "Esaias", "Jeremias", "Klagesangene", "Esekiel", "Daniel", "Hosea", "Joel", "Amos",
        "Obadja", "Jona", "Mika", "Nahum", "Habakkuk", "Sefanja", "Haggai", "Sakarja",
        "Malaki", "Matteus", "Markus", "Lukas", "Johannes", "Apostlenes gjerninger", "Romerne",
        "1 Korintierne", "2 Korintierne", "Galaterne", "Efeserne", "Filipperne", "Kolosserne",
        "1 Tessalonikerne", "2 Tessalonikerne", "1 Timoteus", "2 Timoteus", "Titus", "Filemon",
        "Hebreerne", "Jakob", "1 Peter", "2 Peter", "1 Johannes", "2 Johannes", "3 Johannes",
        "Judas", "Åpenbaringen",
    ],
    "da": [
        "1 Mosebog", "2 Mosebog", "3 Mosebog", "4 Mosebog", "5 Mosebog", "Josua", "Dommerne",
        "Ruth", "1 Samuel", "2 Samuel", "1 Kongebog", "2 Kongebog", "1 Krønikebog", "2 Krønikebog",
        "Ezra", "Nehemias", "Ester", "Job", "Salmerne", "Ordsprogene", "Prædikeren", "Højsangen",
        "Esajas", "Jeremias", "Klagesangene", "Ezekiel", "Daniel", "Hoseas", "Joel", "Amos",
        "Obadias", "Jonas", "Mikas", "Nahum", "Habakkuk", "Sefanias", "Haggaj", "Zakarias",
        "Malakias", "Matthæus", "Markus", "Lukas", "Johannes", "Apostlenes Gerninger", "Romerne",
        "1 Korinther", "2 Korinther", "Galaterne", "Efeserne", "Filipperne", "Kolossenserne",
        "1 Tessaloniker", "2 Tessaloniker", "1 Timoteus", "2 Timoteus", "Titus", "Filemon",
        "Hebræerne", "Jakob", "1 Peter", "2 Peter", "1 Johannes", "2 Johannes", "3 Johannes",
        "Judas", "Aabenbaringen",
    ],
    "cs": [
        "Genesis", "Exodus", "Leviticus", "Numeri", "Deuteronomium", "Jozue", "Soudců", "Rút",
        "1 Samuelova", "2 Samuelova", "1 Královská", "2 Královská", "1 Paralipomenon",
        "2 Paralipomenon", "Ezdráš", "Nehemjáš", "Ester", "Jób", "Žalmy", "Přísloví", "Kazatel",
        "Píseň", "Izajáš", "Jeremiáš", "Pláč", "Ezechiel", "Daniel", "Ozeáš", "Joel", "Ámos",
        "Abdiáš", "Jonáš", "Micheáš", "Nahum", "Abakuk", "Sofoniáš", "Ageus", "Zachariáš",
        "Malachiáš", "Matouš", "Marek", "Lukáš", "Jan", "Skutky", "Římanům", "1 Korintským",
        "2 Korintským", "Galatským", "Efezským", "Filipským", "Koloským", "1 Tesalonickým",
        "2 Tesalonickým", "1 Timoteovi", "2 Timoteovi", "Titovi", "Filemonovi", "Židům", "Jakub",
        "1 Petr", "2 Petr", "1 Jan", "2 Jan", "3 Jan", "Juda", "Zjevení",
    ],
    "hu": [
        "1 Mózes", "2 Mózes", "3 Mózes", "4 Mózes", "5 Mózes", "Józsué", "Bírák", "Ruth",
        "1 Sámuel", "2 Sámuel", "1 Királyok", "2 Királyok", "1 Krónika", "2 Krónika", "Ezsdrás",
        "Nehémiás", "Eszter", "Jób", "Zsoltárok", "Példabeszédek", "Prédikátor", "Énekek éneke",
        "Ézsaiás", "Jeremiás", "Jeremiás siralmai", "Ezékiel", "Dániel", "Hóseás", "Jóel", "Ámós",
        "Abdiás", "Jónás", "Mikeás", "Náhum", "Habakuk", "Sofóniás", "Aggeus", "Zakariás",
        "Malakiás", "Máté", "Márk", "Lukács", "János", "Apostolok cselekedetei", "Róma",
        "1 Korinthus", "2 Korinthus", "Galata", "Efézus", "Filippi", "Kolossé", "1 Thesszalonika",
        "2 Thesszalonika", "1 Timóteus", "2 Timóteus", "Titusz", "Filemon", "Zsidók", "Jakab",
        "1 Péter", "2 Péter", "1 János", "2 János", "3 János", "Júdás", "Jelenések",
    ],
    "el": [
        "Γένεσις", "Έξοδος", "Λευιτικόν", "Αριθμοί", "Δευτερονόμιον", "Ιησούς του Ναυή",
        "Κριταί", "Ρουθ", "1 Σαμουήλ", "2 Σαμουήλ", "1 Βασιλέων", "2 Βασιλέων", "1 Χρονικών",
        "2 Χρονικών", "Έσδρας", "Νεεμίας", "Εσθήρ", "Ιώβ", "Ψαλμοί", "Παροιμίαι", "Εκκλησιαστής",
        "Άσμα Ασμάτων", "Ησαΐας", "Ιερεμίας", "Θρήνοι", "Ιεζεκιήλ", "Δανιήλ", "Ωσηέ", "Ιωήλ",
        "Αμώς", "Αβδιού", "Ιωνάς", "Μιχαίας", "Ναούμ", "Αββακούμ", "Σοφονίας", "Αγγαίος",
        "Ζαχαρίας", "Μαλαχίας", "Ματθαίος", "Μάρκος", "Λουκάς", "Ιωάννης", "Πράξεις", "Ρωμαίους",
        "1 Κορινθίους", "2 Κορινθίους", "Γαλάτας", "Εφεσίους", "Φιλιππησίους", "Κολοσσαείς",
        "1 Θεσσαλονικείς", "2 Θεσσαλονικείς", "1 Τιμόθεον", "2 Τιμόθεον", "Τίτον", "Φιλήμονα",
        "Εβραίους", "Ιάκωβον", "1 Πέτρου", "2 Πέτρου", "1 Ιωάννου", "2 Ιωάννου", "3 Ιωάννου",
        "Ιούδα", "Αποκάλυψις",
    ],
}

SOURCES = {
    "en": ("midvash", "en/web/web.json", "World English Bible (public domain)."),
    "es": ("getbible", "rv1858.json", "Reina-Valera 1909 (dominio público)."),
    "pt": ("midvash", "pt/almeida-livre/almeida-livre.json", "Almeida 1819 / Bíblia Livre (domínio público)."),
    "fr": ("midvash", "fr/lsg/lsg.json", "Louis Segond 1910 (domaine public)."),
    "de": ("midvash", "de/luth1912/luth1912.json", "Lutherbibel 1912 (gemeinfrei)."),
    "it": ("midvash", "it/diodati/diodati.json", "Diodati 1649 (pubblico dominio)."),
    "pl": ("midvash", "pl/bg/bg.json", "Biblia Gdańska (domena publiczna)."),
    "nl": ("midvash", "nl/dutch1917/dutch1917.json", "De Heilige Schrift 1917 (publiek domein)."),
    # midvash ro/vdc is Cornilescu written in Moldovan Cyrillic; getBible has it in Latin script.
    "ro": ("getbible", "cornilescu.json", "Biblia Cornilescu 1924 (domeniu public)."),
    "sv": ("midvash", "sv/sv1917/sv1917.json", "Bibeln 1917 (public domain)."),
    "nb": ("midvash", "nb/nb1930/nb1930.json", "Norsk Bibel 1930 (offentlig eiendom)."),
    # midvash removed dansk1931 (404); getBible "danish" = OT 1931 + NT 1907, public domain.
    "da": ("getbible", "danish.json", "Dansk Bibel 1931/1907 (offentligt domæne)."),
    "cs": ("midvash", "cs/bkr/bkr.json", "Bible kralická (volné dílo)."),
    "hu": ("midvash", "hu/kar/kar.json", "Károli Biblia (közkincs)."),
    "el": ("getbible", "moderngreek.json", "Νεόφυτος Βάμβας 1850 (κοινό κτήμα)."),
}

CAT_ACCENTS = {
    "peace": "0xFFE0FBFC",
    "love": "0xFFFAE1DD",
    "hope": "0xFFFFECB8",
    "faith": "0xFFD8E2DC",
    "healing": "0xFFD6EBE4",
    "psalm": "0xFFDFE7FD",
    "proverbs": "0xFFF0EFEB",
    "morning": "0xFFFBF8EC",
    "evening": "0xFFEAE4E9",
    "strength": "0xFFE6CCB2",
    "wisdom": "0xFFECE4DB",
    "gratitude": "0xFFE8DAEF",
    "christmas": "0xFFFFDAD6",
    "easter": "0xFFFFF1E6",
    "birthday": "0xFFFDE2E4",
    "new-year": "0xFFCDE4DA",
}

CAT_NAMES = {
    "peace": {"en": "Peace", "es": "Paz", "pt": "Paz", "fr": "Paix", "de": "Frieden", "it": "Pace", "pl": "Pokój", "nl": "Vrede", "ro": "Pace", "sv": "Fred", "nb": "Fred", "da": "Fred", "cs": "Pokoj", "hu": "Béke", "el": "Ειρήνη"},
    "love": {"en": "Love", "es": "Amor", "pt": "Amor", "fr": "Amour", "de": "Liebe", "it": "Amore", "pl": "Miłość", "nl": "Liefde", "ro": "Dragoste", "sv": "Kärlek", "nb": "Kjærlighet", "da": "Kærlighed", "cs": "Láska", "hu": "Szeretet", "el": "Αγάπη"},
    "hope": {"en": "Hope", "es": "Esperanza", "pt": "Esperança", "fr": "Espérance", "de": "Hoffnung", "it": "Speranza", "pl": "Nadzieja", "nl": "Hoop", "ro": "Speranță", "sv": "Hoppet", "nb": "Håp", "da": "Håb", "cs": "Naděje", "hu": "Remény", "el": "Ελπίδα"},
    "faith": {"en": "Faith", "es": "Fe", "pt": "Fé", "fr": "Foi", "de": "Glaube", "it": "Fede", "pl": "Wiara", "nl": "Geloof", "ro": "Credință", "sv": "Tro", "nb": "Tro", "da": "Tro", "cs": "Víra", "hu": "Hit", "el": "Πίστη"},
    "healing": {"en": "Healing", "es": "Sanidad", "pt": "Cura", "fr": "Guérison", "de": "Heilung", "it": "Guarigione", "pl": "Uzdrawianie", "nl": "Genezing", "ro": "Vindecare", "sv": "Helande", "nb": "Helbredelse", "da": "Helbredelse", "cs": "Uzdravení", "hu": "Gyógyulás", "el": "Θεραπεία"},
    "psalm": {"en": "Psalms", "es": "Salmos", "pt": "Salmos", "fr": "Psaumes", "de": "Psalmen", "it": "Salmi", "pl": "Psalmy", "nl": "Psalmen", "ro": "Psalmi", "sv": "Psaltaren", "nb": "Salmene", "da": "Salmerne", "cs": "Žalmy", "hu": "Zsoltárok", "el": "Ψαλμοί"},
    "proverbs": {"en": "Proverbs", "es": "Proverbios", "pt": "Provérbios", "fr": "Proverbes", "de": "Sprüche", "it": "Proverbi", "pl": "Przysłowia", "nl": "Spreuken", "ro": "Proverbe", "sv": "Ordspråksboken", "nb": "Ordspråkene", "da": "Ordsprogene", "cs": "Přísloví", "hu": "Példabeszédek", "el": "Παροιμίαι"},
    "morning": {"en": "Morning", "es": "Mañana", "pt": "Manhã", "fr": "Matin", "de": "Morgen", "it": "Mattina", "pl": "Poranek", "nl": "Ochtend", "ro": "Dimineață", "sv": "Morgon", "nb": "Morgen", "da": "Morgen", "cs": "Ráno", "hu": "Reggel", "el": "Πρωί"},
    "evening": {"en": "Evening", "es": "Noche", "pt": "Noite", "fr": "Soir", "de": "Abend", "it": "Sera", "pl": "Wieczór", "nl": "Avond", "ro": "Seară", "sv": "Kväll", "nb": "Kveld", "da": "Aften", "cs": "Večer", "hu": "Este", "el": "Βράδυ"},
    "strength": {"en": "Strength", "es": "Fuerza", "pt": "Força", "fr": "Force", "de": "Stärke", "it": "Forza", "pl": "Siła", "nl": "Kracht", "ro": "Putere", "sv": "Styrka", "nb": "Styrke", "da": "Styrke", "cs": "Síla", "hu": "Erő", "el": "Δύναμη"},
    "wisdom": {"en": "Wisdom", "es": "Sabiduría", "pt": "Sabedoria", "fr": "Sagesse", "de": "Weisheit", "it": "Saggezza", "pl": "Mądrość", "nl": "Wijsheid", "ro": "Înțelepciune", "sv": "Vishet", "nb": "Visdom", "da": "Visdom", "cs": "Moudrost", "hu": "Bölcsesség", "el": "Σοφία"},
    "gratitude": {"en": "Gratitude", "es": "Gratitud", "pt": "Gratidão", "fr": "Gratitude", "de": "Dankbarkeit", "it": "Gratitudine", "pl": "Wdzięczność", "nl": "Dankbaarheid", "ro": "Recunoștință", "sv": "Tacksamhet", "nb": "Takknemlighet", "da": "Taknemmelighed", "cs": "Vděčnost", "hu": "Hála", "el": "Ευγνωμοσύνη"},
    "christmas": {"en": "Christmas", "es": "Navidad", "pt": "Natal", "fr": "Noël", "de": "Weihnachten", "it": "Natale", "pl": "Boże Narodzenie", "nl": "Kerst", "ro": "Crăciun", "sv": "Jul", "nb": "Jul", "da": "Jul", "cs": "Vánoce", "hu": "Karácsony", "el": "Χριστούγεννα"},
    "easter": {"en": "Easter", "es": "Pascua", "pt": "Páscoa", "fr": "Pâques", "de": "Ostern", "it": "Pasqua", "pl": "Wielkanoc", "nl": "Pasen", "ro": "Paște", "sv": "Påsk", "nb": "Påske", "da": "Påske", "cs": "Velikonoce", "hu": "Húsvét", "el": "Πάσχα"},
    "birthday": {"en": "Birthday", "es": "Cumpleaños", "pt": "Aniversário", "fr": "Anniversaire", "de": "Geburtstag", "it": "Compleanno", "pl": "Urodziny", "nl": "Verjaardag", "ro": "Zi de naștere", "sv": "Födelsedag", "nb": "Bursdag", "da": "Fødselsdag", "cs": "Narozeniny", "hu": "Születésnap", "el": "Γενέθλια"},
    "new-year": {"en": "New Year", "es": "Año nuevo", "pt": "Ano novo", "fr": "Nouvel an", "de": "Neujahr", "it": "Capodanno", "pl": "Nowy Rok", "nl": "Nieuwjaar", "ro": "Anul nou", "sv": "Nyår", "nb": "Nyttår", "da": "Nytår", "cs": "Nový rok", "hu": "Újév", "el": "Πρωτοχρονιά"},
}

# Extra public-domain references to thicken thinner categories.
EXTRA = {
    "healing": [
        "Psalm 103:2-3", "Psalm 107:20", "Isaiah 53:5", "Isaiah 58:8", "Jeremiah 17:14",
        "Jeremiah 30:17", "Jeremiah 33:6", "Malachi 4:2", "Matthew 4:23", "Matthew 8:16-17",
        "Matthew 9:35", "Matthew 10:1", "Mark 5:34", "Luke 4:18", "Luke 6:19", "Luke 9:11",
        "John 5:8-9", "Acts 3:6", "Acts 10:38", "James 5:14-15", "3 John 1:2",
        "Exodus 15:26", "Exodus 23:25", "Deuteronomy 7:15", "2 Kings 20:5", "Psalm 30:2",
        "Psalm 41:3", "Psalm 147:3", "Proverbs 4:20-22", "Isaiah 38:16", "Hosea 6:1",
        "Matthew 8:2-3", "Matthew 9:22", "Matthew 14:14", "Mark 1:34", "Mark 16:18",
        "Luke 8:48", "Luke 17:14-15", "John 11:25-26", "Acts 4:30", "Acts 5:16",
        "1 Corinthians 12:9", "Revelation 21:4", "Psalm 6:2", "Psalm 23:3",
    ],
    "hope": [
        "Psalm 31:24", "Psalm 33:18", "Psalm 39:7", "Psalm 42:5", "Psalm 62:5",
        "Psalm 71:5", "Psalm 119:49", "Psalm 119:81", "Psalm 130:5", "Psalm 146:5",
        "Proverbs 23:18", "Isaiah 40:31", "Jeremiah 17:7", "Lamentations 3:21-23",
        "Joel 3:16", "Micah 7:7", "Zechariah 9:12", "Romans 5:3-5", "Romans 8:24-25",
        "Romans 12:12", "Romans 15:4", "Romans 15:13", "1 Corinthians 13:13",
        "2 Corinthians 4:16-18", "Galatians 5:5", "Ephesians 1:18", "Colossians 1:27",
        "1 Thessalonians 1:3", "1 Thessalonians 4:13-14", "1 Timothy 1:1", "Titus 2:13",
        "Hebrews 6:19", "Hebrews 10:23", "1 Peter 1:3", "1 Peter 1:13", "1 Peter 3:15",
        "1 John 3:3", "Revelation 21:4", "Job 14:7", "Psalm 9:18",
    ],
    "strength": [
        "Exodus 15:2", "Deuteronomy 20:4", "Deuteronomy 31:8", "Joshua 1:6", "Joshua 1:7",
        "1 Samuel 30:6", "2 Samuel 22:33", "1 Chronicles 16:11", "1 Chronicles 29:12",
        "2 Chronicles 16:9", "Nehemiah 8:10", "Job 12:13", "Psalm 18:1-2", "Psalm 18:32",
        "Psalm 27:14", "Psalm 28:7-8", "Psalm 29:11", "Psalm 31:24", "Psalm 46:1",
        "Psalm 59:16", "Psalm 68:35", "Psalm 73:26", "Psalm 84:5", "Psalm 89:17",
        "Psalm 105:4", "Psalm 118:14", "Psalm 138:3", "Psalm 144:1", "Proverbs 18:10",
        "Proverbs 24:5", "Isaiah 12:2", "Isaiah 25:4", "Isaiah 30:15", "Isaiah 35:3-4",
        "Isaiah 40:29-31", "Isaiah 41:10", "Isaiah 41:13", "Isaiah 45:24", "Isaiah 52:1",
        "Jeremiah 16:19", "Habakkuk 3:19", "Zechariah 4:6", "Matthew 19:26", "Mark 12:30",
        "Luke 10:27", "John 16:33", "Acts 1:8", "Romans 8:37", "1 Corinthians 16:13",
        "2 Corinthians 4:7", "2 Corinthians 12:9-10", "Ephesians 3:16", "Ephesians 6:10",
        "Philippians 4:13", "Colossians 1:11", "2 Timothy 1:7", "2 Timothy 2:1",
        "Hebrews 11:34", "1 Peter 4:11", "1 Peter 5:10", "Revelation 12:11",
    ],
    "christmas": [
        "Isaiah 7:14", "Isaiah 9:6-7", "Isaiah 11:1", "Micah 5:2", "Matthew 1:18",
        "Matthew 1:21", "Matthew 1:23", "Matthew 2:1-2", "Matthew 2:6", "Matthew 2:10-11",
        "Luke 1:30-33", "Luke 1:46-47", "Luke 2:4-7", "Luke 2:8-11", "Luke 2:13-14",
        "Luke 2:15-16", "Luke 2:20", "John 1:14", "Galatians 4:4-5", "Titus 2:11",
        "Hebrews 1:1-2", "1 John 4:9", "Isaiah 40:9", "Zechariah 9:9", "Matthew 2:9",
        "Luke 1:14", "Luke 1:68", "Luke 2:29-32", "John 1:9", "John 3:16",
        "Romans 6:23", "2 Corinthians 9:15", "Philippians 2:6-8", "1 Timothy 1:15",
        "1 Timothy 3:16", "Hebrews 2:14", "1 John 4:14", "Revelation 12:5",
        "Genesis 3:15", "Numbers 24:17", "Psalm 72:11", "Isaiah 60:1", "Jeremiah 23:5",
        "Matthew 1:25", "Luke 1:35", "Luke 2:12", "John 1:1", "Romans 15:12",
    ],
    "birthday": [
        "Psalm 20:4", "Psalm 37:4", "Psalm 90:12", "Psalm 91:16", "Psalm 118:24",
        "Psalm 128:5-6", "Psalm 139:13-14", "Proverbs 3:1-2", "Proverbs 4:10",
        "Proverbs 9:11", "Proverbs 10:27", "Isaiah 46:4", "Jeremiah 29:11",
        "Lamentations 3:22-23", "Matthew 5:16", "Luke 1:14", "John 10:10",
        "Romans 8:28", "1 Corinthians 2:9", "2 Corinthians 9:8", "Ephesians 2:10",
        "Philippians 1:3", "Philippians 1:6", "Colossians 1:10", "3 John 1:2",
        "Numbers 6:24-26", "Deuteronomy 1:11", "1 Samuel 1:27", "1 Chronicles 4:10",
        "Job 8:7", "Psalm 16:11", "Psalm 21:4", "Psalm 23:6", "Psalm 36:7-8",
        "Psalm 65:11", "Psalm 71:18", "Psalm 92:12-14", "Proverbs 16:31",
        "Ecclesiastes 3:13", "Isaiah 40:31", "Isaiah 58:11", "Jeremiah 17:7-8",
        "Zephaniah 3:17", "Matthew 6:33", "Luke 12:32", "John 15:11",
        "Romans 15:13", "Ephesians 3:20", "Philippians 4:19", "James 1:17",
    ],
    "evening": [
        "Genesis 1:5", "Genesis 24:11", "Exodus 16:6", "Deuteronomy 24:15",
        "Joshua 8:29", "Psalm 4:8", "Psalm 16:7", "Psalm 17:3", "Psalm 30:5",
        "Psalm 42:8", "Psalm 55:17", "Psalm 63:6", "Psalm 77:6", "Psalm 91:5-6",
        "Psalm 104:23", "Psalm 119:55", "Psalm 119:148", "Psalm 134:1", "Psalm 141:2",
        "Ecclesiastes 11:6", "Isaiah 26:9", "Lamentations 2:19", "Daniel 6:10",
        "Matthew 14:23", "Mark 1:32", "Mark 6:46-47", "Luke 6:12", "Luke 21:37",
        "John 20:19", "Acts 16:25", "Acts 20:7", "1 Thessalonians 5:5-6",
        "Psalm 3:5", "Psalm 8:3-4", "Psalm 19:1-2", "Psalm 121:5-6", "Psalm 127:2",
        "Proverbs 3:24", "Isaiah 21:11", "Matthew 26:20", "Luke 24:29",
        "John 13:30", "Romans 13:12", "Ephesians 4:26", "1 Thessalonians 5:7",
    ],
    "wisdom": [
        "Job 12:13", "Job 28:28", "Psalm 19:7", "Psalm 51:6", "Psalm 90:12",
        "Psalm 111:10", "Proverbs 1:7", "Proverbs 2:6", "Proverbs 3:13-14",
        "Proverbs 4:5-7", "Proverbs 8:11", "Proverbs 9:10", "Proverbs 11:2",
        "Proverbs 13:10", "Proverbs 14:8", "Proverbs 15:33", "Proverbs 16:16",
        "Proverbs 17:27", "Proverbs 18:15", "Proverbs 19:20", "Proverbs 24:3-4",
        "Ecclesiastes 2:26", "Ecclesiastes 7:12", "Isaiah 11:2", "Isaiah 33:6",
        "Daniel 2:21", "Matthew 7:24", "Luke 2:52", "Luke 21:15", "Romans 11:33",
        "1 Corinthians 1:25", "1 Corinthians 1:30", "1 Corinthians 2:6-7",
        "1 Corinthians 3:18-19", "Ephesians 1:17", "Ephesians 5:15-17",
        "Colossians 1:9", "Colossians 2:3", "Colossians 3:16", "Colossians 4:5",
        "2 Timothy 3:15", "James 1:5", "James 3:13", "James 3:17",
    ],
    "gratitude": [
        "1 Chronicles 16:8", "1 Chronicles 16:34", "2 Chronicles 5:13", "Ezra 3:11",
        "Psalm 7:17", "Psalm 9:1", "Psalm 28:7", "Psalm 30:12", "Psalm 50:14",
        "Psalm 69:30", "Psalm 75:1", "Psalm 92:1", "Psalm 95:2", "Psalm 100:4",
        "Psalm 105:1", "Psalm 106:1", "Psalm 107:1", "Psalm 107:8", "Psalm 116:17",
        "Psalm 118:1", "Psalm 136:1", "Psalm 147:7", "Isaiah 12:4", "Daniel 2:23",
        "Jonah 2:9", "Matthew 15:36", "Luke 17:16", "John 6:11", "Romans 1:8",
        "1 Corinthians 1:4", "1 Corinthians 15:57", "2 Corinthians 2:14",
        "2 Corinthians 9:11", "2 Corinthians 9:15", "Ephesians 1:16", "Ephesians 5:4",
        "Philippians 4:6", "Colossians 1:3", "Colossians 2:7", "Colossians 3:15",
        "Colossians 3:17", "Colossians 4:2", "1 Thessalonians 1:2", "1 Thessalonians 5:18",
        "2 Thessalonians 1:3", "1 Timothy 1:12", "1 Timothy 4:4", "Hebrews 12:28",
        "Hebrews 13:15", "Revelation 7:12", "Revelation 11:17",
    ],
    "new-year": [
        "Genesis 1:1", "Exodus 12:2", "Deuteronomy 11:12", "Joshua 1:8-9",
        "1 Samuel 7:12", "2 Chronicles 7:14", "Ezra 7:10", "Job 8:7", "Psalm 65:11",
        "Psalm 90:12", "Psalm 90:17", "Psalm 96:1", "Psalm 98:1", "Proverbs 16:3",
        "Proverbs 16:9", "Ecclesiastes 3:1", "Isaiah 42:9", "Isaiah 43:18-19",
        "Isaiah 46:9-10", "Jeremiah 29:11", "Lamentations 3:22-23", "Ezekiel 36:26",
        "Joel 2:25", "Haggai 2:19", "Matthew 6:33-34", "Luke 5:38", "John 13:34",
        "Romans 12:2", "2 Corinthians 5:17", "Galatians 6:9", "Ephesians 4:22-24",
        "Philippians 3:13-14", "Colossians 3:1-2", "Hebrews 13:8", "James 4:13-15",
        "1 Peter 1:3", "Revelation 21:5", "Psalm 20:4", "Psalm 37:5", "Isaiah 40:31",
        "Isaiah 58:11", "Jeremiah 6:16", "Ezekiel 11:19", "Micah 6:8", "Habakkuk 2:3",
        "Zephaniah 3:17", "Matthew 9:17", "Luke 9:62", "John 15:5", "Acts 3:19",
        "Romans 8:28", "2 Corinthians 4:16", "Philippians 1:6", "Colossians 1:10",
        "1 Thessalonians 5:24", "Hebrews 10:23", "James 1:4", "1 John 2:8",
    ],
    "faith": [
        "Genesis 15:6", "2 Chronicles 20:20", "Psalm 27:13", "Psalm 37:3", "Psalm 56:3",
        "Psalm 118:8", "Proverbs 3:5-6", "Isaiah 7:9", "Isaiah 26:4", "Habakkuk 2:4",
        "Matthew 17:20", "Matthew 21:21-22", "Mark 9:23", "Mark 11:22-24", "Luke 17:5-6",
        "John 20:29", "Acts 16:31", "Romans 1:17", "Romans 4:20-21", "Romans 5:1",
        "Romans 10:9-10", "Romans 10:17", "2 Corinthians 5:7", "Galatians 2:16",
        "Galatians 3:11", "Ephesians 2:8-9", "Ephesians 6:16", "1 Timothy 6:12",
        "2 Timothy 4:7", "Hebrews 11:1", "Hebrews 11:6", "Hebrews 12:2", "James 1:6",
        "James 2:17", "1 John 5:4", "Jude 1:20", "Luke 8:50", "John 11:40",
    ],
}

DAILY_POOL_REFS = [
    "Joshua 1:9", "Exodus 14:14", "Psalm 23:1", "Philippians 4:13", "1 Peter 5:7",
    "Isaiah 26:3", "Jeremiah 29:11", "John 3:16", "Romans 8:28", "Psalm 46:1",
    "Isaiah 41:10", "Matthew 11:28", "Philippians 4:6-7", "Psalm 27:1", "John 14:27",
    "Romans 15:13", "2 Timothy 1:7", "Psalm 34:8", "Isaiah 40:31", "Proverbs 3:5-6",
    "Matthew 6:33", "John 16:33", "Psalm 37:5", "Lamentations 3:22-23", "Hebrews 13:8",
    "James 1:17", "Psalm 91:1-2", "Isaiah 43:2", "Deuteronomy 31:6", "Psalm 121:1-2",
    "Romans 8:31", "1 John 4:18", "Galatians 5:22-23", "Ephesians 2:8-9", "Micah 6:8",
    "Zephaniah 3:17", "Psalm 139:14", "Isaiah 54:10", "John 8:12", "Matthew 5:14",
    "Psalm 19:14", "Colossians 3:15", "1 Thessalonians 5:16-18", "Hebrews 11:1",
    "James 4:8", "1 Peter 5:6", "Revelation 21:4", "Psalm 16:11", "Isaiah 55:6",
    "Joel 2:25", "Nahum 1:7", "Habakkuk 3:19", "Matthew 28:20", "Luke 1:37",
    "John 10:10", "Acts 1:8", "Romans 12:2", "1 Corinthians 13:13", "2 Corinthians 5:17",
    "Galatians 6:9", "Ephesians 3:20", "Philippians 1:6", "Colossians 3:23",
    "2 Timothy 3:16", "Titus 2:11", "Hebrews 4:16", "James 1:5", "1 John 1:9",
    "Psalm 1:1-2", "Psalm 4:8", "Psalm 18:2", "Psalm 25:4-5", "Psalm 32:8",
    "Psalm 34:4", "Psalm 40:1-2", "Psalm 51:10", "Psalm 55:22", "Psalm 62:1-2",
    "Psalm 73:26", "Psalm 84:11", "Psalm 90:12", "Psalm 100:4-5", "Psalm 103:1-2",
    "Psalm 118:24", "Psalm 119:105", "Psalm 127:1", "Psalm 133:1", "Psalm 145:18",
    "Proverbs 16:3", "Proverbs 16:9", "Proverbs 18:10", "Isaiah 9:6", "Isaiah 12:2",
    "Isaiah 40:8", "Isaiah 41:13", "Jeremiah 33:3", "Ezekiel 36:26", "Daniel 2:20-21",
    "Hosea 6:3", "Amos 5:24", "Matthew 5:16", "Matthew 6:34", "Mark 10:27",
    "Luke 6:31", "John 1:12", "John 6:35", "John 15:5", "Acts 16:31",
    "Romans 5:8", "Romans 10:9", "1 Corinthians 10:13", "2 Corinthians 12:9",
    "Ephesians 4:32", "Philippians 2:3-4", "Colossians 1:17", "1 Timothy 6:6",
    "Hebrews 12:1-2", "James 1:2-3", "1 Peter 2:9", "1 John 4:7-8", "Revelation 3:20",
    "Genesis 1:1", "Genesis 50:20", "Numbers 6:24-26", "Deuteronomy 6:5",
    "Joshua 24:15", "1 Samuel 16:7", "2 Samuel 22:31", "1 Kings 8:56",
    "1 Chronicles 16:34", "Nehemiah 8:10", "Job 19:25", "Ecclesiastes 3:1",
    "Isaiah 6:8", "Isaiah 25:8", "Jeremiah 17:7-8", "Ezekiel 11:19",
    "Matthew 4:4", "Matthew 7:7", "Luke 12:32", "John 11:25", "John 14:6",
    "Romans 3:23-24", "Romans 6:23", "1 Corinthians 15:57", "2 Corinthians 4:16-18",
    "Galatians 2:20", "Ephesians 6:10", "Philippians 4:19", "Colossians 2:6-7",
    "1 Thessalonians 5:24", "2 Timothy 2:1", "Hebrews 10:23", "James 5:16",
    "1 Peter 1:3", "2 Peter 1:3", "1 John 5:14", "Jude 1:24-25", "Revelation 22:21",
    "Psalm 23:4", "Psalm 27:14", "Psalm 46:10", "Isaiah 30:15", "Isaiah 32:17",
    "Matthew 5:9", "John 13:34", "Romans 12:12", "1 Corinthians 16:14",
    "2 Corinthians 9:8", "Philippians 4:8", "Colossians 3:16", "Hebrews 13:5",
    "James 1:22", "1 Peter 4:8", "1 John 3:18", "Revelation 7:17",
    "Psalm 34:18", "Psalm 37:4", "Isaiah 61:1", "Jeremiah 31:3", "Matthew 19:26",
    "Luke 2:10-11", "John 15:13", "Acts 4:12", "Romans 8:38-39", "Ephesians 3:16-17",
    "Philippians 3:13-14", "Colossians 3:2", "1 Timothy 4:12", "Hebrews 11:6",
    "James 3:17", "1 Peter 3:15", "2 Peter 3:18", "1 John 2:17", "Revelation 21:5",
    "Psalm 9:1", "Psalm 16:8", "Psalm 18:28", "Psalm 20:7", "Psalm 28:7",
    "Psalm 29:11", "Psalm 33:4", "Psalm 36:5", "Psalm 42:11", "Psalm 63:1",
    "Isaiah 43:1", "Isaiah 49:16", "Isaiah 55:8-9", "Jeremiah 32:17",
    "Matthew 22:37", "Mark 12:30-31", "Luke 11:9", "John 4:14", "Acts 2:21",
    "Romans 8:1", "1 Corinthians 1:18", "2 Corinthians 1:3-4", "Galatians 6:2",
    "Ephesians 5:1-2", "Philippians 2:14-15", "1 Thessalonians 4:16-17",
    "2 Timothy 4:7-8", "Hebrews 13:6", "James 4:10", "1 Peter 5:8-9",
    "1 John 4:16", "Revelation 1:8", "Psalm 86:5", "Psalm 94:19", "Psalm 112:7",
    "Proverbs 3:24", "Isaiah 26:4", "Isaiah 40:29", "Matthew 5:44", "Luke 6:35",
    "John 6:47", "Acts 20:35", "Romans 14:8", "1 Corinthians 13:4-7",
    "2 Corinthians 3:17", "Galatians 5:1", "Ephesians 4:2-3", "Colossians 4:2",
    "1 Timothy 1:15", "Hebrews 12:28", "James 5:8", "1 Peter 1:8",
    "1 John 5:11-12", "Revelation 22:17", "Psalm 119:11", "Psalm 119:50",
    "Proverbs 4:23", "Isaiah 12:2", "Daniel 12:3", "Matthew 11:29-30",
    "Luke 10:27", "John 17:3", "Romans 5:1", "1 Corinthians 15:58",
    "2 Corinthians 5:21", "Ephesians 1:3", "Philippians 1:21", "Colossians 1:13-14",
    "1 Thessalonians 5:23", "2 Timothy 1:12", "Hebrews 6:19", "James 1:12",
    "1 Peter 2:24", "1 John 3:1", "Revelation 19:6", "Psalm 138:8",
    "Isaiah 35:10", "Jeremiah 29:13", "Matthew 28:18-19", "John 14:1-3",
    "Romans 8:18", "1 Corinthians 2:9", "2 Corinthians 4:6", "Galatians 5:16",
    "Ephesians 6:13", "Philippians 4:4", "Hebrews 10:24-25", "James 2:26",
    "1 Peter 4:10", "1 John 4:19", "Revelation 21:3",
]

REF_RE = re.compile(
    r"^(?P<book>(?:[1-3]\s+)?[A-Za-z]+(?:\s+(?:of\s+)?[A-Za-z]+)*)\s+"
    r"(?P<chapter>\d+):(?P<start>\d+)(?:-(?P<end>\d+))?$"
)


def envelope(message: str, data: dict) -> dict:
    return {"status": "success", "message": message, "meta": {}, "data": data, "error": []}


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def download(url: str, dest: Path) -> Path:
    if dest.exists() and dest.stat().st_size > 1000:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    last_err = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "daily-verse-json/1.0"})
            with urllib.request.urlopen(req, context=CTX, timeout=180) as resp:
                dest.write_bytes(resp.read())
            print(f"  downloaded {dest.name} ({dest.stat().st_size // 1024} KB)")
            return dest
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Failed {url}: {last_err}")


def parse_ref(raw: str):
    text = " ".join(raw.strip().split())
    match = REF_RE.match(text)
    if not match:
        return None
    book = match.group("book")
    book = ALIASES.get(book, book)
    if book not in NAME_TO_ID:
        return None
    start = int(match.group("start"))
    end = int(match.group("end") or start)
    if end < start:
        end = start
    return NAME_TO_ID[book], int(match.group("chapter")), start, end, book


def clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    text = text.replace("¶", "").replace("''", "'").strip()
    return text


def index_midvash(data: dict) -> dict:
    index = {}
    for book in data.get("books", []):
        osis = book.get("book")
        book_id = book.get("bookId")
        if not book_id:
            for bid, code in ID_TO_OSIS.items():
                if code == osis:
                    book_id = bid
                    break
        if not book_id:
            continue
        for chapter in book.get("chapters", []):
            ch = chapter.get("chapter")
            for verse in chapter.get("verses", []):
                num = verse.get("number") or verse.get("verse")
                index[(book_id, ch, num)] = clean_text(verse.get("text", ""))
    return index


def index_getbible(data: dict) -> dict:
    index = {}
    books = data.get("books") or data.get("text") or []
    if isinstance(data, dict) and "verses" in data and not books:
        books = [data]
    for book in books:
        book_id = book.get("nr") or book.get("book_nr") or book.get("bookId")
        if not book_id:
            name = book.get("name") or book.get("book")
            book_id = NAME_TO_ID.get(ALIASES.get(name, name or ""), None)
        if not book_id:
            continue
        for chapter in book.get("chapters", []):
            ch = chapter.get("chapter") or chapter.get("nr")
            verses = chapter.get("verses", [])
            if isinstance(verses, dict):
                items = verses.items()
            else:
                items = (
                    (
                        v.get("verse") or v.get("nr") or v.get("number"),
                        v.get("text") or v.get("verse_text") or "",
                    )
                    for v in verses
                )
            for num, text in items:
                try:
                    index[(int(book_id), int(ch), int(num))] = clean_text(str(text))
                except (TypeError, ValueError):
                    continue
    return index


LETTER_FIXES = {
    # Old cedilla letters ş/ţ → standard Romanian comma-below ș/ț.
    "ro": str.maketrans("şţŞŢ", "șțȘȚ"),
    # The Kralice source has two capitals mis-decoded (cp1250 read as Latin-1):
    # È is Č ("Èí jsi dcera?") and Ï is Ď ("Ïáblové"). Neither letter is Czech.
    "cs": str.maketrans("ÈÏ", "ČĎ"),
}


def load_index(locale: str) -> dict:
    kind, path, _attr = SOURCES[locale]
    if kind == "midvash":
        url = f"https://raw.githubusercontent.com/midvash/bible-data/main/versions/{path}"
        dest = CACHE / f"{locale}-midvash.json"
        download(url, dest)
        index = index_midvash(json.loads(dest.read_text(encoding="utf-8")))
    else:
        url = f"https://api.getbible.net/v2/{path}"
        dest = CACHE / f"{locale}-getbible.json"
        download(url, dest)
        index = index_getbible(json.loads(dest.read_text(encoding="utf-8")))
    fix = LETTER_FIXES.get(locale)
    if fix:
        index = {k: v.translate(fix) for k, v in index.items()}
    return index


def lookup(index: dict, parsed) -> str | None:
    book_id, chapter, start, end, _book = parsed
    parts = []
    for num in range(start, end + 1):
        text = index.get((book_id, chapter, num))
        if not text:
            return None
        parts.append(text)
    return " ".join(parts)


def format_ref(locale: str, parsed) -> str:
    book_id, chapter, start, end, _book = parsed
    names = BOOK_NAMES.get(locale) or BOOK_NAMES["en"]
    name = names[book_id - 1]
    if start == end:
        return f"{name} {chapter}:{start}"
    return f"{name} {chapter}:{start}-{end}"


def render_verses(index: dict, locale: str, refs: list[str]) -> list[dict]:
    out = []
    seen = set()
    for raw in refs:
        parsed = parse_ref(raw)
        if not parsed:
            continue
        text = lookup(index, parsed)
        if not text:
            continue
        ref = format_ref(locale, parsed)
        key = (text, ref)
        if key in seen:
            continue
        seen.add(key)
        out.append({"verse": text, "reference": ref})
    return out


def collect_existing_refs() -> dict[str, list[str]]:
    by_slug: dict[str, list[str]] = defaultdict(list)
    for path in sorted(EN_DIR.glob("*.json")):
        if path.stem in {"home", "categories"}:
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for item in data.get("data", {}).get("verses", []):
            ref = item.get("reference")
            if ref:
                by_slug[path.stem].append(ref)
    return by_slug


def main() -> None:
    existing = collect_existing_refs()
    for slug, extras in EXTRA.items():
        existing[slug].extend(extras)

    print("Loading Bibles…")
    indexes = {}
    for locale in SOURCES:
        print(f"- {locale}")
        indexes[locale] = load_index(locale)
        print(f"  {len(indexes[locale])} verses indexed")

    slugs = sorted(existing)
    stats = {}
    for locale, index in indexes.items():
        dest = ROOT / "data" / locale / "verses"
        dest.mkdir(parents=True, exist_ok=True)
        attr = SOURCES[locale][2]
        pool = render_verses(index, locale, DAILY_POOL_REFS)
        if not pool:
            raise SystemExit(f"No daily pool for {locale}")
        write_json(
            dest / "home.json",
            envelope(
                "homepage data",
                {
                    "attribution": attr,
                    "daily_verse": pool[0],
                    "weekly_verse": pool[1] if len(pool) > 1 else pool[0],
                    "daily_pool": pool,
                },
            ),
        )
        cats = []
        for slug in slugs:
            name = CAT_NAMES.get(slug, {}).get(locale, slug)
            verses = render_verses(index, locale, existing[slug])
            write_json(
                dest / f"{slug}.json",
                envelope(f"{name} verses", {"category": name, "verses": verses}),
            )
            cats.append(
                {
                    "id": slug,
                    "name": name,
                    "slug": slug,
                    "accent": CAT_ACCENTS.get(slug, "0xFFE0FBFC"),
                    "free": True,
                }
            )
            stats.setdefault(locale, {})[slug] = len(verses)
        write_json(dest / "categories.json", envelope("categories", {"categories": cats}))
        print(f"{locale}: home pool {len(pool)}; " + ", ".join(f"{s}={n}" for s, n in stats[locale].items()))

    print("Done.")


if __name__ == "__main__":
    main()
