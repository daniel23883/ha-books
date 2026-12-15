// Bücher-Panel für Home Assistant. Kein Build-Schritt nötig.

const STATUSES = [
  { key: "want_to_read", label: "Will lesen", icon: "mdi:bookmark-outline" },
  { key: "reading", label: "Lese gerade", icon: "mdi:book-open-page-variant" },
  { key: "read", label: "Gelesen", icon: "mdi:book-check" },
  { key: "abandoned", label: "Abgebrochen", icon: "mdi:book-cancel" },
];
const STATUS_LABEL = Object.fromEntries(STATUSES.map((s) => [s.key, s.label]));

const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[c]);

const normalize = (value) =>
  String(value || "")
    .toLowerCase()
    .replace(/ß/g, "ss")
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, " ")
    .trim();

const stars = (rating) =>
  rating ? "★".repeat(rating) + "☆".repeat(5 - rating) : "";

const formatDate = (iso) =>
  iso ? new Date(iso).toLocaleDateString("de-DE") : "";

const STYLE = `
  :host {
    display: block;
    min-height: 100vh;
    background: var(--primary-background-color);
    color: var(--primary-text-color);
    font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif);
    --radius: var(--ha-card-border-radius, 12px);
  }
  * { box-sizing: border-box; }
  .toolbar {
    display: flex; align-items: center; gap: 8px;
    height: var(--header-height, 56px); padding: 0 12px;
    background: var(--app-header-background-color, var(--primary-color));
    color: var(--app-header-text-color, var(--text-primary-color, #fff));
    position: sticky; top: 0; z-index: 2;
  }
  .toolbar .title { flex: 1; font-size: 20px; }
  .toolbar button { color: inherit; }
  main { max-width: 1200px; margin: 0 auto; padding: 16px; }
  button {
    font: inherit; cursor: pointer; border: none; border-radius: 8px;
    padding: 8px 14px; background: var(--primary-color); color: var(--text-primary-color, #fff);
  }
  button.flat { background: transparent; color: var(--primary-color); }
  button:disabled { opacity: .4; cursor: default; }
  button.danger { background: var(--error-color, #db4437); }
  button.icon { background: transparent; padding: 6px; display: inline-flex; }
  .card {
    background: var(--card-background-color, #fff); border-radius: var(--radius);
    box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.15));
    padding: 16px;
  }
  .overview { display: grid; grid-template-columns: 2fr 1fr 1fr 1fr; gap: 12px; margin-bottom: 16px; }
  @media (max-width: 800px) {
    .overview { grid-template-columns: repeat(3, 1fr); gap: 8px; }
    .overview .current { grid-column: 1 / -1; }
    .overview .card { padding: 12px; }
    .big { font-size: 22px; }
    .label { font-size: 11px; }
    main { padding: 12px; }
    main .grid { grid-template-columns: repeat(auto-fill, minmax(100px, 1fr)); gap: 12px; }
    main .tab { padding: 10px 8px; }

  }
  .current { display: flex; gap: 16px; align-items: center; cursor: pointer; }
  .current img, .current .ph { width: 64px; height: 96px; border-radius: 6px; object-fit: cover; flex: none; }
  .current .info { flex: 1; min-width: 0; }
  .label { font-size: 12px; text-transform: uppercase; letter-spacing: .05em; color: var(--secondary-text-color); }
  .big { font-size: 28px; font-weight: 500; margin-top: 4px; }
  .ttl { font-weight: 500; font-size: 16px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .sub { color: var(--secondary-text-color); font-size: 14px; }
  .bar { height: 8px; border-radius: 4px; background: var(--divider-color, #ddd); overflow: hidden; margin: 8px 0 4px; }
  .bar > div { height: 100%; background: var(--primary-color); }
  .tabs { display: flex; gap: 4px; border-bottom: 1px solid var(--divider-color); margin-bottom: 16px; overflow-x: auto; scrollbar-width: none; }
  .tabs::-webkit-scrollbar { display: none; }
  .tab {
    background: none; color: var(--secondary-text-color); border-radius: 0;
    border-bottom: 2px solid transparent; padding: 10px 14px; white-space: nowrap;
  }
  .tab.active { color: var(--primary-color); border-bottom-color: var(--primary-color); }
  .tab .count { font-size: 12px; opacity: .8; margin-left: 4px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 16px; }
  .tile { cursor: pointer; }
  .tile .cover {
    aspect-ratio: 2 / 3; width: 100%; border-radius: 8px; overflow: hidden;
    background: var(--secondary-background-color); box-shadow: 0 2px 6px rgba(0,0,0,.2);
    transition: transform .15s;
  }
  .tile:hover .cover { transform: translateY(-3px); }
  .tile img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .ph {
    display: flex; align-items: center; justify-content: center; text-align: center; padding: 8px;
    background: linear-gradient(135deg, var(--primary-color), var(--accent-color, #888));
    color: #fff; font-weight: 500; font-size: 14px; overflow: hidden;
  }
  .tile .cover .ph { height: 100%; }
  .tile .ttl { font-size: 14px; margin-top: 6px; }
  .tile .sub { font-size: 12px; }
  .tile .stars { color: #f5b301; font-size: 14px; }
  .empty { text-align: center; padding: 48px 16px; color: var(--secondary-text-color); }
  .overlay {
    position: fixed; inset: 0; background: rgba(0,0,0,.5); z-index: 10;
    display: flex; align-items: center; justify-content: center; padding: 16px;
  }
  .dialog {
    background: var(--card-background-color, #fff); color: var(--primary-text-color);
    border-radius: var(--radius); width: 100%; max-width: 640px; max-height: 90vh;
    overflow: auto; padding: 20px; position: relative;
  }
  .dialog h2 { margin: 0 0 12px; font-size: 20px; font-weight: 500; padding-right: 32px; }
  .close { position: absolute; top: 12px; right: 12px; color: var(--secondary-text-color); }
  .detail { display: grid; grid-template-columns: 140px 1fr; gap: 20px; }
  @media (max-width: 560px) { .detail { grid-template-columns: 1fr; } .detail .cover { max-width: 160px; } }
  .detail .cover { aspect-ratio: 2/3; border-radius: 8px; overflow: hidden; background: var(--secondary-background-color); }
  .detail .cover img { width: 100%; height: 100%; object-fit: cover; }
  .field { margin-bottom: 14px; }
  .field label { display: block; font-size: 13px; color: var(--secondary-text-color); margin-bottom: 4px; }
  select, input[type=text], input[type=number], input[type=search], textarea {
    font: inherit; width: 100%; padding: 8px 10px; border-radius: 8px;
    border: 1px solid var(--divider-color, #ccc);
    background: var(--input-fill-color, var(--secondary-background-color)); color: var(--primary-text-color);
  }
  textarea { min-height: 90px; resize: vertical; }
  input[type=range] { width: 100%; accent-color: var(--primary-color); }
  .row { display: flex; gap: 8px; align-items: center; }
  .row input[type=number] { width: 90px; flex: none; }
  .starpick button { background: none; color: #f5b301; font-size: 28px; padding: 0 2px; line-height: 1; }
  .starpick button.off { color: var(--disabled-text-color, #bbb); }
  .actions { display: flex; justify-content: space-between; gap: 8px; margin-top: 16px; flex-wrap: wrap; }
  .results { display: flex; flex-direction: column; gap: 8px; margin-top: 12px; }
  .result {
    display: flex; gap: 12px; align-items: center; padding: 8px; border-radius: 8px;
    border: 1px solid var(--divider-color); cursor: pointer; background: none; color: inherit; text-align: left;
  }
  .result:hover, .result.selected { border-color: var(--primary-color); background: rgba(var(--rgb-primary-color, 3,169,244), .08); }
  .result img, .result .ph { width: 44px; height: 66px; border-radius: 4px; object-fit: cover; flex: none; font-size: 10px; padding: 2px; }
  .result .info { flex: 1; min-width: 0; }
  .muted { color: var(--secondary-text-color); font-size: 13px; }
  .error { color: var(--error-color, #db4437); margin-top: 8px; }
  ha-icon { --mdc-icon-size: 22px; }
  .chips { display: flex; gap: 8px; align-items: center; margin: 10px 0 6px; flex-wrap: wrap; }
  .chip {
    background: transparent; color: var(--primary-text-color); border: 1px solid var(--divider-color);
    border-radius: 16px; padding: 4px 12px; font-size: 13px;
  }
  .chip.active { background: var(--primary-color); color: var(--text-primary-color, #fff); border-color: var(--primary-color); }
  .spinner {
    width: 16px; height: 16px; border-radius: 50%;
    border: 2px solid var(--divider-color); border-top-color: var(--primary-color);
    animation: spin .8s linear infinite;
  }
  .spinner[hidden] { display: none; }
  @keyframes spin { to { transform: rotate(360deg); } }
  .results { max-height: 46vh; overflow-y: auto; }
  .result:disabled { opacity: .6; cursor: default; }
  .badge { font-size: 12px; color: var(--primary-color); white-space: nowrap; flex: none; }
  .badge.done { color: var(--secondary-text-color); }
  .ok { color: var(--success-color, #43a047); margin-top: 8px; font-size: 14px; }
`;

class BooksPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._data = { books: [], stats: {} };
    this._tab = "reading";
    this._tabChosen = false;
    this._dialog = null; // {type: "detail", id} | {type: "add", ...}
    this._unsub = null;
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) {
      this._render();
      this._subscribe();
    }
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    if (menu) menu.hass = hass;
  }

  set narrow(narrow) {
    this._narrow = narrow;
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    if (menu) menu.narrow = narrow;
  }

  set panel(panel) {
    this._panel = panel;
  }

  connectedCallback() {
    if (this._hass && !this._unsub) this._subscribe();
  }

  disconnectedCallback() {
    if (this._unsub) {
      this._unsub.then((unsub) => unsub()).catch(() => {});
      this._unsub = null;
    }
  }

  _subscribe() {
    if (this._unsub || !this._hass) return;
    this._unsub = this._hass.connection.subscribeMessage(
      (data) => {
        this._data = data;
        if (!this._tabChosen) {
          const reading = data.books.some((b) => b.status === "reading");
          this._tab = reading ? "reading" : "want_to_read";
        }
        this._renderMain();
        this._refreshDetail();
      },
      { type: "books/subscribe" }
    );
    this._unsub.catch((err) => {
      this._unsub = null;
      this._renderError(err.message || String(err));
    });
  }

  _ws(msg) {
    return this._hass.callWS(msg);
  }

  _book(id) {
    return this._data.books.find((b) => b.id === id);
  }

  // ---------- Rendering ----------

  _render() {
    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <div class="toolbar">
        <ha-menu-button></ha-menu-button>
        <div class="title">${esc(this._panel?.title || "Bücher")}</div>
        <button class="flat" id="add" style="color:inherit">
          <ha-icon icon="mdi:plus"></ha-icon> Buch hinzufügen
        </button>
      </div>
      <main id="main"></main>
      <div id="dialog"></div>
    `;
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    menu.hass = this._hass;
    menu.narrow = this._narrow;
    this.shadowRoot.getElementById("add").addEventListener("click", () => this._openAdd());
    this._renderMain();
  }

  _renderError(message) {
    this.shadowRoot.getElementById("main").innerHTML =
      `<div class="card empty">Fehler: ${esc(message)}</div>`;
  }

  _coverHtml(book, cls = "") {
    return book.cover_url
      ? `<img class="${cls}" src="${esc(book.cover_url)}" alt="" loading="lazy">`
      : `<div class="ph ${cls}">${esc(book.title)}</div>`;
  }

  _renderMain() {
    const main = this.shadowRoot.getElementById("main");
    if (!main) return;
    const { books, stats } = this._data;
    const current = stats.current_book_id ? this._book(stats.current_book_id) : null;
    const counts = Object.fromEntries(STATUSES.map((s) => [s.key, 0]));
    books.forEach((b) => counts[b.status]++);

    let shelf = books.filter((b) => b.status === this._tab);
    if (this._tab === "read") {
      shelf = shelf.sort((a, b) => (b.finished || "").localeCompare(a.finished || ""));
    } else if (this._tab === "reading" || this._tab === "abandoned") {
      shelf = shelf.sort((a, b) => (b.status_changed || "").localeCompare(a.status_changed || ""));
    }

    const currentHtml = current
      ? `
        <div class="card current" data-id="${esc(current.id)}">
          ${this._coverHtml(current)}
          <div class="info">
            <div class="label">Aktuelles Buch</div>
            <div class="ttl">${esc(current.title)}</div>
            <div class="sub">${esc(current.author || "")}</div>
            ${current.pages ? `
              <div class="bar"><div style="width:${current.progress || 0}%"></div></div>
              <div class="sub">Seite ${current.current_page} von ${current.pages} · ${Math.round(current.progress || 0)} %</div>`
              : `<div class="sub">Seite ${current.current_page}</div>`}
          </div>
        </div>`
      : `
        <div class="card current">
          <div class="info">
            <div class="label">Aktuelles Buch</div>
            <div class="sub" style="margin-top:8px">Du liest gerade nichts. Wähle ein Buch aus „Will lesen“.</div>
          </div>
        </div>`;

    main.innerHTML = `
      <div class="overview">
        ${currentHtml}
        <div class="card"><div class="label">Bücher ${esc(stats.year || "")}</div><div class="big">${stats.books_this_year ?? 0}</div></div>
        <div class="card"><div class="label">Seiten ${esc(stats.year || "")}</div><div class="big">${(stats.pages_this_year ?? 0).toLocaleString("de-DE")}</div></div>
        <div class="card"><div class="label">Seiten gesamt</div><div class="big">${(stats.pages_total ?? 0).toLocaleString("de-DE")}</div></div>
      </div>
      <div class="tabs">
        ${STATUSES.map((s) => `
          <button class="tab ${s.key === this._tab ? "active" : ""}" data-tab="${s.key}">
            ${s.label}<span class="count">${counts[s.key]}</span>
          </button>`).join("")}
      </div>
      ${shelf.length ? `
        <div class="grid">
          ${shelf.map((b) => `
            <div class="tile" data-id="${esc(b.id)}">
              <div class="cover">${this._coverHtml(b)}</div>
              <div class="ttl">${esc(b.title)}</div>
              <div class="sub">${esc(b.author || "")}</div>
              ${b.status === "reading" && b.pages ? `<div class="bar"><div style="width:${b.progress || 0}%"></div></div>` : ""}
              ${b.rating ? `<div class="stars">${stars(b.rating)}</div>` : ""}
            </div>`).join("")}
        </div>`
        : `<div class="empty">Noch keine Bücher in „${STATUS_LABEL[this._tab]}“.<br><br>
             <button id="add-empty">Buch hinzufügen</button></div>`}
    `;

    main.querySelectorAll(".tab").forEach((el) =>
      el.addEventListener("click", () => {
        this._tab = el.dataset.tab;
        this._tabChosen = true;
        this._renderMain();
      })
    );
    main.querySelectorAll("[data-id]").forEach((el) =>
      el.addEventListener("click", () => this._openDetail(el.dataset.id))
    );
    main.querySelector("#add-empty")?.addEventListener("click", () => this._openAdd());
  }

  _closeDialog() {
    this._dialog = null;
    this.shadowRoot.getElementById("dialog").innerHTML = "";
  }

  _showDialog(inner) {
    const host = this.shadowRoot.getElementById("dialog");
    host.innerHTML = `
      <div class="overlay">
        <div class="dialog" role="dialog" aria-modal="true">
          <button class="icon close" title="Schließen"><ha-icon icon="mdi:close"></ha-icon></button>
          ${inner}
        </div>
      </div>`;
    const overlay = host.querySelector(".overlay");
    overlay.addEventListener("click", (ev) => {
      if (ev.target === overlay) this._closeDialog();
    });
    host.querySelector(".close").addEventListener("click", () => this._closeDialog());
    return host.querySelector(".dialog");
  }

  // ---------- Buchdetail ----------

  _openDetail(id) {
    const book = this._book(id);
    if (!book) return;
    this._dialog = { type: "detail", id };
    const max = book.pages || Math.max(book.current_page, 500);
    const dlg = this._showDialog(`
      <h2>${esc(book.title)}</h2>
      <div class="detail">
        <div class="cover">${book.cover_url ? `<img src="${esc(book.cover_url)}" alt="">` : `<div class="ph" style="height:100%">${esc(book.title)}</div>`}</div>
        <div>
          <div class="sub" style="margin-bottom:12px">
            ${esc(book.author || "Autor unbekannt")}
            ${book.pages ? ` · ${book.pages} Seiten` : ""}
            ${book.isbn ? ` · ISBN ${esc(book.isbn)}` : ""}
          </div>
          <div class="field">
            <label>Liste</label>
            <select id="status">
              ${STATUSES.map((s) => `<option value="${s.key}" ${s.key === book.status ? "selected" : ""}>${s.label}</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label>Aktuelle Seite <span id="pct"></span></label>
            <div class="row">
              <input type="range" id="page-range" min="0" max="${max}" value="${book.current_page}">
              <input type="number" id="page-num" min="0" max="${max}" value="${book.current_page}">
            </div>
          </div>
          <div class="field">
            <label>Bewertung</label>
            <div class="starpick" id="stars"></div>
          </div>
          <div class="field">
            <label>Notizen</label>
            <textarea id="notes" placeholder="Gedanken, Zitate, Empfehlung von …">${esc(book.notes || "")}</textarea>
          </div>
          <div class="muted" id="dates"></div>
        </div>
      </div>
      <div class="actions">
        <button class="danger" id="delete"><ha-icon icon="mdi:delete"></ha-icon> Löschen</button>
        <button id="done">Fertig</button>
      </div>
      <div class="error" id="err"></div>
    `);

    const range = dlg.querySelector("#page-range");
    const num = dlg.querySelector("#page-num");
    const showPct = (page) => {
      const b = this._book(id);
      dlg.querySelector("#pct").textContent = b?.pages
        ? `(${Math.round((Math.min(page, b.pages) / b.pages) * 100)} %)`
        : "";
    };
    showPct(book.current_page);
    range.addEventListener("input", () => { num.value = range.value; showPct(+range.value); });
    num.addEventListener("input", () => { range.value = num.value; showPct(+num.value); });
    const savePage = () => this._update(id, { page: Math.max(0, parseInt(num.value || "0", 10)) });
    range.addEventListener("change", savePage);
    num.addEventListener("change", savePage);

    dlg.querySelector("#status").addEventListener("change", (ev) =>
      this._update(id, { status: ev.target.value })
    );
    const notes = dlg.querySelector("#notes");
    const saveNotes = () => {
      const b = this._book(id);
      if (b && notes.value !== (b.notes || "")) this._update(id, { notes: notes.value });
    };
    notes.addEventListener("blur", saveNotes);
    dlg.querySelector("#done").addEventListener("click", () => { saveNotes(); this._closeDialog(); });
    dlg.querySelector("#delete").addEventListener("click", async () => {
      if (!confirm(`„${book.title}“ wirklich löschen?`)) return;
      await this._ws({ type: "books/delete", book_id: id });
      this._closeDialog();
    });
    this._refreshDetail();
  }

  _refreshDetail() {
    if (this._dialog?.type !== "detail") return;
    const dlg = this.shadowRoot.querySelector(".dialog");
    const book = this._book(this._dialog.id);
    if (!dlg) return;
    if (!book) { this._closeDialog(); return; }

    const starsEl = dlg.querySelector("#stars");
    starsEl.innerHTML = [1, 2, 3, 4, 5].map((n) =>
      `<button class="${book.rating && n <= book.rating ? "" : "off"}" data-n="${n}" title="${n} Sterne">★</button>`
    ).join("");
    starsEl.querySelectorAll("button").forEach((btn) =>
      btn.addEventListener("click", () => {
        const n = +btn.dataset.n;
        this._update(book.id, { rating: book.rating === n ? 0 : n });
      })
    );
    const status = dlg.querySelector("#status");
    if (status && this.shadowRoot.activeElement !== status) status.value = book.status;
    const range = dlg.querySelector("#page-range");
    const num = dlg.querySelector("#page-num");
    if (range && this.shadowRoot.activeElement !== range && this.shadowRoot.activeElement !== num) {
      range.value = book.current_page;
      num.value = book.current_page;
    }
    const parts = [`Hinzugefügt am ${formatDate(book.added)}`];
    if (book.started) parts.push(`begonnen am ${formatDate(book.started)}`);
    if (book.finished) parts.push(`beendet am ${formatDate(book.finished)}`);
    dlg.querySelector("#dates").textContent = parts.join(", ");
  }

  async _update(id, changes) {
    try {
      await this._ws({ type: "books/update", book_id: id, ...changes });
    } catch (err) {
      const el = this.shadowRoot.getElementById("err");
      if (el) el.textContent = err.message || String(err);
    }
  }

  // ---------- Hinzufügen ----------

  _inLibrary(result) {
    const key = (r) =>
      normalize(String(r.title).split(/[:–—]| - /)[0]) + "|" +
      normalize(String(r.author || "").split(",")[0]).split(" ").pop();
    const isbn = result.isbn;
    const k = key(result);
    return this._data.books.some(
      (b) => (isbn && b.isbn && b.isbn === isbn) || key(b) === k
    );
  }

  _openAdd() {
    this._lang = this._lang || "de";
    this._dialog = { type: "add", results: [], seq: 0, added: new Set() };
    const defaultStatus = this._tab;
    const dlg = this._showDialog(`
      <h2>Buch hinzufügen</h2>
      <div class="row">
        <input type="search" id="query" placeholder="Titel, Autor oder ISBN" autocomplete="off" autofocus>
      </div>
      <div class="chips" id="chips">
        <button type="button" class="chip" data-lang="de">Deutsch bevorzugen</button>
        <button type="button" class="chip" data-lang="all">Alle Sprachen</button>
        <span class="spinner" id="spinner" hidden></span>
      </div>
      <div class="muted" id="hint">Die Suche startet beim Tippen. Ein Klick auf ein Buch fügt es hinzu.</div>
      <div class="results" id="results"></div>
      <div class="actions">
        <div class="row" style="flex:1; min-width:200px">
          <label class="muted" for="target" style="white-space:nowrap">Hinzufügen zu</label>
          <select id="target">
            ${STATUSES.map((s) => `<option value="${s.key}" ${s.key === defaultStatus ? "selected" : ""}>${s.label}</option>`).join("")}
          </select>
        </div>
        <div class="row">
          <button class="flat" id="manual" title="Legt das Buch nur mit dem eingegebenen Titel an">Nur mit Titel anlegen</button>
          <button id="done">Fertig</button>
        </div>
      </div>
      <div class="ok" id="ok"></div>
      <div class="error" id="err"></div>
    `);
    dlg.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape") this._closeDialog();
    });
    const query = dlg.querySelector("#query");
    const hint = dlg.querySelector("#hint");
    const resultsEl = dlg.querySelector("#results");
    const spinner = dlg.querySelector("#spinner");
    const errEl = dlg.querySelector("#err");
    const okEl = dlg.querySelector("#ok");
    setTimeout(() => query.focus(), 50);

    const markChips = () =>
      dlg.querySelectorAll(".chip").forEach((c) =>
        c.classList.toggle("active", c.dataset.lang === this._lang)
      );
    markChips();

    const meta = (r) => {
      const parts = [];
      if (r.year) parts.push(r.year);
      if (r.pages) parts.push(`${r.pages} Seiten`);
      if (r.language === "de") parts.push("Deutsch");
      else if (r.language) parts.push(r.language.toUpperCase());
      return parts.join(" · ");
    };

    const renderResults = () => {
      const results = this._dialog.results;
      resultsEl.innerHTML = results.map((r, i) => {
        const have = this._inLibrary(r);
        const added = this._dialog.added.has(i);
        return `
          <button type="button" class="result" data-i="${i}" ${have || added ? "disabled" : ""}>
            ${r.cover_url ? `<img src="${esc(r.cover_url)}" alt="" loading="lazy">` : `<div class="ph">${esc(r.title)}</div>`}
            <div class="info">
              <div class="ttl">${esc(r.title)}</div>
              <div class="sub">${esc(r.author || "Autor unbekannt")}</div>
              <div class="muted">${esc(meta(r))}${r.isbn ? ` · ISBN ${esc(r.isbn)}` : ""}</div>
            </div>
            <div class="badge ${have || added ? "done" : ""}">${added ? "✓ Hinzugefügt" : have ? "✓ In deiner Bibliothek" : "+ Hinzufügen"}</div>
          </button>`;
      }).join("");
      resultsEl.querySelectorAll(".result").forEach((el) =>
        el.addEventListener("click", () => addResult(+el.dataset.i))
      );
    };

    const search = async () => {
      const q = query.value.trim();
      errEl.textContent = "";
      if (q.length < 2) {
        this._dialog.results = [];
        resultsEl.innerHTML = "";
        hint.textContent = "Die Suche startet beim Tippen. Ein Klick auf ein Buch fügt es hinzu.";
        spinner.hidden = true;
        return;
      }
      const seq = ++this._dialog.seq;
      spinner.hidden = false;
      try {
        const { results } = await this._ws({ type: "books/search", query: q, language: this._lang });
        if (this._dialog?.type !== "add" || seq !== this._dialog.seq) return;
        this._dialog.results = results;
        this._dialog.added = new Set();
        hint.innerHTML = results.length
          ? `${results.length} Treffer. Ein Klick fügt das Buch hinzu.`
          : `Nichts gefunden. Probiere nur den Titel oder die ISBN${this._lang === "de" ? ', oder <a href="#" id="all-langs">suche in allen Sprachen</a>' : ""}.`;
        dlg.querySelector("#all-langs")?.addEventListener("click", (ev) => {
          ev.preventDefault();
          this._lang = "all";
          markChips();
          search();
        });
        renderResults();
      } catch (err) {
        if (seq !== this._dialog?.seq) return;
        hint.textContent = "";
        errEl.textContent = err.message || String(err);
      } finally {
        if (seq === this._dialog?.seq) spinner.hidden = true;
      }
    };

    let timer = null;
    query.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(search, 400);
    });
    query.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter") {
        ev.preventDefault();
        clearTimeout(timer);
        search();
      }
    });
    dlg.querySelectorAll(".chip").forEach((chip) =>
      chip.addEventListener("click", () => {
        this._lang = chip.dataset.lang;
        markChips();
        search();
      })
    );

    const add = async (data, label) => {
      const status = dlg.querySelector("#target").value;
      errEl.textContent = "";
      try {
        await this._ws({ type: "books/add", status, ...data });
        this._tab = status;
        this._tabChosen = true;
        okEl.textContent = `„${label}“ wurde zu „${STATUS_LABEL[status]}“ hinzugefügt.`;
        this._renderMain();
        return true;
      } catch (err) {
        errEl.textContent = err.message || String(err);
        return false;
      }
    };
    const addResult = async (i) => {
      const r = this._dialog.results[i];
      if (!r) return;
      const data = { title: r.title };
      for (const key of ["author", "pages", "isbn", "cover_url"]) if (r[key]) data[key] = r[key];
      if (await add(data, r.title)) {
        this._dialog.added.add(i);
        renderResults();
      }
    };
    dlg.querySelector("#manual").addEventListener("click", async () => {
      const title = query.value.trim();
      if (!title) {
        errEl.textContent = "Bitte zuerst einen Titel eingeben.";
        return;
      }
      if (await add({ title }, title)) query.select();
    });
    dlg.querySelector("#done").addEventListener("click", () => this._closeDialog());
  }
}

if (!customElements.get("books-panel")) {
  customElements.define("books-panel", BooksPanel);
}
