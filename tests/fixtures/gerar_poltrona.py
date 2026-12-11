# Gera tests/fixtures/poltrona.jpg: poltrona sintética (couro + madeira) em fundo branco, 1000x1000.
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
W = 1000; rng = np.random.default_rng(7)
im = Image.new("RGB", (W, W), "white"); _d = ImageDraw.Draw(im)
S = 1.13  # escala em torno do centro: silhueta entre 25% e 35%
t = lambda b: tuple(int(500 + (v - 500) * S) for v in b)
class D:
    def rounded_rectangle(self, b, r, **k): _d.rounded_rectangle(t(b), int(r * S), **k)
    def arc(self, b, a0, a1, **k): _d.arc(t(b), a0, a1, **k)
d = D()
COURO, MADEIRA = (150, 78, 62), (92, 58, 36)
def sombra(c, k): return tuple(int(v * k) for v in c)
# pernas e estrutura de madeira
for x0, x1 in [(255, 300), (690, 735), (330, 365), (630, 665)]:
    d.rounded_rectangle((x0, 560, x1, 800), 14, fill=MADEIRA if x0 in (255, 690) else sombra(MADEIRA, .8))
d.rounded_rectangle((240, 545, 760, 600), 18, fill=sombra(MADEIRA, .9))
# almofadas de couro (encosto, assento, braços)
d.rounded_rectangle((280, 235, 720, 470), 60, fill=sombra(COURO, .92))
d.rounded_rectangle((250, 420, 750, 575), 55, fill=COURO)
d.rounded_rectangle((195, 380, 330, 560), 50, fill=sombra(COURO, 1.05))
d.rounded_rectangle((670, 380, 805, 560), 50, fill=sombra(COURO, .97))
for y in (300, 370): d.arc((330, y - 40, 670, y + 40), 200, 340, fill=sombra(COURO, .7), width=5)
a = np.asarray(im).astype(float); obj = a.mean(2) < 250
a[obj] += rng.normal(0, 6, a[obj].shape)  # textura leve
im = Image.fromarray(a.clip(0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.2))
im.save(sys.argv[1], quality=92)
