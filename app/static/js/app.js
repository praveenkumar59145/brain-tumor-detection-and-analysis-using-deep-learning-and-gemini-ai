document.addEventListener("DOMContentLoaded", () => {
  const workspace = document.querySelector(".workspace");
  const menuToggle = document.querySelector("[data-menu-toggle]");
  const sidebar = document.querySelector("[data-sidebar]");
  const setMenuOpen = (open) => {
    if (!sidebar || !workspace || !menuToggle) return;
    sidebar.classList.toggle("sidebar-open", open);
    workspace.classList.toggle("sidebar-visible", open);
    menuToggle.setAttribute("aria-expanded", String(open));
  };
  if (menuToggle && sidebar) {
    menuToggle.addEventListener("click", () => setMenuOpen(!sidebar.classList.contains("sidebar-open")));
    workspace.addEventListener("click", (event) => {
      if (workspace.classList.contains("sidebar-visible") && event.target === workspace) setMenuOpen(false);
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") setMenuOpen(false);
    });
    sidebar.querySelectorAll("a").forEach((link) => link.addEventListener("click", () => setMenuOpen(false)));
  }

  const input = document.querySelector("[data-image-input]");
  const dropzone = document.querySelector("[data-dropzone]");
  const fileName = document.querySelector("[data-file-name]");
  const fileError = document.querySelector("[data-file-error]");
  const previewWrap = document.querySelector("[data-preview-wrap]");
  const previewImage = document.querySelector("[data-preview-image]");
  const previewDimensions = document.querySelector("[data-preview-dimensions]");
  const maxBytes = 10 * 1024 * 1024;
  let previewUrl = "";

  const clearPreview = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = "";
    if (previewWrap) previewWrap.classList.add("d-none");
    if (previewImage) previewImage.removeAttribute("src");
    if (previewDimensions) previewDimensions.textContent = "";
  };
  const showFile = (file) => {
    if (!input || !fileName || !fileError) return false;
    fileError.textContent = "";
    input.setCustomValidity("");
    if (!file) {
      fileName.textContent = "";
      clearPreview();
      return false;
    }

    const extension = file.name.split(".").pop().toLowerCase();
    const supportedType = ["jpg", "jpeg", "png"].includes(extension)
      && (!file.type || ["image/jpeg", "image/png"].includes(file.type));
    if (!supportedType) {
      fileError.textContent = "Choose a JPG, JPEG, or PNG image.";
      input.setCustomValidity("Choose a JPG, JPEG, or PNG image.");
      fileName.textContent = "";
      clearPreview();
      return false;
    }
    if (file.size > maxBytes) {
      fileError.textContent = "This image is larger than 10 MB. Choose a smaller file.";
      input.setCustomValidity("Choose an image that is 10 MB or smaller.");
      fileName.textContent = "";
      clearPreview();
      return false;
    }

    fileName.textContent = file.name;
    clearPreview();
    previewUrl = URL.createObjectURL(file);
    previewImage.src = previewUrl;
    previewWrap.classList.remove("d-none");
    previewImage.addEventListener("load", () => {
      if (previewDimensions && previewImage.naturalWidth && previewImage.naturalHeight) {
        previewDimensions.textContent = `${previewImage.naturalWidth} × ${previewImage.naturalHeight} px`;
      }
    }, { once: true });
    return true;
  };

  if (input) input.addEventListener("change", () => showFile(input.files[0]));
  if (dropzone && input) {
    ["dragenter", "dragover"].forEach((eventName) => dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.add("dropzone-active");
    }));
    ["dragleave", "drop"].forEach((eventName) => dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.remove("dropzone-active");
    }));
    dropzone.addEventListener("drop", (event) => {
      const file = event.dataTransfer.files[0];
      if (!file) return;
      const transfer = new DataTransfer();
      transfer.items.add(file);
      input.files = transfer.files;
      showFile(file);
    });
  }

  document.querySelectorAll("form[data-analysis-form]").forEach((form) => form.addEventListener("submit", () => {
    const button = form.querySelector("[data-submit-button]");
    if (button && input && !input.validationMessage) {
      button.disabled = true;
      button.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Preparing your analysis…';
    }
  }));
  document.querySelectorAll("form[data-confirm]").forEach((form) => form.addEventListener("submit", (event) => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  }));

  const historyBody = document.querySelector("[data-history-rows]");
  const historySearch = document.querySelector("[data-history-search]");
  const pagination = document.querySelector("[data-pagination]");
  if (historyBody && pagination) {
    const rows = Array.from(historyBody.querySelectorAll("[data-history-row]"));
    const pageSize = 8;
    let currentPage = 1;
    const previous = pagination.querySelector("[data-page-prev]");
    const next = pagination.querySelector("[data-page-next]");
    const summary = pagination.querySelector("[data-page-summary]");
    const pageNumber = pagination.querySelector("[data-page-number]");
    const noResults = document.querySelector("[data-no-filter-results]");
    const updateHistory = () => {
      const term = historySearch ? historySearch.value.trim().toLocaleLowerCase() : "";
      const matching = rows.filter((row) => row.dataset.filename.includes(term));
      const pageCount = Math.max(1, Math.ceil(matching.length / pageSize));
      currentPage = Math.min(currentPage, pageCount);
      const start = (currentPage - 1) * pageSize;
      rows.forEach((row) => { row.hidden = true; });
      matching.slice(start, start + pageSize).forEach((row) => { row.hidden = false; });
      summary.textContent = matching.length
        ? `Showing ${start + 1}–${Math.min(start + pageSize, matching.length)} of ${matching.length}`
        : "No matching records";
      pageNumber.textContent = `${currentPage} / ${pageCount}`;
      previous.disabled = currentPage <= 1 || !matching.length;
      next.disabled = currentPage >= pageCount || !matching.length;
      pagination.hidden = matching.length <= pageSize;
      if (noResults) noResults.classList.toggle("d-none", matching.length !== 0);
    };
    previous.addEventListener("click", () => { currentPage -= 1; updateHistory(); });
    next.addEventListener("click", () => { currentPage += 1; updateHistory(); });
    if (historySearch) historySearch.addEventListener("input", () => { currentPage = 1; updateHistory(); });
    updateHistory();
  }
});
