#!/usr/bin/env python3
"""DGT Studio Creator - verifie un module Markdown et prepare le .zip a importer.

    python3 verifier_module.py module.md [--zip mon-module.zip] [--en]

Les medias sont cherches a cote du .md (medias/...). Memes regles que l'import de
DGT Studio. Code de sortie : 0 = pret, 1 = erreurs a corriger. Aucune dependance.
"""
import argparse
import os
import re
import sys
import unicodedata
import zipfile
from urllib.parse import unquote

KINDS = {
    'quiz': 'quiz',
    'cartes': 'rows', 'flip_cards': 'rows', 'flashcards': 'rows',
    'frise': 'rows', 'timeline': 'rows', 'chiffres': 'rows', 'stats': 'rows', 'checklist': 'rows',
    'accordeon': 'sections', 'onglets': 'sections', 'tabs': 'sections', 'etapes': 'sections', 'steps': 'sections',
    'encadre': 'free', 'callout': 'free', 'separateur': 'free',
    'question-ouverte': 'free', 'ai_open': 'free', 'jeu-de-role': 'free', 'ai_roleplay': 'free',
    'video': 'media', 'audio': 'media', 'image': 'media', 'document': 'media',
    'texte-media': 'media', 'texte_media': 'media', 'text-media': 'media',
    'image-annotee': 'media', 'image_annotee': 'media',
    'avant-apres': 'compare', 'avant_apres': 'compare',
}
MEDIA_EXT = {'jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp', 'mp4', 'webm', 'ogv', 'mov', 'mp3', 'ogg',
             'wav', 'm4a', 'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'odt', 'ods', 'odp', 'txt'}
FILE_REF = re.compile(r'\.(%s|svg|avif)$' % '|'.join(sorted(MEDIA_EXT)), re.I)
QTYPES = {
    'qcm': 'choice', 'qru': 'choice', 'vf': 'vf', 'vrai-faux': 'vf', 'saisie': 'answer', 'numerique': 'number',
    'association': 'pairs', 'ordre': 'order', 'ordonnancement': 'order', 'trous': 'gap', 'texte-a-trous': 'gap',
    'liste': 'gap', 'liste-deroulante': 'gap', 'glisser': 'gap', 'glisser-deposer': 'gap',
    'libre': 'open', 'texte-libre': 'open',
    'enquete': 'survey', 'survey': 'survey', 'enquete-multiple': 'survey', 'survey-multiple': 'survey',
}
TEXTS = {
    'unknown': ('bloc inconnu « {0} » : il serait ignoré', 'unknown block "{0}": it would be ignored'),
    'empty': ('bloc « {0} » vide ou incomplet', 'empty or incomplete block "{0}"'),
    'unclosed': ('bloc « {0} » non fermé par « ::: »', 'block "{0}" is not closed by ":::"'),
    'nested': ('bloc « {0} » ouvert dans un autre bloc', 'block "{0}" opened inside another block'),
    'missing': ('média introuvable : {0}', 'media file not found: {0}'),
    'format': ('format de média refusé : {0}', 'media format not accepted: {0}'),
    'outside': ('média hors du dossier du module : {0}', 'media outside the module folder: {0}'),
    'question': ('question incomplète ou sans bonne réponse : {0}', 'incomplete question or no correct answer: {0}'),
    'qtype': ('type de question inconnu « {0} »', 'unknown question type "{0}"'),
    'title': ('il faut une ligne « # Titre du module »', 'a "# Module title" line is required'),
    'ok': ('Module valide : {0} question(s), {1} média(s).', 'Valid module: {0} question(s), {1} media file(s).'),
    'line': ('Ligne {0} : {1}', 'Line {0}: {1}'),
    'zip': ('Fichier créé : {0}', 'File created: {0}'),
}


def plain(s):
    s = unicodedata.normalize('NFD', s.strip().lower())
    return ''.join(c for c in s if not unicodedata.combining(c))


class Checker:
    def __init__(self, path, lang):
        self.root = os.path.dirname(os.path.abspath(path))
        self.lang = lang
        self.errors, self.media, self.questions = [], {}, 0
        with open(path, encoding='utf-8-sig') as f:
            self.lines = f.read().replace('\r\n', '\n').split('\n')

    def t(self, key, *args):
        return TEXTS[key][self.lang].format(*args)

    def error(self, line, key, *args):
        self.errors.append(self.t('line', line, self.t(key, *args)))

    def ref(self, line, ref):
        """Controle une adresse ; les adresses web sont laissees telles quelles."""
        ref = ref.strip().strip('<>')
        if re.match(r'^([a-z][a-z0-9+.-]*:|#|/)', ref, re.I) or not FILE_REF.search(ref):
            return
        name = re.sub(r'^(\./)+', '', unquote(ref))
        full = os.path.realpath(os.path.join(self.root, name))
        if not full.startswith(os.path.realpath(self.root) + os.sep):
            self.error(line, 'outside', ref)
        elif name.rsplit('.', 1)[-1].lower() not in MEDIA_EXT:
            self.error(line, 'format', ref)
        elif not os.path.isfile(full):
            self.error(line, 'missing', ref)
        else:
            self.media[name] = full

    def inline_refs(self, line, text):
        for m in re.finditer(r'\[[^\]]*\]\(\s*<?([^)>]+?)>?(?:\s+"[^"]*")?\s*\)', text):
            self.ref(line, m.group(1))

    def question(self, start, qtype, text, body):
        self.questions += 1
        if qtype and plain(qtype).replace(' ', '-') not in QTYPES:
            self.error(start, 'qtype', qtype)
            return
        kind = QTYPES.get(plain(qtype).replace(' ', '-'), '') if qtype else ''
        options = [b for b in body if re.match(r'^[-*]\s+\[[ xX]\]\s+\S', b)]
        correct = [b for b in options if re.match(r'^[-*]\s+\[[xX]\]', b)]
        answers = [b for b in body if re.match(r'^=\s*\S', b)]
        pairs = [b for b in body if re.match(r'^[-*]\s+(?!\[[ xX]\]).+?=\s*\S', b)]
        order = [b for b in body if re.match(r'^\d+\.\s+\S', b)]
        if not kind:
            kind = 'choice' if options else 'answer' if answers else 'pairs' if pairs else 'order' if order else 'choice'
        ok = {
            'choice': len(options) >= 2 and bool(correct),
            'survey': len(options) >= 2,
            'vf': bool(answers) or (len(options) >= 2 and bool(correct)),
            'answer': bool(answers),
            'number': any(re.match(r'^=\s*[+-]?[\d.,]*\d', a) for a in answers),
            'pairs': len(pairs) >= 2,
            'order': len(order) >= 2,
            'gap': bool(re.search(r'\[\[[^\]]+\]\]', ' '.join([text] + body))),
            'open': True,
        }[kind]
        if not ok:
            self.error(start, 'question', text)

    def quiz(self, start, body):
        current, found = None, False
        for n, raw in enumerate(body, start + 1):
            s = raw.strip()
            m = re.match(r'^\?\s*(?:\(([^)]+)\)\s*)?(.+)$', s)
            if m:
                found = True
                if current:
                    self.question(*current)
                current = (n, m.group(1), m.group(2), [])
            elif current and s:
                current[3].append(s)
        if current:
            self.question(*current)
        if not found:
            self.error(start, 'empty', 'quiz')

    def block(self, start, name, arg, body):
        kind = KINDS.get(plain(name))
        if kind is None:
            self.error(start, 'unknown', name)
        elif kind == 'quiz':
            self.quiz(start, body)
        elif kind == 'rows' and not any(re.match(r'^\s*[-*]\s+\S', b) for b in body):
            self.error(start, 'empty', name)
        elif kind == 'sections' and not any(re.match(r'^\s*#{2,3}\s+\S', b) for b in body):
            self.error(start, 'empty', name)
        elif kind == 'media':
            if not arg:
                self.error(start, 'empty', name)
            else:
                words = arg.split()
                # Chemin, puis options eventuelles (droite 1/3).
                for k in range(len(words), 0, -1):
                    if FILE_REF.search(' '.join(words[:k])):
                        self.ref(start, ' '.join(words[:k]))
                        break
        elif kind == 'compare':
            found = {}
            for n, b in enumerate(body, start + 1):
                m = re.match(r'^\s*(avant|apr[eè]s)\s*:\s*(\S.*?)\s*$', b, re.I)
                if m:
                    found[plain(m.group(1))] = True
                    self.ref(n, m.group(2))
            if len(found) < 2:
                self.error(start, 'empty', name)
        for n, b in enumerate(body, start + 1):
            self.inline_refs(n, b)

    def run(self):
        i, fence = 0, False
        titled = False
        while i < len(self.lines):
            s = self.lines[i].strip()
            if s.startswith('```'):
                fence = not fence
            elif not fence:
                m = re.match(r'^:::\s*([^\W\d][\w-]*)\s*(.*)$', s)
                if m:
                    start, body = i + 1, []
                    i += 1
                    while i < len(self.lines) and not re.match(r'^:::\s*$', self.lines[i].strip()):
                        inner = re.match(r'^:::\s*([^\W\d][\w-]*)', self.lines[i].strip())
                        if inner:
                            self.error(i + 1, 'nested', inner.group(1))
                        body.append(self.lines[i])
                        i += 1
                    if i >= len(self.lines):
                        self.error(start, 'unclosed', m.group(1))
                    self.block(start, m.group(1), m.group(2).strip(), body)
                else:
                    titled = titled or bool(re.match(r'^#\s+\S', s))
                    self.inline_refs(i + 1, s)
            i += 1
        if not titled:
            self.error(1, 'title')
        return not self.errors


def main():
    p = argparse.ArgumentParser(description='DGT Studio Creator')
    p.add_argument('module')
    p.add_argument('--zip', metavar='FICHIER')
    p.add_argument('--en', action='store_true', help='messages in English')
    a = p.parse_args()
    c = Checker(a.module, 1 if a.en else 0)
    if not c.run():
        print('\n'.join(c.errors))
        return 1
    print(c.t('ok', c.questions, len(c.media)))
    if a.zip:
        with zipfile.ZipFile(a.zip, 'w', zipfile.ZIP_DEFLATED) as z:
            z.write(a.module, 'module.md')
            for name, full in sorted(c.media.items()):
                z.write(full, name.replace(os.sep, '/'))
        print(c.t('zip', a.zip))
    return 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
