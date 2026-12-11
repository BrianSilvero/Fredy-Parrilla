# Construcción del sitio

El sitio publicado usa versiones livianas del CSS y del JavaScript. **Después de cambiar
`css/styles.css`, cualquier archivo de `js/` o los scripts de un HTML, hay que correr:**

```
python herramientas/construir.py
```

Solo usa Python (sin paquetes extra). Si no se corre, la web publicada sigue mostrando la versión anterior.

## Qué hace

- **CSS por página** (`css/min/<pagina>.css`): minificado y sin las reglas que esa página no usa.
  El orden de las reglas no cambia, así que el diseño queda igual.
- **Inicio**: su CSS va dentro de `index.html` (`<style>`), para que la primera pantalla no espere otro archivo.
- **JavaScript** (`js/min/*.js`): sin comentarios ni sangrías. El código no se toca.
- **`arranque.js`** va dentro de cada HTML: es chico y tiene que correr antes de pintar.
- **`_headers`**: actualiza las huellas `sha256` de lo que va dentro del HTML. Sin eso, la política de
  seguridad bloquearía el estilo del Inicio y el arranque.

## Qué no se edita a mano

- `css/min/`, `js/min/` y lo que está entre `<!-- construir:... -->` y `<!-- /construir -->` en los HTML.
- Para agregar o quitar un script de una página, cambiar la lista del comentario
  `<!-- construir:js data i18n ... -->` y volver a correr el script.

## Imágenes

La foto de portada y la de la pantalla de idioma salen de `img/galeria/exterior.jpg`, en WebP de
480, 800 y 1195 px (`exterior-*.webp`). Si se cambia la foto, regenerar esas tres versiones. Con un
original de 1920 px o más se puede sumar una versión grande para pantallas anchas.
