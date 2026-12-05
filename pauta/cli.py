"""Comandos da skill pauta (uv run pauta <comando>)."""
import argparse
from datetime import date
from pathlib import Path

CAIXAS = {"story": (100, 560, 980, 1240), "feed": (140, 260, 940, 1000)}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="pauta")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("segmentar", help="confere se a foto serve (fundo claro) e mostra os materiais")
    s.add_argument("foto", type=Path)
    s.add_argument("--materiais", type=int, default=2)
    p = sub.add_parser("pintar", help="pinta o produto e diagrama a peça (PNG); --video gera o Reels")
    p.add_argument("foto", type=Path)
    p.add_argument("--estilo", required=True)
    p.add_argument("--seed", type=int, default=57)
    p.add_argument("--formato", choices=["story", "feed"], default="story")
    p.add_argument("--titulo", default="")
    p.add_argument("--credito", default="")
    p.add_argument("--cliente", required=True)
    p.add_argument("--materiais", type=int, default=2)
    p.add_argument("--saida", type=Path, required=True)
    p.add_argument("--video", action="store_true")
    r = sub.add_parser("reels", help="Reels com várias peças pintadas em sequência e cartela no fim")
    r.add_argument("--peca", nargs=3, action="append", required=True, metavar=("FOTO", "TITULO", "CREDITO"))
    r.add_argument("--estilo", required=True)
    r.add_argument("--cliente", required=True)
    r.add_argument("--cartela", nargs="+", required=True, help="linhas da cartela final")
    r.add_argument("--seed", type=int, default=57)
    r.add_argument("--saida", type=Path, required=True)
    n = sub.add_parser("animar", help="projeto HyperFrames do story em aquarela se pintando (renderize com hyperframes render)")
    n.add_argument("foto", type=Path)
    n.add_argument("--titulo", required=True)
    n.add_argument("--credito", default="")
    n.add_argument("--cliente", required=True)
    n.add_argument("--materiais", type=int, default=2)
    n.add_argument("--seed", type=int, default=57)
    n.add_argument("--projeto", type=Path, required=True, help="pasta do projeto HyperFrames a criar")
    v = sub.add_parser("conferir-video", help="portão anti-slide: reprova vídeo com trecho parado ou pouco movimento")
    v.add_argument("video", type=Path, nargs="+")
    rl = sub.add_parser("reels-hf", help="Reels: várias peças que se pintam (HyperFrames), folha rasgada entre elas, cartela no fim")
    rl.add_argument("--peca", nargs=4, action="append", required=True, metavar=("FOTO", "TITULO", "CREDITO", "MATERIAIS"))
    rl.add_argument("--cliente", required=True)
    rl.add_argument("--cartela", nargs="+", required=True, help="linhas da cartela final")
    rl.add_argument("--seed", type=int, default=57)
    rl.add_argument("--trabalho", type=Path, required=True, help="pasta temporária (projetos e partes)")
    rl.add_argument("--saida", type=Path, required=True)
    c = sub.add_parser("calendario", help="dias de post em dias alternados")
    c.add_argument("--inicio", type=date.fromisoformat, required=True)
    c.add_argument("--fim", type=date.fromisoformat, required=True)
    c.add_argument("--especial", type=date.fromisoformat, action="append", default=[])
    f = sub.add_parser("folha", help="folha de contato das imagens de uma pasta")
    f.add_argument("pasta", type=Path)
    f.add_argument("--saida", type=Path, help="arquivo da folha (padrão: <pasta>/folha.jpg); use para não escrever na pasta do fotógrafo")
    k = sub.add_parser("carrossel", help="fotos puras de um projeto em N carrosséis 4:5, sem intervenção gráfica")
    k.add_argument("pasta", type=Path)
    k.add_argument("--posts", type=int, required=True)
    k.add_argument("--datas", nargs="+", required=True, help="uma data AAAA-MM-DD por carrossel")
    k.add_argument("--saida", type=Path, required=True)
    k.add_argument("--ordem", type=Path, help="arquivo com nomes de foto, um por linha; linha vazia separa carrosséis (capa = 1ª)")
    g = sub.add_parser("entrega", help="organiza a pasta do mês: uma pasta por data com as peças e legenda.txt")
    g.add_argument("pasta", type=Path)
    e = sub.add_parser("estilos", help="estilos implementados e permitidos para o cliente")
    e.add_argument("--cliente", required=True)
    a = ap.parse_args(argv)

    if a.cmd == "segmentar":
        from pauta.segmentar import segmentar
        sg = segmentar(a.foto, a.materiais)
        print(f"silhueta {sg.sil.mean():.1%} da foto; materiais:", {k: (sg.cores[k], f"{m.mean():.1%}") for k, m in sg.materiais.items()})
    elif a.cmd == "pintar":
        from pauta.diagramar import FORMATOS, peca
        from pauta.perfil import carregar_perfil
        from pauta.pintar import pintar
        from pauta.segmentar import segmentar
        perfil = carregar_perfil(a.cliente)
        pt = pintar(segmentar(a.foto, a.materiais), a.estilo, FORMATOS[a.formato], CAIXAS[a.formato], a.seed)
        final = peca(a.formato, pt.imagem, a.titulo, a.credito, perfil)
        a.saida.parent.mkdir(parents=True, exist_ok=True)
        final.save(a.saida)
        print(f"{a.saida} (IoU {pt.iou:.3f})")
        if a.video:
            from pauta.video import cartela, video_pintando
            v = video_pintando(pt.etapas, final, cartela(perfil, [x for x in (a.titulo, a.credito) if x]), a.saida.with_suffix(".mp4"))
            print(v)
    elif a.cmd == "reels":
        from pauta.diagramar import FORMATOS, peca
        from pauta.perfil import carregar_perfil
        from pauta.pintar import pintar
        from pauta.segmentar import segmentar
        from pauta.video import cartela, video_sequencia
        perfil = carregar_perfil(a.cliente)
        pecas = []
        for foto, titulo, credito in a.peca:
            pt = pintar(segmentar(Path(foto)), a.estilo, FORMATOS["story"], CAIXAS["story"], a.seed)
            pecas.append((pt.etapas, peca("story", pt.imagem, titulo, credito, perfil)))
            print(f"{Path(foto).name} (IoU {pt.iou:.3f})")
        print(video_sequencia(pecas, cartela(perfil, a.cartela), a.saida))
    elif a.cmd == "animar":
        from pauta.animar import projeto_story
        from pauta.diagramar import FORMATOS
        from pauta.perfil import carregar_perfil
        from pauta.pintar import pintar
        from pauta.segmentar import segmentar
        pt = pintar(segmentar(a.foto, a.materiais), "aquarela", FORMATOS["story"], CAIXAS["story"], a.seed)
        print(projeto_story(pt.etapas, a.titulo, a.credito, carregar_perfil(a.cliente), a.projeto, a.seed))
    elif a.cmd == "conferir-video":
        from pauta.conferir import conferir_video
        ruins = 0
        for vid in a.video:
            r = conferir_video(vid)
            ruins += not r["ok"]
            print(("OK " if r["ok"] else "REPROVADO ") + f"{vid.name}: maior trecho parado {r['parado_max_s']} s, movimento em {r['ativo']:.0%} do tempo")
        raise SystemExit(1 if ruins else 0)
    elif a.cmd == "reels-hf":
        from pauta.diagramar import FORMATOS
        from pauta.perfil import carregar_perfil
        from pauta.pintar import pintar
        from pauta.reels import reels
        from pauta.segmentar import segmentar
        perfil = carregar_perfil(a.cliente)
        pecas = [(pintar(segmentar(Path(f), int(m)), "aquarela", FORMATOS["story"], CAIXAS["story"], a.seed).etapas, t, c)
                 for f, t, c, m in a.peca]
        print(reels(pecas, a.cartela, perfil, a.saida, a.trabalho, a.seed))
    elif a.cmd == "calendario":
        from pauta.calendario import dias_de_post
        for d in dias_de_post(a.inicio, a.fim, a.especial):
            print(d.isoformat(), "(especial)" if d in a.especial else "")
    elif a.cmd == "folha":
        from pauta.folha import folha_de_contato
        from pauta.carrossel import EXTENSOES
        pecas = [p for p in a.pasta.iterdir() if p.suffix.lower() in EXTENSOES and p.stem != "folha" and not p.name.startswith(".")]
        print(folha_de_contato(pecas, a.saida or a.pasta / "folha.jpg"))
    elif a.cmd == "carrossel":
        from pauta.carrossel import conferir_grupos, dividir, exportar_carrossel, listar_fotos
        if a.ordem:
            blocos = [b.split() for b in a.ordem.read_text(encoding="utf-8").strip().split("\n\n")]
            grupos = [[a.pasta / n for n in b] for b in blocos]
        else:
            grupos = dividir(listar_fotos(a.pasta), a.posts)
        try:
            conferir_grupos(grupos)
        except ValueError as e:
            raise SystemExit(str(e))
        if len(grupos) != a.posts or len(a.datas) != a.posts:
            raise SystemExit(f"{len(grupos)} grupos e {len(a.datas)} datas para {a.posts} posts")
        for i, (g, d) in enumerate(zip(grupos, a.datas), 1):
            out = exportar_carrossel(g, a.saida, f"{d}_carrossel-{i:02d}")
            print(d, len(out), "fotos; capa:", g[0].name)
    elif a.cmd == "entrega":
        from pauta.entrega import organizar_entrega
        for d in organizar_entrega(a.pasta):
            print(d.name, sorted(p.name for p in d.iterdir()))
    elif a.cmd == "estilos":
        from pauta.perfil import carregar_perfil
        from pauta.pintar import ESTILOS
        perm = carregar_perfil(a.cliente).estilos_permitidos
        print("disponíveis:", [x for x in perm if x in ESTILOS])
        print("ainda não implementados:", [x for x in perm if x not in ESTILOS])


if __name__ == "__main__":
    main()
