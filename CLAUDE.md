# Instrucciones de desarrollo del sitio vmsenergy.com

Acuerdos originales entre Jorge (TI y despliegue) y Hugo
(contenido), del 1 de diciembre de 2026.

Consolidacion operativa propuesta el 2 de diciembre de 2026,
tras la recuperacion de los PR #89 y #90.

Estas instrucciones aplican a desarrolladores y asistentes de IA.
No sustituyen los controles tecnicos de GitHub, CI/CD o AWS.

## 1. Responsabilidades y autorizaciones

- Hugo desarrolla contenido en la rama `hugo`.
- Jorge revisa, integra en `staging`, autoriza la promocion a
  `main` y administra los despliegues.
- Los asistentes utilizados para desarrollar contenido no deben
  hacer commits, push, merge ni despliegues por iniciativa propia.
- No modificar infraestructura, permisos, secretos, workflows,
  controles de validacion ni configuraciones AWS sin autorizacion
  expresa de TI.
- No deshabilitar controles para conseguir que una prueba pase.
- No borrar archivos sin autorizacion expresa.
- No utilizar nombres, logotipos ni proyectos que no esten
  publicados o validados por Direccion General.

## 2. Flujo de ramas

- `hugo`: desarrollo de contenido.
- `staging`: integracion y validacion previa a produccion.
- `main`: codigo autorizado para produccion.
- Antes de comenzar, verificar que `hugo` incorpora el ultimo
  `main` autorizado.
- Si existen cambios locales o divergencias, informar a TI.
  No utilizar reset destructivo, rebase o force-push para
  resolverlas automaticamente.
- No promover cambios directamente de `hugo` a produccion.
- Revisar el diff completo antes de entregar un cambio.
- No mezclar desarrollos independientes en una misma entrega.
- Conservar los fines de linea originales. El repositorio
  utiliza LF. No incluir cambios exclusivos de CRLF/LF.

## 3. El sitio es bilingue

Todo cambio de contenido en espanol debe tener su equivalente
en ingles antes de su promocion a produccion.

Esto incluye:

- Texto visible, encabezados, botones y enlaces.
- Menus, submenus y footer.
- Titulos, metadatos y descripciones SEO.
- Datos estructurados JSON-LD.
- Formularios, etiquetas y atributos accesibles.
- Preguntas frecuentes y contenido comercial.

Mantener equivalencia funcional, visual y semantica entre idiomas.
No traducir marcas, identificadores tecnicos ni nombres propios
cuando corresponda conservarlos.

## 4. Generador de ingles

El directorio `en/` se genera mediante `scripts/build_english.py`.

El flujo normal de trabajo es:

1. Ejecutar `python scripts/build_english.py --collect`.
2. Revisar las cadenas nuevas o modificadas.
3. Incorporar sus traducciones en
   `scripts/english-translations.json`.
4. Utilizar `scripts/english-overrides.json` para traducciones
   editoriales que deban conservarse.
5. Ejecutar `python scripts/build_english.py --build` sin
   `--allow-missing` cuando la compilacion estricta sea viable.
6. Verificar los archivos ingleses, las traducciones y el diff.
7. Comprobar que las cadenas introducidas por el cambio ya no
   aparezcan como pendientes.

No editar manualmente `en/` como procedimiento habitual.

Si la deuda historica impide una compilacion estricta, informar
a TI. Una actualizacion selectiva de archivos ingleses solo
puede realizarse mediante un procedimiento revisado y autorizado
por TI, con pruebas y sincronizacion del diccionario compartido.

No utilizar `--allow-missing` como mecanismo para autorizar una
publicacion. Es exclusivamente una opcion de previsualizacion.

No ejecutar `--prune` ni traducciones masivas sin autorizacion.

No enviar informacion privada, credenciales o datos internos a
servicios externos de traduccion.

## 5. Deuda historica de traducciones

La recuperacion de diciembre de 2026 identifico 416 cadenas
pendientes historicas en su revision de referencia.

Esta cifra es una evidencia historica, no una constante ni una
autorizacion para introducir traducciones incompletas.

Para cada entrega:

- Obtener un inventario nuevo sobre la revision base.
- Obtener otro inventario sobre el candidato.
- Comparar los conjuntos exactos de cadenas pendientes.
- Traducir todas las cadenas nuevas introducidas por el cambio.
- Exigir cero nuevas cadenas pendientes antes de la promocion.
- No modificar traducciones historicas ajenas al alcance sin
  autorizacion.
- No regenerar masivamente el sitio para ocultar diferencias.

`scripts/english-pending.json` es un inventario generado.
No es el diccionario oficial ni una fuente de traducciones.

El inventario historico de Hugo con 426 elementos corresponde
a una revision anterior y no debe considerarse vigente.

Generar inventarios en un entorno aislado. No incluir archivos
temporales o inventarios obsoletos en futuras promociones.

Si no es posible completar el ingles, declarar expresamente
el bloqueo y entregar las traducciones propuestas a TI.
El cambio no debe promocionarse incompleto a produccion.

## 6. Menus, enlaces y paginas protegidas

El menu esta incorporado en cada pagina del sitio.

Los cambios de navegacion deben propagarse a todas las paginas
aplicables, tanto en espanol como en ingles.

Excepciones protegidas:

- `catalogo-proyectos.html`
- `proyectos-vms.html`

No modificar estas dos paginas en cambios destinados a
produccion, ni siquiera para propagar menus o footers.

Cualquier excepcion requiere revision y autorizacion de TI.

La proteccion contra modificaciones no implica eliminar estas
paginas del sitemap ni retirarlas de produccion.

Los enlaces en ingles deben apuntar a la pagina inglesa
correspondiente, respetando sus nombres canonicos y aliases.

No introducir enlaces hacia paginas inexistentes.

Verificar navegacion real en escritorio y movil.

## 7. SEO y recursos graficos

Preservar los contratos SEO establecidos:

- Canonical y hreflang reciprocos.
- x-default cuando corresponda.
- Sitemap y robots.txt.
- Redirecciones historicas aprobadas.
- Paginas 404 y rutas canonicas.
- Datos estructurados validos.

No eliminar URLs existentes ni alterar redirecciones sin
revision de TI.

Las paginas nuevas deben incorporarse correctamente al
sitemap y a la navegacion bilingue.

Validar rutas relativas de imagenes, CSS, JavaScript,
fuentes, srcset y propiedades CSS personalizadas.

Considerar las diferencias entre rutas relativas al documento
y rutas relativas a una hoja de estilos externa.

Comprobar la carga de imagenes, fondos CSS, carruseles y
variantes responsivas.

No utilizar parametros UTM para navegacion interna.
Preservar los atributos data-cta establecidos para medicion.

## 8. Validaciones previas a la entrega

Realizar las pruebas oficiales del repositorio y las pruebas
dirigidas correspondientes al alcance del cambio.

Comprobar como minimo:

- Diff limpio, sin modificaciones accidentales.
- Ausencia de cambios en paginas protegidas.
- Cero nuevas cadenas pendientes.
- Paridad ES/EN.
- Contratos SEO.
- Recursos graficos y enlaces.
- Navegacion en escritorio y movil.
- Formularios o interacciones afectados.
- Compatibilidad con staging y produccion.

Consultar la documentacion tecnica existente:

- `docs/english-version.md`
- `docs/PR-VALIDATION.md`
- `docs/PR-READINESS-AUDIT.md`
- `docs/INCREMENTAL-DEPLOY-V1.md`
- `docs/INCREMENTAL-CUTOVER-V4.md`
- `docs/seo-legacy-redirects.md`

No declarar una prueba aprobada si no fue ejecutada.
Distinguir pruebas locales, CI remoto, staging y produccion.

## 9. Promocion y despliegue

No fusionar un PR con validaciones obligatorias fallidas,
pendientes o ausentes.

Una excepcion operativa requiere autorizacion expresa de TI,
evidencia verificable y alcance exacto. No constituye permiso
para desactivar los controles establecidos.

El despliegue productivo utiliza el mecanismo incremental
aprobado por TI.

No realizar sincronizaciones completas de S3, eliminaciones
automaticas ni publicaciones manuales alternativas.

Antes de promover contenido, revisar el plan incremental:

- Objetos nuevos.
- Objetos actualizados.
- Objetos eliminados.
- Paginas protegidas.
- Invalidaciones CloudFront.
- Bloqueos y alcance autorizado.

La aprobacion del codigo no sustituye la autorizacion
operativa del despliegue cuando esta sea necesaria.

## 10. Entrega y comunicacion

Cada entrega debe identificar:

- Rama y commit de referencia.
- Archivos modificados.
- Cambios de contenido y traducciones.
- Pruebas ejecutadas y resultados.
- Pendientes, limitaciones y riesgos.
- Cambios de SEO o navegacion.
- Dependencias o acciones requeridas de TI.

No afirmar que un cambio esta en produccion sin evidencia
del despliegue y de su validacion correspondiente.
