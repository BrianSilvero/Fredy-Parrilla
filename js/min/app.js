/* Generado por herramientas/construir.py: editar el original en js/. */
'use strict';
const sinMovimiento = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const esperar = (ms) => new Promise((resolver) => setTimeout(resolver, ms));
function iniciarIntro() {
const raiz = document.documentElement;
const intro = document.getElementById('intro');
if (!raiz.classList.contains('con-intro') || !intro) {
intro?.remove();
return;
}
const parametros = new URLSearchParams(location.search);
const volver = Object.values(PAGINAS).includes(parametros.get('volver')) ? parametros.get('volver') : null;
const formulario = intro.querySelector('#form-idioma');
const lista = intro.querySelector('#opciones-idioma');
const fondo = [...document.body.children].filter((el) => el !== intro);
fondo.forEach((el) => { el.inert = true; });
document.body.classList.add('intro-activa');
lista.querySelectorAll('input[name="idioma"]').forEach((radio) => { radio.checked = radio.value === idioma(); });
const pintarSugerencia = () => {
const movil = matchMedia('(pointer: coarse)').matches;
const nota = intro.querySelector('#intro-sugerido');
nota.dataset.i18n = movil ? 'intro.sugeridoMovil' : 'intro.sugerido';
nota.textContent = t(nota.dataset.i18n);
};
lista.addEventListener('change', (e) => {
cambiarIdioma(e.target.value, { guardar: false });
pintarSugerencia();
});
pintarSugerencia();
const mostrarIdiomas = () => {
intro.dataset.etapa = 'idioma';
intro.querySelector('#titulo-idioma').focus({ preventScroll: true });
};
const terminar = () => {
fondo.forEach((el) => { el.inert = false; });
document.body.classList.remove('intro-activa');
raiz.classList.remove('con-intro');
arrancarCarteles();
history.replaceState(null, '', location.pathname);
document.getElementById('contenido')?.focus({ preventScroll: true });
intro.addEventListener('transitionend', () => intro.remove(), { once: true });
intro.classList.add('saliendo');
setTimeout(() => intro.remove(), 600);
};
formulario.addEventListener('submit', async (e) => {
e.preventDefault();
cambiarIdioma(new FormData(formulario).get('idioma'));
intro.dataset.etapa = 'salida';
const minimo = sinMovimiento() ? 350 : 1300;
await Promise.all([
esperar(minimo),
Promise.race([document.fonts?.ready ?? Promise.resolve(), esperar(2000)]),
]);
if (volver && volver !== PAGINAS.inicio) location.href = volver;
else terminar();
});
mostrarIdiomas();
}
function iniciarCarrusel() {
const raiz = document.getElementById('carrusel');
if (!raiz) return;
const DURACION_PLATO = 6000;
const DURACION_FINAL = 9000;
const platos = NUESTROS_PLATOS;
const pista = raiz.querySelector('#carrusel-pista');
const pausa = raiz.querySelector('#carrusel-pausa');
const anterior = raiz.querySelector('#carrusel-ant');
const siguiente = raiz.querySelector('#carrusel-sig');
const anuncio = raiz.querySelector('#carrusel-anuncio');
let actual = 0;
let reproduciendo = !sinMovimiento();
let suspendido = false;
let enPantalla = true;
let slides = [];
const categoria = (p) => {
const c = CATEGORIAS.find((x) => x.id === p.cat);
return c ? tr(c.corto || c.nombre) : '';
};
const foto = (p) => h('span', { class: 'vslide-foto con-foto' },
h('img', { src: p.foto, alt: tr(p.nombre), loading: 'lazy', decoding: 'async' }));
const tarjeta = ({ clase = '', fotoEl, cat, nombre, desc, precio = null, href, textoVer, etiqueta }, i) => h('div', {
class: `vslide ${clase}`, dataset: { i: String(i) },
onClick: (e) => {
if (i === actual) return;
e.preventDefault();
ir(i, true);
},
},
fotoEl,
h('span', { class: 'vslide-pie' },
h('span', { class: 'vslide-cat' }, cat),
h('span', { class: 'vslide-nombre' }, nombre),
h('span', { class: 'vslide-desc' }, desc),
h('span', { class: 'vslide-fila' },
precio ? h('span', { class: 'vslide-precio' }, precio) : h('span'),
h('span', { class: 'vslide-acciones' },
h('a', { class: 'vslide-ver', href, 'aria-label': etiqueta }, h('span', {}, textoVer), icono('flecha'))))),
h('span', { class: 'vslide-barra', 'aria-hidden': 'true' }));
const marcar = () => {
slides.forEach((s, i) => {
const activa = i === actual;
s.classList.toggle('activa', activa);
s.setAttribute('aria-hidden', String(!activa));
s.querySelector('.vslide-ver').tabIndex = activa ? 0 : -1;
});
const acciones = slides[actual].querySelector('.vslide-acciones');
if (pausa.parentElement !== acciones && !acciones.contains(document.activeElement)) acciones.prepend(pausa);
slides[actual].style.setProperty('--duracion', `${actual === slides.length - 1 ? DURACION_FINAL : DURACION_PLATO}ms`);
};
const actualizarDetenido = () => {
const introAbierta = document.documentElement.classList.contains('con-intro');
raiz.classList.toggle('detenido', !reproduciendo || suspendido || !enPantalla || introAbierta);
raiz.classList.toggle('sin-reproduccion', !reproduciendo);
};
const centrar = (comportamiento) => {
const s = slides[actual];
pista.scrollTo({ left: s.offsetLeft - (pista.clientWidth - s.offsetWidth) / 2, behavior: comportamiento });
};
function ir(indice, porPersona = false) {
actual = (indice + slides.length) % slides.length;
centrar(sinMovimiento() ? 'auto' : 'smooth');
marcar();
if (porPersona) {
const p = platos[actual];
anuncio.textContent = p ? `${tr(p.nombre)}. ${tr(p.desc)}` : t('home.carta.b');
}
}
const pintarPausa = () => {
pausa.replaceChildren(icono(reproduciendo ? 'pausa' : 'play'));
pausa.setAttribute('aria-label', t(reproduciendo ? 'a11y.pausar' : 'a11y.reanudar'));
actualizarDetenido();
};
const pintar = () => {
const disponibles = PLATOS.filter((p) => p.disponible).length;
const resumen = ['parrilla', 'achuras', 'pastas', 'postres', 'bodega']
.map((id) => CATEGORIAS.find((c) => c.id === id)).filter(Boolean).map((c) => tr(c.corto || c.nombre)).join(' · ');
slides = [
...platos.map((p, i) => tarjeta({
clase: 'vslide-plato', fotoEl: foto(p), cat: categoria(p), nombre: tr(p.nombre), desc: tr(p.desc),
href: PAGINAS.carta, textoVer: t('home.platos.ver'), etiqueta: t('home.platos.ver'),
}, i)),
tarjeta({
clase: 'vslide-final vslide-plato', fotoEl: foto({ foto: 'img/galeria/bodega.jpg', nombre: { es: t('foto.bodega') } }),
cat: t('home.carta.t'), nombre: t('home.platos.finT'), desc: resumen,
href: PAGINAS.carta, textoVer: t('home.carta.b'), etiqueta: t('home.carta.b'),
}, platos.length),
];
pista.replaceChildren(...slides);
anterior.setAttribute('aria-label', t('a11y.anterior'));
siguiente.setAttribute('aria-label', t('a11y.siguiente'));
raiz.setAttribute('aria-label', t('a11y.carrusel'));
pintarPausa();
marcar();
requestAnimationFrame(() => centrar('auto'));
};
pista.addEventListener('animationend', (e) => {
if (e.animationName === 'vitrina-tiempo' && e.target.closest('.vslide') === slides[actual]) ir(actual + 1);
});
let esperaScroll = null;
pista.addEventListener('scroll', () => {
clearTimeout(esperaScroll);
esperaScroll = setTimeout(() => {
const centro = pista.scrollLeft + pista.clientWidth / 2;
const distancia = (s) => Math.abs(s.offsetLeft + s.offsetWidth / 2 - centro);
const cercano = slides.reduce((mejor, s, i) => (distancia(s) < distancia(slides[mejor]) ? i : mejor), 0);
if (cercano !== actual) { actual = cercano; marcar(); }
}, 90);
}, { passive: true });
anterior.addEventListener('click', () => ir(actual - 1, true));
siguiente.addEventListener('click', () => ir(actual + 1, true));
pausa.addEventListener('click', (e) => {
e.stopPropagation();
reproduciendo = !reproduciendo;
pintarPausa();
});
raiz.addEventListener('keydown', (e) => {
if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
e.preventDefault();
ir(actual + (e.key === 'ArrowLeft' ? -1 : 1), true);
slides[actual].querySelector('.vslide-ver').focus({ preventScroll: true });
});
raiz.addEventListener('pointerenter', (e) => { if (e.pointerType === 'mouse') { suspendido = true; actualizarDetenido(); } });
raiz.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse') { suspendido = false; actualizarDetenido(); } });
raiz.addEventListener('focusin', () => { suspendido = true; actualizarDetenido(); });
raiz.addEventListener('focusout', () => { suspendido = false; actualizarDetenido(); });
raiz.addEventListener('pointerdown', (e) => {
if (e.pointerType !== 'mouse' && reproduciendo) { reproduciendo = false; pintarPausa(); }
});
if ('IntersectionObserver' in window) {
new IntersectionObserver(([e]) => { enPantalla = e.isIntersecting; actualizarDetenido(); }).observe(raiz);
}
new MutationObserver(actualizarDetenido).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
window.addEventListener('resize', () => centrar('auto'), { passive: true });
document.addEventListener('fredy:idioma', pintar);
pintar();
}
document.addEventListener('fredy:listo', () => {
iniciarCarrusel();
iniciarIntro();
});
