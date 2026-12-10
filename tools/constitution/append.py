"""Appends the Burmese text of the Constitution of the Republic of the Union of Myanmar (2008), as enacted and as
amended in 2015 and 2020, to myanmar-law (append-only: new commits on top of main; nothing is rewritten), and
brings the English text in constitution/ up to the same amendments.

    python -X utf8 tools/constitution/append.py --repo DIR [--src DIR] [--dry-run] [--verify]

1. Fetches into --src (or reads from there) the official Burmese and English edition of the Constitution printed by
   the Printing and Publishing Enterprise, Ministry of Information, in September 2008, as published by the
   Pyidaungsu Hluttaw (data.pyidaungsu.hluttaw.mm/uploads/pdf/constitution-2008.pdf), and checks its sha256.
2. Reads its Burmese pages (even pages 8-424) with the small PDF reader below (standard library only: Flate,
   text operators, font widths). The Burmese text is set in the Win fonts (WinResearcher, WinKalaw), whose byte
   codes are the Win Innwa key codes, not Unicode; they are converted to Unicode Myanmar in storage order (UTN #11)
   by a fixed table: a deterministic conversion, no OCR. Headings are printed five times over (a bold effect) and
   are read once.
3. Splits the text into the preamble (နိဒါန်း), sections 1-457 (ပုဒ်မ) and Schedules 1-5 (ဇယား), one Markdown file
   each in constitution/my/, named like the English files beside them (preamble.md, section-NNN.md, schedule-N.md).
   A section starts at its number, a paragraph at a sub-section marker such as (က) or (၁); the printed line breaks
   are joined (with a space only after ။ and ၊); chapter and section headings are left out, as in the English files.
4. Commits, oldest first:
   - the text as enacted, in force from 31 January 2011, the day the Pyidaungsu Hluttaw first met (section 441);
   - Pyidaungsu Hluttaw Law No. 45/2015 of 22 July 2015 (section 436(b)), which added items to Schedule 2 and
     Schedule 5; its words are taken from the Burmese text of that law already in this repository
     (acts/2015/045-.../my/), and the English items from the Comparative Constitutions Project's text of the
     Constitution with amendments through 2015 (constituteproject.org);
   - Pyidaungsu Hluttaw Law No. 3/2020 of 26 March 2020 (section 436(b)), which replaced section 262(a)(1) and
     section 344; Burmese from acts/2020/003-.../my/, English of 262(a)(i) from International IDEA's translation of
     the proposal the Hluttaw approved (section 344's English is unchanged: the law changed only the Burmese word for
     "disabled");
   then constitution/my/README.md and this script in a commit by Lexifina. Each amending commit is authored by the
   law at an address that cannot exist and dated 12:00 Asia/Yangon on the day it took effect, with In-force,
   Source and Kind trailers. The committer is Lexifina, dated now and never before the current head.
   --dry-run writes the files and makes no commit.
5. --verify reads the files back: 457 sections, 5 schedules and the preamble, numbered without gaps; the joined
   text equals the text read from the PDF (whitespace aside); and, as an independent check, each section of the
   2020 text is compared with the Government's consolidated Burmese text as carried by WIPO Lex (record 20215,
   "[ ပြင်ဆင် : 22.07.2015, 26.03.2020 ]"), printing how many sections are identical (whitespace aside).

Nothing of the 2008 print is corrected: a stray asat (ဆို်င်ရာ, Schedule 1 item 10(င)) and the printed punctuation
stand as printed. One code the print overstrikes on ၍ in section 295(a)(1) (a medial ha with nothing to sit on) is
dropped. Section 229(a)(5)'s two-line entry, whose "- အဖွဲ့ဝင်များ" is printed beside both lines, and the stacked
alternatives of Schedule 4's oath are read in their logical order.
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import urllib.request
import zlib
from pathlib import Path

PDF_URL = 'https://data.pyidaungsu.hluttaw.mm/uploads/pdf/constitution-2008.pdf'
PDF_SHA = 'ba80d283d37a4ec0b999606a3dc8a5047a53846e5b82cdd36c39bfadbce6bc89'
CCP_URL = 'https://www.constituteproject.org/service/html?cons_id=Myanmar_2015&lang=en'
CCP_PAGE = 'https://www.constituteproject.org/constitution/Myanmar_2015'
CCP_SHA = 'd254c29ee9ad3d12f9af6fb9922f62190d692006267f95f748b8de21afbea018'
IDEA_URL = ('https://constitutionnet.org/sites/default/files/2020-03/Myanmar%202008%20Constitution%20Amendment'
            '%20Proposals%20and%20Voting%20Results%20of%20Union%20Parliament_436%20B_Eng.pdf')
IDEA_SHA = '73a55541ee4acf99e1a33f594e3ba11692d51057aee503ba4982096351c73a18'
WIPO_URL = 'https://www.wipo.int/wipolex/en/legislation/details/20215'
LAW_2015 = 'https://pyidaungsu.hluttaw.mm/law-details/laws/338'
LAW_2020 = 'https://pyidaungsu.hluttaw.mm/law-details/laws/21'
COMMITTER = ('Lexifina', 'myanmar-law@lexifina.com')
BURMESE_PAGES = range(8, 425, 2)
OUT = 'constitution/my'
# English of the new section 262(a)(i): International IDEA, "Myanmar 2008 Constitution Amendment Proposals and
# Voting Results of Union Parliament (For 436 (b))", March 2020, the proposal carried by 591 votes (>75%).
EN_262_A_I = '(i) select suitable persons who have prescribed qualifications under sub-section (a) of section 261;'

# --------------------------------------------------------------------------------------------- PDF reader
WS = b' \t\r\n\f\x00'
DELIM = b'()<>[]{}/%'


class Ref:
    __slots__ = ('n',)

    def __init__(self, n):
        self.n = n


class Name(str):
    pass


class Op(str):
    pass


ESC = {b'n': b'\n', b'r': b'\r', b't': b'\t', b'b': b'\b', b'f': b'\f', b'(': b'(', b')': b')', b'\\': b'\\'}


def tokens(data, pos=0, end=None):
    end = len(data) if end is None else end
    i = pos
    while i < end:
        c = data[i:i + 1]
        if c in WS:
            i += 1
        elif c == b'%':
            while i < end and data[i:i + 1] not in b'\r\n':
                i += 1
        elif c == b'(':
            depth, j, out = 1, i + 1, bytearray()
            while depth:
                ch = data[j:j + 1]
                if ch == b'\\':
                    nx = data[j + 1:j + 2]
                    if nx in ESC:
                        out += ESC[nx]; j += 2
                    elif nx.isdigit():
                        k = j + 1
                        while k < j + 4 and data[k:k + 1].isdigit() and data[k:k + 1] < b'8':
                            k += 1
                        out.append(int(data[j + 1:k], 8) & 255); j = k
                    else:
                        j += 2
                    continue
                if ch == b'(':
                    depth += 1
                elif ch == b')':
                    depth -= 1
                    if not depth:
                        break
                out += ch; j += 1
            yield bytes(out); i = j + 1
        elif data[i:i + 2] in (b'<<', b'>>'):
            yield Op(data[i:i + 2].decode()); i += 2
        elif c == b'<':
            j = data.index(b'>', i)
            h = re.sub(rb'\s', b'', data[i + 1:j])
            yield bytes.fromhex((h + b'0' * (len(h) % 2)).decode()); i = j + 1
        elif c in b'[]{}':
            yield Op(c.decode()); i += 1
        elif c == b'/':
            j = i + 1
            while j < end and data[j:j + 1] not in WS and data[j:j + 1] not in DELIM:
                j += 1
            yield Name(re.sub(r'#([0-9a-fA-F]{2})', lambda m: chr(int(m.group(1), 16)), data[i + 1:j].decode('latin-1')))
            i = j
        else:
            j = i
            while j < end and data[j:j + 1] not in WS and data[j:j + 1] not in DELIM:
                j += 1
            w = data[i:j].decode('latin-1'); i = j
            if re.fullmatch(r'[+-]?(\d+\.?\d*|\.\d+)', w):
                yield float(w) if '.' in w else int(w)
            else:
                yield Op(w)


def parse_objects(it):
    stack = [[]]
    for t in it:
        if isinstance(t, Op):
            if t in ('[', '<<'):
                stack.append([t]); continue
            if t in (']', '>>'):
                items = stack.pop(); kind = items.pop(0)
                stack[-1].append(items if kind == '[' else {items[k]: items[k + 1] for k in range(0, len(items) - 1, 2)})
                continue
            if t == 'R':
                cur = stack[-1]; cur.pop(); n = cur.pop(); cur.append(Ref(n)); continue
            if t in ('true', 'false', 'null'):
                stack[-1].append({'true': True, 'false': False, 'null': None}[t]); continue
        stack[-1].append(t)
    return stack[0]


def content_tokens(data):
    """Content-stream tokens, with arrays (TJ operands) assembled."""
    stack = []
    for t in tokens(data):
        if isinstance(t, Op) and t == '[':
            stack.append([]); continue
        if isinstance(t, Op) and t == ']':
            arr = stack.pop()
            if stack:
                stack[-1].append(arr)
            else:
                yield arr
            continue
        if stack:
            stack[-1].append(t)
        else:
            yield t


def mul(a, b):
    return [a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3], a[2] * b[0] + a[3] * b[2],
            a[2] * b[1] + a[3] * b[3], a[4] * b[0] + a[5] * b[2] + b[4], a[4] * b[1] + a[5] * b[3] + b[5]]


class Pdf:
    def __init__(self, data):
        self.objs = {}
        for m in re.finditer(rb'(?<![0-9])(\d+)\s+(\d+)\s+obj\b', data):
            body = data[m.end():data.find(b'endobj', m.end())]
            s = re.search(rb'stream\r?\n', body)
            if s and b'endstream' in body:
                self.objs[int(m.group(1))] = (parse_objects(tokens(body[:s.start()]))[0],
                                              body[s.end():body.rfind(b'endstream')])
            else:
                vals = parse_objects(tokens(body))
                self.objs[int(m.group(1))] = (vals[0] if vals else None, None)
        for n, (head, raw) in list(self.objs.items()):
            if isinstance(head, dict) and head.get('Type') == 'ObjStm':
                d = self.stream(n); first = head['First']
                nums = parse_objects(tokens(d[:first]))
                for k in range(0, len(nums), 2):
                    nxt = nums[k + 3] if k + 3 < len(nums) else len(d) - first
                    vals = parse_objects(tokens(d, first + nums[k + 1], first + nxt))
                    self.objs.setdefault(nums[k], (vals[0] if vals else None, None))
        root = int(re.findall(rb'/Root\s+(\d+)\s+\d+\s+R', data)[-1])
        self.pages = []
        self._walk(self.get(self.get(Ref(root))['Pages']), {})

    def get(self, v):
        while isinstance(v, Ref):
            v = self.objs.get(v.n, (None, None))[0]
        return v

    def stream(self, n):
        head, raw = self.objs[n]
        length = self.get(head.get('Length'))
        if isinstance(length, int) and length <= len(raw):
            raw = raw[:length]
        flt = self.get(head.get('Filter'))
        for f in (flt if isinstance(flt, list) else [flt] if flt else []):
            if f != 'FlateDecode':
                raise ValueError(f'unsupported filter {f}')
            raw = zlib.decompressobj().decompress(raw)
        return raw

    def _walk(self, node, inherited):
        inh = dict(inherited)
        if 'Resources' in node:
            inh['Resources'] = node['Resources']
        if node.get('Type') == 'Pages':
            for kid in self.get(node['Kids']):
                self._walk(self.get(kid), inh)
        else:
            page = dict(inh); page.update(node); self.pages.append(page)

    def runs(self, pno):
        """Page pno (1-based) as text runs (x, y, font, text), one per show operator, in stream order.
        Simple fonts without a ToUnicode map are read as cp1252 bytes, which for the Win fonts are the
        Win Innwa key codes."""
        page = self.pages[pno - 1]
        fonts = {}
        for name, ref in (self.get(self.get(page.get('Resources') or {}).get('Font')) or {}).items():
            f = self.get(ref)
            fonts[name] = (re.sub(r'^[A-Z]{6}\+', '', str(f.get('BaseFont', ''))),
                           self.get(f.get('FirstChar')) or 0, self.get(f.get('Widths')) or [])
        cont = page['Contents']
        refs = self.get(cont) if isinstance(self.get(cont), list) else [cont]
        data = b'\n'.join(self.stream(r.n) for r in refs)
        out = []; font = None; tm = [1, 0, 0, 1, 0, 0]; tlm = list(tm); tl = 0; ctm = [1, 0, 0, 1, 0, 0]
        stack = []; args = []; fs = 1; tc = 0; tw = 0; tz = 100

        def show(parts):
            nonlocal tm
            m = mul(tm, ctm)
            name, first, widths = fonts.get(font, ('', 0, []))
            s = ''; adv = 0
            for p in parts:
                if isinstance(p, bytes):
                    s += p.decode('cp1252', 'replace')
                    for c in p:
                        w = widths[c - first] if 0 <= c - first < len(widths) else 0
                        adv += (self.get(w) / 1000 * fs + tc + (tw if c == 32 else 0)) * tz / 100
                else:
                    adv -= p / 1000 * fs * tz / 100
                    if p <= -450:
                        s += '\t'
            tm = mul([1, 0, 0, 1, adv, 0], tm)
            if s:
                out.append((round(m[4], 1), round(m[5], 1), round(mul(tm, ctm)[4], 1), name, round(fs * m[0], 1), s))

        def newline():
            nonlocal tlm, tm
            tlm = mul([1, 0, 0, 1, 0, -tl], tlm); tm = list(tlm)

        for t in content_tokens(data):
            if not isinstance(t, Op):
                args.append(t); continue
            if t == 'q': stack.append(list(ctm))
            elif t == 'Q': ctm = stack.pop() if stack else ctm
            elif t == 'cm': ctm = mul(args[-6:], ctm)
            elif t == 'BT': tm = [1, 0, 0, 1, 0, 0]; tlm = list(tm)
            elif t == 'Tf': font, fs = args[-2], args[-1]
            elif t == 'Tc': tc = args[-1]
            elif t == 'Tw': tw = args[-1]
            elif t == 'Tz': tz = args[-1]
            elif t == 'TL': tl = args[-1]
            elif t == 'Tm': tm = list(args[-6:]); tlm = list(tm)
            elif t in ('Td', 'TD'):
                if t == 'TD': tl = -args[-1]
                tlm = mul([1, 0, 0, 1, args[-2], args[-1]], tlm); tm = list(tlm)
            elif t == 'T*': newline()
            elif t == 'Tj': show([args[-1]])
            elif t == "'": newline(); show([args[-1]])
            elif t == '"': tw, tc = args[-3], args[-2]; newline(); show([args[-1]])
            elif t == 'TJ': show(args[-1])
            args = []
        return out


# --------------------------------------------------------------------------------------------- Win Innwa

CONS = {'u': 'က', 'c': 'ခ', '*': 'ဂ', 'C': 'ဃ', 'i': 'င', 'p': 'စ', 'q': 'ဆ', 'Z': 'ဇ', 'n': 'ည', 'ñ': 'ည',
        '#': 'ဋ', 'X': 'ဌ', '!': 'ဍ', '¡': 'ဎ', 'P': 'ဏ', 'w': 'တ', 'x': 'ထ', "'": 'ဒ', '"': 'ဓ', 'e': 'န',
        'E': 'န', 'y': 'ပ', 'z': 'ဖ', 'A': 'ဗ', 'b': 'ဘ', 'r': 'မ', ',': 'ယ', '&': 'ရ', '½': 'ရ', 'v': 'လ',
        'o': 'သ', '[': 'ဟ', 'V': 'ဠ', 't': 'အ', 'ó': 'ဿ', '@': 'ဏ္ဍ', '|': 'ဋ္ဌ', 'Ó': 'ဉာ',
        '{': 'ဧ', 'þ': 'ဤ', '¤': '၎'}
STACK = {'ú': '္က', '©': '္ခ', '¾': '္ဂ', 'ö': '္စ', 'ä': '္ဆ', 'Æ': '္ဇ', 'å': '္တ', 'Å': '္တ', '¬': '္ထ',
         '´': '္ဒ', '¨': '္ဓ', 'é': '္န', 'Ü': '္ပ', 'Ç': '္ဘ', '®': '္မ'}
MEDIAL = {'s': 'ျ', 'ß': 'ျ', 'Q': 'ျှ', 'R': 'ျွ', 'W': 'ျွှ', 'G': 'ွ', 'T': 'ွှ', 'S': 'ှ', '§': 'ှ'}
RA = {'j': 'ြ', 'B': 'ြ', 'M': 'ြ', 'N': 'ြ', '`': 'ြ', '~': 'ြ', '>': 'ြွ', '<': 'ြွ'}
MARK = {'d': 'ိ', 'D': 'ီ', 'k': 'ု', 'K': 'ု', 'l': 'ူ', 'L': 'ူ', 'm': 'ာ', 'g': 'ါ', ':': 'ါ်', 'J': 'ဲ',
        'H': 'ံ', 'I': 'ှု', 'Y': '့', 'h': '့', 'U': '့', 'f': '်', ';': 'း'}
PUNCT = {'/': '။', '?': '၊', 'ü': '၌', 'í': '၍', '\\': '၏'}
DIGIT = dict(zip('0123456789', '၀၁၂၃၄၅၆၇၈၉'))
KINZI = 'F'
# Unicode storage order of what follows the base consonant (UTN #11)
ORDER = {c: i for i, c in enumerate('္ျြွှေိီဲုူါာံ့်း')}


def convert(raw):
    """One run of Win Innwa text to Unicode in storage order. Raises KeyError on an unmapped code."""
    raw = raw.replace(']]', '“').replace('}}', '”')
    out = []
    i, n = 0, len(raw)
    pend = ''          # ေ and ြ typed before their consonant
    while i < n:
        ch = raw[i]
        if ch == 'a' or ch in RA:
            pend += 'ေ' if ch == 'a' else RA[ch]
            i += 1
            continue
        if ch in CONS or ch == 'O' or ch == '0' and not _digit_zero(raw, i):
            if ch == 'p' and i + 1 < n and raw[i + 1] == 's':
                base = 'ဈ'; i += 2
            elif ch == 'O':
                base = 'ဉ' if raw[i + 1:i + 2] == 'f' else 'ဥ'; i += 1
            else:
                base = 'ဝ' if ch == '0' else CONS[ch]; i += 1
            marks, kinzi = pend, False
            pend = ''
            while i < n and (raw[i] in STACK or raw[i] in MEDIAL or raw[i] in MARK or raw[i] == KINZI):
                c = raw[i]
                if c == KINZI:
                    kinzi = True
                else:
                    marks += (STACK.get(c) or MEDIAL.get(c) or MARK[c])
                i += 1
            out.append(('င်္' if kinzi else '') + base + _order(marks))
            continue
        if pend:
            raise KeyError(f'vowel sign e or medial ra before {ch!r} in {raw!r}')
        if ch in PUNCT:
            out.append(PUNCT[ch])
        elif ch in DIGIT:
            out.append(DIGIT[ch])
        elif ch in ' \t()-–—“”':
            out.append(ch)
        elif ch in MARK or ch in MEDIAL or ch in STACK:
            raise KeyError(f'mark {ch!r} with no consonant in {raw!r}')
        else:
            raise KeyError(f'unmapped {ch!r} in {raw!r}')
        i += 1
    if pend:
        raise KeyError(f'dangling {pend!r} in {raw!r}')
    s = ''.join(out)
    s = s.replace('ဦ', 'ဦ')
    s = s.replace('နု်ပ်', 'န်ုပ်')      # ကျွန်ုပ်: asat before u (UTN #11)
    return s


def _digit_zero(raw, i):
    # a 0 is the digit zero inside a run of digits with another digit in it, otherwise the letter wa
    a = b = i
    while a > 0 and raw[a - 1] in '0123456789':
        a -= 1
    while b + 1 < len(raw) and raw[b + 1] in '0123456789':
        b += 1
    return any(c in '123456789' for c in raw[a:b + 1])


def _order(marks):
    # stacked consonants keep their place right after the base; everything else is sorted
    parts = re.findall('္.|.', marks)
    stacks = [p for p in parts if p.startswith('္')]
    rest = sorted((p for p in parts if not p.startswith('္')), key=lambda c: ORDER[c])
    seen = []
    for c in rest:
        if c in seen and c != 'ှ':
            continue                          # a mark typed twice (font overstrike)
        seen.append(c)
    return ''.join(stacks) + ''.join(seen)


# --------------------------------------------------------------------------------------------- page lines
RAW_FIXES = {'pyfvsOf;íS ay:': 'pyfvsOf;í ay:'}      # s. 295(a)(1): a medial ha overstruck on ၍


def page_lines(pdf, pno):
    """The Win-font lines of page pno, top to bottom: {page, x, xe, y, bold, raw, text}. Copies of a run printed
    over themselves (the bold effect) are read once; a line is bold if all its runs were printed over."""
    kept = []
    for x, y, xe, font, size, t in pdf.runs(pno):
        if not font.startswith('Win'):
            continue
        for k in kept:
            if k['t'] == t and abs(k['x'] - x) < 2 and abs(k['y'] - y) < 2:
                k['bold'] += 1
                break
        else:
            kept.append({'x': x, 'y': y, 'xe': xe, 't': t, 'bold': 0})
    kept.sort(key=lambda k: (-k['y'], k['x']))
    lines = []
    for k in kept:
        if lines and abs(lines[-1][0]['y'] - k['y']) < 3:
            lines[-1].append(k)
        else:
            lines.append([k])
    out = []
    for L in lines:
        L.sort(key=lambda k: k['x'])
        raw = L[0]['t']
        for a, b in zip(L, L[1:]):
            gap = b['x'] - a['xe']
            raw += ('\t' if gap > 8 else ' ' if gap > 1.5 else '') + b['t']
        for bad, good in RAW_FIXES.items():
            raw = raw.replace(bad, good)
        out.append({'page': pno, 'x': L[0]['x'], 'xe': L[-1]['xe'], 'y': L[0]['y'],
                    'bold': all(k['bold'] for k in L), 'raw': raw, 'text': convert(raw)})
    return out


# --------------------------------------------------------------------------------------------- structure
D = '၀၁၂၃၄၅၆၇၈၉'
SEC = re.compile(rf'^([{D}]+)။(?:\t|\s+)\s*(.*)$')
ITEM = re.compile(r'^(\([^()\t]{1,6}\))\t\s*(.*)$')


def num(s):
    return int(''.join(str(D.index(c)) for c in s))


def my_num(n):
    return ''.join(D[int(c)] for c in str(n))


def join(a, b):
    a = a.rstrip(); b = b.lstrip()
    if not a:
        return b
    return a + (' ' if a[-1] in '။၊' else '') + b


def tidy(s):
    return re.sub(r'[ \t]+', ' ', s).strip()


def parse(lines):
    """(preamble paragraphs, {section: paragraphs}, {schedule: lines}, indices of the lines left out: the pages
    before the preamble, headings and page numbers)."""
    pre, secs, scheds = [], {}, {}
    state = 'start'; cur = None; block = []; expect = 1; sch = None
    dropped = set(); col = {}

    def flush_block(as_heading):
        nonlocal block
        if block and as_heading:
            ends = [i for i, L in enumerate(block) if L['text'].rstrip()[-1:] == '။' and not L['bold']]
            if ends:                                     # body text ending before the heading
                head = block[ends[-1] + 1:]; block = block[:ends[-1] + 1]
                flush_block(False); block = head
        if block and not as_heading:
            for L in block:
                t = L['text']
                if (L['x'] >= 130 and col.get('x', 999) < 130) or not cur[-1]:
                    cur.append(t)
                else:
                    cur[-1] = join(cur[-1], t)
        elif block:
            dropped.update(L['i'] for L in block)
        block = []

    for i, L in enumerate(lines):
        t = L['text'].rstrip()
        L = dict(L, text=t, i=i)
        if not t.strip() or re.fullmatch(rf'[{D}\s]+', t):
            dropped.add(i)                               # page numbers
            continue
        if state == 'start':
            dropped.add(i)
            if t.strip() == 'နိဒါန်း':
                state = 'pre'
            continue
        if state == 'pre':
            if t.startswith('အခန်း'):
                state = 'sec'; dropped.add(i); continue
            if not pre or t.startswith('-\t') or (L['x'] > 120 and pre[-1].rstrip()[-1:] in '။-'):
                pre.append(t.strip())
            else:
                pre[-1] = join(pre[-1], t)
            continue
        if state == 'sec':
            m = SEC.match(t)
            if m and num(m.group(1)) == expect:
                flush_block(True)
                cur = secs.setdefault(expect, []); expect += 1; col.clear()
                cur.append(m.group(2))
                continue
            if t.startswith('ဇယား') and L['bold']:
                flush_block(True)
                state = 'sch'
            elif L['bold']:
                block.append(L); continue                # chapter headings and bold subheadings
            elif ITEM.match(t):
                flush_block(False)
                cur.append(t); col['x'] = 999
                continue
            elif block or (cur and cur[-1].rstrip().endswith('။') and (
                    L['x'] < 130 or L['x'] > 140 and abs(L['x'] + L['xe'] - 595) < 12)):
                block.append(L); continue                # a heading, unless body text follows it
            elif cur and cur[-1].rstrip().endswith('။') and L['x'] >= 130 and col.get('x', 999) < 130:
                cur.append(t); continue
            else:
                cur[-1] = join(cur[-1], t) if cur[-1] else t
                col['x'] = L['x']
                continue
        if state == 'sch':
            m = re.match(rf'^ဇယား\s*([{D}]+)', t)
            if m and L['bold']:
                if sch is None or num(m.group(1)) == sch + 1:
                    sch = num(m.group(1)); cur = scheds.setdefault(sch, []); cur.append('')
                dropped.add(i)
                continue
            if SEC.match(t) or ITEM.match(t):
                cur.append(t)
            elif L['bold'] and len(cur) == 1:
                cur[0] = (cur[0] + ' ' + t.strip()).strip()   # title, then (ပုဒ်မ ... ကို ရည်ညွှန်းသည်)
            elif len(cur) == 1:
                cur.append(t)
            else:
                cur[-1] = join(cur[-1], t)
    flush_block(True)
    return ([tidy(p) for p in pre], {k: [tidy(p) for p in v] for k, v in secs.items()},
            {k: [tidy(p) for p in v] for k, v in scheds.items()}, dropped)


def replace_once(s, old, new, what):
    if s.count(old) != 1:
        raise SystemExit(f'{what}: expected the printed text once, found {s.count(old)}')
    return s.replace(old, new)


def layout_fixes(secs, scheds):
    """Two printed layouts read in their logical order (see the docstring)."""
    s = secs[229]
    i = [k for k, p in enumerate(s) if p.startswith('(၅) ')]
    assert len(i) == 1
    s[i[0]] = replace_once(s[i[0]], '(၅) တိုင်းဒေသကြီးဝန်ကြီးချုပ်များနှင့် - အဖွဲ့ဝင်များပြည်နယ်ဝန်ကြီးချုပ်များ',
                           '(၅) တိုင်းဒေသကြီးဝန်ကြီးချုပ်များနှင့် ပြည်နယ်ဝန်ကြီးချုပ်များ - အဖွဲ့ဝင်များ', 's. 229')
    four = scheds[4]
    assert len(four) == 2, four
    body = replace_once(four[1], 'ပြည်သူ့လွှတ်တော်၊ ကျွန်ုပ် ———---——— သည် အမျိုးသားလွှတ်တော်၊ ကိုယ်စားလှယ်အဖြစ်'
                                 'တိုင်းဒေသကြီး သို့မဟုတ် ပြည်နယ်လွှတ်တော်ရွေးချယ်ခံရပြီး',
                        'ကျွန်ုပ် ———---——— သည် ပြည်သူ့လွှတ်တော်၊ အမျိုးသားလွှတ်တော်၊ တိုင်းဒေသကြီး သို့မဟုတ် '
                        'ပြည်နယ်လွှတ်တော် ကိုယ်စားလှယ်အဖြစ် ရွေးချယ်ခံရပြီး', 'Schedule 4')
    body = replace_once(body, 'ကတိသစ္စာပြုပါသည်။ ကျမ်းသစ္စာဆိုပါသည်။', 'ကတိသစ္စာပြုပါသည်။\nကျမ်းသစ္စာဆိုပါသည်။',
                        'Schedule 4')
    scheds[4] = [four[0]] + body.split('\n')


def read_2008(pdf_path):
    pdf = Pdf(Path(pdf_path).read_bytes())
    lines = [L for p in BURMESE_PAGES for L in page_lines(pdf, p)]
    pre, secs, scheds, dropped = parse(lines)
    if len(secs) != 457 or sorted(secs) != list(range(1, 458)) or sorted(scheds) != [1, 2, 3, 4, 5] or not pre:
        raise SystemExit(f'structure: {len(secs)} sections, schedules {sorted(scheds)}')
    as_read = render(pre, secs, scheds)
    layout_fixes(secs, scheds)
    return lines, dropped, as_read, render(pre, secs, scheds)


# --------------------------------------------------------------------------------------------- files
def render(pre, secs, scheds):
    f = {f'{OUT}/preamble.md': '# နိဒါန်း\n' + '\n'.join(pre) + '\n'}
    for n, paras in secs.items():
        f[f'{OUT}/section-{n:03d}.md'] = f'# ပုဒ်မ {my_num(n)}\n' + '\n'.join(paras) + '\n'
    for n, paras in scheds.items():
        f[f'{OUT}/schedule-{n}.md'] = f'# ဇယား {my_num(n)}\n' + '\n'.join(paras) + '\n'
    return f


def quoted(text):
    """The quoted passages of an amending provision, as lists of items (a new item starts a line with (X) or N။)."""
    out = []
    for q in re.findall(r'“(.*?)”', text, re.S):
        items = []
        for line in q.split('\n'):
            line = line.strip()
            if not line:
                continue
            if not items or re.match(rf'^\([က-အ]{{1,2}}\)|^[{D}]+။', line):
                items.append(line)
            else:
                items[-1] = join(items[-1], line)
        out.append([tidy(re.sub(r'^(\([က-အ]{1,2}\)|[' + D + r']+။)\s*', r'\1 ', i)) for i in items])
    return out


def act_file(repo, pattern, name):
    hits = sorted(Path(repo).glob(pattern))
    if len(hits) != 1:
        raise SystemExit(f'{pattern}: {len(hits)} matches')
    return git(repo, 'show', f'HEAD:{(hits[0] / name).relative_to(repo).as_posix()}')


def insert_after(lines, head_re, last_marker, new, what):
    """Insert new lines after item last_marker of the numbered heading matching head_re."""
    h = [i for i, L in enumerate(lines) if re.match(head_re, L)]
    if len(h) != 1:
        raise SystemExit(f'{what}: heading {head_re} found {len(h)} times')
    i = h[0] + 1
    while i < len(lines) and not re.match(rf'^[{D}0-9]+[။.] ', lines[i]):
        i += 1
    if not lines[i - 1].startswith(last_marker + ' '):
        raise SystemExit(f'{what}: expected the last item {last_marker}, found {lines[i - 1][:12]!r}')
    return lines[:i] + new + lines[i:]


SCH2_SECTORS = ['ဘဏ္ဍာရေးနှင့်စီမံကိန်းကဏ္ဍ', 'စီးပွားရေးကဏ္ဍ', 'စိုက်ပျိုးရေးနှင့်မွေးမြူရေးကဏ္ဍ',
                'စွမ်းအင်၊ လျှပ်စစ်၊ သတ္တုနှင့် သစ်တောကဏ္ဍ', 'စက်မှုလက်မှုကဏ္ဍ',
                'ပို့ဆောင်ရေး၊ ဆက်သွယ်ရေးနှင့် ဆောက်လုပ်ရေးကဏ္ဍ', 'လူမှုရေးကဏ္ဍ', 'စီမံခန့်ခွဲရေးကဏ္ဍ']
SCH2_AFTER = ['(ဋ)', '(ဂ)', '(ဆ)', '(င)', '(ခ)', '(ဂ)', '(ဆ)', '(ဂ)']
LETTERS_MY = 'က ခ ဂ ဃ င စ ဆ ဇ ဈ ည ဋ ဌ ဍ ဎ ဏ တ ထ ဒ'.split()


def amend_2015_my(files, repo):
    s2 = act_file(repo, 'acts/2015/045-*/my', 'section-002.md')
    s3 = act_file(repo, 'acts/2015/045-*/my', 'section-003.md')
    q2, q3 = quoted(s2), quoted(s3)
    if len(q2) != 8 or len(q3) != 1:
        raise SystemExit(f'Law 45/2015: {len(q2)} + {len(q3)} quoted passages')
    sch = files[f'{OUT}/schedule-2.md'].rstrip('\n').split('\n')
    for k, (items, after) in enumerate(zip(q2, SCH2_AFTER)):
        first = LETTERS_MY.index(after[1:-1]) + 1
        want = [f'({LETTERS_MY[first + j]})' for j in range(len(items))]
        if [i.split(' ')[0] for i in items] != want:
            raise SystemExit(f'Law 45/2015 s. 2: item letters {[i.split(" ")[0] for i in items]} != {want}')
        sch = insert_after(sch, rf'^{my_num(k + 1)}။ ', after, items, f'Schedule 2 item {k + 1}')
    files[f'{OUT}/schedule-2.md'] = '\n'.join(sch) + '\n'
    sch = files[f'{OUT}/schedule-5.md'].rstrip('\n').split('\n')
    if not sch[-1].startswith('၁၉။ ') or [i.split('။')[0] for i in q3[0]] != [my_num(n) for n in range(20, 40)]:
        raise SystemExit('Law 45/2015 s. 3: Schedule 5 items 20-39 do not follow item 19')
    files[f'{OUT}/schedule-5.md'] = '\n'.join(sch + q3[0]) + '\n'


def amend_2020_my(files, repo):
    s2 = act_file(repo, 'acts/2020/003-*/my', 'section-002.md')
    s3 = act_file(repo, 'acts/2020/003-*/my', 'section-003.md')
    (new1,), = quoted(s2)
    (new344,), = quoted(s3)
    if not new1.startswith('(၁) ') or not new344.startswith('၃၄၄။ '):
        raise SystemExit('Law 3/2020: unexpected quoted text')
    p = f'{OUT}/section-262.md'
    lines = files[p].rstrip('\n').split('\n')
    a = lines.index(next(L for L in lines if L.startswith('(က) ')))
    if not lines[a + 1].startswith('(၁) '):
        raise SystemExit('s. 262(a)(1) not found')
    lines[a + 1] = new1
    files[p] = '\n'.join(lines) + '\n'
    files[f'{OUT}/section-344.md'] = '# ပုဒ်မ ၃၄၄\n' + new344.split('။ ', 1)[1] + '\n'


# --------------------------------------------------------------------------------------------- English
LETTERS_EN = 'abcdefghijklmnopqrstuvwxyz'


def ccp_items(ccp_json):
    """Schedule 2 (sector -> [(label, text)]) and Schedule 5 ([(label, text)]) of the CCP text."""
    h = json.loads(ccp_json)['html']
    a = h.index('<h2>SCHEDULE 2.'); b = h.index('<h2>SCHEDULE 3.'); c = h.index('<h2>SCHEDULE 5.')
    clean = lambda s: html.unescape(re.sub(r'<[^>]+>', '', s)).strip()
    s2 = {}; sector = None
    for m in re.finditer(r"<h3>(.*?)</h3>|<li [^>]*list-style-type: '([^']+) '\">\s*<p class=\"content\">(.*?)</p>",
                         h[a:b], re.S):
        if m.group(1):
            sector = int(clean(m.group(1)).split('.')[0]); s2[sector] = []
        else:
            s2[sector].append((m.group(2), clean(m.group(3))))
    s5 = [(m.group(1), clean(m.group(2))) for m in re.finditer(
        r"<li [^>]*list-style-type: '([^']+) '\">\s*<p class=\"content\">(.*?)</p>", h[c:], re.S)]
    return s2, s5


def norm_en(s):
    # the CCP text moves the list's closing "and" to its new last item; nothing else may differ
    return re.sub(r'\s+and$', '', re.sub(r'[\s;.,:]+', ' ', s).strip().lower())


def english_base(repo):
    """The commit holding the 2008 English text: the last to touch section 1, which no amendment changed."""
    return git(repo, 'rev-list', '-1', 'HEAD', '--', 'constitution/section-001.md').strip()


def amend_2015_en(repo, ccp_json):
    s2, s5 = ccp_items(ccp_json)
    path2, path5 = 'constitution/schedule-2.md', 'constitution/schedule-5.md'
    base = english_base(repo)
    lines = git(repo, 'show', f'{base}:{path2}').rstrip('\n').split('\n')
    for sector, items in s2.items():
        h = [i for i, L in enumerate(lines) if L.startswith(f'{sector}. ')]
        i = h[0] + 1
        old = []
        while i < len(lines) and re.match(r'^\([a-z]+\) ', lines[i]):
            old.append(lines[i]); i += 1
        if len(items) <= len(old):
            raise SystemExit(f'CCP Schedule 2 sector {sector}: nothing added')
        for (lab, txt), L in zip(items, old):
            if f'({lab})' != L.split(' ')[0] or norm_en(txt) != norm_en(L.split(' ', 1)[1]):
                raise SystemExit(f'CCP Schedule 2 sector {sector}: {lab} {txt!r} differs from {L!r}')
        new = [f'({lab}) {txt}' for lab, txt in items[len(old):]]
        top = 0
        for L in old:                                    # (a), (b), ... not the (i), (ii) under an item
            top += L.startswith(f'({LETTERS_EN[top]}) ')
        if [n.split(' ')[0] for n in new] != [f'({LETTERS_EN[top + j]})' for j in range(len(new))]:
            raise SystemExit(f'CCP Schedule 2 sector {sector}: labels')
        lines = lines[:i] + new + lines[i:]
    t2 = '\n'.join(lines) + '\n'
    lines = git(repo, 'show', f'{base}:{path5}').rstrip('\n').split('\n')
    old = {int(L.split('.')[0]): L.split(' ', 1)[1] for L in lines if re.match(r'^\d+\. ', L)}
    numbered = [(int(lab), txt) for lab, txt in s5 if lab.isdigit()]     # item 5 is (a), (b) only
    if sorted(old) != list(range(1, 20)):
        raise SystemExit('English Schedule 5: items 1-19 expected')
    for n, txt in numbered:
        if n in old and norm_en(txt) != norm_en(old[n]):
            raise SystemExit(f'CCP Schedule 5: {n} {txt!r} differs from {old[n]!r}')
    new = [f'{n}. {txt}' for n, txt in numbered if n > 19]
    if [n.split('.')[0] for n in new] != [str(n) for n in range(20, 40)]:
        raise SystemExit('CCP Schedule 5: items 20-39 expected')
    t5 = '\n'.join(lines + new) + '\n'
    return {path2: t2, path5: t5}


def amend_2020_en(repo):
    path = 'constitution/section-262.md'
    lines = git(repo, 'show', f'{english_base(repo)}:{path}').rstrip('\n').split('\n')
    old = '(i) select suitable persons who have prescribed qualifications under Sub-Section (a) of Section 261, ' \
          'from among the Region or State Hluttaw representatives or from among persons who are not Hluttaw ' \
          'representatives concerned;'
    if lines[2] != old:
        raise SystemExit(f'English s. 262(a)(i): {lines[2]!r}')
    lines[2] = EN_262_A_I
    return {path: '\n'.join(lines) + '\n'}


# --------------------------------------------------------------------------------------------- sources, git
def fetch(url, path, sha):
    path = Path(path)
    if not path.exists():
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (law-repo builder)'})
        path.write_bytes(urllib.request.urlopen(req, timeout=300).read())
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if sha and got != sha:
        raise SystemExit(f'{path.name}: sha256 {got}, expected {sha}')
    return path


def git(repo, *args, env=None):
    r = subprocess.run(['git', '-c', 'core.autocrlf=false', '-c', 'core.safecrlf=false', *args], cwd=repo,
                       capture_output=True, text=True, encoding='utf-8', env=env)
    if r.returncode:
        raise SystemExit(f'git {" ".join(args)}: {r.stderr.strip()}')
    return r.stdout


def write(repo, files):
    for rel, text in files.items():
        p = Path(repo) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8', newline='\n')


def commit(repo, files, author, adate, message):
    write(repo, files)
    git(repo, 'add', '--sparse', '--', *files)
    if not git(repo, 'diff', '--cached', '--name-only').strip():
        raise SystemExit('nothing to commit')
    head = int(git(repo, 'log', '-1', '--format=%ct').strip())
    now = max(int(dt.datetime.now(dt.timezone.utc).timestamp()), head)
    env = dict(os.environ, GIT_AUTHOR_NAME=author[0], GIT_AUTHOR_EMAIL=author[1], GIT_AUTHOR_DATE=adate or f'{now} +0000',
               GIT_COMMITTER_NAME=COMMITTER[0], GIT_COMMITTER_EMAIL=COMMITTER[1],
               GIT_COMMITTER_DATE=f'{now} +0000')
    r = subprocess.run(['git', '-c', 'core.autocrlf=false', '-c', f'user.name={COMMITTER[0]}', '-c',
                        f'user.email={COMMITTER[1]}', 'commit', '-q', '-F', '-'], cwd=repo, input=message,
                       capture_output=True, text=True, encoding='utf-8', env=env)
    if r.returncode:
        raise SystemExit(f'git commit: {r.stderr.strip()}')
    return git(repo, 'rev-parse', 'HEAD').strip()


def yangon_noon(day):
    return f'{day}T12:00:00+06:30'


# --------------------------------------------------------------------------------------------- checks
def flat(t):
    return re.sub(r'[\s​]+', '', t).replace('့်', '့်').replace('–', '-').replace('—', '-')


def check_text(lines, dropped, as_read):
    """The files as read (before the two layout fixes), joined in order, hold exactly the text of the PDF's
    Burmese lines, less the pages before the preamble, the headings and the page numbers."""
    pdf = flat(''.join(L['text'] for i, L in enumerate(lines) if i not in dropped))
    order = ([f'{OUT}/preamble.md'] + [f'{OUT}/section-{n:03d}.md' for n in range(1, 458)]
             + [f'{OUT}/schedule-{n}.md' for n in range(1, 6)])
    num_of = lambda p: my_num(int(p[-6:-3])) + '။' if '/section-' in p else ''    # the number is in the heading
    body = flat(''.join(num_of(p) + as_read[p].split('\n', 1)[1] for p in order))
    return body == pdf, len(body), len(pdf)


def check_wipo(files, wipo_html):
    """Sections identical (whitespace aside) to the Union Attorney General's Office's consolidated text."""
    h = wipo_html
    body = h[h.index('<div class="htmlView content needTranslation">'):]
    body = re.sub(r'<br\s*/?>|</p>', '\n', body)
    body = html.unescape(re.sub(r'<[^>]+>', '', body))
    body = body[body.index('နိဒါန်း'):body.index('[ပင်ရင်း')]
    parts = re.split(rf'(?m)^\s*([{D}]+)။', body)
    ws, exp = {}, 1
    for k in range(1, len(parts), 2):
        if num(parts[k]) == exp:
            ws[exp] = parts[k + 1]; exp += 1
        else:
            ws[exp - 1] += parts[k] + '။' + parts[k + 1]
    same = []
    for n in range(1, 458):
        mine = flat(files[f'{OUT}/section-{n:03d}.md'].split('\n', 1)[1])
        theirs = flat(ws.get(n, ''))
        theirs = re.sub(r'<ပြင်ဆင်[0-9.]+>', '', theirs)
        if mine == theirs or (theirs.startswith(mine) and '။' not in theirs[len(mine):]):
            same.append(n)                               # their text runs on into the next heading
    return len(same), len(ws)


# --------------------------------------------------------------------------------------------- README
def readme(retrieved, sums, wipo):
    return f"""# ပြည်ထောင်စုသမ္မတမြန်မာနိုင်ငံတော် ဖွဲ့စည်းပုံအခြေခံဥပဒေ (၂၀၀၈ ခုနှစ်) — Burmese text

The Constitution of the Republic of the Union of Myanmar (2008) in Burmese, the language of its official text:
the preamble (`preamble.md`), sections 1-457 (`section-NNN.md`) and Schedules 1-5 (`schedule-N.md`), named like
the English files in `constitution/`. Chapter and section headings are not part of the files, as in the English.

Version: as amended to 26 March 2020, the text in force on {retrieved}.

| In force | Instrument | Provisions |
| --- | --- | --- |
| 2011-01-31 | The Constitution, as enacted (in operation from the first sitting of the Pyidaungsu Hluttaw, s. 441) | all |
| 2015-07-22 | Pyidaungsu Hluttaw Law No. 45/2015 (s. 436(b)), [record]({LAW_2015}) | Schedule 2 items 1-8, Schedule 5 items 20-39 added |
| 2020-03-26 | Pyidaungsu Hluttaw Law No. 3/2020 (s. 436(b)), [record]({LAW_2020}) | s. 262(a)(1) and s. 344 replaced |

No later amendment: the Pyidaungsu Hluttaw's list of laws (first, second and third Hluttaw, to 2026) has no other
law amending the Constitution, and none was made during the state of emergency (February 2021 to July 2025).

## Source

- Text as enacted: the official Burmese and English edition printed by the Printing and Publishing Enterprise,
  Ministry of Information, September 2008, as published by the Pyidaungsu Hluttaw: <{PDF_URL}>
  (retrieved {retrieved}; sha256 `{sums['pdf']}`). Its Burmese is set in the Win Innwa font encoding and was
  converted to Unicode by a fixed table (`tools/constitution/append.py`); nothing else is corrected.
- Amendments: the Burmese text of the two amending laws as held in `acts/2015/045-.../my/` and `acts/2020/003-.../my/`
  (read from the Pyidaungsu Hluttaw's PDFs).
- Check: {wipo[0]} of {wipo[1]} sections are identical, whitespace aside, to the Government's consolidated Burmese
  text (amended to 22.07.2015 and 26.03.2020) as carried by WIPO Lex (<{WIPO_URL}>); the others differ by typing
  slips in that copy, by punctuation, or by headings it runs into the text.

## English (`constitution/`)

The English files are the Ministry of Information's 2008 translation. Their 2015 and 2020 changes come from
reputable unofficial translations: Schedule 2 and Schedule 5 items added in 2015 from the Comparative Constitutions
Project's "Myanmar's Constitution of 2008 with Amendments through 2015" (<{CCP_PAGE}>, sha256 `{sums['ccp']}`), and
s. 262(a)(i) from International IDEA's translation of the proposal the Hluttaw approved in March 2020 (<{IDEA_URL}>,
sha256 `{sums['idea']}`). The English of s. 344 is unchanged: the 2020 law replaced only the Burmese word for
"disabled" (မသန်မစွမ်း, now မသန်စွမ်း).

Reproduce: `python -X utf8 tools/constitution/append.py --repo . --dry-run --verify`.
"""


# --------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', required=True)
    ap.add_argument('--src', default='src')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--verify', action='store_true')
    ap.add_argument('--retrieved', default=dt.date.today().isoformat())
    a = ap.parse_args()
    repo = Path(a.repo).resolve(); src = Path(a.src); src.mkdir(parents=True, exist_ok=True)
    pdf = fetch(PDF_URL, src / 'constitution-2008.pdf', PDF_SHA)
    ccp = fetch(CCP_URL, src / 'constitute-Myanmar_2015.json', CCP_SHA)
    idea = fetch(IDEA_URL, src / 'idea-436b-2020-en.pdf', IDEA_SHA)
    sums = {'pdf': PDF_SHA, 'ccp': CCP_SHA, 'idea': IDEA_SHA}

    lines, dropped, as_read, v2008 = read_2008(pdf)
    ok, n1, n2 = check_text(lines, dropped, as_read)
    print(f'as enacted: {len(v2008)} files (preamble, 457 sections, 5 schedules); text equals the PDF text less '
          f'headings and page numbers: {ok} ({n1}/{n2} characters)')
    if not ok:
        raise SystemExit('text check failed')
    v2015 = dict(v2008); amend_2015_my(v2015, repo)
    v2020 = dict(v2015); amend_2020_my(v2020, repo)
    en2015 = amend_2015_en(repo, ccp.read_text(encoding='utf-8'))
    en2020 = amend_2020_en(repo)
    wipo = (0, 0)
    if a.verify:
        w = fetch(WIPO_URL, src / 'wipo-20215.html', None)
        wipo = check_wipo(v2020, w.read_text(encoding='utf-8'))
        print(f'2020 text: {wipo[0]}/{wipo[1]} sections identical to the consolidated text on WIPO Lex')
    readme_text = readme(a.retrieved, sums, wipo)
    if a.dry_run:
        write(repo, {**v2020, **en2015, **en2020, f'{OUT}/README.md': readme_text})
        print('dry run: files written, no commit')
        return
    if git(repo, 'status', '--porcelain', '--', 'constitution', 'tools/constitution').strip():
        raise SystemExit('constitution/ or tools/constitution/ has uncommitted changes')
    law = ('Pyidaungsu Hluttaw Law No. 45/2015', 'pyidaungsu-hluttaw-law-no-45-2015@laws.mm.invalid')
    law20 = ('Pyidaungsu Hluttaw Law No. 3/2020', 'pyidaungsu-hluttaw-law-no-3-2020@laws.mm.invalid')
    c1 = commit(repo, v2008, ('Constitution of the Republic of the Union of Myanmar (2008)',
                              'constitution-2008@laws.mm.invalid'), yangon_noon('2011-01-31'), f"""\
ပြည်ထောင်စုသမ္မတမြန်မာနိုင်ငံတော် ဖွဲ့စည်းပုံအခြေခံဥပဒေ: Burmese text as enacted

The Constitution of the Republic of the Union of Myanmar (2008) in Burmese, its official language: the preamble,
sections 1-457 and Schedules 1-5, one file each in constitution/my/, named like the English files. In operation
from 31 January 2011, the day the Pyidaungsu Hluttaw first met (section 441).

Read from the official edition printed by the Printing and Publishing Enterprise, Ministry of Information, in
September 2008, as published by the Pyidaungsu Hluttaw. Its Burmese is set in the Win Innwa font encoding; it was
converted to Unicode by a fixed table and put into Unicode storage order: a deterministic conversion, no OCR.
Headings are left out, as in the English files. Not otherwise corrected.

Kind: constitution
In-force: 2011-01-31
Source: {PDF_URL}
Source-status: official (Ministry of Information print, published by the Pyidaungsu Hluttaw)
Text-source: Win Innwa conversion
Language: my
""")
    c2 = commit(repo, {k: v2015[k] for k in (f'{OUT}/schedule-2.md', f'{OUT}/schedule-5.md')} | en2015, law,
                yangon_noon('2015-07-22'), f"""\
ဖွဲ့စည်းပုံအခြေခံဥပဒေကို ပြင်ဆင်သည့် ဥပဒေ (2015): Schedules 2 and 5

Pyidaungsu Hluttaw Law No. 45/2015 of 22 July 2015, approved on 8 July 2015 by more than 75 per cent of the
representatives under section 436(b), adds items to the Region or State Legislative List (Schedule 2, items 1-8)
and the taxes collected by Regions or States (Schedule 5, items 20-39). It changes nothing else.

Burmese (constitution/my/): the inserted items word for word from the law's Burmese text in
acts/2015/045-.../my/sections 2 and 3, read from the Pyidaungsu Hluttaw's PDF. English (constitution/): the added
items from the Comparative Constitutions Project's translation, "Myanmar's Constitution of 2008 with Amendments
through 2015" ({CCP_PAGE}), unofficial.

Kind: constitution
In-force: 2015-07-22
Source: {LAW_2015}
Source-status: official (Pyidaungsu Hluttaw)
English-source: {CCP_PAGE}
""")
    c3 = commit(repo, {k: v2020[k] for k in (f'{OUT}/section-262.md', f'{OUT}/section-344.md')} | en2020, law20,
                yangon_noon('2020-03-26'), f"""\
ဖွဲ့စည်းပုံအခြေခံဥပဒေကို ဒုတိယအကြိမ် ပြင်ဆင်သည့်ဥပဒေ (2020): sections 262 and 344

Pyidaungsu Hluttaw Law No. 3/2020 of 26 March 2020, approved under section 436(b), replaces section 262(a)(1)
(the Chief Minister selects suitable persons with the qualifications of section 261(a)) and section 344 (its
Burmese word for "disabled" becomes မသန်စွမ်း). It changes nothing else.

Burmese: the new wording from the law's Burmese text in acts/2020/003-.../my/. English: section 262(a)(i) from
International IDEA's translation of the proposal the Hluttaw approved (ConstitutionNet, March 2020), unofficial;
the English of section 344 is unchanged.

Kind: constitution
In-force: 2020-03-26
Source: {LAW_2020}
Source-status: official (Pyidaungsu Hluttaw)
English-source: {IDEA_URL}
""")
    script = Path(__file__).read_text(encoding='utf-8')
    c4 = commit(repo, {f'{OUT}/README.md': readme_text, 'tools/constitution/append.py': script}, COMMITTER,
                None, """\
Constitution: README for the Burmese text, and the script that appends it

constitution/my/README.md names the act, its version (as amended to 26 March 2020), the sources, their sha256
and the retrieval date. tools/constitution/append.py recreates constitution/my/ and the 2015 and 2020 changes
to the English files from those sources.
""")
    print('\n'.join((c1, c2, c3, c4)))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
