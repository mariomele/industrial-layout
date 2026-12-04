# FreeCAD and Blender live (MCP) or from the command line

Read this when the user wants to work inside an open FreeCAD or Blender, or when an MCP does not respond.

## FreeCAD
Command line, always available: `"$FC" $K/fc_layout.py` with the variables `LAYOUT`, `VARIANTE`, `OUT`, `SYNC`.

MCP [freecad-mcp](https://github.com/neka-nat/freecad-mcp): installation and tools are in `~/.claude/skills/blender-product-video/references/freecad-mcp.md`. For the layout:
1. `get_rpc_status`. If it does not respond, FreeCAD is closed or the RPC server has not started (workbench **MCP Addon** → **Start RPC Server**). Ask the user to open it; meanwhile, work from the command line.
2. `execute_code` with the `exec(...)` line from phase 4 of SKILL.md. The document is called `Layout`; it is closed and rebuilt on every run.
3. `get_view` with `Isometric` and `Top` to show the result to the user.
4. The user moves and rotates the machines with the dragger (`Transform`) or by changing `Placement`. Only the plan position and the rotation around Z count: any tilt is lost.
5. `SYNC=1`: the poses go back into `layout.json`. Then run the checks and the plan (phase 3). Never the other way round: do not edit the FreeCAD document by hand and then regenerate it without SYNC, or the move is lost.

To check a suspected clash, look at the area with `get_view` and, if needed, measure with `execute_code` (`a.Shape.common(b.Shape).BoundBox`).

## Blender
Command line: `bl_layout.py` (phase 5). **With a Blender GUI open, the Metal GPU hangs when run from the command line**: close it first or use `--motore workbench`.

MCP: Blender 5.1 and later have the **MCP** extension from Blender Lab (Preferences → Extensions; the site is https://www.blender.org/lab/mcp-server/). The extension starts a local server in Blender. On Claude's side you need the MCP client described on that page, added with `claude mcp add` **only with the user's OK**. If it is not set up, work from the command line and save a `.blend` for the user to open.

Live, with the tool that runs Python in Blender:
```python
import sys; sys.argv = ['blender', '--', '<abs>/layout.json', '<abs>/layout_A.blend', '--variante', 'A']
p = '<K>/bl_layout.py'; exec(open(p, encoding='utf-8').read(), {'__file__': p, '__name__': '__main__'})
```
Inside the GUI the script creates a new `Layout` scene and leaves the others alone. The machines are empty objects named after their id. If the user moves them, read `location.xy` (metres, ×1000 for mm) and `rotation_euler.z` (radians), write the poses back into `layout.json`, then regenerate.

## Which to use
| Need | FreeCAD | Blender |
|---|---|---|
| Exact 3D clashes, STEP for the engineering office | yes | no |
| Move machines by hand precisely | yes (numeric Placement) | yes, less precise |
| Scan of the building | no (too heavy) | yes |
| Renders, client views, GLB | no | yes |
