// Keep the chapter readable offline and with scripting disabled.
(() => {
  const book = document.currentScript.dataset.book;
  const root = new URL("../", document.currentScript.src);
  function link(label, path) {
    const a = document.createElement("a");
    a.href = new URL(path, root);
    a.textContent = label;
    return a;
  }
  if (document.body.matches(".g-ref")) {
    document.querySelector("#navigation")?.prepend(link("← Systems Library", "index.html"));
    return;
  }
  const title = document.querySelector("body > h1, #title-block-header h1");
  if (!title) return;
  const books = ["C", "Zig", "C++", "Rust", "Vim"];
  const key = book === "C++" ? "cpp" : book.toLowerCase();
  const directory = book === "C" ? "beej-c-guide/bgc/" : key + "-guide/book/";
  const toc = document.querySelector("#TOC");
  const contents = directory + "index.html";
  const menu = document.createElement("nav");
  menu.className = "book-menu";
  menu.setAttribute("aria-label", "Book navigation");
  menu.append(link("← Library", "index.html"),
    link(book + " contents", toc ? location.href.split("#")[0] + "#TOC" : contents),
    link("Exercises", directory + (book === "C" ? "exercises-index.html" : "map.html")),
    book === "C" ? link("Standards", directory + "c-standards.html") : link("Projects", directory + "projects.html"));
  for (const item of menu.children) {
    if (item.href === location.href.split("#")[0]) item.setAttribute("aria-current", "page");
  }
  document.body.prepend(menu);

  const front = document.createElement("div");
  front.className = "frontispiece";
  title.before(front);
  const binding = document.createElement("div");
  binding.dataset.book = key;
  const cover = link("", contents);
  cover.className = "cover";
  cover.setAttribute("aria-label", book + " contents");
  const volume = document.createElement("span");
  volume.textContent = "Vol. 0" + (books.indexOf(book) + 1);
  const name = document.createElement("b");
  name.textContent = book;
  cover.append(volume, name);
  binding.append(cover);
  front.append(title, binding);

  if (toc) {
    const actions = document.createElement("div");
    actions.className = "book-actions";
    const first = toc.querySelector("li > a[href]");
    if (first) actions.append(link("Start reading →", first.href));
    actions.append(link("Browse chapters ↓", location.href.split("#")[0] + "#TOC"));
    front.after(actions);
  }

  const headings = [...document.querySelectorAll("body > h2, .ex > h2, .local-exercises > h2")];
  headings.forEach((heading, i) => {
    if (!heading.id && !document.getElementById("part-" + i)) heading.id = "part-" + i;
  });
  if (headings.length && !toc) {
    const outline = document.createElement("details");
    outline.className = "outline";
    outline.dataset.book = key;
    const summary = document.createElement("summary");
    summary.textContent = book + " · On this page";
    const nav = document.createElement("nav");
    nav.setAttribute("aria-label", "On this page");
    const links = headings.map(heading => {
      const link = document.createElement("a");
      link.href = "#" + encodeURIComponent(heading.id);
      link.textContent = heading.textContent.trim();
      nav.append(link);
      return link;
    });
    outline.append(summary, nav);
    front.after(outline);

    const desktop = matchMedia("(min-width: 76rem)");
    function layout() {
      outline.open = desktop.matches;
    }
    layout();
    desktop.addEventListener("change", layout);
    let active;
    function highlight() {
      const current = headings.findLastIndex(h => h.getBoundingClientRect().top <= 100);
      if (current === active) return;
      links[active]?.removeAttribute("aria-current");
      links[current]?.setAttribute("aria-current", "location");
      active = current;
      const link = links[current];
      if (!link || !outline.open || !desktop.matches) return;
      if (link.offsetTop < nav.scrollTop || link.offsetTop + link.offsetHeight > nav.scrollTop + nav.clientHeight)
        nav.scrollTop = link.offsetTop;
    }
    highlight();
    window.addEventListener("scroll", highlight, {passive:true});
  }

  for (const table of document.querySelectorAll("table")) {
    const frame = document.createElement("div");
    frame.className = "table-frame";
    table.before(frame);
    frame.append(table);
  }

  const labels = {cpp:"C++", sh:"Shell", text:"Plain text", default:"Listing"};
  for (const pre of document.querySelectorAll("div.sourceCode > pre.sourceCode")) {
    const lang = [...pre.classList].find(c => !["sourceCode","numberSource","numberLines","err"].includes(c));
    const bar = document.createElement("div");
    bar.className = "listing-bar";
    bar.textContent = (labels[lang] || lang || "Code");
    pre.before(bar);
    if (!navigator.clipboard) continue;
    const copy = document.createElement("button");
    copy.textContent = "Copy";
    copy.setAttribute("aria-live", "polite");
    copy.onclick = async () => {
      try {
        await navigator.clipboard.writeText(pre.textContent);
        copy.textContent = "Copied";
      } catch {
        copy.textContent = "Copy failed";
      }
      setTimeout(() => copy.textContent = "Copy", 2000);
    };
    bar.append(copy);
  }
})();
