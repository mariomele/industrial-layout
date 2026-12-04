#!/bin/bash
# Checks the tools industrial-layout uses; prints OK/MANCA for each.
c() { if eval "$2" >/dev/null 2>&1; then echo "OK    $1"; else echo "MANCA $1 — $3"; fi; }
c uv "command -v uv" "brew install uv (obbligatorio)"
c FreeCAD "test -x /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd" "freecad.org (livelli intermedio/avanzato)"
c Blender "test -x ${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" "blender.org (livello avanzato, scansioni)"
c Chrome "test -x '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' || command -v chromium" "serve per i PDF dei fogli"
c dwg2dxf "command -v dwg2dxf" "brew install libredwg (solo per DWG)"
c pdftocairo "command -v pdftocairo" "brew install poppler (solo per PDF vettoriali)"
c import_model.py "test -f ~/.claude/skills/blender-product-video/scripts/import_model.py" "skill blender-product-video (modelli veri in Blender)"
