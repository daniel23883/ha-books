// Bücher-Panel für Home Assistant. Kein Build-Schritt nötig.

const STATUSES = [
  { key: "wishlist", label: "Wunschliste", icon: "mdi:star-outline" },
  { key: "want_to_read", label: "Ungelesen", icon: "mdi:bookmark-outline" },
  { key: "reading", label: "Lese gerade", icon: "mdi:book-open-page-variant" },
  { key: "read", label: "Gelesen", icon: "mdi:book-check" },
  { key: "abandoned", label: "Abgebrochen", icon: "mdi:book-cancel" },
];
const FORMATS = [
  { key: "paper", label: "Papierbuch", short: "Papier" },
  { key: "ebook", label: "E-Book", short: "E-Book" },
  { key: "audiobook", label: "Hörbuch", short: "Hörbuch" },
];
const FORMAT_LABEL = Object.fromEntries(FORMATS.map((f) => [f.key, f.label]));
const isAudio = (book) => book.format === "audiobook";
const hm = (min) => `${Math.floor(min / 60)} h ${String(Math.round(min % 60)).padStart(2, "0")} min`;
const totalOf = (book) => (isAudio(book) ? book.duration_minutes : book.pages) || 0;
const sizeText = (book) => (isAudio(book) ? (book.duration_minutes ? hm(book.duration_minutes) : "") : (book.pages ? `${book.pages} Seiten` : ""));
const progressText = (book) => {
  const total = totalOf(book);
  const pct = Math.round(book.progress || 0);
  if (isAudio(book)) {
    return total ? `${hm(book.current_page)} von ${hm(total)} · ${pct} %` : (book.current_page ? hm(book.current_page) : "");
  }
  return total ? `Seite ${book.current_page} von ${total} · ${pct} %` : `Seite ${book.current_page}`;
};
const STATUS_WORDS = {
  text: { wishlist: "Wunschliste", want_to_read: "Ungelesen", reading: "Lese gerade", read: "Gelesen", abandoned: "Abgebrochen" },
  audio: { wishlist: "Wunschliste", want_to_read: "Ungehört", reading: "Höre gerade", read: "Gehört", abandoned: "Abgebrochen" },
  mixed: { wishlist: "Wunschliste", want_to_read: "Ungelesen/Ungehört", reading: "Lese/Höre gerade", read: "Gelesen/Gehört", abandoned: "Abgebrochen" },
};
// format: "paper" | "ebook" | "audiobook" | "mixed" (Reiter mit gemischten Formaten)
const statusLabel = (status, format) =>
  STATUS_WORDS[format === "audiobook" ? "audio" : format === "mixed" ? "mixed" : "text"][status];
const STATUS_LABEL = STATUS_WORDS.text;

// Lenny, das Bücherschaf, freut sich (gleiche Farben und Form wie das Logo).
const LENNY_SVG = `
<svg class="lenny-svg" viewBox="0 0 256 256" aria-hidden="true">
  <g class="sparks" fill="#F7BE4B">
    <path class="sp s1" d="M36 60 l4 10 10 4 -10 4 -4 10 -4 -10 -10 -4 10 -4z"/>
    <path class="sp s2" d="M222 44 l3 8 8 3 -8 3 -3 8 -3 -8 -8 -3 8 -3z" fill="#1FC2B3"/>
    <path class="sp s3" d="M214 112 l3 7 7 3 -7 3 -3 7 -3 -7 -7 -3 7 -3z"/>
    <circle class="sp s4" cx="30" cy="126" r="5" fill="#1FC2B3"/>
  </g>
  <g class="hop">
    <!-- erhobene Vorderbeine -->
    <rect x="66" y="132" width="14" height="30" rx="7" fill="#3B4252" transform="rotate(34 73 150)"/>
    <rect x="176" y="132" width="14" height="30" rx="7" fill="#3B4252" transform="rotate(-34 183 150)"/>
    <rect x="98" y="182" width="14" height="30" rx="6" fill="#3B4252"/>
    <rect x="144" y="182" width="14" height="30" rx="6" fill="#3B4252"/>
    <g fill="#9AA6B6">
      <circle cx="78" cy="138" r="33"/><circle cx="178" cy="138" r="33"/>
      <circle cx="92" cy="104" r="31"/><circle cx="164" cy="104" r="31"/>
      <circle cx="128" cy="92" r="33"/><circle cx="96" cy="164" r="31"/>
      <circle cx="160" cy="164" r="31"/><circle cx="128" cy="156" r="38"/>
    </g>
    <g fill="#EEF1F5">
      <circle cx="78" cy="138" r="30"/><circle cx="178" cy="138" r="30"/>
      <circle cx="92" cy="104" r="28"/><circle cx="164" cy="104" r="28"/>
      <circle cx="128" cy="92" r="30"/><circle cx="96" cy="164" r="28"/>
      <circle cx="160" cy="164" r="28"/><circle cx="128" cy="156" r="35"/>
    </g>
    <ellipse cx="98" cy="130" rx="17" ry="8" transform="rotate(-24 98 130)" fill="#3B4252"/>
    <ellipse cx="158" cy="130" rx="17" ry="8" transform="rotate(24 158 130)" fill="#3B4252"/>
    <path d="M128 98 C103 98 99 124 103 144 C106 162 117 172 128 172 C139 172 150 162 153 144 C157 124 153 98 128 98 Z" fill="#3B4252"/>
    <!-- glückliche Augen und offener Mund -->
    <path d="M110 131 Q117 122 124 131 M132 131 Q139 122 146 131" stroke="#fff" stroke-width="4" stroke-linecap="round" fill="none"/>
    <circle cx="108" cy="146" r="5" fill="#F28B9B" opacity=".75"/><circle cx="148" cy="146" r="5" fill="#F28B9B" opacity=".75"/>
    <ellipse cx="128" cy="150" rx="11" ry="8" fill="#566074"/>
    <path d="M120 152 Q128 164 136 152 Z" fill="#1D2330"/>
    <path d="M123 160 Q128 165 133 160 Z" fill="#F28B9B"/>
    <g fill="#9AA6B6"><circle cx="118" cy="98" r="13"/><circle cx="138" cy="98" r="13"/></g>
    <g fill="#EEF1F5"><circle cx="118" cy="98" r="11"/><circle cx="138" cy="98" r="11"/></g>
    <!-- Kopfhörer -->
    <path d="M96 134 C92 78 164 78 160 134" fill="none" stroke="#12877E" stroke-width="12" stroke-linecap="round"/>
    <path d="M96 134 C92 78 164 78 160 134" fill="none" stroke="#1FC2B3" stroke-width="7" stroke-linecap="round"/>
    <rect x="84" y="119" width="22" height="40" rx="10" fill="#12877E"/><rect x="86" y="121" width="18" height="36" rx="8" fill="#1FC2B3"/>
    <rect x="150" y="119" width="22" height="40" rx="10" fill="#12877E"/><rect x="152" y="121" width="18" height="36" rx="8" fill="#1FC2B3"/>
  </g>
</svg>`;
const LENNY_TEXT = [
  "Geschafft! Wieder ein Buch gelesen.",
  "Mäh-ravo! Das Buch ist durch.",
  "Gut gemacht! Auf zum nächsten?",
  "Fertig gelesen, das feiern wir!",
];
const LENNY_AUDIO = [
  "Geschafft! Schön zugehört.",
  "Mäh-ravo! Das Hörbuch ist durch.",
  "Gut gemacht! Was hören wir als Nächstes?",
  "Fertig gehört, das feiern wir!",
];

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
// Zeitstempel -> Wert für <input type="date"> (Ortszeit, JJJJ-MM-TT)
const isoToDate = (iso) => {
  if (!iso) return "";
  const d = new Date(iso);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};
const todayDate = () => isoToDate(new Date().toISOString());
// Datumsfeld mit Kalender (ein Tipp irgendwo im Feld öffnet ihn), Symbol und „Heute“-Knopf
const dateBox = (id, iso) => `
  <div class="datebox">
    <input type="date" id="${id}" max="${todayDate()}" value="${isoToDate(iso)}">
    <button type="button" class="flat icon" data-pick="${id}" title="Kalender öffnen" aria-label="Kalender öffnen"><ha-icon icon="mdi:calendar"></ha-icon></button>
    <button type="button" class="flat" data-today="${id}" title="Heutiges Datum eintragen">Heute</button>
  </div>`;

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
    display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
    min-height: var(--header-height, 56px); padding: 4px 12px;
    background: var(--app-header-background-color, var(--primary-color));
    color: var(--app-header-text-color, var(--text-primary-color, #fff));
    position: sticky; top: 0; z-index: 2;
  }
  .toolbar ha-menu-button { flex: none; }
  .toolbar .title { flex: 1 1 0; font-size: 20px; display: flex; flex-direction: column; line-height: 1.15; min-width: 0; }
  .toolbar .title > span { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .toolbar .ver { font-size: 11px; opacity: .8; }
  .toolbar #add, .toolbar .seg { flex: none; }
  .toolbar .logo { background: rgba(255,255,255,.92); border-radius: 10px; padding: 3px; flex: none; }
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
  .nototal a { color: var(--primary-color); }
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
  @media (max-width: 560px) { .detail { grid-template-columns: minmax(0, 1fr); } .detail .cover { max-width: 160px; } }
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
  .short { display: none; }
  @media (max-width: 600px) {
    .long { display: none; } .short { display: inline; }
    .toolbar .title { font-size: 18px; }
    /* Handy: erste Zeile Menü, Logo, Titel, „+ Buch“, zweite Zeile der Umschalter über die ganze Breite */
    .toolbar { padding: 6px 8px; row-gap: 6px; }
    .toolbar .seg { order: 10; flex: 1 0 100%; }
    .toolbar .seg button { flex: 1; }
  }
  .seg { display: flex; border: 1px solid rgba(255,255,255,.6); border-radius: 8px; overflow: hidden; }
  .seg button { background: transparent; color: inherit; border-radius: 0; padding: 6px 12px; }
  .seg button.active { background: rgba(255,255,255,.25); }
  .row.two { gap: 12px; align-items: flex-start; }
  .row.two .field { flex: 1; min-width: 0; }
  .tile .cover { position: relative; }
  .fmt {
    position: absolute; left: 6px; bottom: 6px; background: rgba(0,0,0,.65); color: #fff;
    font-size: 11px; padding: 2px 6px; border-radius: 4px;
  }
  .stats-controls { display: flex; flex-wrap: wrap; gap: 8px 24px; margin-bottom: 16px; align-items: center; }
  .stats-controls .chips { margin: 0; }
  .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-bottom: 16px; }
  .charts { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; }
  .shelf-fmt { margin: 0 0 12px; }
  .chart h3 { margin: 0 0 12px; font-size: 15px; font-weight: 500; }
  .chart svg { width: 100%; height: auto; display: block; overflow: visible; }
  .chart .axis { fill: var(--secondary-text-color); font-size: 11px; }
  .chart .val { fill: var(--primary-text-color); font-size: 11px; }
  .chart .bar-rect { fill: var(--primary-color); }
  .chart .bar-rect.alt { fill: var(--accent-color, #ff9800); }
  .hbar { display: grid; grid-template-columns: 96px 1fr 44px; gap: 8px; align-items: center; margin: 6px 0; font-size: 14px; }
  .hbar .track { height: 14px; border-radius: 7px; background: var(--divider-color, #ddd); overflow: hidden; }
  .hbar .fill { height: 100%; background: var(--primary-color); }
  .hbar .num { text-align: right; color: var(--secondary-text-color); }
  .facts { list-style: none; margin: 0; padding: 0; font-size: 14px; }
  .facts li { padding: 6px 0; border-bottom: 1px solid var(--divider-color); display: flex; justify-content: space-between; gap: 12px; }
  .facts li:last-child { border-bottom: none; }
  .facts .k { color: var(--secondary-text-color); }
  .facts .v { text-align: right; }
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
  .spinner[hidden], .field[hidden] { display: none; }
  .datebox { display: flex; align-items: center; flex-wrap: wrap; gap: 4px; }
  .datebox input[type="date"] { flex: 1 1 130px; min-width: 0; box-sizing: border-box; }
  .datebox button { padding: 6px 8px; flex: none; }
  @keyframes spin { to { transform: rotate(360deg); } }
  .dur { gap: 6px; flex-wrap: wrap; margin: 8px 0; }
  .dur input[type=number] { width: 72px; flex: none; }
  .dur[hidden] { display: none; }
  .candidates { display: flex; flex-direction: column; gap: 6px; margin-top: 8px; }
  .candidate {
    display: grid; grid-template-columns: 1fr auto; gap: 2px 8px; text-align: left;
    background: none; color: inherit; border: 1px solid var(--divider-color); border-radius: 8px; padding: 8px;
  }
  .candidate:hover { border-color: var(--primary-color); }
  .candidate .muted { grid-column: 1; }
  .candidate .len { grid-column: 2; grid-row: 1 / span 2; align-self: center; color: var(--primary-color); font-weight: 500; white-space: nowrap; }
  .scan { margin-top: 12px; padding: 12px; border-radius: 8px; border: 1px solid var(--divider-color); }
  .scan[hidden] { display: none; }
  .scanbox { position: relative; }
  .scanbox video { width: 100%; max-height: 38vh; background: #000; border-radius: 8px; display: block; object-fit: cover; }
  .scanbox video[hidden] { display: none; }
  .scanbox video:not([hidden])::after { content: ""; }
  .scan .muted { margin-top: 8px; }
  .results { max-height: 46vh; overflow-y: auto; }
  .lenny { position: fixed; right: 16px; bottom: 16px; z-index: 20; display: flex; align-items: flex-end; gap: 6px;
    pointer-events: auto; cursor: pointer; animation: lenny-in .45s cubic-bezier(.2,1.3,.4,1) both; }
  .lenny.out { animation: lenny-out .4s ease-in forwards; }
  .lenny .bubble { position: relative; max-width: 210px; background: var(--card-background-color, #fff); color: var(--primary-text-color);
    border: 2px solid var(--primary-color); border-radius: 16px; padding: 10px 14px; font-size: 14px; line-height: 1.3;
    box-shadow: 0 4px 16px rgba(0,0,0,.25); transform-origin: 100% 100%; animation: bubble-pop .4s .25s cubic-bezier(.2,1.5,.4,1) both; }
  .lenny .bubble::after { content: ""; position: absolute; right: -9px; bottom: 14px; width: 14px; height: 14px; background: inherit;
    border-right: 2px solid var(--primary-color); border-top: 2px solid var(--primary-color); transform: rotate(45deg); }
  .lenny .bubble b { display: block; font-size: 12px; color: var(--primary-color); margin-bottom: 2px; letter-spacing: .04em; }
  .lenny-svg { width: 110px; height: 110px; flex: none; overflow: visible; filter: drop-shadow(0 4px 6px rgba(0,0,0,.25)); }
  .lenny .hop { animation: lenny-hop .7s .3s ease-in-out 3; transform-origin: 128px 212px; }
  .lenny .sp { animation: lenny-twinkle .9s ease-in-out infinite alternate; transform-box: fill-box; transform-origin: center; }
  .lenny .s2 { animation-delay: .2s; } .lenny .s3 { animation-delay: .4s; } .lenny .s4 { animation-delay: .6s; }
  @keyframes lenny-in { from { transform: translateY(140%); opacity: 0; } to { transform: none; opacity: 1; } }
  @keyframes lenny-out { to { transform: translateY(140%); opacity: 0; } }
  @keyframes bubble-pop { from { transform: scale(.2); opacity: 0; } to { transform: scale(1); opacity: 1; } }
  @keyframes lenny-hop { 0%, 100% { transform: translateY(0) scale(1, 1); } 20% { transform: translateY(0) scale(1.05, .92); }
    50% { transform: translateY(-26px) scale(.97, 1.04); } 80% { transform: translateY(0) scale(1.05, .92); } }
  @keyframes lenny-twinkle { from { transform: scale(.5) rotate(0); opacity: .4; } to { transform: scale(1.15) rotate(25deg); opacity: 1; } }
  @media (prefers-reduced-motion: reduce) {
    .lenny, .lenny.out, .lenny .bubble, .lenny .hop, .lenny .sp { animation: none; }
    .lenny.out { opacity: 0; transition: opacity .3s; }
  }
  .rw { display: flex; flex-direction: column; gap: 4px; }
  .selopts { display: flex; gap: 8px; padding: 0 4px 4px 56px; }
  .selopts select { flex: 1; min-width: 0; }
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
    this._updateHeader();
  }

  _updateHeader() {
    const name = this._panel?.config?.name || "Bücherschaf";
    const version = this._panel?.config?.version;
    const nameEl = this.shadowRoot.getElementById("app-name");
    if (!nameEl) return;
    nameEl.textContent = name;
    const verEl = this.shadowRoot.getElementById("app-ver");
    verEl.textContent = version ? `Version ${version}` : "";
    this.shadowRoot.querySelector(".logo").title = version ? `${name} ${version}` : name;
  }

  _coverFailed(ev) {
    // Lädt ein Cover nicht, zeigt das Panel den Titel-Platzhalter statt eines kaputten Bilds.
    const img = ev.target;
    if (!(img instanceof HTMLImageElement) || img.dataset.ph === undefined) return;
    const ph = document.createElement("div");
    ph.className = `ph ${img.className}`.trim();
    ph.textContent = img.dataset.ph;
    if (img.closest(".detail")) ph.style.height = "100%";
    img.replaceWith(ph);
  }

  connectedCallback() {
    if (!this._popHandler) {
      this._popHandler = () => this._onPopState();
      window.addEventListener("popstate", this._popHandler);
    }
    if (!this._coverHandler) {
      this._coverHandler = (ev) => this._coverFailed(ev);
      this.shadowRoot.addEventListener("error", this._coverHandler, true);
    }
    if (this._hass && !this._unsub) this._subscribe();
  }

  disconnectedCallback() {
    if (this._popHandler) {
      window.removeEventListener("popstate", this._popHandler);
      this._popHandler = null;
    }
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
        <img class="logo" src="/books_static/logo.svg" alt="" width="36" height="36">
        <div class="title"><span id="app-name"></span><span class="ver" id="app-ver"></span></div>
        <div class="seg" id="views">
          <button data-view="shelf" class="active">Regal</button>
          <button data-view="stats">Statistik</button>
        </div>
        <button class="flat" id="add" style="color:inherit">
          <span class="long">+ Buch hinzufügen</span><span class="short">+ Buch</span>
        </button>
      </div>
      <main id="main"></main>
      <div id="dialog"></div>
      <div id="lenny"></div>
    `;
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    menu.hass = this._hass;
    menu.narrow = this._narrow;
    this._updateHeader();
    this.shadowRoot.getElementById("add").addEventListener("click", () => this._openAdd());
    this.shadowRoot.querySelectorAll("#views button").forEach((btn) =>
      btn.addEventListener("click", () => {
        this._view = btn.dataset.view;
        this._renderMain();
      })
    );
    this._renderMain();
  }

  _renderError(message) {
    this.shadowRoot.getElementById("main").innerHTML =
      `<div class="card empty">Fehler: ${esc(message)}</div>`;
  }

  _coverHtml(book, cls = "") {
    return book.cover_url
      ? `<img class="${cls}" src="${esc(book.cover_url)}" alt="" loading="lazy" data-ph="${esc(book.title)}">`
      : `<div class="ph ${cls}">${esc(book.title)}</div>`;
  }

  _renderMain() {
    const main = this.shadowRoot.getElementById("main");
    if (!main) return;
    this.shadowRoot.querySelectorAll("#views button").forEach((b) =>
      b.classList.toggle("active", b.dataset.view === (this._view || "shelf"))
    );
    if (this._view === "stats") {
      this._renderStats(main);
      return;
    }
    const { books, stats } = this._data;
    const current = stats.current_book_id ? this._book(stats.current_book_id) : null;
    const hasAudio = books.some(isAudio);
    const formatsPresent = new Set(books.map((b) => b.format));
    if (formatsPresent.size < 2) this._shelfFmt = "all";
    const shelfFmt = this._shelfFmt || "all";
    const visible = books.filter((b) => shelfFmt === "all" || b.format === shelfFmt);
    const tabFormat = shelfFmt === "all" ? (hasAudio ? "mixed" : "paper") : shelfFmt;
    const counts = Object.fromEntries(STATUSES.map((s) => [s.key, 0]));
    visible.forEach((b) => counts[b.status]++);

    let shelf = visible.filter((b) => b.status === this._tab);
    if (this._tab === "wishlist" || this._tab === "want_to_read") {
      // Wunschliste und Ungelesen/Ungehört: alphabetisch nach Titel
      shelf = shelf.sort((a, b) => a.title.localeCompare(b.title, "de", { sensitivity: "base", numeric: true }));
    } else if (this._tab === "read") {
      shelf = shelf.sort((a, b) => (b.finished || "").localeCompare(a.finished || ""));
    } else if (this._tab === "reading" || this._tab === "abandoned") {
      shelf = shelf.sort((a, b) => (b.status_changed || "").localeCompare(a.status_changed || ""));
    }

    const audioYear = { count: 0, minutes: 0 };
    books.forEach((b) => {
      if (isAudio(b) && b.status === "read" && b.finished && new Date(b.finished).getFullYear() === (stats.year || new Date().getFullYear())) {
        audioYear.count++;
        audioYear.minutes += b.duration_minutes || 0;
      }
    });

    const currentHtml = current
      ? `
        <div class="card current" data-id="${esc(current.id)}">
          ${this._coverHtml(current)}
          <div class="info">
            <div class="label">${isAudio(current) ? "Aktuelles Hörbuch" : "Aktuelles Buch"}</div>
            <div class="ttl">${esc(current.title)}</div>
            <div class="sub">${esc(current.author || "")}${current.format !== "paper" ? ` · ${FORMAT_LABEL[current.format]}` : ""}</div>
            ${totalOf(current) ? `<div class="bar"><div style="width:${Math.min(100, Math.max(0, current.progress || 0))}%"></div></div>` : ""}
            <div class="sub">${esc(progressText(current))}</div>
            ${totalOf(current) ? "" : `<div class="muted nototal">${isAudio(current) ? "Dauer" : "Seitenzahl"} unbekannt, der Fortschritt lässt sich nicht berechnen. <a href="#" class="set-total" data-id="${esc(current.id)}">${isAudio(current) ? "Dauer" : "Seitenzahl"} eintragen</a></div>`}
          </div>
        </div>`
      : `
        <div class="card current">
          <div class="info">
            <div class="label">Aktuelles Buch</div>
            <div class="sub" style="margin-top:8px">Du liest gerade nichts. Wähle ein Buch aus „Ungelesen“.</div>
          </div>
        </div>`;

    main.innerHTML = `
      <div class="overview">
        ${currentHtml}
        <div class="card"><div class="label">${hasAudio ? "Gelesen/Gehört" : "Gelesen"} ${esc(stats.year || "")}</div><div class="big">${stats.books_this_year ?? 0}</div>${audioYear.count ? `<div class="sub">davon ${audioYear.count} ${audioYear.count === 1 ? "Hörbuch" : "Hörbücher"}</div>` : ""}</div>
        <div class="card"><div class="label">Seiten ${esc(stats.year || "")}</div><div class="big">${(stats.pages_this_year ?? 0).toLocaleString("de-DE")}</div>${audioYear.minutes ? `<div class="sub">+ ${Math.floor(audioYear.minutes / 60)} h ${String(Math.round(audioYear.minutes % 60)).padStart(2, "0")} min gehört</div>` : ""}</div>
        <div class="card"><div class="label">Seiten gesamt</div><div class="big">${(stats.pages_total ?? 0).toLocaleString("de-DE")}</div></div>
      </div>
      ${formatsPresent.size > 1 ? `
        <div class="chips shelf-fmt">
          ${[["all", "Alle Formate"], ...FORMATS.filter((f) => formatsPresent.has(f.key)).map((f) => [f.key, f.short])].map(([k, label]) =>
            `<button type="button" class="chip ${k === shelfFmt ? "active" : ""}" data-shelffmt="${k}">${esc(label)}</button>`).join("")}
        </div>` : ""}
      <div class="tabs">
        ${STATUSES.map((s) => `
          <button class="tab ${s.key === this._tab ? "active" : ""}" data-tab="${s.key}">
            ${statusLabel(s.key, tabFormat)}<span class="count">${counts[s.key]}</span>
          </button>`).join("")}
      </div>
      ${shelf.length ? `
        <div class="grid">
          ${shelf.map((b) => `
            <div class="tile" data-id="${esc(b.id)}">
              <div class="cover">${this._coverHtml(b)}${b.format !== "paper" ? `<span class="fmt">${esc(FORMAT_LABEL[b.format])}</span>` : ""}</div>
              <div class="ttl">${esc(b.title)}</div>
              <div class="sub">${esc(b.author || "")}</div>
              ${isAudio(b) && shelfFmt === "all" ? `<div class="sub">${esc(statusLabel(b.status, "audiobook"))}</div>` : ""}
              ${b.status === "reading" && totalOf(b) ? `<div class="bar"><div style="width:${Math.min(100, Math.max(0, b.progress || 0))}%"></div></div>` : ""}
              ${b.rating ? `<div class="stars">${stars(b.rating)}</div>` : ""}
            </div>`).join("")}
        </div>`
        : `<div class="empty">Noch keine Bücher in „${statusLabel(this._tab, tabFormat)}“.<br><br>
             <button id="add-empty">Buch hinzufügen</button></div>`}
    `;

    main.querySelectorAll("[data-shelffmt]").forEach((el) =>
      el.addEventListener("click", () => {
        this._shelfFmt = el.dataset.shelffmt;
        this._renderMain();
      })
    );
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
    main.querySelectorAll(".set-total").forEach((a) =>
      a.addEventListener("click", (ev) => { ev.preventDefault(); ev.stopPropagation(); this._openDetail(a.dataset.id); })
    );
    main.querySelector("#add-empty")?.addEventListener("click", () => this._openAdd());
  }

  // Lenny freut sich, wenn ein Buch auf „Gelesen“/„Gehört“ gesetzt wird. Verschwindet von selbst.
  _lenny(book) {
    const host = this.shadowRoot.getElementById("lenny");
    if (!host) return;
    clearTimeout(this._lennyTimer);
    const lines = isAudio(book) ? LENNY_AUDIO : LENNY_TEXT;
    host.innerHTML = `
      <div class="lenny" role="status" aria-live="polite" title="Zum Schließen tippen">
        <div class="bubble"><b>Lenny</b>${esc(lines[Math.floor(Math.random() * lines.length)])}</div>
        ${LENNY_SVG}
      </div>`;
    const box = host.querySelector(".lenny");
    const hide = () => {
      clearTimeout(this._lennyTimer);
      box.classList.add("out");
      setTimeout(() => { if (host.contains(box)) host.innerHTML = ""; }, 450);
    };
    box.addEventListener("click", hide);
    this._lennyTimer = setTimeout(hide, 4800);
  }

  // Android-Zurück-Taste: Ein offener Dialog bekommt einen Verlaufseintrag, damit „Zurück“
  // den Dialog schließt und nicht die Seite verlässt.
  _pushDialogHistory() {
    if (this._histPushed) return;
    if (this._ignorePops > 0) { this._pendingPush = true; return; }
    try {
      history.pushState({ ...(history.state || {}), booksDialog: true }, "");
      this._histPushed = true;
    } catch (_) { /* ohne Verlauf bleibt alles beim Alten */ }
  }

  _onPopState() {
    if (this._ignorePops > 0) {
      this._ignorePops--;
      if (this._ignorePops === 0 && this._pendingPush) {
        this._pendingPush = false;
        if (this._dialog) this._pushDialogHistory();
      }
      return;
    }
    if (this._histPushed && this._dialog) this._closeDialog(true);
  }

  _closeDialog(fromBack = false) {
    this._stopScan?.();
    this._stopScan = null;
    this._dialog = null;
    this.shadowRoot.getElementById("dialog").innerHTML = "";
    if (this._histPushed) {
      this._histPushed = false;
      if (!fromBack) {
        // normales Schließen: den eigenen Verlaufseintrag wieder entfernen
        this._ignorePops = (this._ignorePops || 0) + 1;
        try { history.back(); } catch (_) { this._ignorePops = 0; }
      }
    }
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
    this._pushDialogHistory();
    const overlay = host.querySelector(".overlay");
    overlay.addEventListener("click", (ev) => {
      if (ev.target === overlay) this._closeDialog();
    });
    host.querySelector(".close").addEventListener("click", () => this._closeDialog());
    return host.querySelector(".dialog");
  }

  // ---------- Statistik ----------

  _renderStats(main) {
    const MONTHS = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"];
    const all = this._data.books;
    const yearOf = (iso) => new Date(iso).getFullYear();
    // „Beendet am“ ist optional: gelesene Bücher ohne Datum zählen nur unter „Alle Jahre“.
    const read = all.filter((b) => b.status === "read");
    const finished = read.filter((b) => b.finished);
    const undated = read.filter((b) => !b.finished);
    const years = [...new Set(finished.map((b) => yearOf(b.finished)))].sort((a, b) => b - a);
    const nowYear = new Date().getFullYear();
    if (this._statYear === undefined) this._statYear = years.includes(nowYear) || !years.length ? nowYear : years[0];
    this._statFmt = this._statFmt || "all";
    const year = this._statYear;
    const fmt = this._statFmt;

    const inYear = (b, iso) => year === "all" || yearOf(iso) === year;
    const yearScope = year === "all" ? [...finished, ...undated] : finished.filter((b) => inYear(b, b.finished));
    const scope = yearScope.filter((b) => fmt === "all" || b.format === fmt);
    const abandoned = all.filter(
      (b) => b.status === "abandoned" && (fmt === "all" || b.format === fmt) &&
        (year === "all" || (b.status_changed && yearOf(b.status_changed) === year))
    );

    const pagesOf = (b) => (isAudio(b) ? 0 : b.pages || 0);
    const minutesOf = (b) => (isAudio(b) ? b.duration_minutes || 0 : 0);
    const totalPages = scope.reduce((n, b) => n + pagesOf(b), 0);
    const totalMinutes = scope.reduce((n, b) => n + minutesOf(b), 0);
    const rated = scope.filter((b) => b.rating);
    const avgRating = rated.length ? rated.reduce((n, b) => n + b.rating, 0) / rated.length : null;
    const durations = scope
      .filter((b) => b.started && b.finished)
      .map((b) => ({ b, days: (new Date(b.finished) - new Date(b.started)) / 86400000 }))
      .filter((d) => d.days >= 1 / 24);
    const avgDays = durations.length ? durations.reduce((n, d) => n + d.days, 0) / durations.length : null;
    const num = (n, digits = 0) => n.toLocaleString("de-DE", { maximumFractionDigits: digits });
    const hours = (min) => `${Math.floor(min / 60)} h ${String(Math.round(min % 60)).padStart(2, "0")} min`;

    // Balken: pro Monat (ein Jahr) oder pro Jahr (alle Jahre)
    let labels, bucket;
    if (year === "all") {
      const ys = [...years].reverse();
      labels = ys.map(String);
      bucket = (b) => (b.finished ? ys.indexOf(yearOf(b.finished)) : -1);
    } else {
      labels = MONTHS;
      bucket = (b) => new Date(b.finished).getMonth();
    }
    const per = (valueFn) => {
      const out = labels.map(() => 0);
      scope.forEach((b) => { const i = bucket(b); if (i >= 0) out[i] += valueFn(b); });
      return out;
    };
    const bars = (values, titleFn, alt = false) => {
      const W = 360, H = 170, top = 18, bottom = 22;
      const max = Math.max(...values, 1);
      const slot = W / values.length;
      const bw = Math.min(slot * 0.68, 34);
      const parts = values.map((v, i) => {
        const h = Math.round(((H - top - bottom) * v) / max);
        const x = i * slot + (slot - bw) / 2;
        const y = H - bottom - h;
        return `<g><title>${esc(labels[i])}: ${esc(titleFn(v))}</title>
          <rect class="bar-rect ${alt ? "alt" : ""}" x="${x.toFixed(1)}" y="${y}" width="${bw.toFixed(1)}" height="${Math.max(h, v ? 2 : 0)}" rx="3"></rect>
          ${v ? `<text class="val" x="${(x + bw / 2).toFixed(1)}" y="${y - 4}" text-anchor="middle">${num(v, 1)}</text>` : ""}
          <text class="axis" x="${(x + bw / 2).toFixed(1)}" y="${H - 6}" text-anchor="middle">${esc(labels[i])}</text></g>`;
      });
      return `<svg viewBox="0 0 ${W} ${H}" role="img">${parts.join("")}
        <line x1="0" x2="${W}" y1="${H - bottom}" y2="${H - bottom}" stroke="var(--divider-color)"></line></svg>`;
    };
    const hbars = (rows) => {
      const max = Math.max(...rows.map((r) => r.value), 1);
      return rows.map((r) => `
        <div class="hbar"><span>${esc(r.label)}</span>
          <div class="track"><div class="fill" style="width:${(r.value / max) * 100}%"></div></div>
          <span class="num">${r.value}</span></div>`).join("");
    };

    const bookCounts = per(() => 1);
    const audioOnly = fmt === "audiobook";
    const volume = per((b) => (audioOnly ? minutesOf(b) / 60 : pagesOf(b)));
    const formatRows = FORMATS.map((f) => ({ label: f.label, value: yearScope.filter((b) => b.format === f.key).length }));
    const ratingRows = [5, 4, 3, 2, 1].map((n) => ({ label: "★".repeat(n), value: rated.filter((b) => b.rating === n).length }));
    const sizeOf = (b) => (audioOnly ? minutesOf(b) : pagesOf(b));
    const pagesBooks = scope.filter((b) => sizeOf(b) > 0).sort((a, b) => sizeOf(b) - sizeOf(a));
    const byDays = [...durations].sort((a, b) => a.days - b.days);
    const monthsSpan = year === "all" ? Math.max(labels.length * 12, 1) : (year === nowYear ? new Date().getMonth() + 1 : 12);
    const audioOnlyStats = fmt === "audiobook";
    const hasAudioScope = scope.some(isAudio);
    const dur = (d) => (d < 1 ? `${Math.round(d * 24)} Std.` : `${num(d, d < 10 ? 1 : 0)} Tage`);

    const chip = (attr, value, label, active) =>
      `<button type="button" class="chip ${active ? "active" : ""}" data-${attr}="${value}">${esc(label)}</button>`;

    main.innerHTML = `
      <div class="stats-controls">
        <div class="chips">
          ${years.map((y) => chip("year", y, y, y === year)).join("")}
          ${years.length ? chip("year", "all", "Alle Jahre", year === "all") : chip("year", nowYear, nowYear, true)}
        </div>
        <div class="chips">
          ${chip("sfmt", "all", "Alle Formate", fmt === "all")}
          ${FORMATS.map((f) => chip("sfmt", f.key, f.short, fmt === f.key)).join("")}
        </div>
      </div>
      ${read.length === 0 ? `<div class="card empty">Noch keine gelesenen Bücher. Sobald du ein Buch auf „Gelesen“ setzt, erscheint hier deine Statistik.</div>` : `
      <div class="kpis">
        <div class="card"><div class="label">${audioOnlyStats ? "Bücher gehört" : hasAudioScope ? "Gelesen/Gehört" : "Bücher gelesen"}</div><div class="big">${scope.length}</div></div>
        ${audioOnlyStats ? "" : `<div class="card"><div class="label">Seiten</div><div class="big">${num(totalPages)}</div></div>`}
        ${totalMinutes ? `<div class="card"><div class="label">Hörzeit</div><div class="big" style="font-size:22px">${hours(totalMinutes)}</div></div>` : ""}
        <div class="card"><div class="label">Ø Bewertung</div><div class="big">${avgRating ? `${num(avgRating, 1)} ★` : "–"}</div><div class="sub">${rated.length} bewertet</div></div>
        <div class="card"><div class="label">${audioOnlyStats ? "Ø Hördauer" : "Ø Lesedauer"}</div><div class="big">${avgDays ? dur(avgDays) : "–"}</div><div class="sub">${durations.length ? `bei ${durations.length} Büchern` : "noch keine Daten"}</div></div>
        <div class="card"><div class="label">Abgebrochen</div><div class="big">${abandoned.length}</div></div>
      </div>
      <div class="charts">
        <div class="card chart"><h3>Bücher ${year === "all" ? "pro Jahr" : `pro Monat ${year}`}</h3>
          ${bars(bookCounts, (v) => `${v} ${v === 1 ? "Buch" : "Bücher"}`)}</div>
        <div class="card chart"><h3>${audioOnly ? "Hörzeit in Stunden" : "Seiten"} ${year === "all" ? "pro Jahr" : `pro Monat ${year}`}</h3>
          ${bars(volume, (v) => (audioOnly ? `${num(v, 1)} Stunden` : `${num(v)} Seiten`), true)}
          ${!audioOnly && fmt === "all" ? `<div class="muted" style="margin-top:6px">Hörbücher zählen nicht bei den Seiten. Zugeordnet wird nach dem Monat des Abschlusses.</div>` : ""}</div>
        <div class="card chart"><h3>Nach Format${year === "all" ? "" : ` ${year}`}</h3>${hbars(formatRows)}</div>
        <div class="card chart"><h3>Bewertungen</h3>${rated.length ? hbars(ratingRows) : `<div class="muted">Noch keine Bewertungen in dieser Auswahl.</div>`}</div>
        <div class="card chart"><h3>Auffälliges</h3>
          <ul class="facts">
            <li><span class="k">Bücher pro Monat im Schnitt</span><span class="v">${num(scope.length / monthsSpan, 1)}</span></li>
            ${pagesBooks.length ? `<li><span class="k">${audioOnly ? "Längstes Hörbuch" : "Längstes Buch"}</span><span class="v">${esc(pagesBooks[0].title)} (${audioOnly ? hours(sizeOf(pagesBooks[0])) : `${sizeOf(pagesBooks[0])} S.`})</span></li>` : ""}
            ${byDays.length ? `<li><span class="k">${audioOnly ? "Schnellstgehört" : "Schnellstgelesen"}</span><span class="v">${esc(byDays[0].b.title)} (${dur(byDays[0].days)})</span></li>
            <li><span class="k">${audioOnly ? "Am längsten gehört" : "Am längsten gelesen"}</span><span class="v">${esc(byDays[byDays.length - 1].b.title)} (${dur(byDays[byDays.length - 1].days)})</span></li>` : ""}
            ${!pagesBooks.length && !byDays.length ? `<li><span class="k">Keine Daten in dieser Auswahl</span></li>` : ""}
          </ul></div>
      </div>`}`;

    main.querySelectorAll("[data-year]").forEach((el) =>
      el.addEventListener("click", () => {
        this._statYear = el.dataset.year === "all" ? "all" : +el.dataset.year;
        this._renderMain();
      })
    );
    main.querySelectorAll("[data-sfmt]").forEach((el) =>
      el.addEventListener("click", () => {
        this._statFmt = el.dataset.sfmt;
        this._renderMain();
      })
    );
  }

  // ---------- Buchdetail ----------

  _openDetail(id) {
    const book = this._book(id);
    if (!book) return;
    this._dialog = { type: "detail", id };
    const audio = isAudio(book);
    const max = totalOf(book) || Math.max(book.current_page + (audio ? 300 : 0), audio ? 600 : 500);
    const dur = book.duration_minutes || 0;
    const dlg = this._showDialog(`
      <h2>${esc(book.title)}</h2>
      <div class="detail">
        <div class="cover">${book.cover_url ? `<img src="${esc(book.cover_url)}" alt="" data-ph="${esc(book.title)}">` : `<div class="ph" style="height:100%">${esc(book.title)}</div>`}</div>
        <div>
          <div class="sub" style="margin-bottom:12px">
            ${esc(book.author || "Autor unbekannt")}
            ${sizeText(book) ? ` · ${sizeText(book)}` : ""}
            ${book.isbn ? ` · ISBN ${esc(book.isbn)}` : ""}
          </div>
          <div class="row two">
            <div class="field">
              <label>Format</label>
              <select id="format">
                ${FORMATS.map((f) => `<option value="${f.key}" ${f.key === book.format ? "selected" : ""}>${f.label}</option>`).join("")}
              </select>
            </div>
            <div class="field">
              <label>Liste</label>
              <select id="status">
                ${STATUSES.map((s) => `<option value="${s.key}" ${s.key === book.status ? "selected" : ""}>${statusLabel(s.key, book.format)}</option>`).join("")}
              </select>
            </div>
          </div>
          ${audio ? "" : `
          <div class="field">
            <label>Seiten gesamt <span class="muted">(optional, für den Fortschritt)</span></label>
            <input type="number" id="pages-total" min="0" max="10000" placeholder="unbekannt" value="${book.pages || ""}">
          </div>`}
          <div class="row two">
            <div class="field">
              <label>Begonnen am</label>
              ${dateBox("d-start", book.started)}
            </div>
            <div class="field" id="d-end-field" ${book.status === "read" ? "" : "hidden"}>
              <label>Beendet am</label>
              ${dateBox("d-end", book.finished)}
            </div>
          </div>
          ${audio ? `
          <div class="field">
            <label>Dauer des Hörbuchs <span class="muted">(optional)</span></label>
            <div class="row dur">
              <input type="number" id="dur-h" min="0" max="999" placeholder="0" value="${dur ? Math.floor(dur / 60) : ""}"> <span>Std.</span>
              <input type="number" id="dur-m" min="0" max="59" placeholder="0" value="${dur ? dur % 60 : ""}"> <span>Min.</span>
              <button type="button" class="flat" id="dur-find">Bei Audible suchen</button>
            </div>
            <div class="candidates" id="dur-candidates"></div>
          </div>` : ""}
          <div class="field" id="progress-field">
            ${audio && dur ? `
            <label>Restzeit <span class="muted" id="heard-info"></span></label>
            <div class="row">
              <input type="range" id="rest-range" min="0" max="${dur}" value="${Math.min(dur, book.current_page)}" aria-label="Gehörte Zeit in Minuten">
            </div>
            <div class="row dur">
              <input type="number" id="rest-h" min="0" max="999" placeholder="0" value="${Math.floor(Math.max(0, dur - book.current_page) / 60)}"> <span>Std.</span>
              <input type="number" id="rest-m" min="0" max="59" placeholder="0" value="${Math.max(0, dur - book.current_page) % 60}"> <span>Min.</span>
            </div>
            <div class="error" id="rest-err"></div>
            ` : `
            <label>${audio ? "Bisher gehört (Minuten)" : "Aktuelle Seite"} <span id="pct"></span></label>
            <div class="row">
              <input type="range" id="page-range" min="0" max="${max}" value="${book.current_page}">
              <input type="number" id="page-num" min="0" max="${max}" value="${book.current_page}">
            </div>
            ${audio ? `<div class="muted">Trag die Dauer des Hörbuchs ein, dann kannst du stattdessen die Restzeit eintragen.</div>` : ""}
            `}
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

    dlg.dataset.format = book.format;
    dlg.dataset.hasDuration = audio && dur ? "1" : "0";
    const range = dlg.querySelector("#page-range");
    const num = dlg.querySelector("#page-num");
    const showPct = (page) => {
      const b = this._book(id);
      const total = b ? totalOf(b) : 0;
      const pct = dlg.querySelector("#pct");
      if (!pct) return;
      pct.textContent = total
        ? `(${Math.round((Math.min(page, total) / total) * 100)} %${isAudio(b) ? `, ${hm(+page)}` : ""})`
        : (b && isAudio(b) && page ? `(${hm(+page)})` : "");
    };
    if (range) {
      showPct(book.current_page);
      range.addEventListener("input", () => { num.value = range.value; showPct(+range.value); });
      num.addEventListener("input", () => { range.value = num.value; showPct(+num.value); });
      const savePage = () => this._update(id, { page: Math.max(0, parseInt(num.value || "0", 10)) });
      range.addEventListener("change", savePage);
      num.addEventListener("change", savePage);
    }

    // Restzeit (Hörbuch, Dauer bekannt): die Felder zeigen die Restzeit, der
    // Schieberegler die gehörte Zeit (links Anfang, rechts Ende). Gehört = Dauer minus Restzeit.
    const restRange = dlg.querySelector("#rest-range");
    const restH = dlg.querySelector("#rest-h");
    const restM = dlg.querySelector("#rest-m");
    const showHeard = (left) => {
      const b = this._book(id);
      const total = b ? totalOf(b) : 0;
      const heard = dlg.querySelector("#heard-info");
      if (!heard || !total) return;
      const page = Math.max(0, total - left);
      heard.textContent = `Gehört: ${hm(page)} von ${hm(total)} · ${Math.round((Math.min(page, total) / total) * 100)} %`;
    };
    const setRest = (left) => {
      restRange.value = Math.max(0, +restRange.max - left);
      restH.value = Math.floor(left / 60);
      restM.value = left % 60;
      showHeard(left);
    };
    const saveRest = (left) => {
      const b = this._book(id);
      const total = b ? totalOf(b) : 0;
      if (left > total) {
        dlg.querySelector("#rest-err").textContent = `Die Restzeit ist länger als das Hörbuch (${hm(total)}).`;
        return;
      }
      dlg.querySelector("#rest-err").textContent = "";
      this._update(id, { page: total - left });
    };
    if (restRange) {
      const fromRange = () => +restRange.max - +restRange.value;
      showHeard(fromRange());
      restRange.addEventListener("input", () => setRest(fromRange()));
      restRange.addEventListener("change", () => saveRest(fromRange()));
      const fromFields = () =>
        Math.max(0, parseInt(restH.value || "0", 10)) * 60 + Math.min(59, Math.max(0, parseInt(restM.value || "0", 10)));
      const applyFields = () => { const left = fromFields(); setRest(left); saveRest(left); };
      restH.addEventListener("change", applyFields);
      restM.addEventListener("change", applyFields);
    }

    // Dauer (Hörbuch)
    const durH = dlg.querySelector("#dur-h");
    const durM = dlg.querySelector("#dur-m");
    const saveDuration = () => {
      const minutes = Math.max(0, parseInt(durH.value || "0", 10)) * 60 + Math.min(59, Math.max(0, parseInt(durM.value || "0", 10)));
      this._update(id, { duration: minutes });
    };
    durH?.addEventListener("change", saveDuration);
    durM?.addEventListener("change", saveDuration);
    dlg.querySelector("#dur-find")?.addEventListener("click", async () => {
      const box = dlg.querySelector("#dur-candidates");
      const b = this._book(id);
      box.innerHTML = `<div class="muted">Suche bei Audible …</div>`;
      try {
        const { results } = await this._ws({ type: "books/audio_search", title: b.title, author: b.author || null });
        if (!results.length) {
          box.innerHTML = `<div class="muted">Bei Audible nichts Passendes gefunden. Trag die Dauer von Hand ein.</div>`;
          return;
        }
        box.innerHTML = results.map((r, i) => `
          <button type="button" class="candidate" data-i="${i}">
            <span class="ttl">${esc(r.title)}</span>
            <span class="muted">${esc([r.author, r.narrators ? `Sprecher: ${r.narrators}` : "", r.year, r.abridged ? "gekürzt" : ""].filter(Boolean).join(" · "))}</span>
            <span class="len">${hm(r.minutes)}</span>
          </button>`).join("");
        box.querySelectorAll(".candidate").forEach((el) =>
          el.addEventListener("click", () => {
            const r = results[+el.dataset.i];
            durH.value = Math.floor(r.minutes / 60);
            durM.value = r.minutes % 60;
            saveDuration();
            box.innerHTML = `<div class="ok">Dauer ${hm(r.minutes)} übernommen.</div>`;
          })
        );
      } catch (err) {
        box.innerHTML = `<div class="error">${esc(err.message || String(err))}</div>`;
      }
    });

    dlg.querySelector("#pages-total")?.addEventListener("change", (ev) =>
      this._update(id, { pages: Math.max(0, parseInt(ev.target.value || "0", 10)) })
    );
    // Datumsfelder: Kalender bei Tipp ins Feld, auf das Symbol und „Heute“ setzt das Datum
    const openPicker = (input) => { try { input.showPicker?.(); } catch (_) { /* nicht erlaubt: das native Feld bleibt bedienbar */ } };
    dlg.querySelectorAll(".datebox").forEach((box) => {
      const input = box.querySelector("input");
      input.addEventListener("click", () => openPicker(input));
      box.querySelector("[data-pick]").addEventListener("click", () => { input.focus(); openPicker(input); });
      box.querySelector("[data-today]").addEventListener("click", () => {
        input.value = todayDate();
        input.dispatchEvent(new Event("change"));
      });
    });
    dlg.querySelector("#d-start").addEventListener("change", (ev) =>
      this._update(id, { started: ev.target.value })
    );
    dlg.querySelector("#d-end").addEventListener("change", (ev) =>
      this._update(id, { finished: ev.target.value })
    );
    dlg.querySelector("#status").addEventListener("change", (ev) =>
      this._update(id, { status: ev.target.value })
    );
    dlg.querySelector("#format").addEventListener("change", (ev) =>
      this._update(id, { format: ev.target.value })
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

  _refreshDetail(force = false) {
    if (this._dialog?.type !== "detail") return;
    const dlg = this.shadowRoot.querySelector(".dialog");
    const book = this._book(this._dialog.id);
    if (!dlg) return;
    if (!book) { this._closeDialog(); return; }

    if (dlg.dataset.format && dlg.dataset.format !== book.format) {
      this._openDetail(book.id);
      return;
    }
    const coverImg = dlg.querySelector(".detail .cover");
    if (coverImg && coverImg.dataset.url !== (book.cover_url || "")) {
      coverImg.dataset.url = book.cover_url || "";
      coverImg.innerHTML = book.cover_url ? `<img src="${esc(book.cover_url)}" alt="" data-ph="${esc(book.title)}">` : `<div class="ph" style="height:100%">${esc(book.title)}</div>`;
    }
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
    const format = dlg.querySelector("#format");
    if (format && this.shadowRoot.activeElement !== format) format.value = book.format;
    status?.querySelectorAll("option").forEach((o) => { o.textContent = statusLabel(o.value, book.format); });

    const hasDuration = isAudio(book) && book.duration_minutes ? "1" : "0";
    if (dlg.dataset.hasDuration !== hasDuration) {
      this._openDetail(book.id);
      return;
    }
    const range = dlg.querySelector("#page-range");
    const num = dlg.querySelector("#page-num");
    if (range && this.shadowRoot.activeElement !== range && this.shadowRoot.activeElement !== num) {
      range.value = book.current_page;
      num.value = book.current_page;
    }
    const durNow = dlg.querySelector("#dur-h");
    if (durNow && this.shadowRoot.activeElement !== durNow && this.shadowRoot.activeElement !== dlg.querySelector("#dur-m")) {
      const d = book.duration_minutes || 0;
      durNow.value = d ? Math.floor(d / 60) : "";
      dlg.querySelector("#dur-m").value = d ? d % 60 : "";
    }
    const restRange = dlg.querySelector("#rest-range");
    const restH = dlg.querySelector("#rest-h");
    const restM = dlg.querySelector("#rest-m");
    if (restRange && this.shadowRoot.activeElement !== restRange && this.shadowRoot.activeElement !== restH && this.shadowRoot.activeElement !== restM) {
      const total = totalOf(book);
      restRange.max = total;
      const left = Math.max(0, total - book.current_page);
      restRange.value = total - left;
      restH.value = Math.floor(left / 60);
      restM.value = left % 60;
      const heard = dlg.querySelector("#heard-info");
      if (heard && total) heard.textContent = `Gehört: ${hm(book.current_page)} von ${hm(total)} · ${Math.round((Math.min(book.current_page, total) / total) * 100)} %`;
    }
    const sync = (el, value) => {
      if (el && (force || this.shadowRoot.activeElement !== el)) el.value = value;
    };
    sync(dlg.querySelector("#pages-total"), book.pages || "");
    sync(dlg.querySelector("#d-start"), isoToDate(book.started));
    sync(dlg.querySelector("#d-end"), isoToDate(book.finished));
    const endField = dlg.querySelector("#d-end-field");
    if (endField) endField.hidden = book.status !== "read";
    const maxNow = totalOf(book) || Math.max(book.current_page + (isAudio(book) ? 300 : 0), isAudio(book) ? 600 : 500);
    if (range) range.max = maxNow;
    if (num) num.max = maxNow;
    const pctEl = dlg.querySelector("#pct");
    if (pctEl && num) {
      const total = totalOf(book);
      const page = +num.value || 0;
      pctEl.textContent = total
        ? `(${Math.round((Math.min(page, total) / total) * 100)} %${isAudio(book) ? `, ${hm(page)}` : ""})`
        : (isAudio(book) && page ? `(${hm(page)})` : "");
    }
    dlg.querySelector("#dates").textContent = `Hinzugefügt am ${formatDate(book.added)}`;
  }

  async _update(id, changes) {
    try {
      const before = this._book(id)?.status;
      const res = await this._ws({ type: "books/update", book_id: id, ...changes });
      if (res?.book?.status === "read" && before && before !== "read") this._lenny(res.book);
    } catch (err) {
      const el = this.shadowRoot.getElementById("err");
      if (el) el.textContent = err.message || String(err);
      this._refreshDetail(true); // abgelehnte Eingaben zurücksetzen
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
    this._dialog = { type: "add", results: [], seq: 0, selected: new Map() };
    const defaultStatus = this._tab;
    const dlg = this._showDialog(`
      <h2>Buch hinzufügen</h2>
      <div class="row">
        <input type="search" id="query" placeholder="Titel, Autor oder ISBN" autocomplete="off" autofocus>
        <button type="button" class="flat" id="scan-btn" title="ISBN-Strichcode scannen">
          <ha-icon icon="mdi:barcode-scan"></ha-icon> Scannen
        </button>
      </div>
      <div class="scan" id="scan" hidden>
        <div class="scanbox"><video id="scan-video" playsinline muted></video></div>
        <div class="muted" id="scan-msg"></div>
        <div class="row" style="margin-top:8px">
          <button type="button" class="flat" id="scan-photo">Foto aufnehmen</button>
          <button type="button" class="flat" id="scan-stop">Abbrechen</button>
        </div>
        <input type="file" accept="image/*" capture="environment" id="scan-file" hidden>
      </div>
      <div class="chips" id="chips">
        <button type="button" class="chip" data-lang="de">Deutsch bevorzugen</button>
        <button type="button" class="chip" data-lang="all">Alle Sprachen</button>
        <span class="spinner" id="spinner" hidden></span>
      </div>
      <div class="muted" id="hint">Die Suche startet beim Tippen. Ein Klick wählt ein Buch aus, ein zweiter Klick wählt es wieder ab.</div>
      <div class="results" id="results"></div>
      <div class="row dur" id="add-dur" hidden>
        <label class="muted">Dauer</label>
        <input type="number" id="add-dur-h" min="0" max="999" placeholder="0"> <span>Std.</span>
        <input type="number" id="add-dur-m" min="0" max="59" placeholder="0"> <span>Min.</span>
      </div>
      <div class="actions">
        <div class="row">
          <button class="flat" id="manual" title="Legt das Buch nur mit dem eingegebenen Titel an">Nur mit Titel anlegen</button>
          <button class="flat" id="done">Schließen</button>
          <button id="add-sel" disabled>Bücher hinzufügen</button>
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
      dlg.querySelectorAll(".chip[data-lang]").forEach((c) =>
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

    const keyOf = (r) =>
      r.isbn || normalize(String(r.title).split(/[:–—]| - /)[0]) + "|" +
      normalize(String(r.author || "").split(",")[0]);

    const durationMinutes = () =>
      (parseInt(dlg.querySelector("#add-dur-h").value || "0", 10) * 60) +
      parseInt(dlg.querySelector("#add-dur-m").value || "0", 10);

    const updateAddButton = () => {
      const n = this._dialog.selected.size;
      const btn = dlg.querySelector("#add-sel");
      btn.disabled = n === 0;
      btn.textContent = n === 0 ? "Bücher hinzufügen" : n === 1 ? "1 Buch hinzufügen" : `${n} Bücher hinzufügen`;
      // „Dauer“ gibt es nur, wenn genau ein Hörbuch gewählt ist (mehrere: Laufzeit kommt automatisch).
      const audios = [...this._dialog.selected.values()].filter((e) => e.format === "audiobook").length;
      dlg.querySelector("#add-dur").hidden = audios !== 1;
    };

    const renderResults = () => {
      const results = this._dialog.results;
      resultsEl.innerHTML = results.map((r, i) => {
        const have = this._inLibrary(r);
        const sel = !have && this._dialog.selected.get(keyOf(r));
        const badge = have ? "✓ In deiner Bibliothek"
          : sel ? `✓ Ausgewählt<br><span class="muted">${esc(FORMAT_LABEL[sel.format] || sel.format)} · ${esc(statusLabel(sel.status, sel.format))}</span>`
          : "Auswählen";
        const opts = !sel ? "" : `
          <div class="selopts" data-key="${esc(keyOf(r))}">
            <select class="sel-fmt" aria-label="Format für „${esc(r.title)}“">
              ${FORMATS.map((f) => `<option value="${f.key}" ${f.key === sel.format ? "selected" : ""}>${f.label}</option>`).join("")}
            </select>
            <select class="sel-list" aria-label="Liste für „${esc(r.title)}“">
              ${STATUSES.map((st) => `<option value="${st.key}" ${st.key === sel.status ? "selected" : ""}>${statusLabel(st.key, sel.format)}</option>`).join("")}
            </select>
          </div>`;
        return `
          <div class="rw">
          <button type="button" class="result ${sel ? "selected" : ""}" data-i="${i}" aria-pressed="${sel ? "true" : "false"}" ${have ? "disabled" : ""}>
            ${r.cover_url ? `<img src="${esc(r.cover_url)}" alt="" loading="lazy" data-ph="${esc(r.title)}">` : `<div class="ph">${esc(r.title)}</div>`}
            <div class="info">
              <div class="ttl">${esc(r.title)}</div>
              <div class="sub">${esc(r.author || "Autor unbekannt")}</div>
              <div class="muted">${esc(meta(r))}${r.isbn ? ` · ISBN ${esc(r.isbn)}` : ""}</div>
            </div>
            <div class="badge ${have ? "done" : ""}">${badge}</div>
          </button>${opts}</div>`;
      }).join("");
      // Format und Liste lassen sich für jedes gewählte Buch noch ändern.
      resultsEl.querySelectorAll(".selopts").forEach((box) => {
        const entry = this._dialog.selected.get(box.dataset.key);
        if (!entry) return;
        box.querySelector(".sel-fmt").addEventListener("change", (ev) => {
          entry.format = ev.target.value;
          this._lastFormat = entry.format;
          renderResults();
        });
        box.querySelector(".sel-list").addEventListener("change", (ev) => {
          entry.status = ev.target.value;
          renderResults();
        });
      });
      resultsEl.querySelectorAll(".result").forEach((el) =>
        el.addEventListener("click", () => toggleResult(+el.dataset.i))
      );
      updateAddButton();
    };

    // Ein Klick wählt aus (Liste und Format werden dabei für dieses Buch festgehalten), ein zweiter hebt auf.
    const toggleResult = (i) => {
      const r = this._dialog.results[i];
      if (!r || this._inLibrary(r)) return;
      const key = keyOf(r);
      const selected = this._dialog.selected;
      if (selected.has(key)) {
        selected.delete(key);
      } else {
        // Startwerte: zuletzt benutztes Format, Liste des aktuellen Reiters. Danach unter dem Buch änderbar.
        selected.set(key, { result: r, status: defaultStatus, format: this._lastFormat || "paper", minutes: 0 });
      }
      errEl.textContent = "";
      okEl.textContent = "";
      renderResults();
    };

    const search = async () => {
      const q = query.value.trim();
      errEl.textContent = "";
      if (q.length < 2) {
        this._dialog.results = [];
        resultsEl.innerHTML = "";
        hint.textContent = "Die Suche startet beim Tippen. Ein Klick wählt ein Buch aus, ein zweiter Klick wählt es wieder ab.";
        spinner.hidden = true;
        return;
      }
      const seq = ++this._dialog.seq;
      spinner.hidden = false;
      try {
        const { results } = await this._ws({ type: "books/search", query: q, language: this._lang });
        if (this._dialog?.type !== "add" || seq !== this._dialog.seq) return;
        this._dialog.results = results;
        hint.innerHTML = results.length
          ? `${results.length} Treffer. Ein Klick wählt ein Buch aus, ein zweiter wählt es wieder ab. Format und Liste stellst du direkt unter dem gewählten Buch ein.`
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
    dlg.querySelectorAll(".chip[data-lang]").forEach((chip) =>
      chip.addEventListener("click", () => {
        this._lang = chip.dataset.lang;
        markChips();
        search();
      })
    );

    const bookData = (r, format, minutes) => {
      const data = { title: r.title };
      for (const key of ["author", "pages", "isbn", "cover_url"]) if (r[key]) data[key] = r[key];
      if (format === "audiobook") {
        delete data.pages;
        if (minutes > 0) data.duration = minutes;
      }
      return data;
    };
    // „Nur mit Titel anlegen“: Papierbuch in „Ungelesen“, alles Weitere in den Details.
    const add = async (data, label) => {
      errEl.textContent = "";
      try {
        await this._ws({ type: "books/add", status: "want_to_read", format: "paper", ...data });
        this._tab = "want_to_read";
        this._tabChosen = true;
        okEl.textContent = `„${label}“ wurde zu „${statusLabel("want_to_read", "paper")}“ hinzugefügt.`;
        this._renderMain();
        return true;
      } catch (err) {
        errEl.textContent = err.message || String(err);
        return false;
      }
    };
    // Erst dieser Knopf fügt alle gewählten Bücher auf einmal hinzu.
    const addSelected = async () => {
      const btn = dlg.querySelector("#add-sel");
      const entries = [...this._dialog.selected.entries()];
      if (!entries.length) return;
      btn.disabled = true;
      errEl.textContent = "";
      okEl.textContent = "Bücher werden hinzugefügt …";
      const failed = [];
      let last = null;
      const audioEntries = entries.filter(([, e]) => e.format === "audiobook");
      if (audioEntries.length === 1) audioEntries[0][1].minutes = durationMinutes();
      for (const [key, sel] of entries) {
        try {
          await this._ws({ type: "books/add", status: sel.status, format: sel.format, ...bookData(sel.result, sel.format, sel.minutes) });
          this._dialog.selected.delete(key);
          last = sel;
        } catch (err) {
          failed.push(`„${sel.result.title}“: ${err.message || err}`);
        }
      }
      if (last) {
        this._tab = last.status;
        this._tabChosen = true;
        this._lastFormat = last.format;
        this._renderMain();
      }
      if (failed.length) {
        okEl.textContent = "";
        errEl.textContent = `Nicht hinzugefügt: ${failed.join("; ")}`;
        renderResults();
      } else {
        this._closeDialog();
      }
    };
    dlg.querySelector("#add-sel").addEventListener("click", addSelected);
    dlg.querySelector("#manual").addEventListener("click", async () => {
      const title = query.value.trim();
      if (!title) {
        errEl.textContent = "Bitte zuerst einen Titel eingeben.";
        return;
      }
      if (await add({ title }, title)) query.select();
    });
    dlg.querySelector("#done").addEventListener("click", () => this._closeDialog());

    // --- Barcode-Scan ---
    const scanEl = dlg.querySelector("#scan");
    const scanMsg = dlg.querySelector("#scan-msg");
    const fileInput = dlg.querySelector("#scan-file");
    const stopScan = () => {
      this._scan?.stop?.();
      this._scan = null;
      scanEl.hidden = true;
    };
    this._stopScan = stopScan;
    const found = (isbn) => {
      stopScan();
      query.value = isbn;
      okEl.textContent = `ISBN ${isbn} erkannt.`;
      this._lang = "all";
      markChips();
      clearTimeout(timer);
      search();
    };
    const loadScanner = () => {
      if (!this._scannerModule) {
        const base = new URL(import.meta.url);
        this._scannerModule = import(new URL("scanner.js" + base.search, base).href);
      }
      return this._scannerModule;
    };
    const photoHint = "Mach ein scharfes Foto vom Strichcode (der Code sollte gut sichtbar und beleuchtet sein).";
    fileInput.addEventListener("change", async () => {
      const file = fileInput.files?.[0];
      fileInput.value = "";
      if (!file) return;
      scanMsg.textContent = "Foto wird ausgewertet …";
      try {
        const scanner = await loadScanner();
        const isbn = await scanner.decodeFile(file);
        if (isbn) found(isbn);
        else scanMsg.textContent = "Kein ISBN-Strichcode erkannt. Geh näher ran, achte auf Licht ohne Spiegelung, oder tippe die ISBN ein.";
      } catch (err) {
        scanMsg.textContent = `Auswertung fehlgeschlagen: ${err.message || err}`;
      }
    });
    dlg.querySelector("#scan-photo").addEventListener("click", () => fileInput.click());
    dlg.querySelector("#scan-stop").addEventListener("click", stopScan);
    dlg.querySelector("#scan-btn").addEventListener("click", async () => {
      errEl.textContent = "";
      okEl.textContent = "";
      if (this._scan) return;
      let scanner;
      try {
        scanner = await loadScanner();
      } catch (err) {
        errEl.textContent = "Der Scanner konnte nicht geladen werden.";
        return;
      }
      scanEl.hidden = false;
      const video = dlg.querySelector("#scan-video");
      if (!scanner.liveScanAvailable()) {
        video.hidden = true;
        scanMsg.textContent = "Die Live-Kamera braucht eine sichere Verbindung (HTTPS). " + photoHint;
        fileInput.click();
        return;
      }
      video.hidden = false;
      scanMsg.textContent = "Halte den ISBN-Strichcode (Rückseite des Buchs) ruhig vor die Kamera.";
      this._scan = { stop() {} };
      try {
        this._scan = await scanner.startLive(video, found, () => {});
      } catch (err) {
        this._scan = null;
        video.hidden = true;
        scanMsg.textContent = err?.name === "NotAllowedError"
          ? "Der Kamerazugriff wurde nicht erlaubt. Erlaube ihn in den Einstellungen von Browser oder App, oder nutze „Foto aufnehmen“."
          : `Keine Kamera verfügbar. ${photoHint}`;
      }
    });
  }
}

if (!customElements.get("books-panel")) {
  customElements.define("books-panel", BooksPanel);
}
