# Materials and lighting

## Principled BSDF values (linear RGB)
| Material | Base color | Metallic | Roughness | Other |
|---|---|---|---|---|
| Car paint (red) | 0.7, 0.05, 0.05 | 0.8 | 0.25 | Coat weight 1.0, coat roughness 0.03 |
| Chrome | 0.9, 0.9, 0.9 | 1.0 | 0.1 | |
| Brushed aluminum | 0.8, 0.8, 0.8 | 1.0 | 0.35 | |
| Glass | 0.9, 0.95, 1.0 | 0 | 0.02 | Transmission 1.0, IOR 1.5 |
| Tire rubber | 0.02, 0.02, 0.02 | 0 | 0.8 | |
| Carbon fiber | 0.02, 0.02, 0.02 | 0 | 0.4 | Add a procedural weave later if it shows |
| Clay (grey review) | 0.5, 0.5, 0.5 | 0 | 0.6 | Use for shape review before paint |

- Roughness is the main lever. Real paint is never perfectly glossy: keep it above 0.05 except for chrome-like mirrors.
- Use metallic 0 or 1, not in between, except for worn edges.

## Studio lighting
- Three-point: key (large area, 45 degrees), fill (opposite side, weaker), rim (behind, for the silhouette).
- Light sizes 2–4 m. Bigger lights make softer shadows.
- Dark world (0.02–0.05) for the studio look of the reel's wireframe stage. A lighter world (0.3) gives a neutral reflection.
- For reflections on paint, add a few large panel lights (1 x 3 m) above the car.

## Track or environment shot
- Ground plane with an asphalt material (roughness 0.7, color 0.05).
- Sky: world color gradient or an HDRI if one is available. Do not invent an HDRI.
- Put the camera at 1.2–1.6 m height for a low, aggressive shot. Use a 35–50 mm lens.

## Cycles settings
- Preview: 16 samples, denoise on, 640x360.
- Final: 256–512 samples, denoise on, 1920x1080 (or the reel's aspect, 9:16 at 1080x1920 for a phone).
- Render time is set by the CPU. Keep a preview under about 1 minute.

## Composition
- Rule of thirds for the car. Leave headroom above the body.
- Show the front three-quarter view for the hero shot; the side profile for proportion checks.
- Motion or speed cues in the background (blurred track) help a static render.
