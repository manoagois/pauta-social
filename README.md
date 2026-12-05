<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/pauta-dark.jpg">
    <source media="(prefers-color-scheme: light)" srcset="assets/pauta-light.jpg">
    <img alt="Pauta" src="assets/pauta-light.jpg" width="100%">
  </picture>
</p>

# Pauta

**O mês de social media, planejado e pintado.**

[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-1634C4)](LICENSE)
![Agent Skills](https://img.shields.io/badge/Agent%20Skills-Claude%20Code-133AAA)
![Python](https://img.shields.io/badge/python-3.11%2B-1634C4)

A skill que eu uso para montar o mês de social media dos meus clientes. Ela faz a parte chata (calendário, recorte de foto, diagramação, legenda) e deixa a parte boa com você: decidir o que vale a pena postar.

Você diz a marca e o mês. Ela devolve a estratégia numa página, o calendário em dias alternados, as peças em PNG, os stories que se pintam sozinhos e as legendas no tom da marca. Nada é produzido antes de você aprovar o plano.

## Instalação (30 segundos)

Precisa de [uv](https://docs.astral.sh/uv/) e Python 3.11+.

<details open>
<summary><strong>Claude Code</strong></summary>

```bash
git clone https://github.com/manoagois/pauta-social.git
cd pauta-social && uv sync
ln -s "$PWD" ~/.claude/skills/pauta
```

</details>

<details>
<summary><strong>Codex</strong></summary>

```bash
git clone https://github.com/manoagois/pauta-social.git
cd pauta-social && uv sync
ln -s "$PWD" ~/.codex/skills/pauta
```

</details>

Para os stories e Reels em vídeo, instale também o [HyperFrames](https://github.com/heygen-com/hyperframes) e o ffmpeg. Sem eles, a skill faz as peças em PNG normalmente.

## Como pedir

> Monta a pauta de dezembro da Casa Ateliê. Tem o Dia do Arquiteto no dia 15 e recesso a partir do dia 24.

> Carrossel ilustrado em aquarela com três poltronas brasileiras dos anos 50.

> Tenho a pasta de fotos do projeto da arquiteta Ana em ~/Desktop/projeto-ana. Vira dois carrosséis.

## O que ela faz

1. **Briefing.** Lê o perfil da marca: tom de voz, persona, fontes, logo, cores, o que nunca fazer. Marca nova? Ela entrevista você e preenche o perfil.
2. **Estratégia.** Uma página: objetivo do mês, 3 a 4 pilares, mix de formatos. O que funcionou antes só entra com dado real do Insights.
3. **Calendário.** Um dia sim, um dia não, data especial sempre entra. Cada dia com tema, peça, formato e a ideia dos 2 stories.
4. **Aprovação.** Você aprova ou corta. Só depois ela produz.
5. **Fotos.** Busca no site oficial do fabricante ou do designer e recorta o fundo. Foto ruim, ela troca ou pergunta.
6. **Peças.** Story 1080×1920 e feed 1080×1350, com foto real ou ilustração pintada em código.
7. **Vídeo.** O story em que a peça se pinta sozinha, pincelada por pincelada, e o Reels em que a folha rasga e revela a próxima. Um portão reprova vídeo com cara de slide.
8. **Legendas** no tom do perfil, com crédito ao designer e ao arquiteto.
9. **Entrega** numa pasta por data, com a folha de contato do mês.

## Estilos de ilustração

| Estilo | Cara |
|---|---|
| `aquarela` | nanquim e aguada, papel com textura |
| `pen_wash` | traço de caneta com lavada leve |
| `linha_continua` | um traço só, sem tirar a caneta |
| `blueprint` | planta técnica em azul |

Cada perfil diz quais estilos a marca aceita.

## Sua marca

Copie `clientes/_modelo/` para `clientes/<sua-marca>/` e preencha. O exemplo pronto é `clientes/exemplo/`, de uma loja fictícia. Fontes pagas nunca entram no repositório: o perfil aponta para o caminho instalado na sua máquina.

## Comandos

```bash
uv run pauta --help                 # todos os comandos
uv run pauta estilos --cliente exemplo
uv run pauta calendario --inicio 2026-12-01 --fim 2026-12-31 --especial 2026-12-15
uv run pytest -q                    # testes
```

## Créditos

Pintura em aquarela a partir de [claude-drawing](https://github.com/cloveric/claude-drawing-skill) (MIT). Transições de vídeo do [HyperFrames](https://github.com/heygen-com/hyperframes) (Apache-2.0). Checklist de texto adaptado de [instagram-skills](https://github.com/sergebulaev/instagram-skills) e estrutura da estratégia de [social-media-skills](https://github.com/blacktwist/social-media-skills) (MIT). Detalhes em [NOTICE](NOTICE).

## Licença

[MIT](LICENSE)
