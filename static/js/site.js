/* Select Perfumes – interações leves do site público (sem bibliotecas). */
(function () {
  "use strict";
  document.documentElement.classList.add("js");

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  /* Cabeçalho muda de fundo ao rolar */
  const header = $("[data-header]");
  const onScroll = () => header && header.classList.toggle("is-scrolled", window.scrollY > 40);
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* Abre/fecha painéis (menu, busca, filtros) */
  function panel(name, focusSel) {
    const el = $(`[data-${name}]`);
    if (!el) return;
    const open = () => {
      el.classList.add("is-open");
      el.setAttribute("aria-hidden", "false");
      document.body.classList.add("no-scroll");
      const f = focusSel && $(focusSel, el);
      if (f) setTimeout(() => f.focus(), 150);
    };
    const close = () => {
      el.classList.remove("is-open");
      el.setAttribute("aria-hidden", "true");
      document.body.classList.remove("no-scroll");
    };
    $$(`[data-${name}-open]`).forEach((b) => b.addEventListener("click", open));
    $$(`[data-${name}-close]`).forEach((b) => b.addEventListener("click", close));
    document.addEventListener("keydown", (e) => e.key === "Escape" && close());
  }
  panel("menu");
  panel("search", "input");
  panel("filters");

  /* Filtros aplicam sozinhos no computador */
  const filtersForm = $("[data-filters-form]");
  if (filtersForm && window.matchMedia("(min-width: 1000px)").matches) {
    filtersForm.addEventListener("change", () => filtersForm.submit());
  }

  /* Slider de banners da página inicial */
  const slider = $("[data-slider]");
  if (slider) {
    const slides = $$("[data-slide]", slider);
    const dots = $$("[data-dot]", slider);
    let current = 0;
    let timer;
    const go = (i) => {
      slides[current].classList.remove("is-active");
      dots[current] && dots[current].classList.remove("is-active");
      current = (i + slides.length) % slides.length;
      slides[current].classList.add("is-active");
      dots[current] && dots[current].classList.add("is-active");
    };
    const start = () => { if (slides.length > 1) timer = setInterval(() => go(current + 1), 6500); };
    dots.forEach((d) => d.addEventListener("click", () => { clearInterval(timer); go(+d.dataset.dot); start(); }));
    start();
  }

  /* Galeria da página do produto */
  const gallery = $("[data-gallery]");
  if (gallery) {
    const imgs = $$("[data-gallery-img]", gallery);
    const thumbs = $$("[data-gallery-thumb]", gallery);
    const show = (i) => {
      imgs.forEach((im, k) => im.classList.toggle("is-active", k === i));
      thumbs.forEach((t, k) => t.classList.toggle("is-active", k === i));
    };
    thumbs.forEach((t) => t.addEventListener("click", () => show(+t.dataset.galleryThumb)));
    // Deslizar o dedo para trocar a foto no celular
    let startX = null, idx = 0;
    const main = $(".gallery__main", gallery);
    main.addEventListener("touchstart", (e) => { startX = e.touches[0].clientX; }, { passive: true });
    main.addEventListener("touchend", (e) => {
      if (startX === null || imgs.length < 2) return;
      const dx = e.changedTouches[0].clientX - startX;
      idx = imgs.findIndex((im) => im.classList.contains("is-active"));
      if (Math.abs(dx) > 40) show((idx + (dx < 0 ? 1 : -1) + imgs.length) % imgs.length);
      startX = null;
    });
  }

  /* Barra de compra fixa aparece depois de passar o botão principal */
  const buybar = $(".buybar");
  const buyBtn = $(".btn--wa");
  if (buybar && buyBtn && "IntersectionObserver" in window) {
    new IntersectionObserver(([entry]) => {
      buybar.classList.toggle("is-visible", !entry.isIntersecting && entry.boundingClientRect.top < 0);
    }).observe(buyBtn);
  }

  /* Elementos aparecem suavemente ao rolar */
  const reveals = $$(".reveal");
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          io.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -8% 0px" });
    reveals.forEach((el, i) => { el.style.transitionDelay = `${(i % 4) * 90}ms`; io.observe(el); });
  } else {
    reveals.forEach((el) => el.classList.add("is-visible"));
  }
})();
