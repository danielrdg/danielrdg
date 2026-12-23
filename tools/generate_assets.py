import json
import sys
from html import escape
from pathlib import Path

import uharfbuzz as hb

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
FONT_DIR = Path(sys.argv[1] if len(sys.argv) > 1 else "/usr/share/fonts/opentype/inter")
ICONS = json.loads((ROOT / "tools" / "icons.json").read_text())

THEMES = {
    "light": dict(surface="#f6f8fa", border="#d1d9e0", text="#1f2328", muted="#59636e", accent="#0a7d5a", bg="#ffffff"),
    "dark": dict(surface="#151b23", border="#3d444d", text="#f0f6fc", muted="#9198a1", accent="#3fd49a", bg="#0d1117"),
}


def load_font(name):
    face = hb.Face(hb.Blob.from_file_path(str(FONT_DIR / name)))
    return hb.Font(face), face.upem


FONTS = {
    "bold": load_font("InterDisplay-Bold.otf"),
    "semibold": load_font("Inter-SemiBold.otf"),
    "medium": load_font("Inter-Medium.otf"),
    "regular": load_font("Inter-Regular.otf"),
}


def number(value):
    return f"{value:.1f}".rstrip("0").rstrip(".")


def text(x, y, content, size, fill, weight="regular"):
    font, upem = FONTS[weight]
    scale = size / upem
    buffer = hb.Buffer()
    buffer.add_str(content)
    buffer.guess_segment_properties()
    hb.shape(font, buffer)
    commands = []
    cursor = x

    funcs = hb.DrawFuncs()
    origin = [0, 0]

    def point(px, py):
        return f"{number(origin[0] + px * scale)} {number(origin[1] - py * scale)}"

    funcs.set_move_to_func(lambda a, b, _: commands.append("M" + point(a, b)))
    funcs.set_line_to_func(lambda a, b, _: commands.append("L" + point(a, b)))
    funcs.set_cubic_to_func(
        lambda a, b, c, d, e, f, _: commands.append(f"C{point(a, b)} {point(c, d)} {point(e, f)}")
    )
    funcs.set_quadratic_to_func(lambda a, b, c, d, _: commands.append(f"Q{point(a, b)} {point(c, d)}"))
    funcs.set_close_path_func(lambda _: commands.append("Z"))

    for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
        origin[:] = [cursor + position.x_offset * scale, y - position.y_offset * scale]
        font.draw_glyph(info.codepoint, funcs)
        cursor += position.x_advance * scale
    return f'<path fill="{fill}" d="{"".join(commands)}"/>'


def svg(width, height, title, body, style=""):
    css = f"<style>{style}</style>" if style else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'role="img" aria-label="{escape(title)}">{css}{"".join(body)}</svg>\n'
    )


def node(x, y, radius, theme, filled=False):
    fill, stroke = (theme["accent"],) * 2 if filled else (theme["bg"], theme["muted"])
    return f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="3"/>'


def line(x1, y1, x2, y2, color, width=2):
    return f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{color}" stroke-width="{width}" fill="none"/>'


STEPS = ["Ticket", "Plan", "Build", "Test", "Review", "Draft PR", "Approval"]
APPROVAL = 6


def flow(theme, start, gap, y, radius, label_size, labelled):
    end = start + gap * (len(STEPS) - 1)
    build, review = start + gap * 2, start + gap * 4
    lift = radius * 4.4
    body = [
        line(start, y, end, y, theme["border"], 3),
        f'<path d="M{review} {y - radius}C{review} {y - lift} {build} {y - lift} {build} {y - radius}" '
        f'stroke="{theme["border"]}" stroke-width="3" stroke-dasharray="5 7" fill="none"/>',
        f'<circle class="run" cx="{start}" cy="{y}" r="{number(radius * 0.55)}" fill="{theme["accent"]}"/>',
    ]
    for index, label in enumerate(STEPS):
        approved = index == APPROVAL
        body.append(node(start + gap * index, y, radius, theme, approved))
        if index in labelled:
            body.append(
                text(
                    start + gap * index - radius, y + radius + label_size * 1.6, label, label_size,
                    theme["text"] if approved else theme["muted"], "semibold" if approved else "regular",
                )
            )
    style = (
        ".run{opacity:0}@media (prefers-reduced-motion:no-preference){.run{animation:run 9s linear infinite}}"
        f"@keyframes run{{0%{{transform:translateX(0);opacity:1}}75%,92%{{transform:translateX({gap * APPROVAL}px);opacity:1}}"
        f"100%{{transform:translateX({gap * APPROVAL}px);opacity:0}}}}"
    )
    return body, style


HERO_TITLE = (
    "Daniel Rodrigues, full-stack software engineer. Multi-agent orchestration and AI harness at Aegro. "
    "Porto Alegre, Brazil. Workflow: ticket, plan, build, test, review, draft PR, human approval."
)


def hero(theme):
    body = [
        text(0, 82, "Daniel Rodrigues", 88, theme["text"], "bold"),
        text(2, 146, "Full-stack software engineer", 38, theme["text"], "medium"),
        text(2, 194, "Multi-agent orchestration and AI harness at Aegro. Porto Alegre, Brazil.", 29, theme["muted"]),
    ]
    motif, style = flow(theme, 13, 172, 306, 11, 26, range(7))
    return svg(1200, 366, HERO_TITLE, body + motif, style)


def hero_mobile(theme):
    body = [
        text(0, 64, "Daniel Rodrigues", 70, theme["text"], "bold"),
        text(1, 116, "Full-stack software engineer", 34, theme["text"], "medium"),
        text(1, 166, "Multi-agent orchestration and AI harness", 27, theme["muted"]),
        text(1, 204, "at Aegro. Porto Alegre, Brazil.", 27, theme["muted"]),
    ]
    motif, style = flow(theme, 13, 78, 300, 11, 24, (0, 2, 4, 6))
    return svg(600, 356, HERO_TITLE, body + motif, style)


def glyph_lounge(t):
    cells = [(x, y) for y in (0, 26, 52) for x in (0, 26, 52)]
    return "".join(
        f'<rect x="{x}" y="{y}" width="18" height="18" rx="3" fill="{t["accent"] if (x, y) == (26, 26) else "none"}" '
        f'stroke="{t["accent"] if (x, y) == (26, 26) else t["muted"]}" stroke-width="3"/>'
        for x, y in cells
    )


def glyph_crew(t):
    paths = "".join(f'<path d="M9 35C35 35 32 {y} 58 {y}" stroke="{t["muted"]}" stroke-width="3" fill="none"/>' for y in (9, 35, 61))
    dots = "".join(node(61, y, 7, t | {"bg": t["surface"]}) for y in (9, 35, 61))
    return paths + node(9, 35, 8, t, True) + dots


def glyph_checklist(t):
    rows = ""
    for index, y in enumerate((9, 35, 61)):
        color = t["accent"] if index == 0 else t["muted"]
        rows += f'<path d="M2 {y}l6 6 11-12" stroke="{color}" stroke-width="3.5" fill="none"/>' + line(30, y, 70, y, color, 3)
    return rows


def glyph_voices(t):
    heights = (22, 44, 66, 34, 54, 18)
    return "".join(
        line(4 + i * 12.5, 35 - h / 2, 4 + i * 12.5, 35 + h / 2, t["accent"] if i == 2 else t["muted"], 4)
        for i, h in enumerate(heights)
    )


CARDS = {
    "maitre": ("maître", ["A terminal orchestrator for Claude", "Code, with a lounge to watch agents."], "TypeScript, early stage", glyph_lounge),
    "maitre-cli": ("maitre-cli", ["Run Claude Code agents as a crew,", "with failover between accounts."], "TypeScript", glyph_crew),
    "harness-me-up": ("harness-me-up", ["Audits a repository and gets it ready", "for coding agents."], "Agent skill", glyph_checklist),
    "elysium": ("elysium", ["The 24 voices of Disco Elysium,", "answering inside Claude Code."], "Claude Code plugin", glyph_voices),
}


def card(theme, name, lines, kind, glyph):
    body = [
        f'<rect x="1" y="1" width="598" height="248" rx="14" fill="{theme["surface"]}" stroke="{theme["border"]}" stroke-width="2"/>',
        text(34, 76, name, 42, theme["text"], "semibold"),
        *(text(34, 126 + i * 36, row, 27, theme["muted"]) for i, row in enumerate(lines)),
        f'<circle cx="41" cy="212" r="7" fill="{theme["accent"]}"/>',
        text(60, 220, kind, 24, theme["text"], "medium"),
        f'<g transform="translate(508 32) scale(0.8)">{glyph(theme)}</g>',
    ]
    return svg(600, 250, f"{name}: {' '.join(lines)}", body)


STACK = [
    ("Languages", [("Java", "openjdk"), ("TypeScript", "typescript"), ("JavaScript", "javascript")]),
    ("Backend", [("Spring Boot", "springboot"), ("OpenAPI", "openapiinitiative")]),
    ("Frontend and mobile", [("Angular", "angular"), ("React", "react"), ("Flutter", "flutter")]),
    ("Data", [("PostgreSQL", "postgresql"), ("MongoDB", "mongodb"), ("Supabase", "supabase")]),
    ("Tooling", [("Docker", "docker"), ("Git", "git"), ("Claude Code", "claudecode"), ("GitHub Actions", "githubactions")]),
]
STACK_TITLE = "Tech stack. " + " ".join(f"{group}: {', '.join(n for n, _ in items)}." for group, items in STACK)


def logo(x, y, name, slug, theme):
    return (
        f'<path transform="translate({x} {y - 24}) scale(1.25)" fill="{theme["text"]}" d="{ICONS[slug]}"/>'
        + text(x + 42, y, name, 25, theme["text"], "medium")
    )


def stack(theme):
    body = []
    for row, (group, items) in enumerate(STACK):
        top = row * 72
        if row:
            body.append(line(0, top, 1200, top, theme["border"]))
        body.append(text(0, top + 46, group, 26, theme["muted"]))
        body += [logo(290 + column * 226, top + 46, *item, theme) for column, item in enumerate(items)]
    return svg(1200, 72 * len(STACK), STACK_TITLE, body)


def stack_mobile(theme):
    body, y = [], 0
    for row, (group, items) in enumerate(STACK):
        if row:
            body.append(line(0, y, 600, y, theme["border"]))
        body.append(text(0, y + 42, group, 25, theme["muted"]))
        for index, item in enumerate(items):
            body.append(logo((index % 2) * 300, y + 94 + (index // 2) * 52, *item, theme))
        y += 126 + ((len(items) - 1) // 2) * 52
    return svg(600, y, STACK_TITLE, body)


def main():
    OUT.mkdir(exist_ok=True)
    for name, theme in THEMES.items():
        files = {
            "hero": hero(theme),
            "hero-mobile": hero_mobile(theme),
            "stack": stack(theme),
            "stack-mobile": stack_mobile(theme),
            **{f"card-{slug}": card(theme, *data) for slug, data in CARDS.items()},
        }
        for file, content in files.items():
            (OUT / f"{file}-{name}.svg").write_text(content)


if __name__ == "__main__":
    main()
