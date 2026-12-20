"""Text extraction from uploaded files (PDF, DOCX, TXT), without Django."""

import io
import re
import zipfile


def extraire_texte(contenu, nom=''):
    """Plain text of a file's bytes. Returns '' when the format is unknown or broken."""
    nom = (nom or '').lower()
    try:
        if nom.endswith('.pdf') or contenu[:5] == b'%PDF-':
            return _pdf(contenu)
        if nom.endswith('.docx') or contenu[:2] == b'PK':
            return _docx(contenu)
        return contenu.decode('utf-8', errors='ignore')
    except Exception:
        return ''


def _pdf(contenu):
    try:
        from pypdf import PdfReader
    except ImportError:
        # Fallback: readable text between parentheses in uncompressed PDFs.
        return ' '.join(m.decode('latin-1', 'ignore') for m in re.findall(rb'\(([^()]{2,})\)', contenu))
    lecteur = PdfReader(io.BytesIO(contenu))
    return '\n'.join((page.extract_text() or '') for page in lecteur.pages[:30])


def _docx(contenu):
    with zipfile.ZipFile(io.BytesIO(contenu)) as archive:
        xml = archive.read('word/document.xml').decode('utf-8', 'ignore')
    xml = re.sub(r'</w:p>', '\n', xml)
    return re.sub(r'<[^>]+>', '', xml)
