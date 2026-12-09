# Entrega: prevención de fraude laboral (8 dic 2026)

Rama: `hugo` · base `c8656aa`. Sin commit ni push.

## Archivos
- `prevencion-fraude-laboral.html` (nuevo): comunicado oficial firmado por VMS Energy de México, señales de fraude, fuentes oficiales de vacantes (carreras.html y perfil de OCC, con códigos QR), canales oficiales, proceso de reclutamiento, formulario de verificación/reporte y FAQ (FAQPage, BreadcrumbList, WebPage en JSON-LD).
- `assets/descargas/Comunicado_Fraude_Laboral_VMS_Energy.pdf` y `Official_Notice_Job_Fraud_VMS_Energy.pdf` (nuevos): comunicado gráfico en español e inglés, ambos descargables desde la landing en las dos versiones del sitio; sus 3 QR verificados (carreras, OCC y esta landing).
- `assets/img/integridad/qr-vms-carreras.png` y `qr-vms-bolsa-trabajo-occ.png` (nuevos): QR verificados; apuntan a https://vmsenergy.com/carreras.html y https://www.occ.com.mx/empleos/bolsa-de-trabajo-VMS-ENERGY-DE-MEXICO-S-DE-RL-DE-CV.
- `vms-aviso.js` (nuevo): aviso de integridad en la parte superior de todas las páginas que cargan `vms-header.js`. Bilingüe según `lang`, cerrable por sesión, se apaga solo el 8 mar 2027 (`FIN`). No aparece en la propia landing. Mide clics con `data-cta="aviso-fraude-laboral"`.
- `vms-header.js`: carga `vms-aviso.js` (mismo patrón que `vms-language.js`; el generador lo enruta a `../vms-aviso.js` en `en/`).
- `carreras.html`: nota de prevención de fraude bajo la lista de vacantes.
- `sitemap.xml`: nueva URL en español.
- `scripts/english-translations.json`: 123 cadenas nuevas, agregadas al final sin reordenar.

## Formulario
Usa `data-vms-form-type="suggestions"` (llega al buzón de quejas y sugerencias) con los campos `Origen`, `Tipo_de_solicitud`, `Telefono`, `Contacto_reportado`, `Donde_vio_la_oferta` y capturas adjuntas. No requiere cambios de backend. Opcional para TI: crear un tipo `integrity_report` con asunto y destinatario propios.

## Inglés: bloqueo declarado
`build_english.py --build` estricto falla por deuda histórica (primera cadena: «Seleccione»), no por este cambio. En una copia aislada: base 418 pendientes → candidato 418 (cero nuevas). Con `--allow-missing` (solo vista previa) el build regenera ~109 archivos de `en/` por deriva previa, así que no se tocó `en/`. Se necesita que TI genere o autorice `en/prevencion-fraude-laboral.html`, `en/carreras.html`, `en/vms-header.js` y la entrada EN del sitemap. Los QR se comparten con la versión inglesa vía `../assets/img/integridad/`.

## Pruebas (copia aislada, local)
- `test_english.py` OK (9) · `check_english_authoring.py` OK · `test_seo_contract.py` OK (13) · `audit_english.py` sin errores.
- `audit_links.py`: sin enlaces rotos nuevos.
- Revisión visual ES escritorio/móvil (landing, aviso, carreras). Formulario no enviado (endpoint solo en staging/producción).

## Pendiente de validación interna
RH: proceso de reclutamiento y «correos terminan en @vmsenergy.com». Jurídico: texto del comunicado.

---

# Entrega 2 (separable): enlace permanente en el pie de página

Depende de la entrega 1 (la landing debe existir). Se puede revisar e integrar por separado.

## Alcance
- Enlace «Prevención de fraude laboral» → `prevencion-fraude-laboral.html` en el bloque legal del pie.
- 90 páginas con el pie estándar (`<nav aria-label="Avisos legales">`): insertado entre «Política Interna Antilavado» y «Buzón de sugerencias».
- 8 páginas con pie heredado en lista (`carrito-triol`, `checkout-triol`, `gracias-compra-triol`, `lp-cables-alta-tension`, `lp-cables-ehv`, `lp-cables-fv`, `lp-esp-cables`, `lp-kei-cable-potencia`) y la plantilla `partials/footer.html`: insertado después de «Política Antisoborno», con el mismo estilo de sus vecinos.
- Páginas protegidas `catalogo-proyectos.html` y `proyectos-vms.html`: **sin cambios**, conforme a CLAUDE.md §6.
- Sin pie legal y sin cambios: `404.html`, `especialidad_servicio.html` (redirección), `stand-rim-2026*.html`, `tabla-decision-conceptos.html`.
- Cada archivo conserva su codificación de entidades y sus fines de línea.

## Inglés
La cadena ya está traducida («Job scam prevention»). En copia aislada el build (vista previa) la propaga a los pies de `en/` sin nuevas pendientes. `en/` no se tocó: requiere el mismo build autorizado por TI de la entrega 1.

## Pruebas (copia aislada, local)
`test_english.py` OK · `check_english_authoring.py` OK · `test_seo_contract.py` OK · `audit_english.py` sin errores · `audit_links.py` sin enlaces rotos nuevos · sin duplicados del enlace · revisión visual del pie estándar (escritorio/móvil) y del pie heredado. `validate_pr_diff.py` requiere `BASE_SHA`/`HEAD_SHA` del CI y no se ejecutó localmente.
