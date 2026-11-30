// Filtro de categorias (no navegador) e estado de carregamento do botão "Atualizar".
document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    document.querySelectorAll(".chip").forEach((c) => c.classList.toggle("active", c === chip));
    const cat = chip.dataset.cat;
    document.querySelectorAll(".card").forEach((card) => {
      card.hidden = cat !== "all" && card.dataset.cat !== cat;
    });
  });
});

document.querySelectorAll("form[data-loading]").forEach((form) => {
  form.addEventListener("submit", () => {
    const btn = form.querySelector("button");
    btn.disabled = true;
    btn.classList.add("loading");
    btn.querySelector(".label").textContent = form.dataset.loading;
  });
});
