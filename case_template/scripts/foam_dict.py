"""Small span parser for the supplied OpenFOAM dictionaries; no eval or execution."""
import re

TOKEN = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|[{}();]|[^\s{}();]+', re.S)

def entries(text):
    ts = [(m.group(), m.start(), m.end()) for m in TOKEN.finditer(text)
          if not m.group().startswith(('//', '/*'))]
    result = {}
    def walk(i, path):
        while i < len(ts):
            key, a, b = ts[i]
            if key == '}':
                return i + 1
            if key == ';':
                i += 1
                continue
            if key.startswith('#include'):
                i += 2
                continue
            if key.startswith('$') and i + 1 < len(ts) and ts[i+1][0] == ';':
                i += 2
                continue
            i += 1
            if i >= len(ts):
                break
            if ts[i][0] == '{':
                i = walk(i + 1, path + [key])
                continue
            start = ts[i][1]
            braces = parens = 0
            while i < len(ts):
                token, ta, tb = ts[i]
                if token == ';' and braces == 0 and parens == 0:
                    result['/'.join(path + [key])] = (start, ta, text[start:ta].strip())
                    i += 1
                    break
                braces += (token == '{') - (token == '}')
                parens += (token == '(') - (token == ')')
                i += 1
        return i
    walk(0, [])
    return result

def replace(text, updates):
    spans = entries(text)
    missing = set(updates) - set(spans)
    if missing:
        raise ValueError('Missing dictionary entries: ' + str(sorted(missing)))
    for key in sorted(updates, key=lambda k: spans[k][0], reverse=True):
        a, b, _ = spans[key]
        text = text[:a] + str(updates[key]) + text[b:]
    return text

def strip_comments(text):
    return re.sub(r'//[^\n]*|/\*.*?\*/', '', text, flags=re.S)

def vector(value):
    return [float(x) for x in value.strip('() \n\t').split()]

def foam(value):
    if isinstance(value, (list, tuple)):
        return '(' + ' '.join(foam(v) for v in value) + ')'
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, float):
        return format(value, '.14g')
    return str(value)
