# Research log and sources

Collected while building the skill. Each item says what it supports and whether it was opened.

## Modeling (hard surface, vehicles)
- [3D Cars: Inside and Out (CGMasters)](https://cgmasters.com/3d-cars-inside-and-out-in-blender/): guide-mesh and subdivision course. Search snippet only. Vendor claims.
- [Master Car Creation review](https://www.carbodydesign.com/2018/09/master-car-creation-3d-course/2/): guide meshes and Shrinkwrap, read via the search result.
- [Hard Surface Modelling (GameDev.tv)](https://gamedev.tv/courses/blender-hard-surface): topology and modifiers. Search snippet only.
- [Blender Artists, Hard Surface Modeling Ep. 8](https://blenderartists.org/t/hard-surface-modeling-in-blender-ep-8/1627248): SubD sharp edges. Search snippet only.
- [Blender Artists, Surface smoothness while modelling car](https://blenderartists.org/t/surface-smoothness-while-modelling-car/657093): Shift+E crease and quads. Search snippet only.

## bpy API and versions
- [Blender 5.0 Python change log](https://docs.blender.org/api/5.0/change_log.html): BLOCKED in this session (DNS). Snippet only.
- [Blender 5.0 Python API notes](https://developer.blender.org/docs/release_notes/5.0/python_api/): BLOCKED in this session. Snippet only.
- [Blender 5.1 Python API notes](https://developer.blender.org/docs/release_notes/5.1/python_api/): snippet only.

## Lighting and rendering
- [Packt, Generating studio lighting (Cycles)](https://www.packtpub.com/en-ru/product/photorealistic-materials-and-textures-in-blender-cycles-fourth-edition-15-9781805129639/chapter/chapter-11-lighting-a-scene-in-cycles/generating-studio-lighting): emission-based studio setup. Snippet only.
- [Creative Bloq, studio lighting tips](https://www.creativebloq.com/advice/top-5-studio-lighting-tips-for-3d-artists): reflections follow form. Snippet only.

## Headless and GUI
- [HPC guide, scaling Blender rendering](https://hpcdocs.hpc.arizona.edu/running_jobs/visualization/blender/scaling_up_blender_rendering/): Xvfb plus `blender -b`. Snippet only.
- [Blender devtalk, Unable to open display](https://devtalk.blender.org/t/blender-2-8-unable-to-open-a-display-by-the-rendering-on-the-background-cycles/8607/18): Eevee needs OpenGL, so it fails headless. Snippet only.
- [webdriver.io, Headless and Xvfb](https://webdriver.io/docs/headless-and-xvfb): general Xvfb usage. Snippet only.

## Ecosystem
- [blender-mcp (sandraschi)](https://github.com/sandraschi/blender-mcp): MCP server with a Blender add-on over TCP. Snippet only.
- [blender-ai-mcp](https://mcpservers.org/servers/patrykiti/blender-ai-mcp): discontinued per its page. Snippet only.

## Round 7 sources (autonomous search)
- [Mercedes-Benz SSK, Wikipedia](https://en.wikipedia.org/wiki/Mercedes-Benz_SSK): wheelbase about 2950 mm, length about 4240 mm, width about 1700 mm, height about 1730 mm. Used for roadster_v3 proportions. Other spec sites disagree on height (one lists 1250 mm), so the figure is approximate.
- [Vehiclesizes, SSK W06 roadster](https://www.vehiclesizes.com/cars/mercedes-benz/ssk/ssk-w06-roadster-1928): cross-check of the dimensions above. Its height conflicts with Wikipedia.
- [Lynda, Blender Vehicle Modeling: front fender](https://www.lynda.com/Blender-tutorials/Adding-detail-front-fender/180810/363893-4.html): fenders as separate pieces. Search snippet only.
- Cycle fenders were standard on SSK-style roadsters. The roadster_v3 fenders are standing rings, cut to the upper half, not cut arches.
