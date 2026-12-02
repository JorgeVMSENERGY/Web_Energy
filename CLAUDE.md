# Instrucciones para Claude en este repositorio (sitio vmsenergy.com)

Acordado con Jorge (despliegue) y Hugo (contenido) el 1-dic-2026.

## El sitio es bilingüe: todo cambio de texto en español debe tener su versión en inglés
- `en/` se genera con `scripts/build_english.py`; **no editar `en/` a mano**.
- Después de cambiar cualquier texto visible, meta, título o JSON-LD en una página en español:
  1. `python scripts/build_english.py --collect` → revisa `scripts/english-pending.json`.
  2. Agrega la traducción de **cada cadena nueva o modificada** en `scripts/english-translations.json`
     (o en `scripts/english-overrides.json` si es una traducción editorial que no debe reemplazarse).
  3. `python scripts/build_english.py --build` (sin `--allow-missing`).
  4. Verifica que las cadenas del cambio ya no estén en `english-pending.json` y que la página en `en/` muestre el inglés.
- Si no puedes completar el inglés, dilo explícitamente al entregar el cambio y deja las traducciones propuestas para Jorge.
- Los enlaces nuevos en el menú o en las páginas en inglés sólo cuando exista la página en `en/`.

## Flujo
- No hacer commits ni push: Hugo hace el commit en la rama `hugo`; Jorge revisa, pasa a `staging`/`main` y despliega.
- Antes de trabajar, verificar que la rama `hugo` tenga lo último de `main`.
- Conservar los fines de línea de cada archivo (el repositorio guarda LF). Un archivo «modificado» sólo por CRLF no se incluye en el commit.
- El menú está escrito dentro de cada página: un cambio de menú se propaga a todas las páginas que lo tienen.
- No borrar archivos; no usar nombres, logotipos ni proyectos que no estén ya publicados o validados por Dirección General.
