"""Conservative parser for dot-atom RFC message identifiers."""
import re

_ATOM = r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+"
_DOT_ATOM = _ATOM + r'(?:\.' + _ATOM + r')*'
MESSAGE_ID = re.compile(r'<' + _DOT_ATOM + '@' + _DOT_ATOM + r'>')
