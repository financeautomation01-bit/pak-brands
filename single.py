"""Packs the website into one file (suits-test.html) for trying on a phone before it is online."""
import re
r = lambda n: open(n, encoding='utf-8').read()
h = r('index.html').replace('<script src="data.js"></script>', '<script>' + r('data.js') + r('details.js') + '</script>')
h = re.sub(r'<link rel="(manifest|icon|apple-touch-icon)"[^>]*>', '', h)
open('suits-test.html', 'w', encoding='utf-8').write(h)
