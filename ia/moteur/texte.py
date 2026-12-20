"""Text preparation shared by every model (no Django)."""

import re
import unicodedata

MOTS_VIDES = set("""
a au aux avec ce ces cette dans de des du elle en et eux il ils je la le les leur lui ma mais me
meme mes moi mon ne nos notre nous on ou par pas pour qu que qui sa se ses son sur ta te tes toi
ton tu un une vos votre vous c d j l m n s t y ete etre avoir fait faire plus tres sans sous chez
entre vers afin ainsi aussi cet est sont ont nous etc
the and or of to in for on with by an be is are as at from this that it we you your our will
""".split())

_JETON = re.compile(r'[a-z0-9][a-z0-9+#]*(?:\.[a-z0-9]+)*')
_EMAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+')
_TELEPHONE = re.compile(r'(?:\+?\d[\s.-]?){8,}')
_URL = re.compile(r'https?://\S+|www\.\S+')


def sans_accents(texte):
    texte = unicodedata.normalize('NFKD', texte or '')
    return ''.join(c for c in texte if not unicodedata.combining(c))


def normaliser(texte):
    return sans_accents(texte).lower()


def jetons(texte, mots_vides=True):
    mots = _JETON.findall(normaliser(texte))
    if mots_vides:
        mots = [m for m in mots if m not in MOTS_VIDES and len(m) > 1]
    return mots


def masquer_donnees_personnelles(texte):
    """Remove e-mails, phone numbers and links before a text reaches a model (item 34)."""
    texte = _EMAIL.sub(' ', texte or '')
    texte = _URL.sub(' ', texte)
    return _TELEPHONE.sub(' ', texte)


def contient_donnees_personnelles(texte):
    texte = texte or ''
    return bool(_EMAIL.search(texte) or _TELEPHONE.search(texte))
