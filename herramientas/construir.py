"""Construye los archivos livianos que usa el sitio publicado. Solo usa la biblioteca estándar.

    python herramientas/construir.py

Se editan siempre los originales (css/styles.css, js/*.js y los HTML); este script regenera:
  - css/min/<pagina>.css: el CSS minificado de cada página, sin las reglas que esa página no usa
    (se respeta el orden original, así la cascada no cambia).
  - En el Inicio ese CSS va dentro del HTML (<style>): la primera pantalla no espera otro archivo.
  - js/min/*.js: el JavaScript sin comentarios ni sangrías.
  - arranque.js va dentro de cada HTML (es chico y tiene que correr antes de pintar).
  - _headers: las huellas (sha256) de lo que va dentro del HTML, para la política de seguridad.

En los HTML, lo que está entre <!-- construir:... --> y <!-- /construir --> lo escribe este script.
"""
import base64
import hashlib
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CSS_FUENTE = RAIZ / 'css' / 'styles.css'
PAGINAS = {  # archivo HTML → nombre corto
    'index.html': 'inicio', 'carta.html': 'carta', 'pedir.html': 'pedir', 'reservar.html': 'reservar',
    'noches-de-show.html': 'noches', 'historia.html': 'historia', 'contacto.html': 'contacto',
}
CSS_EN_LINEA = {'inicio'}  # páginas con el CSS dentro del HTML


# ---------- CSS ----------
def proteger_cadenas(texto):
    """Reemplaza las cadenas entre comillas por marcas, para minificar sin tocarlas."""
    cadenas = []

    def guardar(m):
        cadenas.append(m.group(0))
        return f'\x00{len(cadenas) - 1}\x00'
    return re.sub(r"'[^'\n]*'|\"[^\"\n]*\"", guardar, texto), cadenas


def restaurar_cadenas(texto, cadenas):
    return re.sub(r'\x00(\d+)\x00', lambda m: cadenas[int(m.group(1))], texto)


def min_declaraciones(cuerpo):
    cuerpo = re.sub(r'\s+', ' ', cuerpo).strip()
    cuerpo = re.sub(r'\s*([{};:,])\s*', r'\1', cuerpo)
    cuerpo = re.sub(r'(?<![\w.])0(\.\d)', r'\1', cuerpo)  # 0.5 → .5
    cuerpo = re.sub(r';}', '}', cuerpo)
    return cuerpo.rstrip(';')


def min_selector(sel):
    sel = re.sub(r'\s+', ' ', sel).strip()
    return re.sub(r'\s*([,>~+])\s*', r'\1', sel)


def min_prelude(pre):
    pre = re.sub(r'\s+', ' ', pre).strip()
    return re.sub(r'\(\s*([\w-]+)\s*:\s*', r'(\1:', pre).replace(' )', ')')


def analizar(texto, i=0):
    """Devuelve una lista de nodos: ('regla', selector, cuerpo) o ('at', prelude, hijos|cuerpo)."""
    nodos = []
    n = len(texto)
    while i < n:
        while i < n and texto[i].isspace():
            i += 1
        if i >= n:
            break
        if texto[i] == '}':
            return nodos, i + 1
        j = i
        while texto[j] not in '{;':
            j += 1
        prelude = texto[i:j].strip()
        if texto[j] == ';':  # @charset / @import (no hay, pero por las dudas)
            nodos.append(('suelto', prelude, None))
            i = j + 1
            continue
        anidado = re.match(r'@(media|supports|layer|container)\b', prelude)
        if anidado:
            hijos, i = analizar(texto, j + 1)
            nodos.append(('at', prelude, hijos))
        else:
            profundidad, k = 1, j + 1
            while profundidad:
                if texto[k] == '{':
                    profundidad += 1
                elif texto[k] == '}':
                    profundidad -= 1
                k += 1
            nodos.append(('regla', prelude, texto[j + 1:k - 1]))
            i = k
    return nodos, i


def sin_negaciones(sel):
    """Quita el contenido de :not(), :is() y :where(): esas clases no son obligatorias."""
    salida, i = '', 0
    while i < len(sel):
        m = re.match(r':(not|is|where)\(', sel[i:])
        if m:
            profundidad, k = 1, i + len(m.group(0))
            while profundidad:
                profundidad += {'(': 1, ')': -1}.get(sel[k], 0)
                k += 1
            i = k
            continue
        salida += sel[i]
        i += 1
    return salida


def selector_usado(sel, fichas):
    clases = re.findall(r'\.(-?[A-Za-z_][\w-]*)', sin_negaciones(sel))
    return all(c in fichas for c in clases)


def podar(nodos, fichas):
    salida = []
    for tipo, pre, cont in nodos:
        if tipo == 'at':
            hijos = podar(cont, fichas)
            if hijos:
                salida.append((tipo, pre, hijos))
        elif tipo == 'regla' and not pre.startswith('@'):
            selectores = [s for s in pre.split(',') if selector_usado(s, fichas)]
            if selectores:
                salida.append((tipo, ','.join(selectores), cont))
        else:
            salida.append((tipo, pre, cont))
    return salida


def escribir(nodos):
    partes = []
    for tipo, pre, cont in nodos:
        if tipo == 'at':
            partes.append(f'{min_prelude(pre)}{{{escribir(cont)}}}')
        elif tipo == 'suelto':
            partes.append(min_prelude(pre) + ';')
        elif pre.startswith('@keyframes'):
            partes.append(f'{min_prelude(pre)}{{{min_declaraciones(cont)}}}')
        elif pre.startswith('@'):
            partes.append(f'{min_prelude(pre)}{{{min_declaraciones(cont)}}}')
        else:
            partes.append(f'{min_selector(pre)}{{{min_declaraciones(cont)}}}')
    return ''.join(partes)


def quitar_keyframes_sin_uso(nodos, texto_usado):
    salida = []
    for tipo, pre, cont in nodos:
        if tipo == 'regla' and pre.startswith('@keyframes'):
            nombre = pre.split()[1]
            if not re.search(rf'(?<![\w-]){re.escape(nombre)}(?![\w-])', texto_usado):
                continue
        if tipo == 'at':
            cont = quitar_keyframes_sin_uso(cont, texto_usado)
        salida.append((tipo, pre, cont))
    return salida


def css_de_pagina(arbol, fichas):
    podado = podar(arbol, fichas)
    sin_kf = lambda ns: [(t, p, sin_kf(c) if t == 'at' else c) for t, p, c in ns if not (t == 'regla' and p.startswith('@keyframes'))]
    usado = escribir(sin_kf(podado))
    return escribir(quitar_keyframes_sin_uso(podado, usado))


# ---------- JS ----------
PREVIO_REGEX = set('(,=:[!&|?{};+-*%<>~^')


def min_js(fuente):
    """Quita comentarios, sangrías y renglones vacíos. No toca cadenas, plantillas ni regex."""
    out, i, n = [], 0, len(fuente)
    pila = []  # 'tpl' dentro de una plantilla, 'expr' dentro de ${ }
    llaves = []  # profundidad de llaves al abrir cada ${
    profundidad = 0
    ultimo = ''  # último carácter significativo emitido en código
    inicio_linea = True
    while i < n:
        c = fuente[i]
        en_tpl = pila and pila[-1] == 'tpl'
        if en_tpl:
            if c == '\\':
                out.append(fuente[i:i + 2]); i += 2; continue
            if c == '`':
                pila.pop(); out.append(c); i += 1; ultimo = '`'; continue
            if fuente.startswith('${', i):
                pila.append('expr'); llaves.append(profundidad); out.append('${'); i += 2; ultimo = '{'; continue
            out.append(c); i += 1; continue
        if inicio_linea and c in ' \t':
            i += 1; continue
        if c == '\n':
            if out and out[-1] != '\n':
                out.append('\n')
            inicio_linea = True; i += 1; continue
        inicio_linea = False
        if fuente.startswith('//', i):
            while i < n and fuente[i] != '\n':
                i += 1
            while out and out[-1] in ' \t':
                out.pop()
            continue
        if fuente.startswith('/*', i):
            fin = fuente.index('*/', i + 2)
            i = fin + 2
            while out and out[-1] in ' \t':
                out.pop()
            continue
        if c in '\'"':
            j = i + 1
            while fuente[j] != c:
                j += 2 if fuente[j] == '\\' else 1
            out.append(fuente[i:j + 1]); i = j + 1; ultimo = c; continue
        if c == '`':
            pila.append('tpl'); out.append(c); i += 1; continue
        if c == '/' and (ultimo in PREVIO_REGEX or ultimo == '' or re.search(r'\b(return|typeof|case|in|of)\s*$', ''.join(out[-12:]))):
            j, clase = i + 1, False
            while True:
                d = fuente[j]
                if d == '\\':
                    j += 2; continue
                if d == '[':
                    clase = True
                elif d == ']':
                    clase = False
                elif d == '/' and not clase:
                    break
                j += 1
            j += 1
            while j < n and fuente[j].isalpha():
                j += 1
            out.append(fuente[i:j]); i = j; ultimo = '/'; continue
        if c == '{':
            profundidad += 1
        elif c == '}':
            if pila and pila[-1] == 'expr' and llaves[-1] == profundidad:
                pila.pop(); llaves.pop(); out.append('}'); i += 1; continue
            profundidad -= 1
        out.append(c)
        if not c.isspace():
            ultimo = c
        i += 1
    return ''.join(out).strip() + '\n'


# ---------- HTML ----------
def huella(texto):
    return "'sha256-" + base64.b64encode(hashlib.sha256(texto.encode('utf-8')).digest()).decode() + "'"


def reemplazar_bloque(html, clave, nuevo):
    patron = re.compile(r'(<!-- construir:' + clave + r'(?: [^>]*)? -->\n)(.*?)(\s*<!-- /construir -->)', re.S)
    m = patron.search(html)
    if not m:
        sys.exit(f'Falta el bloque construir:{clave}')
    sangria = re.search(r'([ \t]*)<!-- construir:' + clave, html).group(1)
    return html[:m.start(2)] + sangria + nuevo + html[m.end(2):]


def main():
    fuente_css = re.sub(r'/\*.*?\*/', '', CSS_FUENTE.read_text(encoding='utf-8'), flags=re.S)
    protegido, cadenas = proteger_cadenas(fuente_css)
    arbol, _ = analizar(protegido)

    (RAIZ / 'css' / 'min').mkdir(exist_ok=True)
    (RAIZ / 'js' / 'min').mkdir(exist_ok=True)
    aviso_js = '/* Generado por herramientas/construir.py: editar el original en js/. */\n'

    for js in sorted((RAIZ / 'js').glob('*.js')):
        if js.name == 'arranque.js':
            continue
        (RAIZ / 'js' / 'min' / js.name).write_text(aviso_js + min_js(js.read_text(encoding='utf-8')), encoding='utf-8', newline='\n')

    arranque = min_js((RAIZ / 'js' / 'arranque.js').read_text(encoding='utf-8')).strip()
    # Huella con finales de línea LF y CRLF: Git en Windows puede cambiarlos al bajar el repositorio.
    huellas_estilo, huellas_script = set(), {huella(arranque), huella(arranque.replace('\n', '\r\n'))}

    for archivo, nombre in PAGINAS.items():
        ruta = RAIZ / archivo
        html = ruta.read_text(encoding='utf-8')
        m = re.search(r'<!-- construir:js ([^>]*) -->', html)
        scripts = m.group(1).split()
        textos = [html, (RAIZ / 'js' / 'arranque.js').read_text(encoding='utf-8')]
        textos += [(RAIZ / 'js' / f'{s}.js').read_text(encoding='utf-8') for s in scripts]
        fichas = set(re.findall(r'[A-Za-z0-9_-]+', '\n'.join(textos)))

        css = restaurar_cadenas(css_de_pagina(arbol, fichas), cadenas)
        # Las rutas de styles.css son relativas a css/: se ajustan a donde queda cada CSS.
        prefijo = '' if nombre in CSS_EN_LINEA else '../../'
        css = re.sub(r"url\((['\"]?)\.\./", lambda m: f'url({m.group(1)}{prefijo}', css)
        if nombre in CSS_EN_LINEA:
            html = reemplazar_bloque(html, 'css', f'<style>{css}</style>')
            huellas_estilo.add(huella(css))
            (RAIZ / 'css' / 'min' / f'{nombre}.css').unlink(missing_ok=True)
        else:
            (RAIZ / 'css' / 'min' / f'{nombre}.css').write_text(css + '\n', encoding='utf-8', newline='\n')
            html = reemplazar_bloque(html, 'css', f'<link rel="stylesheet" href="css/min/{nombre}.css" />')

        atributo = ' data-inicio' if nombre == 'inicio' else ''
        html = reemplazar_bloque(html, 'arranque', f'<script{atributo}>{arranque}</script>')
        sangria = re.search(r'([ \t]*)<!-- construir:js', html).group(1)
        etiquetas = f'\n{sangria}'.join(f'<script src="js/min/{s}.js"></script>' for s in scripts)
        html = reemplazar_bloque(html, 'js', etiquetas)
        ruta.write_text(html, encoding='utf-8', newline='')
        print(f'{archivo:22} css {len(css):6} bytes {"(en el HTML)" if nombre in CSS_EN_LINEA else ""}')

    cabeceras = RAIZ / '_headers'
    texto = cabeceras.read_text(encoding='utf-8')
    estilo = ' '.join(["'self'"] + sorted(huellas_estilo))
    script = ' '.join(["'self'"] + sorted(huellas_script))
    texto = re.sub(r"style-src [^;]*;", f'style-src {estilo};', texto)
    texto = re.sub(r"script-src [^;]*;", f'script-src {script};', texto)
    cabeceras.write_text(texto, encoding='utf-8', newline='')
    print('_headers actualizado')


if __name__ == '__main__':
    main()
