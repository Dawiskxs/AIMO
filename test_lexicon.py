import sys
sys.path.insert(0, r'dist\AIMO\_internal')
from misaki import en

g2p = en.G2P()
r1 = g2p.lexicon.lookup('Kokoro', None, None, None)
print('Frozen Kokoro:', r1)
r2 = g2p.lexicon.lookup('hello', None, None, None)
print('Frozen hello:', r2)
