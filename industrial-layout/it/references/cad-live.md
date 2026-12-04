# FreeCAD e Blender dal vivo (MCP) o da riga di comando

Leggila quando l'utente vuole lavorare dentro FreeCAD o Blender aperti, o quando un MCP non risponde.

## FreeCAD
Riga di comando, sempre disponibile: `"$FC" $K/fc_layout.py` con le variabili `LAYOUT`, `VARIANTE`, `OUT`, `SYNC`.

MCP [freecad-mcp](https://github.com/neka-nat/freecad-mcp): installazione e strumenti in `~/.claude/skills/blender-product-video/references/freecad-mcp.md`. Per il layout:
1. `get_rpc_status`. Se non risponde: FreeCAD è chiuso o il server RPC non è partito (banco di lavoro **MCP Addon** → **Start RPC Server**). Chiedi all'utente di aprirlo; nel frattempo vai da riga di comando.
2. `execute_code` con la riga `exec(...)` della fase 4 di SKILL.md. Il documento si chiama `Layout`; a ogni giro viene chiuso e rifatto.
3. `get_view` con `Isometric` e `Top` per far vedere il risultato all'utente.
4. L'utente sposta e ruota le macchine con il trascinatore (`Transform`) o cambiando `Placement`. Solo la posizione in pianta e la rotazione attorno a Z contano: un'inclinazione viene persa.
5. `SYNC=1`: le pose tornano in `layout.json`. Poi controlli e pianta (fase 3). Mai il contrario: non modificare a mano il documento FreeCAD e poi rigenerarlo senza SYNC, perché si perde lo spostamento.

Per controllare un'interferenza sospetta guarda la zona con `get_view` e, se serve, misura con `execute_code` (`a.Shape.common(b.Shape).BoundBox`).

## Blender
Riga di comando: `bl_layout.py` (fase 5). **Con un Blender GUI aperto la GPU Metal da riga di comando si blocca**: chiudilo prima o usa `--motore workbench`.

MCP: in Blender 5.1 e successivi c'è l'estensione **MCP** di Blender Lab (Preferenze → Estensioni; il sito è https://www.blender.org/lab/mcp-server/). L'estensione apre un server locale in Blender; dal lato di Claude serve il client MCP descritto in quella pagina, da aggiungere con `claude mcp add` **solo con l'ok dell'utente**. Se non è configurato, lavora da riga di comando e salva un `.blend` che l'utente apre.

Dal vivo, con lo strumento che esegue Python in Blender:
```python
import sys; sys.argv = ['blender', '--', '<abs>/layout.json', '<abs>/layout_A.blend', '--variante', 'A']
p = '<K>/bl_layout.py'; exec(open(p, encoding='utf-8').read(), {'__file__': p, '__name__': '__main__'})
```
Dentro la GUI lo script crea una scena nuova `Layout` e lascia stare le altre. Le macchine sono oggetti vuoti con il nome dell'id: se l'utente le sposta, leggi `location.xy` (metri, ×1000 per i mm) e `rotation_euler.z` (radianti) e riscrivi le pose in `layout.json`, poi rigenera.

## Quale usare
| Serve | FreeCAD | Blender |
|---|---|---|
| Interferenze 3D esatte, STEP per l'ufficio tecnico | sì | no |
| Spostare macchine a mano con precisione | sì (Placement numerico) | sì, meno preciso |
| Scansione del locale | no (troppo pesante) | sì |
| Render, viste per il cliente, GLB | no | sì |
