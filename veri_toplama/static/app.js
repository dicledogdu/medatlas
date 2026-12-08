"use strict";
const MESSAGES = {
  tagline: [
    "Sağlık literatürünün araştırma haritası",
    "Your research map for health literature",
  ],
  language: ["Dil", "Language"],
  dark: ["Karanlık mod", "Dark mode"],
  light: ["Açık mod", "Light mode"],
  loading: ["Yükleniyor…", "Loading…"],
  searchTab: ["Makale ara", "Search papers"],
  themesTab: ["Temalar", "Themes"],
  gapsTab: ["Araştırma fırsatları", "Research opportunities"],
  statsTab: ["İstatistikler", "Statistics"],
  aboutTab: ["Hakkında", "About"],
  literature: ["Literatür keşfi", "Literature discovery"],
  searchTitle: [
    "Bir sonraki araştırmana buradan başla.",
    "Start your next research question here.",
  ],
  searchDescription: [
    "Sağlık makalelerini keşfet, benzer çalışmaları bul ve kaynaklı bir araştırma raporu oluştur.",
    "Explore health literature, find related studies and generate an evidence-linked research report.",
  ],
  queryLabel: [
    "Araştırma konusu veya arama sorgusu",
    "Research topic or search query",
  ],
  placeholder: [
    "Örn. makine öğrenmesi ile kanser tanısı",
    "e.g. machine learning for cancer diagnosis",
  ],
  searchAction: ["Makale ara", "Search papers"],
  reportAction: ["AI raporu oluştur", "Generate AI report"],
  resultCount: ["Arama sonucu", "Search results"],
  reportCount: ["Raporda makale", "Papers in report"],
  languageNote: [
    "Arayüz ve raporlar seçili dilde; makaleler kaynak dilindedir. Türkçe sorgular yerel Ollama ile İngilizceye dönüştürülür.",
    "The interface and reports follow your language; papers remain in their source language. Turkish queries are translated locally with Ollama.",
  ],
  themesTitle: ["Literatürdeki ana temalar", "Main themes in the literature"],
  themesDescription: [
    "Küme isimleri ve anahtar kelimeleri makalelerden otomatik çıkarılır; kaynak dilinde gösterilir.",
    "Cluster names and keywords are extracted from the papers and shown in their source language.",
  ],
  gapsTitle: [
    "Araştırma fırsatlarını incele",
    "Explore research opportunities",
  ],
  gapsDescription: [
    "Korpustaki tema yoğunluklarını karşılaştırarak daha az temsil edilen alanları keşfet.",
    "Compare theme density to explore areas with less representation in this corpus.",
  ],
  gapCaution: [
    "Bu ekran, tema başına makale sayısını sabit eşikle karşılaştırır. Düşük sayı bilimsel bir araştırma boşluğunun kanıtı değildir; örneklem ve arama sorguları dağılımı etkiler.",
    "This view compares paper counts against a fixed threshold. A low count does not prove a scientific research gap; sampling and search queries affect the distribution.",
  ],
  statsTitle: ["Korpusun görünümü", "A view of the corpus"],
  statsDescription: [
    "Kurulu veritabanından hesaplanan sayılar ve yayın dağılımları.",
    "Counts and publication distributions calculated from the installed database.",
  ],
  themeChart: ["En büyük 10 tema", "10 largest themes"],
  sourceChart: ["Birincil kaynak dağılımı", "Primary source distribution"],
  yearChart: ["Yayın yıllarına göre makaleler", "Papers by publication year"],
  aboutTitle: ["MedAtlas hakkında", "About MedAtlas"],
  aboutDescription: [
    "TÜBİTAK 2209-A kapsamında geliştirilen sağlık literatürü araştırma aracı.",
    "A health literature research tool developed within TÜBİTAK 2209-A.",
  ],
  methodTitle: ["Arama ve temalar", "Search and themes"],
  methodBody: [
    "MiniLM ile 384 boyutlu metin vektörleri ve ChromaDB cosine araması kullanılır. Temalar TF-IDF ve MiniBatchKMeans ile hesaplanır.",
    "384-dimensional MiniLM embeddings and ChromaDB cosine search power retrieval. Themes are computed with TF-IDF and MiniBatchKMeans.",
  ],
  ollamaTitle: ["Yerel Ollama ve RAG", "Local Ollama and RAG"],
  ollamaBody: [
    "Seçili makalelerin özetleri yerel Ollama modeline bağlam olarak verilir. Raporlar yalnızca getirilen çalışmalara dayanmalı, belirsizlikleri belirtmeli ve kaynak numaraları içermelidir.",
    "Abstracts from the selected papers are supplied to the local Ollama model as context. Reports should rely on retrieved studies, acknowledge uncertainty and include numbered citations.",
  ],
  dataTitle: ["Veri kaynakları", "Data sources"],
  dataBody: [
    "PubMed kayıtları Europe PMC üzerinden alınır. arXiv preprintleri ve Crossref metadata kayıtlarıyla birlikte tekrarlar birleştirilir.",
    "PubMed records are retrieved through Europe PMC. Duplicates are merged with arXiv preprints and Crossref metadata records.",
  ],
  limitsTitle: ["Kapsam ve sınırlar", "Scope and limitations"],
  limitsBody: [
    "Korpus tam ve sistematik bir literatür taraması değildir. arXiv kayıtları hakem değerlendirmesinden geçmemiş olabilir. AI raporları kaynaklarıyla birlikte gözden geçirilmelidir; bu araç klinik karar desteği sunmaz.",
    "The corpus is not an exhaustive systematic review. arXiv records may not be peer reviewed. AI reports need review against their sources; this tool does not provide clinical decision support.",
  ],
  footer: ["· Araştırma için geliştirildi", "· Built for research"],
  papers: ["Makale", "Papers"],
  themes: ["Tema", "Themes"],
  dimensions: ["Vektör boyutu", "Vector dimensions"],
  database: ["Veritabanı", "Database"],
  ready: ["{count} makale hazır", "{count} papers ready"],
  emptyCorpus: [
    "Makale verileri henüz aktarılmadı",
    "No papers have been imported yet",
  ],
  offline: ["Uygulamaya bağlanılamadı", "Cannot connect to the application"],
  llmReady: ["Ollama bağlı · {model}", "Ollama connected · {model}"],
  llmMissing: [
    "Ollama modeli yüklü değil · {model}",
    "Ollama model not installed · {model}",
  ],
  llmOffline: ["Ollama servisi kapalı", "Ollama service unavailable"],
  refresh: ["Durumu yenile", "Refresh status"],
  enterQuery: [
    "Lütfen bir araştırma konusu yaz.",
    "Please enter a research topic.",
  ],
  searching: ["İlgili makaleler aranıyor…", "Searching for related papers…"],
  generating: [
    "Yerel Ollama raporu hazırlıyor. Bu işlem biraz sürebilir…",
    "Local Ollama is preparing the report. This may take a while…",
  ],
  requestError: ["İstek tamamlanamadı", "The request could not be completed"],
  noResults: [
    "Sonuç bulunamadı. Farklı bir sorgu dene.",
    "No results found. Try another query.",
  ],
  found: ["{count} makale bulundu", "{count} papers found"],
  queryTranslation: ["Literatür sorgusu: {query}", "Literature query: {query}"],
  source: ["Kaynak", "Source"],
  year: ["Yıl", "Year"],
  authors: ["Yazarlar", "Authors"],
  similarity: ["Benzerlik", "Similarity"],
  openPaper: ["Makaleyi aç", "Open paper"],
  doi: ["DOI", "DOI"],
  preprint: ["Preprint", "Preprint"],
  below100: ["100 makalenin altında", "Fewer than 100 papers"],
  belowThreshold: ["Eşiğin altında", "Below threshold"],
  aboveThreshold: ["Eşik ve üzerinde", "At or above threshold"],
  threshold: [
    "Eşik: {count} makale / tema",
    "Threshold: {count} papers / theme",
  ],
  noData: [
    "Bu bölüm için veri bulunamadı.",
    "No data available for this section.",
  ],
  paperCount: ["{count} makale", "{count} papers"],
  themeCount: ["{count} tema", "{count} themes"],
  reportTitle: ["Kaynaklı araştırma raporu", "Evidence-linked research report"],
  citations: ["Kullanılan çalışmalar", "Retrieved studies"],
  reportMeta: [
    "{count} makale incelendi · {model}",
    "{count} papers reviewed · {model}",
  ],
  reportWarning: [
    "Bu rapor bir AI çıktısıdır. İddiaları aşağıdaki çalışmalarla doğrula.",
    "This is an AI-generated report. Verify claims against the studies below.",
  ],
  reportLanguage: [
    "Rapor {language} dilinde oluşturuldu. Başka dilde rapor için yeniden oluştur.",
    "This report was generated in {language}. Generate it again for another language.",
  ],
  turkish: ["Türkçe", "Turkish"],
  english: ["İngilizce", "English"],
  back: ["Aramaya dön", "Back to search"],
};
function stored(key, fallback) {
  try {
    return localStorage.getItem(key) || fallback;
  } catch {
    return fallback;
  }
}
function save(key, value) {
  try {
    localStorage.setItem(key, value);
  } catch {}
}
let language = ["tr", "en"].includes(stored("medatlas-language", "en"))
  ? stored("medatlas-language", "en")
  : "en";
const state = {
  health: null,
  healthError: false,
  llm: null,
  themes: null,
  gaps: null,
  statistics: null,
  timeline: null,
  sources: null,
  results: null,
  report: null,
  busy: false,
  feedback: null,
};
const $ = (id) => document.getElementById(id);
const h = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
function t(key, params = {}) {
  return (MESSAGES[key]?.[language === "tr" ? 0 : 1] || key).replace(
    /\{(\w+)\}/g,
    (_, name) => String(params[name] ?? ""),
  );
}
const number = (value) =>
  Number(value).toLocaleString(language === "tr" ? "tr-TR" : "en-US");
function safeURL(value) {
  try {
    const url = new URL(value);
    return ["https:", "http:"].includes(url.protocol) ? url.href : "";
  } catch {
    return "";
  }
}
async function api(path, body) {
  const response = await fetch(
    path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : undefined,
  );
  const data = await response.json();
  if (!response.ok)
    throw new Error(
      typeof data.detail === "string" ? data.detail : t("requestError"),
    );
  return data;
}
function setBusy(value) {
  state.busy = value;
  $("search-button").disabled = value;
  $("report-button").disabled = value || !state.llm?.available;
  $("search-form").setAttribute("aria-busy", String(value));
}
function feedback(key, params = {}, error = false) {
  state.feedback = { key, params, error };
  renderFeedback();
}
function renderFeedback() {
  const f = state.feedback;
  $("search-feedback").innerHTML = f
    ? `<div class="feedback ${f.error ? "error" : ""}">${h(t(f.key, f.params))}${f.params.detail ? ": " + h(f.params.detail) : ""}</div>`
    : "";
}
function applyLanguage() {
  document.documentElement.lang = language;
  document.title =
    "MedAtlas — " +
    (language === "tr" ? "Sağlık Literatürü" : "Health Literature");
  $("language-select").value = language;
  document
    .querySelectorAll("[data-i18n]")
    .forEach((el) => (el.textContent = t(el.dataset.i18n)));
  document
    .querySelectorAll("[data-placeholder]")
    .forEach((el) => (el.placeholder = t(el.dataset.placeholder)));
  renderThemeButton();
  renderAll();
}
function renderThemeButton() {
  const dark = document.documentElement.dataset.theme === "dark";
  $("theme-toggle").textContent =
    (dark ? "☀ " : "☾ ") + t(dark ? "light" : "dark");
  $("theme-toggle").setAttribute("aria-pressed", String(dark));
}
function switchTab(name) {
  document.querySelectorAll(".tab-button").forEach((el) => {
    const selected = el.dataset.tab === name;
    el.classList.toggle("active", selected);
    el.setAttribute("aria-selected", String(selected));
    el.tabIndex = selected ? 0 : -1;
  });
  document.querySelectorAll(".tab-content").forEach((el) => {
    el.hidden = el.id !== name;
    el.classList.toggle("active", el.id === name);
  });
}
function renderStatus() {
  $("status-text").textContent = state.health
    ? state.health.papers
      ? t("ready", { count: number(state.health.papers) })
      : t("emptyCorpus")
    : t(state.healthError ? "offline" : "loading");
  const status = state.llm;
  $("llm-status").textContent = status
    ? t(
        status.available
          ? "llmReady"
          : status.reachable
            ? "llmMissing"
            : "llmOffline",
        { model: status.model },
      )
    : t("loading");
  $("about-model").textContent = status ? "Ollama · " + status.model : "";
  setBusy(state.busy);
}
function paperRights(paper) {
  if (!paper.license) return "";
  const url = safeURL(paper.license_source_url);
  return `<span class="hint">${h(paper.authors || "")} · ${h(paper.license)} ${url ? `<a href="${h(url)}" target="_blank" rel="noopener noreferrer">${h(language === "tr" ? "Lisans ve kaynak" : "License and source")}</a>` : ""} · ${h(paper.changes || "")}</span>`;
}
function paperLink(paper) {
  const url =
    safeURL(paper.url) ||
    (paper.doi ? safeURL("https://doi.org/" + paper.doi) : "");
  return url
    ? `<a href="${h(url)}" target="_blank" rel="noopener noreferrer">${h(t("openPaper"))} ↗</a>`
    : "";
}
function renderResults() {
  if (!state.results) return;
  const data = state.results;
  $("search-results").innerHTML =
    `<div class="hint">${h(t("found", { count: number(data.total) }))}</div>${data.translated_query && data.translated_query !== data.query ? `<p class="hint">${h(t("queryTranslation", { query: data.translated_query }))}</p>` : ""}` +
    data.results
      .map(
        (p) =>
          `<article class="result-card"><div class="result-header"><span class="badge">#${p.rank}</span><span>${h(t("similarity"))} ${number(p.similarity)}%</span>${p.source === "arxiv" ? `<span class="badge">${h(t("preprint"))}</span>` : ""}</div><h3>${h(p.title || t("papers"))}</h3><p class="result-abstract">${h(p.abstract)}</p><div class="result-meta"><span>${h(t("source"))}: ${h(p.source)}</span><span>${h(t("year"))}: ${h(p.year)}</span><span>${h(t("authors"))}: ${h(p.authors)}</span>${paperLink(p)}</div>${paperRights(p)}</article>`,
      )
      .join("");
}
function renderThemes() {
  const themes = state.themes?.themes?.items;
  $("themes-container").innerHTML = themes?.length
    ? themes
        .map(
          (theme) =>
            `<article class="theme-card"><span class="badge">${h(number(theme.percentage))}%</span><h3>${h(theme.name)}</h3><p class="hint">${h(t("paperCount", { count: number(theme.paper_count) }))}</p><div class="keywords">${theme.keywords.map((word) => `<span class="badge">${h(word)}</span>`).join("")}</div></article>`,
        )
        .join("")
    : `<p>${h(t("noData"))}</p>`;
}
function stat(label, value) {
  return `<div class="stat-card"><span class="stat-label">${h(t(label))}</span><strong class="stat-value">${h(value)}</strong></div>`;
}
function bars(entries) {
  if (!entries.length) return `<p class="hint">${h(t("noData"))}</p>`;
  const max = Math.max(...entries.map(([, count]) => count), 1);
  return entries
    .map(
      ([label, count]) =>
        `<div class="bar-row" aria-label="${h(label + ": " + number(count))}"><span class="bar-label">${h(label)}</span><div class="bar-track" aria-hidden="true"><div class="bar-fill" style="width:${Math.max(0, Math.min(100, (count / max) * 100))}%"></div></div><span class="bar-number">${h(number(count))}</span></div>`,
    )
    .join("");
}
function renderStatistics() {
  const s = state.statistics;
  if (s)
    $("statistics-summary").innerHTML =
      stat("papers", number(s.total_papers)) +
      stat("themes", number(s.total_themes)) +
      stat("dimensions", s.embedding_dimension) +
      stat("database", "ChromaDB");
  $("theme-chart").innerHTML = bars(
    Object.entries(s?.theme_distribution || {})
      .sort((a, b) => b[1] - a[1])
      .slice(0, 10),
  );
  const sources = Object.entries(state.sources || {}).map(([name, value]) => [
    name,
    value.count,
  ]);
  $("source-chart").innerHTML = bars(sources);
  $("about-sources").innerHTML = bars(sources);
  $("timeline-chart").innerHTML = bars(
    Object.entries(state.timeline?.timeline || {}).sort(
      (a, b) => Number(a[0]) - Number(b[0]),
    ),
  );
}
function renderGaps() {
  const data = state.gaps;
  if (!data) {
    $("gaps-container").innerHTML = `<p>${h(t("noData"))}</p>`;
    return;
  }
  $("gaps-overview").innerHTML =
    stat("below100", number(data.critical_gaps.length)) +
    stat("belowThreshold", number(data.total_gaps)) +
    stat("aboveThreshold", number(data.strong_areas));
  const items = [
    ...data.all_gaps.map((g) => ({ name: g.theme, count: g.papers })),
    ...data.strong_research_areas.map((g) => ({
      name: g.theme,
      count: g.papers,
    })),
  ].sort((a, b) => a.count - b.count);
  $("gaps-container").innerHTML =
    `<p class="hint">${h(t("threshold", { count: number(data.threshold) }))}</p>` +
    items
      .map(
        (g) =>
          `<article class="theme-card"><h3>${h(g.name)}</h3><p>${h(t("paperCount", { count: number(g.count) }))}</p><span class="badge">${h(t(g.count < data.threshold ? "belowThreshold" : "aboveThreshold"))}</span></article>`,
      )
      .join("");
}
function reportMarkup(text) {
  return h(text)
    .split("\n")
    .map((line) =>
      /^#{1,3} /.test(line)
        ? `<h3>${line.replace(/^#{1,3} /, "")}</h3>`
        : line.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>"),
    )
    .join("\n");
}
function renderReport() {
  const r = state.report;
  if (!r) return;
  $("ai-report").hidden = false;
  const foreign = r.language !== language;
  $("ai-report").innerHTML =
    `<h2>${h(t("reportTitle"))}</h2><p>${h(r.topic)}</p><p class="hint">${h(t("reportMeta", { count: number(r.related_papers), model: r.model }))}</p>${foreign ? `<div class="notice">${h(t("reportLanguage", { language: t(r.language === "tr" ? "turkish" : "english") }))}</div>` : ""}<div class="report-text">${reportMarkup(r.report)}</div><p class="notice">${h(t("reportWarning"))}</p><h3>${h(t("citations"))}</h3><ol class="citations">${(r.citations || []).map((c) => `<li value="${Number(c.id)}">${h(c.title)} (${h(c.year)}) · ${h(c.source)} ${paperLink(c)} ${paperRights(c)}</li>`).join("")}</ol><div class="report-actions"><button id="report-back" class="button secondary">${h(t("back"))}</button></div>`;
  $("report-back").addEventListener("click", () => {
    $("ai-report").hidden = true;
    $("search-results").hidden = false;
    state.report = null;
  });
}
function renderAll() {
  renderStatus();
  renderFeedback();
  renderResults();
  renderThemes();
  renderGaps();
  renderStatistics();
  renderReport();
}
async function refreshLLM() {
  try {
    state.llm = await api("/api/llm/status");
  } catch {
    state.llm = { available: false, reachable: false };
  }
  renderStatus();
}
async function search(event) {
  event?.preventDefault();
  if (state.busy) return;
  const query = $("search-input").value.trim();
  if (!query) {
    feedback("enterQuery", {}, true);
    return;
  }
  setBusy(true);
  feedback("searching");
  $("search-results").hidden = false;
  $("ai-report").hidden = true;
  state.report = null;
  try {
    state.results = await api("/api/search", {
      query,
      n_results: Number($("result-count").value),
      language,
    });
    feedback(state.results.total ? "found" : "noResults", {
      count: number(state.results.total),
    });
    renderResults();
  } catch (error) {
    feedback("requestError", { detail: error.message }, true);
  } finally {
    setBusy(false);
  }
}
async function report() {
  if (state.busy) return;
  const topic = $("search-input").value.trim();
  if (!topic) {
    feedback("enterQuery", {}, true);
    return;
  }
  setBusy(true);
  feedback("generating");
  $("search-results").hidden = true;
  state.report = null;
  $("ai-report").hidden = true;
  try {
    state.report = await api("/api/generate-report", {
      topic,
      n_papers: Number($("report-count").value),
      language,
    });
    state.feedback = null;
    renderFeedback();
    renderReport();
    $("ai-report").scrollIntoView({ behavior: "auto", block: "start" });
  } catch (error) {
    $("search-results").hidden = false;
    feedback("requestError", { detail: error.message }, true);
    await refreshLLM();
  } finally {
    setBusy(false);
  }
}
document.addEventListener("DOMContentLoaded", async () => {
  $("language-select").addEventListener("change", (event) => {
    language = event.target.value;
    save("medatlas-language", language);
    applyLanguage();
  });
  $("theme-toggle").addEventListener("click", () => {
    const mode =
      document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = mode;
    save("medatlas-theme", mode);
    renderThemeButton();
  });
  document
    .querySelectorAll(".tab-button")
    .forEach((el) =>
      el.addEventListener("click", () => switchTab(el.dataset.tab)),
    );
  $("refresh-status").addEventListener("click", refreshLLM);
  document.querySelector(".tabs").addEventListener("keydown", (event) => {
    if (!["ArrowRight", "ArrowLeft", "Home", "End"].includes(event.key)) return;
    const tabs = [...document.querySelectorAll(".tab-button")];
    const current = tabs.indexOf(document.activeElement);
    if (current < 0) return;
    const next =
      event.key === "Home"
        ? 0
        : event.key === "End"
          ? tabs.length - 1
          : (current + (event.key === "ArrowRight" ? 1 : -1) + tabs.length) %
            tabs.length;
    event.preventDefault();
    switchTab(tabs[next].dataset.tab);
    tabs[next].focus();
  });
  $("search-form").addEventListener("submit", search);
  $("report-button").addEventListener("click", report);
  applyLanguage();
  await Promise.allSettled([
    ...Object.entries({
      health: "/api/health",
      themes: "/api/themes",
      gaps: "/api/research-gaps",
      statistics: "/api/statistics",
      timeline: "/api/timeline",
      sources: "/api/sources",
    }).map(async ([key, path]) => {
      try {
        state[key] = await api(path);
        renderAll();
      } catch {
        if (key === "health") {
          state.healthError = true;
          renderStatus();
        }
      }
    }),
    refreshLLM(),
  ]);
});
