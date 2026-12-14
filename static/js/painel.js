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

  /* ---------------- Promoção ----------------
     Desconto (%) e preço promocional se calculam um ao outro,
     com prévia de como o preço vai aparecer no site. */
  const brl = (n) => "R$ " + Number(n).toFixed(2).replace(".", ",").replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const num = (v) => parseFloat(String(v).replace(",", "."));

  function wirePromo(root, getPrice, onChange) {
    const pct = $("[data-promo-pct], input[name=discount_percent]", root);
    const val = $("[data-promo-val], input[name=promo_price]", root);
    const preview = $("[data-promo-preview]", root);
    const update = () => {
      const price = getPrice(), v = num(val.value);
      const ok = price > 0 && v > 0 && v < price;
      if (preview) {
        preview.hidden = !ok;
        if (ok) {
          $("[data-prev-old]", preview).textContent = brl(price);
          $("[data-prev-new]", preview).textContent = brl(v);
          $("[data-prev-badge]", preview).textContent = "−" + Math.round(100 - (v / price) * 100) + "%";
        }
      }
      onChange && onChange();
    };
    const fromPct = () => {
      const price = getPrice(), p = num(pct.value);
      if (price > 0 && p > 0 && p < 100) val.value = (Math.round(price * (100 - p)) / 100).toFixed(2);
      update();
    };
    const fromVal = () => {
      const price = getPrice(), v = num(val.value);
      pct.value = price > 0 && v > 0 && v < price ? Math.round(100 - (v / price) * 100) : "";
      update();
    };
    pct.addEventListener("input", fromPct);
    val.addEventListener("input", fromVal);
    $$("[data-pct]", root).forEach((b) => b.addEventListener("click", () => { pct.value = b.dataset.pct; fromPct(); }));
    return { pct, val, update, fromVal };
  }

  /* Data de término: atalhos (Só hoje, Até domingo, 7 dias, Fim do mês) */
  const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const WEEK = ["domingo", "segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado"];
  function wireUntil(root, emptyText) {
    const input = $("input[name=promo_until]", root);
    const help = $("[data-until-help]", root);
    const chips = $$("button[data-until]", root);
    const describe = () => {
      chips.forEach((c) => c.classList.toggle("is-picked", !!c.dataset.picked && c.dataset.picked === input.value));
      if (!input.value) {
        help.textContent = emptyText;
        chips.forEach((c) => c.classList.toggle("is-picked", c.dataset.until === "none"));
        return;
      }
      const [y, m, d] = input.value.split("-").map(Number);
      const day = new Date(y, m - 1, d);
      const today = new Date(); today.setHours(0, 0, 0, 0);
      const diff = Math.round((day - today) / 86400000);
      const dd = String(d).padStart(2, "0") + "/" + String(m).padStart(2, "0");
      const when = diff === 0 ? "hoje" : diff === 1 ? "amanhã" : (day.getDay() === 0 || day.getDay() === 6 ? "no " : "na ") + WEEK[day.getDay()];
      help.textContent = diff < 0 ? "Essa data já passou: escolha de hoje em diante."
        : "Termina " + when + " (" + dd + ") às 23h59. Depois, o preço volta ao normal sozinho.";
    };
    chips.forEach((b) => b.addEventListener("click", () => {
      const t = new Date(); t.setHours(0, 0, 0, 0);
      const k = b.dataset.until;
      if (k === "none") input.value = "";
      else {
        if (k === "sunday") t.setDate(t.getDate() + ((7 - t.getDay()) % 7));
        else if (k === "month") t.setMonth(t.getMonth() + 1, 0);
        else if (k !== "today") t.setDate(t.getDate() + Number(k));
        input.value = iso(t);
      }
      b.dataset.picked = input.value;
      describe();
      input.dispatchEvent(new Event("input", { bubbles: true }));
    }));
    input.addEventListener("change", describe);
    describe();
    return { input, describe };
  }

  /* Janela rápida na lista de perfumes */
  const dialog = $("[data-promo-dialog]");
  if (dialog && typeof dialog.showModal === "function") {
    const form = $("[data-promo-form]", dialog);
    const err = $("[data-promo-error]", dialog);
    let price = 0;
    const promo = wirePromo(dialog, () => price, () => { err.hidden = true; });
    const until = wireUntil(dialog, "Sem data de término: fica em promoção até você tirar.");
    $$("[data-promo-open]").forEach((btn) => btn.addEventListener("click", (e) => {
      e.preventDefault();
      price = num(btn.dataset.price);
      form.action = btn.dataset.action;
      $("[data-promo-name]", dialog).textContent = btn.dataset.name;
      $("[data-promo-price]", dialog).textContent = brl(price);
      promo.val.value = btn.dataset.promo || "";
      promo.pct.value = "";
      promo.fromVal();
      until.input.value = btn.dataset.until || "";
      until.describe();
      $("[data-promo-remove]", dialog).hidden = !btn.dataset.promo;
      err.hidden = true;
      dialog.showModal();
    }));
    $("[data-promo-close]", dialog).addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });
    form.addEventListener("submit", (e) => {
      if (e.submitter && e.submitter.value === "remove") return;
      const v = num(promo.val.value);
      if (!(v > 0 && v < price)) {
        e.preventDefault();
        err.textContent = "Escolha um desconto ou digite um preço menor que " + brl(price) + ".";
        err.hidden = false;
      } else if (until.input.value && until.input.value < iso(new Date())) {
        e.preventDefault();
        err.textContent = "A data de término não pode ser no passado.";
        err.hidden = false;
      }
    });
  }

  /* Seção "Promoção" no cadastro/edição do perfume */
  const box = $("[data-promo-box]");
  if (box) {
    const priceInput = $(box.dataset.priceInput);
    const toggle = $("input[name=on_sale]", box);
    const fields = $("[data-promo-fields]", box);
    const promo = wirePromo(box, () => num(priceInput.value));
    wireUntil(box, "Sem data de término: fica em promoção até você desligar.");
    const sync = () => { fields.hidden = !toggle.checked; };
    toggle.addEventListener("change", () => { sync(); if (toggle.checked) promo.pct.focus(); });
    [promo.pct, promo.val].forEach((i) => i.addEventListener("input", () => { if (i.value) { toggle.checked = true; sync(); } }));
    $$("[data-pct]", box).forEach((b) => b.addEventListener("click", () => { toggle.checked = true; sync(); }));
    priceInput.addEventListener("input", () => (promo.pct.value ? promo.pct.dispatchEvent(new Event("input")) : promo.fromVal()));
    sync();
    promo.fromVal();
  }
})();
