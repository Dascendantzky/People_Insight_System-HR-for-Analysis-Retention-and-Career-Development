(() => {
  const motionPreference = matchMedia("(prefers-reduced-motion: reduce)");
  const hintKey = "people-insights.motion";
  const linkSelector = [
    ".intro-actions a", ".tools a", ".career-entry a", ".nav-buttons a",
    ".handoff-action a", ".prediction-handoff a",
  ].join(", ");
  let pendingLink = null;

  function clearHint() {
    try { sessionStorage.removeItem(hintKey); } catch {}
  }

  document.addEventListener("click", event => {
    const link = event.target.closest?.(linkSelector);
    pendingLink = null;
    if (motionPreference.matches || !link || event.defaultPrevented || event.button !== 0 ||
        event.metaKey || event.ctrlKey || event.shiftKey || event.altKey ||
        (link.target && link.target !== "_self") || link.hasAttribute("download")) return;

    const target = new URL(link.href, location.href);
    if (target.origin !== location.origin || target.pathname === location.pathname) return;
    pendingLink = {
      card: link.closest(".pi-hover-card") || link,
      url: target.href,
    };
  });

  window.addEventListener("pageswap", event => {
    clearHint();
    if (!event.viewTransition || !pendingLink || motionPreference.matches) return;
    if (event.activation?.entry?.url !== pendingLink.url) return;

    const {card, url} = pendingLink;
    try {
      sessionStorage.setItem(hintKey, JSON.stringify({url, expires: Date.now() + 5000}));
    } catch {
      return;
    }
    card.classList.add("pi-motion-match");
    event.viewTransition.finished.finally(() => {
      card.classList.remove("pi-motion-match");
      pendingLink = null;
    }).catch(() => {});
  });

  window.addEventListener("pagereveal", event => {
    let hint;
    try { hint = JSON.parse(sessionStorage.getItem(hintKey)); } catch {}
    clearHint();
    if (!event.viewTransition || motionPreference.matches || hint?.url !== location.href ||
        Date.now() > hint.expires) return;

    const heading = document.querySelector("[data-motion-heading]");
    if (!heading) return;
    heading.classList.add("pi-motion-match");
    event.viewTransition.finished.finally(() => {
      heading.classList.remove("pi-motion-match");
    }).catch(() => {});
  });

  const finePointer = matchMedia("(hover: hover) and (pointer: fine)");
  let spotlightFrame = 0;
  let nextSpotlight = null;
  document.addEventListener("pointermove", event => {
    if (motionPreference.matches || !finePointer.matches || event.pointerType !== "mouse") return;
    const card = event.target.closest?.(".pi-hover-card");
    if (!card) return;
    nextSpotlight = {card, x: event.clientX, y: event.clientY};
    if (spotlightFrame) return;
    spotlightFrame = requestAnimationFrame(() => {
      spotlightFrame = 0;
      const {card, x, y} = nextSpotlight;
      const rect = card.getBoundingClientRect();
      card.style.setProperty("--pi-spot-x", `${x - rect.left}px`);
      card.style.setProperty("--pi-spot-y", `${y - rect.top}px`);
    });
  }, {passive: true});
})();
