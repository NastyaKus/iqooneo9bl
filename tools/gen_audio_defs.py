#!/usr/bin/env python3
"""Перегенерирует novel/game/core/audio.rpy по файлам в audio/ и проверяет,
что все m_/s_/a_ имена, используемые в скриптах, существуют. Код выхода 1 — если нет."""
import os, re, sys
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "novel", "game")
lines = ["## Сгенерировано tools/gen_audio_defs.py — не редактировать руками.",
         "## Музыка — Кирилл (Suno) и его темы Ии; эффекты — tools/make_sfx.py.", ""]
defined = set()
for d, pre in [("music", "m_"), ("sfx", "s_"), ("amb", "a_")]:
    for f in sorted(os.listdir(os.path.join(G, "audio", d))):
        if f.endswith(".ogg"):
            name = pre + f[:-4]
            defined.add(name)
            lines.append('define audio.%s = "audio/%s/%s"' % (name, d, f))
    lines.append("")
open(os.path.join(G, "core", "audio.rpy"), "w").write("\n".join(lines))
used = {}
for root, _, files in os.walk(G):
    for f in files:
        if f.endswith(".rpy") and "audio.rpy" not in f:
            for i, line in enumerate(open(os.path.join(root, f)), 1):
                for m in re.finditer(r"\b(play|queue)\s+\w+\s+([msa]_\w+)", line):
                    used.setdefault(m.group(2), []).append("%s:%d" % (os.path.relpath(os.path.join(root, f), G), i))
missing = {k: v for k, v in used.items() if k not in defined}
for k, v in sorted(missing.items()):
    print("НЕТ ФАЙЛА:", k, "->", ", ".join(v))
# прямые пути к файлам
for root, _, files in os.walk(G):
    for f in files:
        if f.endswith(".rpy"):
            for i, line in enumerate(open(os.path.join(root, f)), 1):
                for m in re.finditer(r'"(audio/[\w/]+\.ogg)"', line):
                    if not os.path.exists(os.path.join(G, m.group(1))):
                        print("НЕТ ФАЙЛА:", m.group(1), "->", "%s:%d" % (f, i)); missing[m.group(1)] = 1
print("audio defs: %d, используется: %d, отсутствует: %d" % (len(defined), len(used), len(missing)))
sys.exit(1 if missing else 0)
