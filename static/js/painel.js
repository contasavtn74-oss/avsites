/* Select Perfumes – interações do painel do dono. */
(function () {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));

  /* Menu lateral no celular */
  const side = $("[data-side]");
  $$("[data-side-open]").forEach((b) => b.addEventListener("click", () => side.classList.add("is-open")));
  $$("[data-side-close]").forEach((b) => b.addEventListener("click", () => side.classList.remove("is-open")));

  /* Avisos somem sozinhos */
  function toast(text, type = "success") {
    let box = $("[data-toasts]");
    if (!box) {
      box = document.createElement("div");
      box.className = "toasts";
      box.dataset.toasts = "";
      document.querySelector(".main").prepend(box);
    }
    const t = document.createElement("div");
    t.className = `toast toast--${type}`;
    t.textContent = text;
    box.appendChild(t);
    dismiss(t);
  }
  function dismiss(t) {
    setTimeout(() => { t.classList.add("is-leaving"); setTimeout(() => t.remove(), 400); }, 3500);
  }
  $$(".toasts .toast").forEach(dismiss);

  /* Liga/desliga com um clique, sem recarregar a página */
  $$("form[data-toggle]").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = $("button", form);
      btn.classList.add("is-loading");
      try {
        const res = await fetch(form.action, {
          method: "POST",
          body: new FormData(form),
          headers: { "X-Requested-With": "fetch" },
          credentials: "same-origin",
        });
        if (!res.ok) throw new Error();
        const data = await res.json();
        btn.setAttribute("aria-pressed", String(data.value));
        btn.textContent = data.value ? btn.dataset.on : btn.dataset.off;
        if (form.action.includes("in_stock")) {
          btn.classList.toggle("chip--ok", data.value);
          btn.classList.toggle("chip--off", !data.value);
        } else {
          btn.classList.toggle("chip--gold", data.value);
        }
        toast(data.message);
      } catch (err) {
        form.submit(); // sem JavaScript/erro: envia normalmente
      } finally {
        btn.classList.remove("is-loading");
      }
    });
  });

  /* Prévia das fotos escolhidas */
  const drop = $("[data-dropzone]");
  if (drop) {
    const input = $("input[type=file]", drop);
    const preview = $("[data-preview]", drop);
    const render = () => {
      preview.innerHTML = "";
      Array.from(input.files).forEach((file) => {
        if (!file.type.startsWith("image/")) return;
        const img = document.createElement("img");
        img.src = URL.createObjectURL(file);
        img.alt = file.name;
        preview.appendChild(img);
      });
      const label = $(".dropzone__text b", drop);
      label.textContent = input.files.length ? `${input.files.length} foto(s) selecionada(s)` : "Toque para escolher fotos";
    };
    input.addEventListener("change", render);
    ["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, () => drop.classList.add("is-over")));
    ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, () => drop.classList.remove("is-over")));
  }
})();
