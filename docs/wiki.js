/* Keep the persistent Wiki shell; the generated HTML still supports direct links. */
(() => {
  const pane = document.querySelector("#content");
  const pagesMenu = document.querySelector(".pages-menu");
  const links = [...pagesMenu.querySelectorAll(".page-link")];
  const mobile = matchMedia("(max-width: 720px)");
  const fitMenu = () => { pagesMenu.open = !mobile.matches; };
  fitMenu();
  mobile.addEventListener("change", fitMenu);

  function resolveLinks(root, base) {
    for (const node of root.querySelectorAll("[href], [src]")) {
      for (const attr of ["href", "src"]) {
        const value = node.getAttribute(attr);
        if (value && !value.startsWith("#")) node.setAttribute(attr, new URL(value, base).href);
      }
    }
  }

  // Routes can deepen while the header and sidebar stay in the original DOM.
  resolveLinks(document.querySelector(".site-header"), location.href);
  resolveLinks(pagesMenu, location.href);
  const key = url => url.pathname;
  const known = new Set(links.map(link => key(new URL(link.href))));
  const canonical = document.querySelector('link[rel="canonical"]');
  const cache = new Map();
  let rendered = key(new URL(location.href));
  let pending;
  cache.set(rendered, {html: pane.innerHTML, title: document.title, url: location.href, canonical: canonical.href});

  async function select(url, push) {
    pending?.abort();
    if (key(url) === rendered) {
      pane.removeAttribute("aria-busy");
      return;
    }

    const request = new AbortController();
    pending = request;
    pane.setAttribute("aria-busy", "true");
    try {
      let next = cache.get(key(url));
      if (!next) {
        const response = await fetch(url, {cache: "no-cache", signal: request.signal});
        if (!response.ok || new URL(response.url).origin !== location.origin) throw new Error("Could not read wiki page");
        const doc = new DOMParser().parseFromString(await response.text(), "text/html");
        const content = doc.querySelector("#content");
        const link = doc.querySelector('link[rel="canonical"]');
        if (!content || !link) throw new Error("Not a wiki page");
        next = {html: content.innerHTML, title: doc.title, url: response.url, canonical: link.getAttribute("href")};
        cache.set(key(url), next);
      }
      if (request.signal.aborted) return;
      const fragment = document.createElement("template");
      fragment.innerHTML = next.html;
      resolveLinks(fragment.content, next.url);
      if (push) history.pushState(null, "", url);
      pane.replaceChildren(fragment.content);
      document.title = next.title;
      canonical.href = next.canonical;
      rendered = key(url);
      for (const link of links) {
        if (key(new URL(link.href)) === rendered) link.setAttribute("aria-current", "page");
        else link.removeAttribute("aria-current");
      }
      if (mobile.matches) pagesMenu.open = false;
      pane.focus({preventScroll: true});
      const anchor = url.hash.length > 1 ? document.getElementById(url.hash.slice(1)) : null;
      if (anchor) anchor.scrollIntoView();
      else scrollTo(0, 0);
    } catch {
      // Native navigation is the recovery path if a generated page is unavailable.
      if (!request.signal.aborted) (push ? location.assign(url) : location.reload());
    } finally {
      if (pending === request) {
        pending = null;
        pane.removeAttribute("aria-busy");
      }
    }
  }

  document.addEventListener("click", event => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const link = event.target.closest?.("a[href]");
    if (!link || link.target || link.hasAttribute("download")) return;
    const url = new URL(link.href);
    if (url.origin !== location.origin || !known.has(key(url))) return;
    if (key(url) === rendered && key(url) === key(new URL(location.href))) {
      if (!url.hash) {
        event.preventDefault();
        if (pending) select(url, false);
      }
      return;
    }
    event.preventDefault();
    select(url, true);
  });
  addEventListener("popstate", () => select(new URL(location.href), false));
})();
