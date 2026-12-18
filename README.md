# R10 · Modelo 3D interactivo

Rehabilitació local · av. Roma 10 · Barcelona

Modelo 3D en el navegador (three.js r147) generado a partir de los planos del proyecto (PDF 30-11-26):
F1 muro cortina (1:200), B1 baños (1:50), P.P1 pavimentos, I.E1 iluminación e I.C1 clima.

## Ver el modelo

Abre `index.html` (portada con el menú: Plantas · Vista 3D · Renders). El modelo 3D está en `modelo3d.html`, un único archivo autónomo que funciona sin conexión.

### Publicarlo con GitHub Pages (necesario para el giroscopio del iPad)

1. Crea un repositorio nuevo en GitHub, por ejemplo `r10-3d`.
2. Sube el contenido de esta carpeta: `index.html`, `modelo3d.html`, `plantas.html`, `renders.html`, `README.md`, `.nojekyll` y las carpetas `assets/`, `planos/`, `renders/` y `fuente/`.
   Puedes hacerlo arrastrando los archivos en *Add file → Upload files*.
3. Ve a *Settings → Pages*. En *Source* elige *Deploy from a branch*, rama `main` y carpeta `/ (root)`, y guarda.
4. Al cabo de un minuto el modelo estará en `https://<tu-usuario>.github.io/r10-3d/`.

Como la página se sirve por https, en el iPad funciona el botón **Movimiento iPad** (giroscopio).
Ojo: GitHub Pages es público aunque el repositorio sea privado, salvo en los planes de pago de empresa.

## Qué incluye

- Muros, pilares (negros en fachada), núcleo y tabiques de baños a escala, con altura libre de 2,50 m.
- Muro cortina con vidrio, vidrio gris delante del panel, y panel de madera de veta vertical de 0,70 m × 1,5 cm.
- Pavimento porcelánico 60×60, borde porcelánico 60×20 con acabado madera y baños 30×30 antracita.
- Techo con bandeja Rejiband, tira LED, 18 apliques, downlights de baño y luces de emergencia.
- 12 splits de suelo blancos con rejillas.
- Cortinas de lamas verticales de 10 cm color crema, que se pueden recoger y orientar.
- Variante A con rasilla 28×14 en espiga, y variante B con tablero y franja en antracita.
- Modos de día (sol que entra por la fachada) y de noche (luces encendidas).
- Vistas 3D, Planta y Recorrer, con teclado, ratón, botones táctiles y giroscopio en iPad.

## Regenerar desde los planos (`fuente/`)

Hace falta Python 3 con `pymupdf`, `opencv-python-headless`, `numpy` y `scipy`, además de three.js 0.147.0 (`npm pack three@0.147.0`).
Los scripts se ejecutan en este orden: `extract.py` → `bath.py` → `geom.py` → `lights.py` → `clima.py` → `ao.py` → `build.py`.
`viewer.html` es la plantilla del visor y `build.py` incrusta en ella los datos (`*.json`) y three.js.
Las rutas de los scripts apuntan a carpetas temporales: ajústalas a tu equipo.
