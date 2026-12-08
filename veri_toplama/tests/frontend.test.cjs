const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const base = path.join(__dirname, "..");
const context = vm.createContext({
  URL,
  document: { addEventListener() {} },
  console,
});
vm.runInContext(
  fs.readFileSync(path.join(base, "static/app.js"), "utf8"),
  context,
);
const app = vm.runInContext("({MESSAGES,h,safeURL,reportMarkup,t})", context);
test("all interface keys have Turkish and English text and matching variables", () => {
  for (const [key, pair] of Object.entries(app.MESSAGES)) {
    assert.equal(pair.length, 2, key);
    assert.ok(
      pair.every((text) => typeof text === "string" && text.length),
      key,
    );
    const variables = (text) =>
      [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
    assert.deepEqual(variables(pair[0]), variables(pair[1]), key);
  }
  const html = fs.readFileSync(path.join(base, "templates/index.html"), "utf8");
  for (const match of html.matchAll(/data-(?:i18n|placeholder)="([^"]+)"/g))
    assert.ok(app.MESSAGES[match[1]], match[1]);
});
test("unsafe source URLs are blocked and report HTML is escaped", () => {
  assert.equal(app.safeURL("javascript:alert(1)"), "");
  assert.equal(app.safeURL("data:text/html,test"), "");
  assert.equal(
    app.safeURL("https://pubmed.ncbi.nlm.nih.gov/1/"),
    "https://pubmed.ncbi.nlm.nih.gov/1/",
  );
  assert.ok(!app.reportMarkup("<img src=x onerror=alert(1)>").includes("<img"));
  assert.ok(
    app
      .reportMarkup("## Evidence\n**Study** [1]")
      .includes("<h3>Evidence</h3>"),
  );
});
test("language switch changes dynamic labels", () => {
  vm.runInContext("language='en'", context);
  assert.equal(app.t("found", { count: 5 }), "5 papers found");
  vm.runInContext("language='tr'", context);
  assert.equal(app.t("found", { count: 5 }), "5 makale bulundu");
});

test("generating a report hides stale results and back restores them", async () => {
  const elements = {};
  function element(id) {
    return (elements[id] ||= {
      value: "Clinical topic",
      hidden: false,
      innerHTML: "",
      listeners: {},
      setAttribute() {},
      addEventListener(name, fn) {
        this.listeners[name] = fn;
      },
      scrollIntoView() {
        this.scrolled = true;
      },
    });
  }
  context.document.getElementById = element;
  context.fetch = async () => ({
    ok: true,
    json: async () => ({
      topic: "Clinical topic",
      language: "tr",
      report: "## Evidence\nStudy [1]",
      related_papers: 1,
      model: "test:model",
      citations: [],
    }),
  });
  element("report-count").value = "8";
  vm.runInContext("state.busy=false;state.llm={available:true}", context);
  await vm.runInContext("report()", context);
  assert.equal(element("search-results").hidden, true);
  assert.equal(element("ai-report").hidden, false);
  assert.equal(element("ai-report").scrolled, true);
  element("report-back").listeners.click();
  assert.equal(element("search-results").hidden, false);
  assert.equal(element("ai-report").hidden, true);
});

test('new profiles use English by default',()=>{
  const fresh=vm.createContext({URL,document:{addEventListener(){}},console});
  vm.runInContext(fs.readFileSync(path.join(base,'static/app.js'),'utf8'),fresh);
  assert.equal(vm.runInContext('language',fresh),'en');
  assert.equal(vm.runInContext("t('searchTab')",fresh),'Search papers');
});
