/*
 * Select Perfumes – filtros do catálogo na VERSÃO ESTÁTICA (Netlify).
 *
 * No site com Django, quem filtra é o servidor. Na versão estática não existe
 * servidor, então a página traz todos os perfumes e este script aplica, no
 * próprio navegador, os mesmos parâmetros da URL: categoria, marca, preco,
 * q (busca) e ordem.
 */
(function () {
  "use strict";
  const grid = document.querySelector("[data-catalog-grid]");
  const empty = document.querySelector("[data-static-empty]");
  if (!grid && !empty) return;

  const params = new URLSearchParams(location.search);
  const categoria = params.get("categoria") || "";
  const marca = params.get("marca") || "";
  const preco = params.get("preco") || "";
  const q = (params.get("q") || "").trim();
  const ordem = params.get("ordem") || "recentes";

  const norm = (s) => (s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const ranges = JSON.parse((document.getElementById("price-ranges") || {}).textContent || "[]");
  const range = ranges.find((r) => r.code === preco);

  const cards = grid ? Array.from(grid.querySelectorAll(".card")) : [];
  cards.forEach((card, i) => { card.dataset.order = i; });

  let visible = 0;
  cards.forEach((card) => {
    const price = parseFloat(card.dataset.price);
    const ok =
      (!categoria || card.dataset.cats.split(" ").includes(categoria)) &&
      (!marca || card.dataset.brand === marca) &&
      (!range || ((range.min === null || price >= range.min) && (range.max === null || price <= range.max))) &&
      (!q || norm(card.dataset.name).includes(norm(q)));
    card.hidden = !ok;
    if (ok) visible += 1;
  });

  /* Ordenação */
  const sorters = {
    "menor-preco": (a, b) => a.dataset.price - b.dataset.price,
    "maior-preco": (a, b) => b.dataset.price - a.dataset.price,
    nome: (a, b) => a.dataset.name.localeCompare(b.dataset.name, "pt-BR"),
    recentes: (a, b) => a.dataset.order - b.dataset.order,
  };
  if (grid) cards.slice().sort(sorters[ordem] || sorters.recentes).forEach((c) => grid.appendChild(c));

  /* Título, contagem e estado vazio */
  const title = document.querySelector(".page-hero__title");
  const count = document.querySelector(".page-hero__count");
  const tabs = Array.from(document.querySelectorAll(".tabs a"));
  const activeTab = tabs.find((a) => new URLSearchParams(a.getAttribute("href").split("?")[1] || "").get("categoria") === categoria && categoria);
  if (title) {
    if (q) title.textContent = `Resultados para “${q}”`;
    else if (activeTab) title.textContent = activeTab.textContent.trim();
  }
  if (count) count.textContent = `${visible} fragrância${visible === 1 ? "" : "s"}`;
  if (activeTab) {
    tabs.forEach((a) => a.classList.toggle("is-active", a === activeTab));
    document.title = `${activeTab.textContent.trim()} – ${document.title}`;
  }
  if (empty) empty.hidden = visible > 0;
  if (grid) grid.hidden = visible === 0;

  /* Formulários mostram os filtros escolhidos */
  document.querySelectorAll('input[name="q"]').forEach((i) => { if (i.type !== "hidden") i.value = q; });
  const setRadio = (name, value) => {
    const r = document.querySelector(`input[type=radio][name="${name}"][value="${CSS.escape(value)}"]`);
    if (r) r.checked = true;
  };
  setRadio("categoria", categoria);
  setRadio("preco", preco);
  const selMarca = document.querySelector('select[name="marca"]');
  if (selMarca) selMarca.value = marca;
  const selOrdem = document.querySelector('select[name="ordem"]');
  if (selOrdem) selOrdem.value = ordem;

  /* Busca mantém a categoria escolhida */
  const hidden = document.querySelector('.toolbar__search input[type=hidden][name="categoria"]');
  if (categoria && !hidden) {
    const form = document.querySelector(".toolbar__search");
    if (form) {
      const h = document.createElement("input");
      h.type = "hidden"; h.name = "categoria"; h.value = categoria;
      form.appendChild(h);
    }
  }
})();
