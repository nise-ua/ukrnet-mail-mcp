"""Parse bounded IMAP BODYSTRUCTURE and render one selected text part."""
import base64
import binascii
import quopri
import re
from email.header import decode_header, make_header
from html.parser import HTMLParser
from urllib.parse import unquote_to_bytes


class InvalidStructure(ValueError):
    pass


def parse_structure(data):
    """Parse BODYSTRUCTURE without requesting any message part contents."""
    chunks = []
    for item in data:
        if isinstance(item, tuple) and len(item) == 2 and all(isinstance(x, bytes) for x in item):
            chunks.extend(item)
        elif isinstance(item, bytes):
            chunks.append(item)
    raw = b''.join(chunks)
    if len(raw) > 131072:
        raise InvalidStructure()
    match = re.search(rb'\bBODYSTRUCTURE\s+', raw, re.I)
    if not match:
        raise InvalidStructure()
    pos = match.end()
    count = 0

    def value(depth=0):
        nonlocal pos, count
        count += 1
        if count > 4000 or depth > 30:
            raise InvalidStructure()
        while pos < len(raw) and raw[pos] in b' \r\n\t': pos += 1
        if pos >= len(raw): raise InvalidStructure()
        if raw[pos] == 40:
            pos += 1
            out = []
            while True:
                while pos < len(raw) and raw[pos] in b' \r\n\t': pos += 1
                if pos >= len(raw): raise InvalidStructure()
                if raw[pos] == 41:
                    pos += 1
                    return out
                out.append(value(depth + 1))
        if raw[pos] == 34:
            pos += 1
            out = bytearray()
            while pos < len(raw):
                c = raw[pos]; pos += 1
                if c == 34: return out.decode('utf-8', 'replace')
                if c == 92:
                    if pos >= len(raw): raise InvalidStructure()
                    c = raw[pos]; pos += 1
                out.append(c)
            raise InvalidStructure()
        if raw[pos] == 123:
            match = re.match(rb'\{(\d+)\}\r\n', raw[pos:])
            if not match: raise InvalidStructure()
            pos += match.end()
            size = int(match.group(1))
            if size > 16384 or pos + size > len(raw): raise InvalidStructure()
            result = raw[pos:pos + size].decode('utf-8', 'replace')
            pos += size
            return result
        match = re.match(rb'[^()\s]+', raw[pos:])
        if not match: raise InvalidStructure()
        pos += match.end()
        token = match.group().decode('ascii', 'replace')
        if token.upper() == 'NIL': return None
        if token.isdigit(): return int(token)
        return token

    result = value()
    if not isinstance(result, list): raise InvalidStructure()
    return result, raw[:match.start()] + raw[pos:]


def _params(value):
    if not isinstance(value, list): return {}
    return {str(value[i]).lower(): str(value[i + 1]) for i in range(0, len(value) - 1, 2) if value[i] is not None and value[i + 1] is not None}


def _filename(*groups):
    """Recognize ordinary and RFC 2231 encoded or continued filenames."""
    for params in groups:
        for name in ('filename', 'name'):
            matching = {k: v for k, v in params.items() if k == name or k.startswith(name + '*')}
            if not matching:
                continue
            value = matching.get(name) or matching.get(name + '*')
            encoded = name + '*' in matching and name not in matching
            if value is None:
                pieces = []
                index = 0
                while True:
                    key = name + '*' + str(index)
                    encoded_key = key + '*'
                    if encoded_key in matching:
                        encoded = True
                        pieces.append(matching[encoded_key])
                    elif key in matching:
                        pieces.append(matching[key])
                    else:
                        break
                    index += 1
                value = ''.join(pieces)
            if encoded:
                charset, sep, rest = value.partition("'")
                if sep and "'" in rest:
                    _, _, value = rest.partition("'")
                else:
                    charset = 'utf-8'
                try:
                    value = unquote_to_bytes(value).decode(charset or 'utf-8', 'replace')
                except LookupError:
                    value = unquote_to_bytes(value).decode('utf-8', 'replace')
            return value or 'unnamed attachment'
    return None


def describe(structure):
    attachments, texts = [], []
    def walk(node, path, depth):
        if depth > 20 or not isinstance(node, list) or len(node) < 2:
            raise InvalidStructure()
        if isinstance(node[0], list):
            i = 0
            while i < len(node) and isinstance(node[i], list):
                i += 1
            if i >= len(node) or not isinstance(node[i], str): raise InvalidStructure()
            # Multipart extensions follow subtype: parameters, disposition, language, location.
            params = _params(node[i + 1]) if len(node) > i + 1 else {}
            disposition = node[i + 2] if len(node) > i + 2 else None
            disp = disposition[0].lower() if isinstance(disposition, list) and disposition and isinstance(disposition[0], str) else ''
            disp_params = _params(disposition[1]) if isinstance(disposition, list) and len(disposition) > 1 else {}
            filename = _filename(disp_params, params)
            if disp == 'attachment' or filename:
                if filename:
                    try: filename = str(make_header(decode_header(filename)))
                    except (ValueError, LookupError): pass
                attachments.append({'part': '.'.join(map(str, path or [1])), 'content_type': 'multipart/' + node[i].lower(), 'size': None, 'filename': filename})
                return
            for index in range(i):
                walk(node[index], path + [index + 1], depth + 1)
            return
        if len(node) < 7 or not isinstance(node[0], str) or not isinstance(node[1], str) or not isinstance(node[6], int):
            raise InvalidStructure()
        kind = node[0].lower() + '/' + node[1].lower()
        params = _params(node[2])
        disposition_index = 9 if node[0].lower() == 'text' else 11 if kind == 'message/rfc822' else 8
        disposition = node[disposition_index] if len(node) > disposition_index else None
        disp = disposition[0].lower() if isinstance(disposition, list) and disposition and isinstance(disposition[0], str) else ''
        disp_params = _params(disposition[1]) if isinstance(disposition, list) and len(disposition) > 1 else {}
        filename = _filename(disp_params, params)
        if filename:
            try: filename = str(make_header(decode_header(filename)))
            except (ValueError, LookupError): pass
        part = '.'.join(map(str, path or [1]))
        info = {'part': part, 'content_type': kind, 'size': node[6], 'filename': filename, 'charset': params.get('charset', 'utf-8'), 'encoding': str(node[5] or '').lower()}
        if disp == 'attachment' or filename or not kind.startswith('text/'):
            attachments.append(info)
        elif kind in ('text/plain', 'text/html'):
            info.update(charset=params.get('charset', 'utf-8'), encoding=str(node[5] or '').lower())
            texts.append(info)
    walk(structure, [], 0)
    return (next((x for x in texts if x['content_type'] == 'text/plain'), texts[0] if texts else None), attachments)


class InertHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0
    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'template', 'iframe', 'object'): self.hidden += 1
        elif not self.hidden and tag in ('p', 'div', 'br', 'li', 'tr'): self.parts.append('\n')
    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'template', 'iframe', 'object') and self.hidden: self.hidden -= 1
        elif not self.hidden and tag in ('p', 'div', 'li', 'tr'): self.parts.append('\n')
    def handle_data(self, data):
        if not self.hidden: self.parts.append(data)


def render(raw, info):
    encoding = info['encoding']
    if encoding == 'base64':
        try: raw = base64.b64decode(raw, validate=False)
        except (ValueError, binascii.Error):
            # A bounded IMAP partial can end mid-quantum. MIME line breaks do
            # not count toward base64's four-character quantum.
            encoded = re.sub(rb'[^A-Za-z0-9+/]', b'', raw)
            raw = base64.b64decode(encoded[:len(encoded) // 4 * 4], validate=False)
    elif encoding == 'quoted-printable': raw = quopri.decodestring(raw)
    elif encoding not in ('7bit', '8bit', 'binary', ''): raise InvalidStructure()
    try: text = raw.decode(info['charset'], 'replace')
    except LookupError: text = raw.decode('utf-8', 'replace')
    if info['content_type'] == 'text/html':
        parser = InertHTML()
        parser.feed(text)
        text = ''.join(parser.parts)
    return text
