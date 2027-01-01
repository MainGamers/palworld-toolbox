(() => {
  const byId = id => document.getElementById(id);
  const api = () => window.pywebview?.api;
  const size = bytes => {
    const n = Math.min(4, Math.floor(Math.log(Math.max(1, bytes)) / Math.log(1024)));
    return (bytes / 1024 ** n).toFixed(n ? 1 : 0) + " " + ["B", "KiB", "MiB", "GiB", "TiB"][n];
  };
  const element = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  let generation = 0;
  async function render(host, notice = "") {
    if (!api() || !host?.isConnected) return;
    const ticket = ++generation;
    const result = await api().storage_info();
    if (ticket !== generation || !host.isConnected) return;
    const { labels: l, sizes, folders, pending, counts } = result;
    const card = element("section", "", "disk-card");
    const status = element("div", l[notice || result.error || (pending ? "scheduled" : "hint")], "disk-info");
    status.setAttribute("role", "status");
    function button(label, action, cls) {
      const btn = element("button", label, cls);
      btn.type = "button";
      btn.onclick = async () => {
        btn.disabled = true;
        try { await action(); }
        catch { status.textContent = l.failed; }
        finally { btn.disabled = false; }
      };
      return btn;
    }
    const top = element("div", "", "disk-line");
    top.append(element("strong", l.title));
    if (sizes) top.append(element("b", size(sizes.cache + sizes.backup + sizes.data)));
    top.append(button(l.refresh, () => render(host)));
    card.append(top);
    if (sizes) {
      const meter = element("div", "", "disk-meter");
      const legend = element("div", "", "disk-line disk-legend");
      for (const key of ["data", "backup", "cache"]) {
        const bar = element("div", "", "disk-" + key);
        bar.style.flexGrow = sizes[key];
        meter.append(bar);
        legend.append(element("span", l[key] + "  " + size(sizes[key]), "disk-" + key));
      }
      card.append(meter, legend);
      for (const [key, path] of Object.entries(folders)) {
        const row = element("div", "", "disk-line disk-folder");
        const location = element("span", path);
        location.title = path;
        row.append(element("strong", l[key]), location, button(l.open, async () => {
          if (!await api().storage_open(key)) status.textContent = l.failed;
        }));
        card.append(row);
      }
    }
    card.append(status);
    const actions = element("div", "", "disk-line disk-actions");
    const include = element("input");
    include.type = "checkbox";
    const schedule = async mode => {
      const code = await api().storage_schedule(mode, mode === "all" && include.checked);
      await render(host, code);
    };
    if (pending) actions.append(button(l.cancel, () => schedule("cancel")));
    else if (sizes) {
      if (counts.backup) {
        const label = element("label");
        label.append(include, document.createTextNode(l.include));
        card.append(label);
      }
      const clear = button(l.clear, () => schedule("cache"));
      clear.disabled = !counts.cache;
      actions.append(clear, button(l.all, () => schedule("all"), "disk-danger"));
    }
    card.append(actions);
    host.replaceChildren(card);
  }
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) if (entry.isIntersecting) render(entry.target);
  });
  function mount() {
    const host = byId("local-storage");
    if (host) {
      observer.disconnect();
      observer.observe(host);
    }
  }
  window.mountStorage = mount;
  window.addEventListener("pywebviewready", mount);
  let language = document.documentElement.lang;
  new MutationObserver(() => {
    if (language === document.documentElement.lang) return;
    language = document.documentElement.lang;
    mount();
  }).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
  mount();
})();
