"""Citation identity checks. These do not establish scientific entailment."""
import re


def citation_ids(text):
    ids = set()
    for group in re.findall(r'\[([\d\s,;–-]+)\]', text):
        for part in re.split(r'[,;]', group):
            part = part.strip()
            match = re.fullmatch(r'(\d+)\s*[-–]\s*(\d+)', part)
            if match:
                first, last = map(int, match.groups())
                if first < 1 or last < first or last - first > 100:
                    raise ValueError('Invalid citation range')
                ids.update(range(first, last + 1))
            elif re.fullmatch(r'\d+', part) and int(part) > 0:
                ids.add(int(part))
            else:
                raise ValueError('Invalid numeric citation')
    return ids


def validate_citations(text, source_count):
    ids = citation_ids(text)
    if not ids or not ids <= set(range(1, source_count + 1)):
        raise ValueError('Report must cite only retrieved sources')
    return sorted(ids)
