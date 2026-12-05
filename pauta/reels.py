"""Reels com várias peças que se pintam (HyperFrames), ligadas por uma folha rasgada, e cartela no fim.

Cada peça é um story curto de pauta.animar; entre uma e outra a folha pintada rasga
(`torn-paper-rip`, do registro do HyperFrames, Apache-2.0) e revela a folha em branco
da próxima. Tudo é renderizado peça a peça e juntado pelo ffmpeg.
"""
import glob
import os
import shutil
import subprocess
from pathlib import Path

from PIL import Image

from pauta.animar import projeto_story

AQUI = Path(__file__).parent / "hyperframes"
FPS = 30


def cli_hyperframes() -> list[str]:
    """Comando do CLI do HyperFrames: $PAUTA_HYPERFRAMES ou o launcher do plugin mais novo."""
    if os.environ.get("PAUTA_HYPERFRAMES"):
        return os.environ["PAUTA_HYPERFRAMES"].split()
    achados = sorted(glob.glob(os.path.expanduser(
        "~/.claude/plugins/cache/hyperframes/hyperframes/*/skills/hyperframes/scripts/plugin-cli.mjs")))
    if not achados:
        raise RuntimeError("CLI do HyperFrames não encontrado: instale o plugin hyperframes ou defina PAUTA_HYPERFRAMES")
    return ["node", achados[-1]]


def renderizar(projeto: Path, saida: Path) -> Path:
    saida.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(cli_hyperframes() + ["render", "--quality", "delivery", "-o", str(saida.resolve())],
                   cwd=projeto, check=True, capture_output=True)
    return saida


def _quadro(video: Path, saida: Path, fim: bool) -> Path:
    pos = ["-sseof", "-0.05"] if fim else ["-ss", "0"]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *pos, "-i", str(video), "-frames:v", "1", str(saida)], check=True)
    return saida


def projeto_rasgo(de: Path, para: Path, pasta: Path, direcao: str = "left-to-right", duracao: float = 1.2) -> Path:
    """Projeto HyperFrames de 1 transição: a imagem `de` rasga e revela `para` (1080x1920)."""
    (pasta / "compositions" / "components").mkdir(parents=True, exist_ok=True)
    (pasta / "assets").mkdir(exist_ok=True)
    shutil.copy(AQUI / "torn-paper-rip.html", pasta / "compositions" / "components" / "torn-paper-rip.html")
    shutil.copy(de, pasta / "assets" / "de.png")
    shutil.copy(para, pasta / "assets" / "para.png")
    (pasta / "index.html").write_text(f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>* {{ margin: 0; padding: 0; box-sizing: border-box; }} html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: #faf6ee; }}
#root {{ position: relative; width: 1080px; height: 1920px; overflow: hidden; }}
.mount {{ position: absolute; inset: 0; container-type: size; overflow: hidden; }}</style></head>
<body>
<template data-slot="torn-paper-rip-from"><img src="assets/de.png" alt="" /></template>
<template data-slot="torn-paper-rip-to"><img src="assets/para.png" alt="" /></template>
<div id="root" data-composition-id="main" data-start="0" data-duration="{duracao}" data-width="1080" data-height="1920" data-fps="{FPS}">
  <div id="torn-paper-rip-mount" class="mount clip" data-composition-id="torn-paper-rip"
    data-composition-src="compositions/components/torn-paper-rip.html"
    data-variable-values='{{"direction":"{direcao}","tone":"cream","roughness":45}}'
    data-start="0" data-duration="{duracao}" data-track-index="0" data-width="1080" data-height="1920"></div>
</div>
<script>window.__timelines["main"] = gsap.timeline({{ paused: true }});</script>
</body></html>
""")
    return pasta


def projeto_fecho(linhas: list[str], perfil, papel: Path, pasta: Path, duracao: float = 4.0) -> Path:
    """Fechamento: o logo surge de uma mancha de tinta (`ink-bleed-reveal`, Apache-2.0) e as linhas
    da cartela entram embaixo, com a assinatura do cliente."""
    import html
    (pasta / "compositions" / "components").mkdir(parents=True, exist_ok=True)
    (pasta / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
    shutil.copy(AQUI / "ink-bleed-reveal.html", pasta / "compositions" / "components" / "ink-bleed-reveal.html")
    shutil.copy(papel, pasta / "assets" / "papel.jpg")
    fontes = {}
    for k in ("titulo", "apoio"):
        src = Path(perfil.fontes.get(k) or perfil.fontes["titulo"])
        shutil.copy(src, pasta / "assets" / "fonts" / src.name)
        fontes[k] = f"assets/fonts/{src.name}"
    marca = ""
    if perfil.logo and Path(perfil.logo).exists():
        shutil.copy(perfil.logo, pasta / "assets" / "logo.png")
        marca = '<img src="assets/logo.png" alt="" style="width: 78cqmin" />'
    tinta = (perfil.cores or {}).get("texto", "#1c1c1c")
    texto = "".join(f'<p class="ln">{html.escape(x)}</p>' for x in linhas)
    if perfil.assinatura:
        texto += f'<p class="ass">{html.escape(perfil.assinatura)}</p>'
    (pasta / "index.html").write_text(f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
@font-face {{ font-family: "Titulo"; src: url("{fontes['titulo']}"); }}
@font-face {{ font-family: "Apoio"; src: url("{fontes['apoio']}"); }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }} html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: #faf6ee; }}
:root {{ --brand: {tinta}; --fg: {tinta}; --bg: transparent; }}
#root {{ position: relative; width: 1080px; height: 1920px; overflow: hidden; }}
#papel {{ position: absolute; inset: 0; width: 1080px; height: 1920px; }}
#marca {{ position: absolute; left: 140px; top: 560px; width: 800px; height: 500px; container-type: size; }}
#marca .ibr-grain {{ display: none; }}  /* o papel da pintura já tem grão; o do bloco viraria um retângulo cinza */
#texto {{ position: absolute; left: 80px; right: 80px; top: 1120px; text-align: center; color: {tinta}; }}
.ln {{ font-family: "Titulo"; font-size: 72px; line-height: 1.1; }}
.ass {{ font-family: "Apoio"; font-size: 28px; letter-spacing: 0.06em; margin-top: 36px; }}
</style></head>
<body>
<template data-slot="ink-bleed-reveal-mark">{marca}</template>
<div id="root" data-composition-id="main" data-start="0" data-duration="{duracao}" data-width="1080" data-height="1920" data-fps="{FPS}">
  <img id="papel" class="clip" data-start="0" data-duration="{duracao}" data-track-index="0" src="assets/papel.jpg" alt="" />
  <div id="marca" class="clip" data-composition-id="ink-bleed-reveal"
    data-composition-src="compositions/components/ink-bleed-reveal.html"
    data-variable-values='{{"blobs":5,"accent":"green","exit":"none"}}'
    data-start="0" data-duration="{duracao}" data-track-index="1"></div>
  <div id="texto" class="clip" data-start="0" data-duration="{duracao}" data-track-index="2" data-layout-allow-safe-zone>{texto}</div>
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
tl.fromTo("#texto p", {{ opacity: 0, filter: "blur(6px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.5, stagger: 0.25, ease: "expo.out" }}, 1.6);
window.__timelines["main"] = tl;
</script>
</body></html>
""")
    return pasta


def _parado(img: Path, segundos: float, saida: Path) -> Path:
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-i", str(img), "-t", f"{segundos}",
                    "-r", str(FPS), "-vf", "format=yuv420p", "-c:v", "libx264", "-crf", "18", str(saida)], check=True)
    return saida


def juntar(videos: list[Path], saida: Path) -> Path:
    lista = saida.with_suffix(".txt")
    lista.write_text("".join(f"file '{v.resolve()}'\n" for v in videos))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lista),
                    "-r", str(FPS), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-an",
                    "-movflags", "+faststart", str(saida)], check=True)
    lista.unlink()
    return saida


def reels(pecas: list[tuple[list[Image.Image], str, str]], linhas: list[str], perfil, saida: Path,
          trabalho: Path, seed: int = 57) -> Path:
    """pecas: (etapas da aquarela com cenário, título, crédito). Escala a pintura pelo número de peças."""
    escala, parado = (0.6, 2.2) if len(pecas) <= 3 else (0.45, 1.8)
    trabalho.mkdir(parents=True, exist_ok=True)
    partes = []
    for i, (etapas, titulo, credito) in enumerate(pecas):
        proj = projeto_story(etapas, titulo, credito, perfil, trabalho / f"peca{i}", seed, escala, parado)
        partes.append(renderizar(proj, trabalho / f"peca{i}.mp4"))
        de = _quadro(partes[-1], trabalho / f"fim{i}.png", fim=True)
        partes.append((de, i))  # marcador: a transição sai depois, quando a próxima peça existir
    # troca os marcadores (quadro final, i) pela transição até o começo da peça seguinte ou a cartela
    final = []
    for k, p in enumerate(partes):
        if isinstance(p, tuple):
            de, i = p
            para = trabalho / f"peca{min(i + 1, len(pecas) - 1)}" / "assets" / "papel.jpg"  # a última rasga para a folha do fecho
            para_png = trabalho / f"para{i}.png"
            Image.open(para).convert("RGB").save(para_png)
            proj = projeto_rasgo(de, para_png, trabalho / f"rasgo{i}", "left-to-right" if i % 2 == 0 else "right-to-left")
            final.append(renderizar(proj, trabalho / f"rasgo{i}.mp4"))
        else:
            final.append(p)
    fecho = projeto_fecho(linhas, perfil, trabalho / "peca0" / "assets" / "papel.jpg", trabalho / "fecho")
    final.append(renderizar(fecho, trabalho / "fecho.mp4"))
    return juntar(final, saida)
