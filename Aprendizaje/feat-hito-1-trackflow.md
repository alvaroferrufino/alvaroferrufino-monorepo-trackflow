# Integración de Hito 1 en el monorepo

**Nombre de la rama:** `feat/hito-1-trackflow`

> La fuente principal para el alcance es el commit `b735d6e`.
> La integración de archivos no equivale a revalidar cada comportamiento.

## 1. Qué significa integrar

Un monorepo es un repositorio que contiene varios proyectos relacionados.
Imagina una biblioteca común que reúne cuadernos de varios equipos.
Integrar significa incorporar una entrega a esa biblioteca con su estructura.
No significa necesariamente convertirla en un único programa ni volver a probarla entera.

## 2. Cambio registrado

El commit `b735d6e` se titula “feat(hito-1): integrate hito-1-trackflow into monorepo”.
El resumen del commit enumera 68 archivos y 4102 líneas añadidas.
El contenido quedó bajo `hito-1-trackflow/`.
El commit incorpora documentación, páginas y utilidades del proyecto previo.
Entre las páginas incluidas están `index.html`, `application.html` y `careers.html`.
También incluye `pickup-point.html`, `public-forms.js` y `validation.js`.
La carpeta incluye `language-switcher.js` y un `package.json` propio.
Se incorporan guías README y directorios base de varias áreas del proyecto.
El commit incorpora un recurso de imagen; no se documenta aquí su contenido.

El listado de archivos contiene la carpeta `hito-1-trackflow/uis/`.
También hay subcarpetas de agentes, datos, docs, infraestructura y otras áreas.
No se deduce de esos directorios vacíos o guías que todos sean servicios activos.
La nota evita enumerar rutas no necesarias como si cada una fuera un programa ejecutable.

## 3. Para qué sirve la integración

El proyecto Hito 1 pasa a estar versionado dentro del repositorio común.
Esto facilita que el equipo consulte el material junto con el resto del monorepo.
La estructura deja identificada la entrega en su propio directorio.
El cambio se conserva en Git como una unidad que se puede revisar históricamente.

## 4. Conceptos útiles

Git es un sistema que registra cambios y permite volver a versiones anteriores.
Un commit es una fotografía de cambios con un identificador y un mensaje.
Una ruta es la ubicación de un archivo dentro del árbol del repositorio.
Un recurso estático, como HTML o una imagen, puede formar parte del proyecto
sin que el commit pruebe que se sirvió en un servidor.
Un paquete o aplicación ejecutable requiere instrucciones y entorno adecuados.
La presencia de `package.json` permite ver metadatos y scripts, no prueba ejecución.

## 5. Diagrama ASCII

```text
Entrega Hito 1 previa
        |
        | archivos y estructura versionados
        v
Directorio hito-1-trackflow/
        |
        +---- páginas HTML y scripts incluidos
        |
        +---- documentación y carpetas de referencia incluidas
        |
        v
Repositorio monorepo de TrackFlow
```

### Lectura paso a paso

1. El material de partida era una entrega identificada como Hito 1.
2. Git registra sus archivos bajo una carpeta dedicada.
3. Se incluyen páginas, scripts, guías y estructura de áreas del proyecto.
4. El repositorio común puede rastrear esa entrega junto a otros componentes.
5. El diagrama no afirma despliegue, conexión de servicios ni pruebas posteriores.

## 6. Qué se puede afirmar de las piezas

`hito-1-trackflow/index.html` y las otras páginas HTML forman parte del commit.
Los scripts `validation.js` y `public-forms.js` también aparecen en el diff.
La carpeta contiene documentación en inglés y español según el listado del commit.
Hay metadatos npm en `hito-1-trackflow/package.json`.
No se afirma qué comando exacto se ejecutó sobre esos scripts.
No se afirma un servicio HTTP ni un puerto añadido por este commit.
No se infiere que se copiara toda la historia Git del proyecto de origen.

## 7. Decisiones y fuera de alcance

- Se mantuvo la entrega identificable bajo `hito-1-trackflow/`.
- El alcance visible es la incorporación de archivos al monorepo.
- No se afirma una reescritura de las páginas ni migración funcional completa.
- No se afirma que se haya creado un backend en el commit.
- No se adjudican endpoints ni puertos de servicio.
- No se afirman despliegues, credenciales o pruebas de ejecución.
- No se concluye que todas las funciones heredadas se hayan revalidado.
- La existencia de carpetas de documentación no prueba que cada área tenga producto implementado.

## 8. Evidencia de verificación y límites

El historial local muestra el commit `b735d6e` en `origin/feat/hito-1-trackflow`.
El mensaje de commit describe la integración.
El resumen `git show --stat` muestra 68 archivos y 4102 inserciones.
Ese resumen respalda el alcance y la ubicación de los archivos.
No se consultó una salida de pruebas asociada a este commit.
No se ejecutaron aquí las páginas o scripts del Hito 1.
Por ello, la evidencia confirma contenido versionado, no comportamiento en navegador.
Tampoco confirma compatibilidad con una instalación actual ni despliegue.

Una validación posterior tendría que seguir la guía real del subproyecto,
seleccionar pruebas existentes y guardar sus resultados con el entorno usado.
Esta nota no inventa un comando de prueba porque no consta su ejecución.

## 9. Aprendizajes

- Reunir código y validar su comportamiento son tareas diferentes.
- Una carpeta dedicada reduce la confusión entre proyecto antiguo y monorepo.
- Un resumen de commit aporta evidencia de alcance y conteo, no de calidad funcional.
- Conviene conservar los nombres de rama y commit exactos para rastrear cambios.
- Los directorios de referencia no deben describirse como servicios activos sin evidencia.
- El contenido heredado merece una estrategia de pruebas propia si se modifica después.

## 10. Preguntas de entrevista

**¿Qué significa integrar Hito 1 en un monorepo?**

**Respuesta sencilla**
Poner los archivos de esa entrega dentro del repositorio común, en su propia carpeta.

**Respuesta profesional**
El commit `b735d6e` incorpora la estructura y los archivos de Hito 1 bajo
`hito-1-trackflow/`, haciendo que Git los gestione junto al monorepo.
Eso describe integración de repositorio, no revalidación funcional completa.

**¿Qué demuestra el commit `b735d6e`?**

**Respuesta sencilla**
Demuestra que se registró la incorporación de archivos, no que todo se ejecutó.

**Respuesta profesional**
El historial y su estadística verifican 68 rutas cambiadas y 4102 líneas añadidas.
Sin una salida de pruebas no puedo afirmar que las páginas o scripts pasaran validación.

**¿Por qué no basta con mover archivos para cerrar una integración?**

**Respuesta sencilla**
Porque después hay que comprobar que siguen funcionando en el nuevo lugar.

**Respuesta profesional**
El cambio de ubicación puede alterar rutas, dependencias o instrucciones de ejecución.
Se requiere verificación en el entorno destino; esa evidencia no está registrada aquí.

## 11. Resumen final

La rama `feat/hito-1-trackflow` integra una entrega amplia bajo un directorio propio.
El commit `b735d6e` es la evidencia histórica disponible.
No se infieren pruebas, despliegues, puertos ni resultados funcionales.
