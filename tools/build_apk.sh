#!/usr/bin/env bash
# Сборка APK «Нас двое».
#
#   RENPY_SDK=/путь/к/renpy-8.5.3-sdk tools/build_apk.sh [папка_назначения]
#
# Нужно: Ren'Py 8.5.3 SDK + RAPT (rapt/ внутри SDK) с установленным Android SDK
# (rapt/android.py installsdk), JDK 21. Ключи подписи — novel/android.keystore и
# novel/bundle.keystore (лежат в репозитории, чтобы обновления ставились поверх).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SDK="${RENPY_SDK:?укажи RENPY_SDK — путь к renpy-8.5.3-sdk}"
DEST="${1:-$ROOT/dist}"

mkdir -p "$DEST"

# Пересобрать служебную графику и звук, если их нет.
[ -f "$ROOT/novel/game/gui/textbox.png" ] || python3 "$ROOT/tools/make_gui.py"
[ -f "$ROOT/novel/game/audio/sfx/sms.ogg" ] || python3 "$ROOT/tools/make_sfx.py"

# Аудио-имена и проверка скриптов.
python3 "$ROOT/tools/gen_audio_defs.py"
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy "$SDK/renpy.sh" "$ROOT/novel" lint

# Сборка.
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
    "$SDK/renpy.sh" "$SDK/launcher" android_build "$ROOT/novel" --destination "$DEST"

ls -la "$DEST"
