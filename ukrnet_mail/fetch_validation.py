"""Validate the section attached to a bounded IMAP FETCH literal."""
import re


def header_section_matches(prefix, expected_fields):
    match = re.search(rb'\bBODY\[HEADER\.FIELDS\s+\(([^()]*)\)\]<0>(?:\s|\{|$)', prefix, re.I)
    if not match:
        return False
    fields = match.group(1).upper().split()
    return len(fields) == len(expected_fields) and set(fields) == set(expected_fields)
