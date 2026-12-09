(() => {
  const dialog = document.getElementById("photo-viewer");
  if (!dialog || typeof dialog.showModal !== "function") return;
  const image = document.getElementById("photo-viewer-image");
  const caption = document.getElementById("photo-viewer-caption");
  const original = document.getElementById("photo-viewer-original");
  const defaultCaption = caption.textContent;

  for (const link of document.querySelectorAll(".home-photo-strip a, a[data-photo-viewer]")) {
    link.setAttribute("aria-haspopup", "dialog");
    link.setAttribute("aria-controls", dialog.id);
    link.addEventListener("click", event => {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      image.src = link.href;
      if (original) original.href = link.href;
      image.alt = link.querySelector("img").alt;
      caption.textContent = link.dataset.photoCaption || defaultCaption;
      dialog.showModal();
    });
  }

  dialog.addEventListener("click", event => {
    if (event.target !== dialog) return;
    const box = dialog.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right ||
        event.clientY < box.top || event.clientY > box.bottom) dialog.close();
  });
})();
