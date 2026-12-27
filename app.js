const $ = (id) => document.getElementById(id);
const sections = ["providers", "models", "subscriptions"];
let providers = [];
let subscriptions = [];
let sharedModelIds = new Set();
let modelLimit = 50;

function element(tag, value, className) {
  const node = document.createElement(tag);
  if (value != null) node.textContent = value;
  if (className) node.className = className;
  return node;
}

function sourceLink(label, url) {
  const link = element("a", label);
  if (new URL(url).protocol !== "https:") throw new Error("来源必须使用 HTTPS");
  link.href = url;
  return link;
}

// Stable quote fragments use the same fields as scripts/render_prices.py.
function quoteLink(label, context, ...parts) {
  const fragment = parts.join("-").replace(/[^A-Za-z0-9._~\u4e00-\u9fff]+/g, "-")
    .replace(/^-+|-+$/g, "").toLowerCase();
  const link = element("a", label);
  link.href = "./prices.html#" + fragment;
  link.setAttribute("aria-label", [label, ...context, "查看完整报价"].filter(Boolean).join(" · "));
  return link;
}

function addOptions(id, values) {
  for (const [value, label] of values) $(id).add(new Option(label, value));
}

function showSection() {
  const requested = location.hash.slice(1);
  const active = sections.includes(requested) ? requested : "providers";
  for (const id of sections) $(id).hidden = id !== active;
  document.querySelectorAll("nav a").forEach(link => {
    if (link.hash === "#" + active) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
}

function displayMoney(value, currency) {
  const digits = new Intl.NumberFormat("zh-CN", {maximumSignificantDigits: 12}).format(value);
  return currency + " " + digits;
}

function renderProviders() {
  $("provider-list").replaceChildren(...providers.map(provider => {
    const item = element("li");
    const heading = element("div", null, "provider-head");
    heading.append(element("h3", provider.name));
    const links = element("div", null, "provider-links");
    links.append(sourceLink("官网 ↗", provider.website), sourceLink("模型报价 ↗", provider.pricingUrl), sourceLink("接入文档 ↗", provider.docsUrl));
    const endpoint = element("p", "API 地址　", "endpoint");
    endpoint.append(element("code", provider.baseUrl));
    const observation = element("p", null, "source-note");
    const checked = provider.observedAt.slice(0, 10);
    const count = new Set(provider.models.map(model => model.id)).size;
    observation.textContent = provider.models.length
      ? checked + " 核验 · " + count + " 个模型 ID · " + provider.models.length + " 条报价"
      : checked + " 核验 · 公开目录暂无可核验的 token 报价";
    item.append(heading, endpoint, observation, links);
    return item;
  }));
}

function renderModels() {
  const query = $("model-search").value.trim().toLowerCase();
  const providerId = $("model-provider").value;
  const order = $("model-sort").value;
  const rows = providers.flatMap(provider => provider.models
    .filter(model => (!$("shared-only").checked || sharedModelIds.has(model.id))
      && (!providerId || provider.id === providerId)
      && [model.id, model.name, model.tier].join(" ").toLowerCase().includes(query))
    .map(model => ({provider, model})));
  if (order === "name" && $("shared-only").checked) {
    rows.sort((a,b) => a.model.id.localeCompare(b.model.id));
  } else if (order === "name") {
    const rank = new Map(providers.map((provider, i) => [provider.id, i]));
    rows.sort((a,b) => rank.get(a.provider.id) - rank.get(b.provider.id) || a.model.id.localeCompare(b.model.id));
  } else {
    rows.sort((a,b) => a.model.currency.localeCompare(b.model.currency) || a.model[order] - b.model[order] || a.model.id.localeCompare(b.model.id));
  }
  const count = new Set(rows.map(({model}) => model.id)).size;
  $("model-count").textContent = rows.length
    ? count + " 个模型 ID · " + rows.length + " 条报价 · 已显示 " + Math.min(rows.length, modelLimit) + " 条"
    : $("shared-only").checked && !sharedModelIds.size
      ? "本次快照中，不同中转站的模型 ID 没有完全匹配的记录。取消勾选可分别查看报价。"
      : "没有符合条件的公开报价。";
  $("model-rows").replaceChildren(...rows.slice(0,modelLimit).map(({provider,model}) => {
    const row = element("tr");
    const title = element("td");
    title.append(quoteLink(model.name, [provider.name, model.tier], "model", provider.id, model.tier, model.id));
    if (model.id !== model.name) title.append(element("small",model.id));
    if (model.tier) title.append(element("small",model.tier));
    const source = element("td");
    source.append(sourceLink("官方目录 ↗",provider.sourceUrl));
    row.append(title, element("td",provider.name), element("td",displayMoney(model.input,model.currency)), element("td",displayMoney(model.output,model.currency)), source);
    return row;
  }));
  $("more-models").hidden = rows.length <= modelLimit;
}

function renderSubscriptions() {
  const rows = subscriptions.filter(row =>
    (!$("sub-product").value || row.product === $("sub-product").value) &&
    (!$("sub-market").value || row.market === $("sub-market").value) &&
    (!$("sub-period").value || row.period === $("sub-period").value));
  $("sub-count").textContent = rows.length ? "共 " + rows.length + " 条报价" : "没有符合条件的订阅报价。";
  $("sub-rows").replaceChildren(...rows.map(plan => {
    const row = element("tr");
    const title = element("td");
    const period = {month:"月",year:"年"}[plan.period];
    title.append(quoteLink(plan.product, [plan.plan, marketName(plan.market), plan.channel, plan.currency, "按" + period + "付费"],
      "plan", plan.product, plan.plan, plan.market, plan.channel, plan.currency, plan.period));
    title.append(element("small",plan.plan));
    const source = element("td");
    source.append(sourceLink("核对报价 ↗",plan.sourceUrl));
    row.append(title,element("td",plan.channel),element("td",marketName(plan.market)),element("td",displayMoney(plan.price,plan.currency) + " / " + period),element("td",plan.observedAt),source);
    return row;
  }));
}

function marketName(code) {
  return new Intl.DisplayNames(["zh-CN"],{type:"region"}).of(code);
}

async function readData(path) {
  const response = await fetch("./data/" + path);
  if (!response.ok) throw new Error("无法读取 " + path);
  return response.json();
}

for (const id of ["model-search","model-provider","model-sort","shared-only"]) {
  $(id).addEventListener("input", () => { modelLimit = 50; renderModels(); });
}
for (const id of ["sub-product","sub-market","sub-period"]) $(id).addEventListener("change",renderSubscriptions);
$("more-models").addEventListener("click",() => { modelLimit += 50; renderModels(); });
window.addEventListener("hashchange",showSection);
showSection();
$("status").hidden = false;

try {
  const [catalog,plans] = await Promise.all([readData("models.json"),readData("subscriptions.json")]);
  providers = catalog.providers;
  subscriptions = plans.subscriptions;
  const seen = new Set();
  for (const provider of providers) {
    for (const id of new Set(provider.models.map(model => model.id))) {
      if (seen.has(id)) sharedModelIds.add(id);
      seen.add(id);
    }
  }
  addOptions("model-provider",providers.map(p => [p.id,p.name]));
  addOptions("sub-product",[...new Set(subscriptions.map(s => s.product))].sort().map(p => [p,p]));
  addOptions("sub-market",[...new Set(subscriptions.map(s => s.market))].sort().map(m => [m,marketName(m)]));
  renderProviders();
  renderModels();
  renderSubscriptions();
  $("status").hidden = true;
} catch (error) {
  $("status").textContent = "价格快照读取失败，请刷新重试。" + error.message;
}
