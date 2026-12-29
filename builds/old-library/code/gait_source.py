"""Reproduce the heel contact sample numbers in layout.py from PhysioNet."""
from urllib.request import urlopen

def contacts(side):
    url = 'https://physionet.org/files/gaitndd/1.0.0/control1.' + side
    raw = urlopen(url, timeout=30).read()
    assert len(raw) == 135000
    signal = []
    for i in range(0, len(raw), 3):
        a, b, c = raw[i:i+3]
        signal.extend((a + ((b & 15) << 8), c + ((b >> 4) << 8)))
    signal = [v if v < 2048 else v-4096 for v in signal]
    assert sum(signal) % 65536 == {'let':22230, 'rit': 47858}[side]
    return [i for i in range(6000, 12200) if signal[i-1] < -1000 <= signal[i]]

if __name__ == '__main__':
    right, left = contacts('rit'), contacts('let')
    hits = sorted(right + left)
    assert hits[::2] == right and hits[1::2] == left
    print(tuple(hits))
