/* 页签切换（后续迭代会在此扩展竞技场/对局库/设置页） */
document.querySelectorAll("nav.tabs button").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("nav.tabs button").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    document.querySelectorAll("section.page").forEach(p => p.classList.remove("active"));
    document.getElementById("page-" + btn.dataset.page).classList.add("active");
    const hook = { arena: "onArenaShow", library: "onLibraryShow",
                   settings: "onSettingsShow", console: "_onPageShow" }[btn.dataset.page];
    if (hook && typeof window[hook] === "function") window[hook](btn.dataset.page);
  });
});
