/* バリューチェーン・ブロックビューワー（試作 v0.1）
   DATA（tools/build.py が埋め込む）を読み、SVG にブロックを描く。外部ライブラリなし。 */
(() => {
"use strict";

// ---------- 索引 ----------
const LAYERS = DATA.layers.map(l => l.id);
const LAYER = Object.fromEntries(DATA.layers.map(l => [l.id, l]));
// pw（電源系部品）は部品・チップの一種だが、電力が制約のシステムを見分けるために形だけ分ける。取引の流れとしては semi のまま
const POWER_PORT = {id: "pw", name: "電源系部品", desc: "電源 IC・パワー半導体", color: "#fcce8d"};
const FLOW = Object.fromEntries(DATA.flows.concat(POWER_PORT).map(f => [f.id, f]));
const ACT = Object.fromEntries(DATA.activities.map(a => [a.id, a]));
const MOVE = Object.fromEntries(DATA.moves.map(m => [m.id, m]));
const THEME = Object.fromEntries(DATA.themes.concat(DATA.parts).map(t => [t.id, t]));   // parts：大テーマに無い部材の束（電源系部品）
const GROUP = Object.fromEntries(DATA.themeGroups.map(g => [g.id, g]));
const COMP = Object.fromEntries(DATA.companies.map(c => [c.id, c]));
const TYPE_ORDER = DATA.types;
const MOVE_COLOR = {IN: "#84a3a5", OUT: "#f3ede3", COST: "#d3ad8b", VA: "#fcce8d", OUTSOURCE: "#f95142", INSOURCE: "#ff8f46"};
const ICON = g => `assets/icons/grp_${g}.png`;

// 配色は toru 指定の 11 色だけを使う（semi-tech-dashboard-draft と同じ。ダーク固定）
const PAL = {bg: "#1e1610", sand: "#d3ad8b", cream: "#fcce8d", paper: "#f3ede3", red: "#f95142", orange: "#ff8f46",
  yellow: "#f2bb4e", teal: "#84a3a5", green: "#4d7c71", blue: "#405987", navy: "#1f2f49"};
function mix(a, b, t) {   // a を t、b を 1-t の割合で混ぜる
  const h = x => [1, 3, 5].map(i => parseInt(x.slice(i, i + 2), 16));
  const A = h(a), Bc = h(b);
  return "#" + A.map((v, i) => Math.round(v * t + Bc[i] * (1 - t)).toString(16).padStart(2, "0")).join("");
}
// 企業の色：種類ごとにパレットの 1 色を割り当て、同じ種類の中は濃さで分ける
const TYPE_HUE = {"素材": [PAL.sand, .34], "装置": [PAL.teal, .40], "受託製造": [PAL.yellow, .30], "IDM": [PAL.blue, .62],
  "IP・EDA": [PAL.cream, .28], "ファブレス": [PAL.green, .58], "システム・クラウド": [PAL.red, .30]};
const COLOR = {};
const typeCount = {};
DATA.companies.forEach(c => {
  const [hue, t0] = TYPE_HUE[c.type] || [PAL.sand, .34];
  const k = typeCount[c.type] = (typeCount[c.type] || 0) + 1;
  const t = t0 + ((k - 1) % 4) * .08;
  COLOR[c.id] = {fill: mix(hue, PAL.bg, t), stroke: mix(hue, PAL.bg, .8), sw: mix(hue, PAL.bg, Math.min(1, t + .35))};
});

const chainKey = ch => `${ch.company}.${ch.segment}`;
const blockKey = (ck, layer) => `${ck}:${layer}`;
const byDecade = {};
DATA.decades.forEach(d => byDecade[d] = []);
DATA.chains.forEach(ch => byDecade[ch.decade].push(ch));

// ---------- 状態（ブラウザ内に保存） ----------
// 保存の鍵を v2 に上げ、初期表示（代表的な企業・コンパクト）を全員に効かせる。v1 の if だけは引き継ぐ
const STORE = "vcview.v2";
const readStore = k => { try { return JSON.parse(localStorage.getItem(k)) || null; } catch (e) { return null; } };
const saved = readStore(STORE) || (() => { const old = readStore("vcview.v1"); return old && old.ifs ? {ifs: old.ifs} : {}; })();
// 初期値：代表的な企業だけ ON（featured 以外を OFF）
const FEATURED_OFF = Object.fromEntries(DATA.companies.filter(c => !(DATA.featured || []).includes(c.id)).map(c => [c.id, true]));
const S = Object.assign({
  decade: "2020s", off: FEATURED_OFF, segOff: {}, open: {}, compact: true, mfg: false, diff: false, links: false, onlyTheme: false, sel: null, focus: false, ifs: {}
}, saved);
// 保存した後に名簿へ加わった企業は、代表的な企業でなければ OFF で始める（保存した名簿 known と比べる）。
// known を持たない古い保存は、known を入れる前に加えた Cadence と Siemens EDA だけを新しい企業とみなす
{
  const known = new Set(saved.known || (saved.off ? DATA.companies.map(c => c.id).filter(id => !["cadence", "siemenseda"].includes(id)) : DATA.companies.map(c => c.id)));
  DATA.companies.forEach(c => { if (!known.has(c.id) && !(DATA.featured || []).includes(c.id)) S.off[c.id] = true; });
  S.known = DATA.companies.map(c => c.id);
}
const persist = () => { try { localStorage.setItem(STORE, JSON.stringify(S)); } catch (e) {} };

// ---------- if を反映したチェーン ----------
function ifOf(decade, ck) { return ((S.ifs[decade] || {})[ck]) || null; }
function ifMut(ck) {
  const d = S.ifs[S.decade] || (S.ifs[S.decade] = {});
  return d[ck] || (d[ck] = {rm: {}, va: {}, cost: {}, addIn: {}, addOut: {}, adopt: {}});
}
function findRawBlock(decade, key) {
  const [ck, layer] = key.split(":");
  const ch = byDecade[decade].find(c => chainKey(c) === ck);
  return ch && ch.blocks.find(b => b.layer === layer);
}
function effChains(decade) {
  return byDecade[decade].map(ch => {
    const ck = chainKey(ch), f = ifOf(decade, ck);
    let blocks = ch.blocks.map(b => Object.assign({}, b, {key: blockKey(ck, b.layer), ck, company: ch.company, segment: ch.segment}));
    if (f) {
      Object.entries(f.adopt || {}).forEach(([layer, srcKey]) => {
        if (blocks.some(b => b.layer === layer)) return;
        const src = findRawBlock(decade, srcKey);
        if (!src) return;
        blocks.push(Object.assign({}, src, {key: blockKey(ck, layer), ck, company: ch.company, segment: ch.segment, ifAdopt: srcKey}));
      });
      blocks.sort((a, b) => LAYERS.indexOf(a.layer) - LAYERS.indexOf(b.layer));
      blocks.forEach(b => {
        if (f.rm && f.rm[b.layer]) b.ifRemoved = true;
        if (f.va && f.va[b.layer]) { b.ifVa = f.va[b.layer]; b.va = Math.max(1, Math.min(5, b.va + b.ifVa)); }
        if (f.cost && f.cost[b.layer]) b.ifCost = true;
        if (f.addIn && f.addIn[b.layer]) { b.ifIn = f.addIn[b.layer].slice(); b.in = b.in.concat(b.ifIn); }
        if (f.addOut && f.addOut[b.layer]) { b.ifOut = f.addOut[b.layer].slice(); b.out = b.out.concat(b.ifOut); }
      });
    }
    return {ck, company: ch.company, segment: ch.segment, blocks, isIf: !!f};
  });
}

// ---------- 接続の形 ----------
const PROF = {
  mat: (() => { const p = []; for (let i = 0; i <= 10; i++) { const t = Math.PI - Math.PI * i / 10; p.push([Math.cos(t), Math.sin(t)]); } return p; })(),
  tool: [[-.75, 0], [-.75, 1], [.75, 1], [.75, 0]],
  ip: [[-1, 0], [0, 1], [1, 0]],
  cap: [[-.55, 0], [-1, 1], [1, 1], [.55, 0]],
  semi: [[-1, 0], [-1, 1], [-.28, 1], [-.28, .35], [.28, .35], [.28, 1], [1, 1], [1, 0]],
  prod: [[-1, 0], [-.5, 1], [.5, 1], [1, 0]],
  svc: [[-1, 0], [-.7, 1], [0, .3], [.7, 1], [1, 0]],
  pw: [[-.05, 0], [-1, .56], [-.12, .56], [-.5, 1], [1, .36], [.28, .36], [.75, 0]],   // 稲妻
};
// 中心 c、辺の向き t、法線 n に沿って形の点を並べる（u は t 方向に増える）
function portPts(cx, cy, t, n, flow, hh, dd) {
  return PROF[flow].map(([u, v]) => [cx + t[0] * u * hh + n[0] * v * dd, cy + t[1] * u * hh + n[1] * v * dd]);
}
// 電源系部品の口（上辺の凹・下辺の凸）は、形が細かいので副次の口より大きくし、名前と重ならない右寄りに置く
const boltX = (x, w) => x + w - 58, BH = 10, BD = 13;
let PIN_Y = 20;   // 主入力・主出力の凹凸の高さ位置（コンパクト時は 14）
const HH = 9, DD = 9, SH = 6, SD = 6, SP0 = 30, SPD = 22;
function blockPath(x, y, w, h, b) {
  const pts = [[x, y]];
  b.in.slice(1).forEach((f, i) => pts.push(...portPts(x + SP0 + i * SPD, y, [1, 0], [0, 1], f, SH, SD)));
  if (b.power) pts.push(...portPts(boltX(x, w), y, [1, 0], [0, 1], "pw", BH, BD));
  pts.push([x + w, y]);
  pts.push(...portPts(x + w, y + PIN_Y, [0, 1], [1, 0], b.out[0], HH, DD));
  pts.push([x + w, y + h]);
  // 凹とかみ合うよう、左右の向きを凹と同じにして逆順にたどる
  if ((b.sells || []).length) pts.push(...portPts(boltX(x, w), y + h, [1, 0], [0, 1], "pw", BH, BD).reverse());
  const sec = b.out.slice(1).map((f, i) => [x + SP0 + i * SPD, f]).reverse();
  sec.forEach(([px, f]) => pts.push(...portPts(px, y + h, [-1, 0], [0, 1], f, SH, SD)));
  pts.push([x, y + h]);
  pts.push(...portPts(x, y + PIN_Y, [0, -1], [1, 0], b.in[0], HH, DD));
  return "M" + pts.map(p => p[0].toFixed(1) + "," + p[1].toFixed(1)).join("L") + "Z";
}
function flowSwatch(flow, size = 16) {
  if (flow === "pw") {   // 稲妻は横に倒すと読めないので、下向き（下辺の凸と同じ向き）で描く
    const q = portPts(size / 2, size * .2, [1, 0], [0, 1], flow, size * .46, size * .8).reverse();
    return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}"><path d="M${[[0, 0], [size, 0], [size, size * .2], ...q, [0, size * .2]].map(v => v.join(",")).join("L")}Z" fill="${FLOW[flow].color}"/></svg>`;
  }
  // 右向きの凸を小さく描いた見本
  const p = portPts(4, size / 2, [0, 1], [1, 0], flow, size * .38, size * .42);
  const pts = [[0, 2], [4, 2], ...p, [4, size - 2], [0, size - 2]];
  return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}"><path d="M${pts.map(q => q.join(",")).join("L")}Z" fill="${FLOW[flow].color}"/></svg>`;
}

// ---------- 配置 ----------
const MQ = window.matchMedia("(max-width: 760px)");
let GUT = 172;   // 行ラベルの幅（スマホでは狭める）
const COLW = 182, COLW_MFG = 352, HEADH = 54, COHEAD = 22, ROWPAD = 14;
const colW = l => (l === "MFG" && S.mfg) ? COLW_MFG : COLW;
function colX(l) { let x = GUT; for (const id of LAYERS) { if (id === l) return x; x += colW(id); } return x; }
function blockH(b) {
  if (S.compact) return (S.mfg && b.layer === "MFG" && (b.mfg || b.serves)) ? 46 : 26 + b.va * 2;
  let h = 38 + b.va * 7;
  if (S.mfg && b.layer === "MFG" && (b.mfg || b.serves)) h = Math.max(h, 98);
  return h;
}
const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;"}[c]));
const clip = (s, n) => s.length > n ? s.slice(0, n - 1) + "…" : s;

// 表示する行：チェックの入った事業と、選んでいるブロックの事業・その接続先と有力候補の事業（shown）。
// 取引先は選んでいる間だけ出し、チェックは変えない。選択を外すか別のブロックへ移れば、残す必要のない行は消える
function visibleChains(chains, shown) {
  return chains.filter(ch => (!S.off[ch.company] && !S.segOff[ch.ck]) || shown.has(ch.ck));
}
// 企業の並び：その年代に持つ最も上流の階層 → 企業の種類（左パネルと同じ順） → 名簿の順
// 並びは、その年代の全企業・全事業で決めてから、表示中の企業だけを取り出す。
// こうすると、企業や事業を外しても残りの行は動かない（Cadence を外しても Siemens EDA は Synopsys の隣に残る）
function orderCompanies(chains) {
  const shown = new Set(chains.map(ch => ch.company));
  const minL = {};
  effChains(S.decade).forEach(ch => ch.blocks.forEach(b => {
    const i = LAYERS.indexOf(b.layer);
    if (minL[ch.company] == null || i < minL[ch.company]) minL[ch.company] = i;
  }));
  const idx = Object.fromEntries(DATA.companies.map((c, i) => [c.id, i]));
  const type = id => TYPE_ORDER.indexOf(COMP[id].type);
  const order = Object.keys(minL).sort((a, b) => minL[a] - minL[b] || type(a) - type(b) || idx[a] - idx[b]);
  // 同業の組（Synopsys と Cadence）は、年代によって持つ階層が違っても隣に並べる（vc_master.json の companyNextTo）
  Object.entries(DATA.companyNextTo || {}).forEach(([id, to]) => {
    const i = order.indexOf(id), j = order.indexOf(to);
    if (i < 0 || j < 0) return;
    order.splice(i, 1);
    order.splice(order.indexOf(to) + 1, 0, id);
  });
  return order.filter(id => shown.has(id));
}

// ---------- 相手探し ----------
// サービスの入力のうち「買うもの」だけを取り出す。
// platform（OS・CUDA・アプリストアなど機器に載るソフト）の完成品は「載る先」、aftermarket（保守）の完成品・装置は「面倒を見る対象」で、
// どちらも買う相手ではないので、供給者探しから外す（外さないと、PC メーカーが Windows のサプライヤに見えるなど向きが逆に見える）
// captive（アプリストア・ゲームソフト・車載ソフトなど自社機器の上のサービス）は、自社の利用者に向けたもので、他社と売り買いする口を持たない
const buyIn = x => x.role === "captive" || x.self_supplied ? []   /* self_supplied：自社の前の工程だけで動くサービス（DGX Cloud） */ : (x.role === "platform" || x.role === "aftermarket") ? x.in.filter(f => f !== "prod" && f !== "tool") : x.in;
// own_use（自社向けのチップ：A シリーズ・Trainium・Maia など、自社用のサーバ：クラウド各社の自社設計サーバなど）は、チップ・完成品を他社に売らない。
// if の「出力を増やす」で部品・チップを足したときだけ、外販した場合の相手を出す
const ownFlow = x => x.layer === "SYS" ? "prod" : "semi";
const withheld = x => !!x.own_use && !(x.ifOut || []).includes(ownFlow(x));
const sellOut = x => x.role === "captive" ? [] : withheld(x) ? x.out.filter(f => f !== ownFlow(x)) : x.out;
const ownUseNote = x => !x.own_use ? "" : `<div class="hint ownuse">${withheld(x)
  ? `自社向けの${x.layer === "SYS" ? "サーバ・設備" : "チップ"}です（${S.decade}）。外部の顧客候補は出していません。${MQ.matches ? "" : `if の「出力を増やす」で${FLOW[ownFlow(x)].name}を足すと、外販した場合の候補が出ます。`}`
  : `自社向けの${x.layer === "SYS" ? "サーバ・設備" : "チップ"}を外販した場合（if）の顧客候補を含みます。`}</div>`;
// サービス列の「データ・サービス」の行き先：platform（ソフト）は機器とサービスへ、aftermarket（保守）は工場へ、
// 運営型のサービス（クラウド・通信・SI）は他のサービスへだけ渡る（PC やサーバに「差さる」のはソフトだけ）
// 製品の種別（kind：自動車・PC・サーバ・携帯端末など）。完成品は、その種別を買う相手（buys_kind）にだけ渡る
const KIND = Object.fromEntries(DATA.kinds.map(k => [k.id, k.name]));
const KIND_FOR = Object.fromEntries(DATA.kinds.filter(k => k.for).map(k => [k.id, k.for]));   // 売り先の製品が決まっている部品（車載部品 → 自動車、SSD → PC・サーバ）
const meets = (a, b) => (a || []).some(k => (b || []).includes(k));
const canSell = (seller, buyer, f) => {
  if (f === "semi" && (seller.kind || []).some(k => KIND_FOR[k])) return seller.kind.some(k => meets(KIND_FOR[k], buyer.kind));
  if (f === "mat" && seller.layer === "MAT" && buyer.layer === "MAT") return meets(seller.kind, ["blank"]) && meets(buyer.kind, ["mask"]);   // 素材どうしは、マスクブランクス → フォトマスクだけ
  if (f === "prod" && seller.kind && buyer.buys_kind) return meets(seller.kind, buyer.buys_kind);
  if (f !== "svc" || seller.layer !== "SVC") return true;
  // hosts：動かす機器をサプライヤ側に置くソフト（CUDA ← GeForce を積んだ PC）。機器は顧客にせず、載る機器は接続データで示す
  if (seller.role === "platform") return (buyer.layer === "SYS" && !seller.hosts) || buyer.layer === "SVC";
  if (seller.role === "aftermarket") return buyer.layer === "MFG";
  return buyer.layer === "SVC";
};
// 素材は、シリコンウェハ・SiC・レジストなどの種別で分ける（ウェハと SiC 基板は、同じ T01 でも競合・代替にならない）
// 種別の無いブロック（チップなど）は、どちらかの主テーマ（先頭）を相手も持つときに同業とみなす。脇のテーマだけの重なりは同業としない
const sameTrade = (a, b) => (a.themes || []).includes((b.themes || [])[0]) || (b.themes || []).includes((a.themes || [])[0]);
// シリコンウェハは、一つの工程ではなく前工程の全体に渡る。serves の "fab" は、前工程（露光）を持つ工場すべてに合う（化合物半導体が主の工場 T16 は除く）
const feedsFab = (s, m) => (s.serves || "").split(/\s+/).includes("fab") && m.layer === "MFG" && (m.mfg || "").split(/\s+/).includes("litho") && (m.themes || [])[0] !== "T16";
// 共有するテーマの書き方：電源系部品は記号でなく名前で出す
const themeText = ts => { const T = ts.filter(t => !THEME[t].part); return [T.length ? "テーマ " + T.join("・") : "", ...ts.filter(t => THEME[t].part).map(t => THEME[t].name)].filter(Boolean).join("　"); };
const stepName = id => id === "fab" ? "前工程の全体（ウェハ）" : DATA.mfgSteps.find(m => m.id === id).name;
// 売る部材：大テーマと、電源系部品などの束（sells）
const sold = b => (b.themes || []).concat(b.sells || []);
function partnersOf(sel, chains) {
  const all = chains.flatMap(ch => ch.blocks.filter(b => !b.ifRemoved));
  const links = DATA.links.filter(l => l.decade === S.decade);
  const linked = new Map();
  links.forEach(l => {
    if (l.from === sel.key) linked.set(l.to, {dir: "down", flow: l.flow, note: l.note});
    if (l.to === sel.key) linked.set(l.from, {dir: "up", flow: l.flow, note: l.note});
  });
  const selThemes = new Set(sel.themes || []);
  const selGroups = new Set((sel.themes || []).map(t => THEME[t] && THEME[t].group));
  const steps = s => new Set((s || "").split(/\s+/).filter(Boolean));
  const out = [];
  all.forEach(b => {
    if (b.ck === sel.ck) return;
    // 同じ会社で同じ階層にある別の事業は、競合にも取引の候補にもしない（社内の別の階層との取引は残す）
    if (b.company === sel.company && b.layer === sel.layer && !linked.has(b.key)) return;
    const up = [...new Set(buyIn(sel).filter(f => sellOut(b).includes(f) && canSell(b, sel, f)))];     // b が sel に供給できる
    const down = [...new Set(sellOut(sel).filter(f => buyIn(b).includes(f) && canSell(sel, b, f)))];   // sel が b に供給できる
    const lk = linked.get(b.key);
    // 同じ階層で主入力・主出力が同じ相手は、取引先ではなく競合として分ける（形が「かみ合わない」相手なので、先に判定する）
    // 競合は、さらに製品の種別（種別の無いブロックは主な大テーマ）が重なる相手に限る（車とサーバ、メモリと GPU は競合とみなさない）
    const rival = !lk && b.layer === sel.layer && b.in[0] === sel.in[0] && b.out[0] === sel.out[0] && (b.role || "") === (sel.role || "") &&
      (b.kind && sel.kind ? meets(b.kind, sel.kind) : sameTrade(b, sel));
    if (!up.length && !down.length && !lk && !rival) return;
    // buys（部材として買うテーマ：PC・サーバのメモリなど）は、その部材を売る相手とだけ突き合わせる。競合の判定には使わない
    // buys_from: "DEV" の買い手（スマートフォン）は、チップだけを買い、SSD などの完成した部品は買わない
    const takes = (buyer, seller) => !buyer.buys_from || buyer.buys_from === seller.layer;
    const bought = [...(up.includes("semi") && takes(sel, b) ? sold(b).filter(t => (sel.buys || []).includes(t)) : []),
      ...(down.includes("semi") && takes(b, sel) ? (b.buys || []).filter(t => sold(sel).includes(t)) : [])];
    const shared = [...new Set([...(b.themes || []).filter(t => selThemes.has(t)), ...bought])];
    const sharedG = [...new Set((b.themes || []).map(t => THEME[t] && THEME[t].group).filter(g => selGroups.has(g)))];
    const sv = [...steps(b.serves)].filter(s => steps(sel.mfg).has(s)).concat([...steps(sel.serves)].filter(s => steps(b.mfg).has(s)), feedsFab(b, sel) || feedsFab(sel, b) ? ["fab"] : []);
    const strong = !rival && (!!lk || shared.length > 0 || sv.length > 0);   // グループだけの重なりは「形だけ」側に置く
    out.push({b, up, down, linked: lk, shared, sharedG, serves: sv, strong, rival,
      score: (lk ? 100 : 0) + shared.length * 10 + sharedG.length * 4 + sv.length * 3});
  });
  out.sort((a, b) => b.score - a.score);
  return out;
}

// ---------- 描画 ----------
const svg = document.getElementById("cv");
// 描き直しても、ハイライト中のブロックを画面の同じ位置に保つための記録
// hold：年代変更でハイライトのブロックが無くなったあと、位置を保ち続ける企業の行 {key, y}
// 規則：行＝企業、列＝産業階層。ハイライトの有無にかかわらず、この二つの画面上の位置を保つ
const view = {pos: {}, cols: {}, sel: null, padT: 0, hold: null};
// ブロックが無いときに代わりに合わせる行：同じ事業、無ければ同じ企業
function rowKey(pos, key) {
  const ck = key.split(":")[0], keys = Object.keys(pos);
  return pos[key] ? key : keys.find(k => k.startsWith(ck + ":")) || keys.find(k => k.startsWith(ck.split(".")[0] + ".")) || null;
}
// 描き直す前に、動かしたくないブロック（錨）と画面上の位置を決める。画面の外にあるときは錨にしない
function findAnchor(wrap) {
  // その階層の列が見えていれば、列の位置も保つ
  const colAt = key => {
    const c = view.cols[key.split(":")[1]], x = c.x - wrap.scrollLeft;
    return x + c.w > GUT && x < wrap.clientWidth ? x : null;
  };
  const at = key => {
    const p = key && view.pos[key];
    if (!p) return null;
    const y = p.y + view.padT - wrap.scrollTop;
    return y + p.h > HEADH && y < wrap.clientHeight ? {key, x: colAt(key), y} : null;
  };
  const a = at(S.sel) || at(view.sel);
  if (a || S.sel || !view.hold) return a;
  const k = rowKey(view.pos, view.hold.key);
  if (!k) return {...view.hold, x: colAt(view.hold.key)};   // いまの年代に企業の行が無い：最後の高さを覚えておく
  const y = view.pos[k].y + view.padT - wrap.scrollTop;
  return y + view.pos[k].h > HEADH && y < wrap.clientHeight ? {key: view.hold.key, x: colAt(view.hold.key), y} : null;   // 利用者が画面の外へ動かしたら放す
}
// 錨が元の位置に来るスクロール量と、上下・右に足りない余白を求める
function settle(wrap, anchor, pos, W, H) {
  const key = anchor ? rowKey(pos, anchor.key) : null;
  const top = key ? pos[key].y - anchor.y : Math.max(0, wrap.scrollTop - view.padT);
  const left = anchor && anchor.x != null ? colX(anchor.key.split(":")[1]) - anchor.x : wrap.scrollLeft;
  return {top, left,
    padT: Math.max(0, Math.ceil(-top)),
    padB: key ? Math.max(0, Math.ceil(top + wrap.clientHeight - H)) : 0,
    padR: anchor ? Math.max(0, Math.ceil(left + wrap.clientWidth - W)) : 0};
}

// jump：ハイライトを別の場所へ移す操作（転換点・右の一覧）。位置は保たず、このあと scrollToKey で移る
function render(jump) {
  const wrap = document.getElementById("wrap");
  const anchor = jump === true ? null : findAnchor(wrap), want = S.sel;
  GUT = MQ.matches ? 112 : 172;
  PIN_Y = S.compact ? 14 : 20;
  persist();
  renderDecades();
  renderLeft();
  renderEntry();
  const chains = effChains(S.decade);
  const prev = DATA.decades[DATA.decades.indexOf(S.decade) - 1];
  const prevChains = prev ? Object.fromEntries(byDecade[prev].map(ch => [chainKey(ch), ch])) : {};
  const evs = DATA.events.filter(e => e.decade === S.decade);

  let sel = null;
  if (S.sel) sel = chains.flatMap(c => c.blocks).find(b => b.key === S.sel) || null;
  if (!sel) S.sel = null;
  const partners = sel ? partnersOf(sel, chains) : [];
  const pmap = new Map(partners.map(p => [p.b.key, p]));
  if (!sel) S.focus = false;
  const near = partners.filter(p => p.linked || p.strong);
  const shown = new Set(sel ? [sel.ck, ...near.map(p => p.b.ck)] : []);
  let vis = visibleChains(chains, shown);
  // ブロックを押して新しく現れた取引先があれば、描いたあとに見える位置まで動かす（年代や絞り込みの変更では動かさない）
  if (sel && jump !== true && view.sel !== sel.key && near.some(p => !view.pos[p.b.key])) requestAnimationFrame(() => showTogether(sel.key, near.map(p => p.b.key)));
  // 「ハイライトだけに絞る」：選んだ事業と、接続済み・有力候補のある事業の行だけ残す
  if (sel && S.focus) {
    vis = vis.filter(ch => shown.has(ch.ck));
  }

  const W = colX("SVC") + COLW + 40;
  const parts = [], labelParts = [];   // labelParts：左の行ラベル（横にスクロールしても残す）
  const pos = {};   // blockKey -> {x,y,w,h}
  let y = HEADH;

  // 列の帯
  const bandParts = [];
  LAYERS.forEach((l, i) => {
    bandParts.push(`<rect class="colband ${i % 2 ? "alt" : ""}" x="${colX(l)}" y="0" width="${colW(l)}" height="__H__"/>`);
  });
  // 列見出し
  const head = LAYERS.map(l => {
    const x = colX(l), L = LAYER[l];
    let s = `<g class="colhead"><image href="${ICON(L.icon.replace("grp_", ""))}" x="${x + 10}" y="8" width="36" height="36" style="image-rendering:pixelated"/>` +
      `<text x="${x + 52}" y="26">${esc(L.name)}</text>`;
    if (l === "MFG" && S.mfg) s += `<text x="${x + 52}" y="42" style="font-size:10px;font-weight:400;fill:var(--text-secondary)">前工程 ｜ 後工程 ｜ 横断</text>`;
    return s + "</g>";
  }).join("");

  if (!vis.length) {
    parts.push(`<text class="empty" x="${GUT + 20}" y="${HEADH + 40}">この年代に表示する企業がありません。左の一覧で企業を ON にしてください。</text>`);
    y += 80;
  }

  const comps = orderCompanies(vis);
  comps.forEach(cid => {
    const c = COMP[cid], col = COLOR[cid];
    if (!S.compact) labelParts.push(`<g class="cohead"><rect x="8" y="${y + 4}" width="6" height="14" rx="1" fill="${col.sw}"/>` +
      `<text x="20" y="${y + 16}">${esc(c.name)}</text>` + (GUT < 150 ? "</g>" :
      `<text x="20" y="${y + 16}" dx="${[...c.name].reduce((a, ch) => a + (ch.charCodeAt(0) < 256 ? 7.5 : 12.5), 0) + 10}" style="font-size:10.5px;font-weight:400;fill:var(--text-muted)">${esc(c.type)}・${esc(c.country)}</text></g>`));
    if (!S.compact) y += COHEAD;
    let firstRow = true;
    c.segments.forEach(sg => {
      const ch = vis.find(v => v.company === cid && v.segment === sg.id);
      if (!ch) return;
      const rowTop = y + 6;
      const pch = prevChains[ch.ck];
      let rowH = Math.max(...ch.blocks.map(blockH), S.compact ? 30 : 52);
      const ghosts = [];
      if (S.diff && pch) {
        pch.blocks.forEach(pb => { if (!ch.blocks.some(b => b.layer === pb.layer)) ghosts.push(pb); });
      }
      // 行ラベル
      const segName = sg.name;
      const nc = Math.floor((GUT - 30) / 11);
      if (S.compact) {
        const ncs = Math.floor((GUT - 26) / 10.5);
        if (firstRow) labelParts.push(`<g class="cohead"><rect x="8" y="${rowTop + 3}" width="5" height="12" rx="1" fill="${col.sw}"/><text x="18" y="${rowTop + 13}"><title>${esc(c.name)}</title>${esc(clip(c.name, Math.floor((GUT - 24) / 12)))}</text></g>`);
        labelParts.push(`<text class="seglabel" x="18" y="${rowTop + (firstRow ? 27 : 14)}" style="font-size:10px"><title>${esc(segName)}</title>${esc(clip(segName, ncs))}</text>`);
        firstRow = false;
      } else {
      labelParts.push(`<text class="seglabel" x="22" y="${rowTop + 16}"><title>${esc(segName)}</title>${esc(segName.slice(0, nc))}</text>`);
      if (segName.length > nc) labelParts.push(`<text class="seglabel" x="22" y="${rowTop + 30}">${esc(clip(segName.slice(nc), nc))}</text>`);
      }
      if (ch.isIf && !S.compact) labelParts.push(`<text x="22" y="${rowTop + 46}" style="font-size:10px;fill:var(--sign)">if 入力あり</text>`);
      // 前年代の影
      ghosts.forEach(pb => {
        const x = colX(pb.layer), w = colW(pb.layer), h = S.compact ? 26 + pb.va * 2 : 38 + pb.va * 7;
        parts.push(`<g class="ghost"><path class="body" d="${blockPath(x, rowTop, w, h, pb)}"/>` +
          `<text x="${x + 14}" y="${rowTop + 16}">${esc(clip("前の年代：" + pb.label, Math.floor((w - 24) / 10.5)))}</text></g>`);
      });
      // ブロック
      ch.blocks.forEach(b => {
        const x = colX(b.layer), w = colW(b.layer), h = blockH(b);
        pos[b.key] = {x, y: rowTop, w, h};
        let cls = "blk";
        if (b.ifAdopt || b.ifVa || b.ifCost || b.ifIn || b.ifOut) cls += " if";
        if (b.ifRemoved) cls += " removed";
        if (sel) {
          if (b.key === sel.key) cls += " sel";
          else {
            const p = pmap.get(b.key);
            if (p && p.linked) cls += " linked";
            else if (p && p.strong) cls += " cand";
            else if (p && p.rival) cls += " rival";
            else if (p && !S.onlyTheme) cls += " weak";
            else if (b.ck !== sel.ck) cls += " dim";
          }
        }
        const fillC = b.ifAdopt ? COLOR[b.ifAdopt.split(".")[0]].fill : col.fill;
        let g = `<g class="${cls}" data-key="${b.key}"><title>${esc(c.name)}｜${esc(b.label)}</title>` +
          `<path class="body" d="${blockPath(x, rowTop, w, h, b)}" fill="${fillC}" stroke="${col.stroke}"/>`;
        g += `<g class="inner">`;
        const isNew = S.diff && prev && (!pch || !pch.blocks.some(pb => pb.layer === b.layer));
        const maxC = Math.floor((w - 30 - (isNew ? 30 : 0) - (b.power ? 58 : 0)) / 11.2);
        const mvs = evs.filter(e => `${e.company}.${e.segment}:${e.layer}` === b.key);
        const maxCc = S.compact ? Math.floor((w - 30 - (b.power ? 58 : mvs.length * 14) - (isNew ? 30 : 0)) / 11.2) : maxC;
        g += `<text class="lbl" x="${x + 15}" y="${rowTop + (S.compact ? 18 : 15)}">${esc(clip((b.ifAdopt ? "if 取込：" : "") + b.label, maxCc))}</text>`;
        if (isNew) g += `<rect x="${x + w - 40}" y="${rowTop + (S.compact ? 7 : 5)}" width="30" height="13" rx="3" fill="#84a3a5"/><text class="newtag" x="${x + w - 25}" y="${rowTop + (S.compact ? 17 : 15)}" text-anchor="middle">NEW</text>`;
        // 主活動のチップ（コンパクトでは出さない）
        if (!S.compact) DATA.activities.forEach((a, i) => {
          const on = (b.acts || "").includes(a.id);
          const cx = x + 15 + i * 13, cy = rowTop + 23;
          g += `<rect x="${cx}" y="${cy}" width="11" height="11" rx="2" fill="${on ? "#f3ede3" : "none"}" stroke="${on ? "none" : "rgba(243,237,227,.25)"}"/>` +
            `<text class="chip" x="${cx + 5.5}" y="${cy + 8.5}" style="fill:${on ? "#1e1610" : "rgba(243,237,227,.35)"}">${a.id}</text>`;
        });
        // 製造の工程（展開時）
        if (S.mfg && b.layer === "MFG" && (b.mfg || b.serves)) {
          const mine = new Set((b.mfg || "").split(/\s+/)), sv = new Set((b.serves || "").split(/\s+/));
          const cw = (w - 30) / DATA.mfgSteps.length;
          DATA.mfgSteps.forEach((s, i) => {
            const sx = x + 15 + i * cw + (s.stage === "後工程" ? 2 : 0) + (s.stage === "横断" ? 4 : 0), sy = rowTop + (S.compact ? 26 : 42);
            const f = mine.has(s.id) ? "#d3ad8b" : "none";
            const st = sv.has(s.id) ? "#84a3a5" : (mine.has(s.id) ? "none" : "rgba(243,237,227,.2)");
            const sh = S.compact ? 12 : 16;
            g += `<rect x="${sx}" y="${sy}" width="${cw - 3}" height="${sh}" rx="2" fill="${f}" stroke="${st}" stroke-width="${sv.has(s.id) ? 1.6 : 1}"><title>${esc(s.name)}</title></rect>`;
            if (!S.compact) g += `<text class="stepTxt" x="${sx + (cw - 3) / 2}" y="${sy + 27}">${esc(s.name.slice(0, 3))}</text>`;
            if (sv.has(s.id)) g += `<circle cx="${sx + (cw - 3) / 2}" cy="${sy + sh / 2}" r="2.5" fill="#84a3a5"/>`;
          });
        }
        // テーマグループのアイコン
        const gs = S.compact ? [] : [...new Set((b.themes || []).map(t => THEME[t] && THEME[t].group).filter(Boolean))].slice(0, 3);
        gs.forEach((gid, i) => {
          g += `<image href="${ICON(gid)}" x="${x + w - 30 - i * 22}" y="${rowTop + h - 26}" width="20" height="20" style="image-rendering:pixelated"><title>${esc(GROUP[gid].name)}</title></image>`;
        });
        // 六つの動き（この年代の出来事）
        mvs.forEach((e, i) => {
          g += `<text class="badge" x="${S.compact ? x + w - 14 - (mvs.length - i) * 14 - (isNew ? 30 : 0) : x + 15 + i * 16}" y="${S.compact ? rowTop + 18 : rowTop + h - 10}" style="fill:${MOVE_COLOR[e.move]}">${e.dir < 0 ? "−" : ""}${MOVE[e.move].glyph}<title>${e.year} ${esc(e.title)}</title></text>`;
        });
        if (b.ifCost) g += `<text class="badge" x="${x + w - 30 - gs.length * 22}" y="${rowTop + h - 10}" style="fill:${MOVE_COLOR.COST}">▼</text>`;
        if (b.ifRemoved) g += `<text x="${x + w - 12}" y="${rowTop + (S.compact ? h - 4 : h - 30)}" text-anchor="end" style="font-size:11px;font-weight:700;fill:var(--sign)">if 外部化</text>`;
        g += `</g></g>`;
        parts.push(g);
      });
      y += rowH + (S.compact ? 6 : ROWPAD) + (S.compact && ch.blocks.some(b => (b.sells || []).length) ? 10 : 0);   // 下辺の稲妻が次の行に隠れない分
    });
    y += S.compact ? 6 : 6;
  });

  // 接続線
  const lines = [];
  const curve = (a, b2, cls, flow) => {
    const pa = pos[a], pb = pos[b2];
    if (!pa || !pb) return;
    const x1 = pa.x + pa.w + DD, y1 = pa.y + PIN_Y, x2 = pb.x, y2 = pb.y + PIN_Y;
    const dx = Math.max(60, Math.abs(x2 - x1) * .45);
    const c1 = x2 > x1 ? x1 + dx : x1 + 90, c2 = x2 > x1 ? x2 - dx : x2 - 90;
    const color = cls === "real" && flow ? `style="stroke:${FLOW[flow].color}"` : "";
    lines.push(`<path class="lnk ${cls}" ${color} d="M${x1},${y1} C${c1},${y1} ${c2},${y2} ${x2},${y2}"/>`);
  };
  if (S.links && !sel) DATA.links.filter(l => l.decade === S.decade).forEach(l => curve(l.from, l.to, "all"));
  let candLines = 0;
  if (sel) partners.forEach(p => {
    if (!(p.linked || p.strong)) return;
    if (!p.linked && ++candLines > 10) return;   // 候補の線は点数の高い 10 本まで
    const upstream = p.linked ? p.linked.dir === "up" : p.up.length > 0;
    const [a, b2] = upstream ? [p.b.key, sel.key] : [sel.key, p.b.key];
    curve(a, b2, p.linked ? "real" : "cand", p.linked && p.linked.flow);
  });

  const H = Math.max(y + 30, 300);
  const fit = settle(wrap, anchor, pos, W, H);
  const fullW = W + fit.padR, fullH = fit.padT + H + fit.padB, y0 = -fit.padT;
  const band = h => bandParts.join("").replace(/y="0"/g, `y="${y0}"`).replace(/__H__/g, h);
  svg.setAttribute("width", fullW);
  svg.setAttribute("height", fullH);
  svg.setAttribute("viewBox", `0 ${y0} ${fullW} ${fullH}`);
  svg.innerHTML = band(fullH) + parts.join("") + lines.join("");
  // 行ラベルは別の SVG に描き、横にスクロールしても左端に残す（縦は本体と一緒に動く）
  const ls = document.getElementById("cvLabels");
  ls.setAttribute("width", GUT); ls.setAttribute("height", fullH); ls.setAttribute("viewBox", `0 ${y0} ${GUT} ${fullH}`);
  svg.style.marginLeft = -GUT + "px";
  ls.innerHTML = `<rect x="0" y="${y0}" width="${GUT}" height="${fullH}" fill="#1e1610"/><line x1="${GUT - .5}" y1="${y0}" x2="${GUT - .5}" y2="${y0 + fullH}" stroke="#4a3d31"/>` + labelParts.join("");
  // 列見出しは別の SVG に描き、スクロールしても上端に残す（本体の見出し部分に重ねる）
  const hs = document.getElementById("cvHead");
  hs.setAttribute("width", fullW); hs.setAttribute("height", HEADH); hs.setAttribute("viewBox", `0 0 ${fullW} ${HEADH}`);
  hs.style.marginBottom = -HEADH + "px";
  hs.innerHTML = `<rect x="0" y="0" width="${fullW}" height="${HEADH}" fill="#1e1610"/>` + bandParts.join("").replace(/__H__/g, HEADH) + head +
    `<line x1="0" y1="${HEADH - .5}" x2="${fullW}" y2="${HEADH - .5}" stroke="#4a3d31"/>`;

  // 選んでいたブロックが消えた、または消えたまま年代を動かしている間だけ、企業の行を保つ。選択を自分で外したら終わり
  view.hold = !sel && anchor && (want || !view.sel) ? {key: anchor.key, y: anchor.y} : null;
  view.cols = Object.fromEntries(LAYERS.map(l => [l, {x: colX(l), w: colW(l)}]));
  view.pos = pos; view.sel = sel ? sel.key : null; view.padT = fit.padT;
  renderFocus(sel, pos, vis.length);
  renderRight(sel, partners, chains, evs);
  renderEvents(evs);
  markLauncher();
  wrap.scrollTop = fit.top + fit.padT;
  wrap.scrollLeft = fit.left;
}

// ---------- 年代 ----------
function renderDecades() {
  const el = document.getElementById("decades");
  el.innerHTML = DATA.decades.map(d => {
    const n = DATA.events.filter(e => e.decade === d).length;
    return `<button data-d="${d}" class="${d === S.decade ? "on" : ""}" title="転換点 ${n} 件">${d}<span class="dots">${"<i></i>".repeat(Math.min(n, 8))}</span></button>`;
  }).join("");
}
function showDecade() {
  const on = document.querySelector("#decades button.on");
  if (on && MQ.matches) on.scrollIntoView({inline: "center", block: "nearest"});
}
document.getElementById("decades").addEventListener("click", e => {
  const b = e.target.closest("button[data-d]");
  if (!b) return;
  S.decade = b.dataset.d;
  render();
  showDecade();
  if (!document.getElementById("forces").hidden) { if (S.sel) openForces(); else closeForces(); }
});

// ---------- 左パネル ----------
function renderLeft() {
  const present = new Set(byDecade[S.decade].map(ch => ch.company));
  const presentSeg = new Set(byDecade[S.decade].map(chainKey));
  const q = (document.getElementById("coSearch").value || "").trim().toLowerCase();
  const labels = {};
  byDecade[S.decade].forEach(ch => { labels[ch.company] = (labels[ch.company] || "") + " " + ch.blocks.map(b => b.label).join(" "); });
  const hit = c => !q || (c.name + " " + c.id + " " + c.segments.map(s => s.name).join(" ") + (labels[c.id] || "")).toLowerCase().includes(q);
  S.grpClosed = S.grpClosed || {draft: true};
  let h = `<h3>企業（${S.decade}）</h3><div class="bulk"><button data-bulk="all">すべて</button><button data-bulk="none">なし</button><button data-bulk="present">この年代の企業</button><button data-bulk="featured" title="${esc((DATA.featured || []).map(id => COMP[id] && COMP[id].name).join("・"))}">代表的な企業</button></div>`;
  h += `<h3>事業から絞り込んで探す</h3><div class="doms">` + DATA.domains.map(d => {
    const st = domState(d.id);
    return st === null ? "" : `<button class="dom ${st}" data-dom="${d.id}" aria-pressed="${st === "on" ? "true" : st === "off" ? "false" : "mixed"}" title="${esc(d.desc)}"><img src="assets/icons/${d.icon}.png" alt="">${esc(d.name)}</button>`;
  }).join("") + `</div>`;
  TYPE_ORDER.forEach(type => {
    const cs = DATA.companies.filter(c => c.type === type && c.status !== "draft" && hit(c));
    if (!cs.length) return;
    const closed = !q && S.grpClosed[type];
    const nOn = cs.filter(c => !S.off[c.id]).length;
    h += `<h3 class="grp" data-grp="${esc(type)}">${closed ? "▶" : "▼"} ${esc(type)} <span class="cnt">${nOn}/${cs.length}</span></h3>`;
    if (closed) return;
    cs.forEach(c => {
      const on = !S.off[c.id], open = !!S.open[c.id];
      h += `<div class="co ${present.has(c.id) ? "" : "absent"}"><div class="co-row">` +
        `<button class="caret" data-open="${c.id}" title="事業を開く・閉じる">${open ? "▼" : "▶"}</button>` +
        `<label><input type="checkbox" data-co="${c.id}" ${on ? "checked" : ""}><span class="sw" style="background:${COLOR[c.id].sw}"></span><span class="nm">${esc(c.name)}</span></label></div>`;
      if (open) {
        h += `<div class="segs">` + c.segments.map(sg => {
          const k = `${c.id}.${sg.id}`;
          return `<label class="${presentSeg.has(k) ? "" : "absent"}"><input type="checkbox" data-seg="${k}" ${S.segOff[k] ? "" : "checked"} ${on ? "" : "disabled"}>${esc(sg.name)}</label>`;
        }).join("") + `</div>`;
      }
      h += `</div>`;
    });
  });
  const drafts = DATA.companies.filter(c => c.status === "draft" && hit(c));
  if (drafts.length) {
    const closed = !q && S.grpClosed.draft;
    h += `<h3 class="grp" data-grp="draft" title="まだブロックを起こしていない企業（manual/データ収集手順.md）">${closed ? "▶" : "▼"} 下書き（未作成） <span class="cnt">${drafts.length}</span></h3>`;
    if (!closed) h += `<div class="drafts">` + drafts.map(c => `<div>${esc(c.name)}<span class="sub">　${esc(c.type)}</span></div>`).join("") + `</div>`;
  }
  if (q && !h.includes('class="co')) h += `<div class="hint">「${esc(q)}」に当たる企業はありません。</div>`;
  document.getElementById("left").innerHTML = h;
}
// ---------- 事業から絞り込んで探す：押した種類の事業だけを ON にする（ほかは OFF）。関心のある事業の入口で、そこからブロックを押して取引先を辿る ----------
// 絞り込みの実体は企業・事業のチェックボックス。S.entry は、どの種類を入口にしているかだけを覚える
const SEGS = DATA.companies.filter(c => c.status !== "draft").flatMap(c => c.segments.map(s => ({cid: c.id, key: `${c.id}.${s.id}`, domains: s.domains || []})));
const segOn = s => !S.off[s.cid] && !S.segOff[s.key];
function domState(id) {
  const m = SEGS.filter(s => s.domains.includes(id)), n = m.filter(segOn).length;
  if (!m.length) return null;
  if (S.entry) return S.entry === id ? "on" : "off";
  return n === m.length ? "on" : n ? "part" : "off";
}
function enterDomain(id) {
  if (!S.entry) S.before = {off: S.off, segOff: S.segOff};   // 「絞り込みを解除」で戻す先
  S.off = {}; S.segOff = {};
  DATA.companies.forEach(c => {
    const ss = SEGS.filter(s => s.cid === c.id);
    if (!ss.some(s => s.domains.includes(id))) S.off[c.id] = true;   // 企業ごと OFF のときは、事業のチェックは触らない
    else ss.forEach(s => { if (!s.domains.includes(id)) S.segOff[s.key] = true; });
  });
  S.entry = id; S.sel = null; S.focus = false;
  closeForces();
  render(true);
  document.getElementById("wrap").scrollTo(0, 0);
}
function renderEntry() {
  const el = document.getElementById("entryBar"), d = S.entry && DATA.domains.find(x => x.id === S.entry);
  el.hidden = !d;
  if (d) el.innerHTML = `「${esc(d.name)}」に絞り込み中<button id="entryOff">絞り込みを解除</button>`;
}
document.getElementById("entryBar").addEventListener("click", e => {
  if (!e.target.closest("#entryOff")) return;
  const b = S.before || {off: {}, segOff: {}};
  S.off = b.off; S.segOff = b.segOff; S.entry = S.before = null;
  render();
});
// 表示に加わった相手が画面の外にあるとき、押したブロックを画面に残したまま、相手の行がいちばん多く見える位置まで動かす（動きは最小にする）
function showTogether(key, others) {
  const wrap = document.getElementById("wrap"), me = view.pos[key];
  if (!me || S.sel !== key) return;
  const M = 10, H = wrap.clientHeight - HEADH, now = wrap.scrollTop - view.padT + HEADH;   // now：見えている範囲の上端（描画座標）
  const rows = others.map(k => view.pos[k]).filter(Boolean);
  const fits = (q, t) => q.y - M >= t && q.y + q.h + M <= t + H;
  const tops = [now, ...[me, ...rows].flatMap(q => [q.y - M, q.y + q.h + M - H])].filter(t => fits(me, t));
  const count = t => rows.filter(q => fits(q, t)).length;
  const best = tops.sort((a, b) => count(b) - count(a) || Math.abs(a - now) - Math.abs(b - now))[0];
  if (best != null && Math.abs(best - now) > 1) wrap.scrollTo({top: best + view.padT - HEADH, behavior: "smooth"});
}
document.getElementById("coSearch").addEventListener("input", () => renderLeft());
document.getElementById("left").addEventListener("click", e => {
  const o = e.target.closest("[data-open]");
  if (o) { S.open[o.dataset.open] = !S.open[o.dataset.open]; render(); return; }
  const gp = e.target.closest("[data-grp]");
  if (gp) { S.grpClosed[gp.dataset.grp] = !S.grpClosed[gp.dataset.grp]; persist(); renderLeft(); return; }
  const dm = e.target.closest("[data-dom]");
  if (dm) { enterDomain(dm.dataset.dom); return; }
  const bk = e.target.closest("[data-bulk]");
  if (bk) {
    S.entry = S.before = null; S.segOff = {};   // 事業からの絞り込みを終え、外したチェックも戻す
    if (bk.dataset.bulk === "none") S.sel = null;
    const present = new Set(byDecade[S.decade].map(ch => ch.company));
    DATA.companies.forEach(c => {
      if (bk.dataset.bulk === "all") delete S.off[c.id];
      else if (bk.dataset.bulk === "none") S.off[c.id] = true;
      else if (bk.dataset.bulk === "featured") { if ((DATA.featured || []).includes(c.id)) delete S.off[c.id]; else S.off[c.id] = true; }
      else if (present.has(c.id)) delete S.off[c.id]; else S.off[c.id] = true;
    });
    render();
  }
});
document.getElementById("left").addEventListener("change", e => {
  const t = e.target;
  if (t.dataset.co) { if (t.checked) delete S.off[t.dataset.co]; else S.off[t.dataset.co] = true; }
  if (t.dataset.seg) { if (t.checked) delete S.segOff[t.dataset.seg]; else S.segOff[t.dataset.seg] = true; }
  // 選んでいるブロックの企業・事業のチェックを外したら、選択も外す（外したのに行が残らないように）
  if (!t.checked && S.sel && (S.sel.startsWith(t.dataset.co + ".") || S.sel.startsWith(t.dataset.seg + ":"))) S.sel = null;
  render();
});

// ---------- 右パネル ----------
function flowTags(list, ifList) {
  const n = list.length - (ifList ? ifList.length : 0);
  return list.map((f, i) => `<span class="flowtag ${i >= n ? "if" : ""}">${flowSwatch(f)}${esc(FLOW[f].name)}${i === 0 ? "" : (i >= n ? "（if）" : "")}</span>`).join("");
}
function blockName(b) { return `${COMP[b.company].name}｜${b.label}`; }

function renderRight(sel, partners, chains, evs) {
  const el = document.getElementById("right");
  document.body.classList.toggle("has-sel", !!sel);
  if (!sel) { el.innerHTML = MQ.matches ? "" : legendHTML(); return; }
  const c = COMP[sel.company], sg = c.segments.find(s => s.id === sel.segment);
  let h = `<button class="pclose" data-desel="1" aria-label="選択を外す">×</button><h2>${esc(sel.label)}</h2><button class="forceslink" data-forces="1">5つの力で見る ›</button><div class="sub">${esc(c.name)}｜${esc(sg.name)}｜${S.decade}｜${esc(LAYER[sel.layer].name)}</div>`;
  if (sel.ifAdopt) h += `<div class="note">if：${esc(blockName(Object.assign({company: sel.ifAdopt.split(".")[0]}, findRawBlock(S.decade, sel.ifAdopt))))} を取り込んだ仮説のブロック</div>`;
  if (sel.note) h += `<div class="note">${esc(sel.note)}</div>`;
  h += `<div class="kv">${sel.kind ? `<b>製品の種別</b><span>${sel.kind.map(k => esc(KIND[k])).join("・")}</span>` : ""}<b>主活動</b><span>${(sel.acts || "").split("").map(a => esc(ACT[a].name)).join("・") || "—"}</span>` +
    `<b>入力</b><span>${flowTags(sel.in, sel.ifIn)}${sel.power ? flowTags(["pw"]) : ""}</span><b>出力</b><span>${flowTags(sel.out, sel.ifOut)}${(sel.sells || []).length ? flowTags(["pw"]) : ""}</span>` +
    `<b>付加価値</b><span>${"■".repeat(sel.va)}${"□".repeat(5 - sel.va)}${sel.ifVa ? "（if " + (sel.ifVa > 0 ? "+" : "") + sel.ifVa + "）" : ""}</span>`;
  if (sel.mfg) h += `<b>自社工程</b><span>${sel.mfg.split(/\s+/).map(s => esc(stepName(s))).join("・")}</span>`;
  if (sel.serves) h += `<b>供給工程</b><span>${sel.serves.split(/\s+/).map(s => esc(stepName(s))).join("・")}</span>`;
  h += `</div>`;
  if ((sel.themes || []).length) {
    h += `<h4>要素技術（semi-tech の大テーマ）</h4><div class="themes">` + sel.themes.map(t => {
      const th = THEME[t];
      return `<div class="theme"><img src="${ICON(th.group)}" alt="">${esc(t)} ${esc(th.name)}</div>`;
    }).join("") + (sel.buys || []).map(t => `<div class="theme"><img src="${ICON(THEME[t].group)}" alt="">${THEME[t].part ? "" : esc(t) + " "}${esc(THEME[t].name)}<span class="sub">（買って使う）</span></div>`).join("") + `</div>`;
  }
  const mine = evs.filter(e => e.company === sel.company && e.segment === sel.segment);
  if (mine.length) {
    h += `<h4>この年代の動き（${esc(sg.name)}）</h4><ul class="evlist">` + mine.map(e =>
      `<li><span class="mv" style="color:${MOVE_COLOR[e.move]}">${e.dir < 0 ? "−" : ""}${MOVE[e.move].glyph}</span>${e.year} ${esc(e.title)}${!e.source ? "" : /^https?:/.test(e.source) ? ` <a class="sub" href="${esc(e.source)}" target="_blank" rel="noopener">出典</a>` : `<span class="sub">（${esc(e.source)}）</span>`}</li>`).join("") + `</ul><section class="tri-box" hidden></section>`;
  }
  // 相手
  const occupied = new Set(chains.find(ch => ch.ck === sel.ck).blocks.map(b => b.layer));
  // 選んだブロックから見た向き：up＝相手がサプライヤ、down＝相手がカスタマー
  const linksOf = (p, dir) => !p.linked ? [] : DATA.links.filter(l => l.decade === S.decade && (dir === "up" ? l.from === p.b.key && l.to === sel.key : l.from === sel.key && l.to === p.b.key));
  const flowsOf = (p, dir) => p.linked ? linksOf(p, dir).map(l => l.flow) : p[dir];
  const li = (p, kind, dir) => {
    const b = p.b, hidden = !view.pos[b.key];
    const why = [];
    if (dir) why.push([...new Set(flowsOf(p, dir))].map(f => FLOW[f].name).join("・"));
    linksOf(p, dir).forEach(l => { if (l.note) why.push(l.note); });
    if (p.shared.length) why.push(themeText(p.shared));
    else if (p.sharedG.length) why.push("グループ " + p.sharedG.map(g => GROUP[g].name).join("・"));
    if (p.serves.length) why.push("工程 " + p.serves.map(stepName).join("・"));
    const canAdopt = !p.linked || true;
    const adopt = canAdopt && !occupied.has(b.layer) && !b.ifAdopt ? `<button data-adopt="${b.key}" title="このブロックを自社に取り込んだら（if）">取り込む</button>` : "";
    const color = kind === "linked" ? "var(--a)" : kind === "cand" ? "var(--sign)" : kind === "rival" ? "var(--gapc)" : "var(--teal)";
    return `<li data-go="${b.key}"><span class="dot" style="background:${color}"></span><div><div class="who">${esc(COMP[b.company].name)}<span class="sub">｜${esc(b.label)}</span>${hidden ? ' <span class="hid">（非表示）</span>' : ""}</div><div class="why">${esc(why.join("　"))}</div></div>${adopt}</li>`;
  };
  // サプライヤとカスタマーの群に分けて並べる（両方になりうる候補は、両方の群に入れる）
  const roles = (list, kind) => [["up", "← サプライヤ", "このブロックの供給元"], ["down", "→ カスタマー", "このブロックの供給先"]].map(([dir, name, desc]) => {
    const g = list.filter(p => flowsOf(p, dir).length);
    return g.length ? `<h5 class="role">${name}（${g.length}）<span>${desc}</span></h5><ul class="plist">${foldList(g.map(p => li(p, kind, dir)), 8)}</ul>` : "";
  }).join("");
  const L = partners.filter(p => p.linked), C = partners.filter(p => !p.linked && p.strong),
    Rv = partners.filter(p => p.rival), Wk = partners.filter(p => !p.linked && !p.strong && !p.rival);
  h += `<h4>接続済み（${L.length}）</h4>` + (L.length ? roles(L, "linked") : `<div class="hint">この年代の接続データはありません。</div>`);
  h += ownUseNote(sel);
  h += `<h4>未接続の有力候補（${C.length}）</h4><div class="hint">形が合い、大テーマか工程も重なる相手（線は上位10件）。</div>` + roles(C, "cand");
  if (Rv.length) h += `<h4>同じ形の競合（${Rv.length}）</h4><div class="hint">同じ階層で、入れるもの・出すものと、製品の種別（または大テーマ）が同じ相手。</div><ul class="plist">${Rv.slice(0, 10).map(p => li(p, "rival")).join("")}</ul>`;
  if (!S.onlyTheme && Wk.length) h += `<h4>形だけ合う相手（${Wk.length}）</h4>${roles(Wk, "weak")}`;
  // if レバー
  const f = ifOf(S.decade, sel.ck) || {};
  const on = (k) => f[k] && f[k][sel.layer];
  const opts = DATA.flows.map(fl => `<option value="${fl.id}">${esc(fl.name)}</option>`).join("");
  h += `<div class="ifsec"><h4>if：もしこの事業がこう動いたら</h4><div class="levers">` +
    `<button data-if="rm" class="${on("rm") ? "on" : ""}">↗ 外に切り出す</button>` +
    `<button data-if="cost" class="${on("cost") ? "on" : ""}">▼ コストを下げる</button>` +
    `<button data-if="va+">▲ 付加価値を上げる</button>` +
    `<button data-if="va-">△ 付加価値を下げる</button>` +
    `<div class="row2"><select id="ifInSel">${opts}</select><button data-if="in">← 入力を増やす</button></div>` +
    `<div class="row2"><select id="ifOutSel">${sel.own_use ? opts.replace(`value="${ownFlow(sel)}"`, `value="${ownFlow(sel)}" selected`) : opts}</select><button data-if="out">→ 出力を増やす</button></div>` +
    `<div class="row2"><button data-if="clear" style="flex:1">この事業の if を消す</button></div></div>` +
    `<div class="hint" style="margin-top:6px">内に取り込む（↙）は、上の候補の「取り込む」から。if は破線で重ねて描き、このブラウザにだけ年代ごとに保存します。</div></div>`;
  el.innerHTML = h;
  if (mine.length) showTri(el.querySelector(".tri-box"), mine);
}

function legendHTML() {
  let h = `<h2>見方</h2><div class="hint">ブロックを押すと、かみ合う相手が光ります。左の一覧で企業と事業を ON/OFF、上で年代を切り替えます。押したブロックの接続先と候補は、左で OFF にしていても、選んでいる間は表示します。</div><div class="hint"><a href="guide/">はじめての方へ：半導体業界の歴史と広がりの巡り方</a></div>`;
  h += `<h4>ブロック</h4><div class="hint">1 行 = 1 企業の 1 事業（IR セグメント）。列 = 5 階層。高さ = 付加価値の大きさ。小さな文字は自社で持つ主活動：` +
    DATA.activities.map(a => `<b>${a.id}</b> ${esc(a.name)}`).join("、") + `。右下のアイコンは要素技術のグループ。</div>`;
  h += `<h4>凸凹の形 = やりとりされるもの</h4><div class="legend">` +
    DATA.flows.concat(POWER_PORT).map(f => `<div class="lg">${flowSwatch(f.id, 20)}<span><b>${esc(f.name)}</b>　<span class="sub">${esc(f.desc)}</span></span></div>`).join("") +
    `<div class="hint">左端の凹 = 主な入力、右端の凸 = 主な出力。上辺の凹・下辺の凸は副次の入力・出力。同じ事業の隣り合うブロックは凸凹がかみ合います（社内の接続）。</div></div>`;
  h += `<h4>六つの動き</h4><div class="legend">` +
    DATA.moves.map(m => `<div class="lg"><span class="mv" style="color:${MOVE_COLOR[m.id]}">${m.glyph}</span>${esc(m.name)}</div>`).join("") +
    `<div class="hint">「−」付きは逆向き（撤退・低下）。下の帯は、この年代の転換点です。見出しの「産業の転換点」を押すと、全年代を縦に並べたランチャーが開きます。</div></div>`;
  h += `<h4>光り方</h4><div class="legend">` +
    `<div class="lg"><span class="glowkey" style="box-shadow:0 0 6px 2px var(--accent);border:2px solid var(--accent)"></span>選んだブロック</div>` +
    `<div class="lg"><span class="glowkey" style="box-shadow:0 0 6px 2px var(--a);border:2px solid var(--a)"></span>接続済み（データにある取引）</div>` +
    `<div class="lg"><span class="glowkey" style="box-shadow:0 0 6px 2px var(--sign);border:2px dashed var(--sign)"></span>未接続の有力候補（形＋テーマ/工程）</div>` +
    `<div class="lg"><span class="glowkey" style="border:1.5px dotted var(--gapc)"></span>同じ形の競合（同じ階層・同じ入出力）</div>` +
    `<div class="lg"><span class="glowkey" style="border:1.5px dotted var(--teal)"></span>形だけ合う相手</div></div>`;
  h += `<h4>製造を工程まで展開</h4><div class="hint">製造の列が広がり、前工程・後工程・横断の 11 工程が並びます。塗り = 自社で行う工程、青緑の枠と点 = 装置・材料で供給する工程。</div>`;
  h += `<div class="legend-copy">© 2026 福田徹 · <a href="https://creativecommons.org/licenses/by-nc/4.0/deed.ja" target="_blank" rel="license noopener noreferrer">CC BY-NC 4.0</a><div class="hint">オリジナルの解説・図表・データに適用（第三者の権利を除く）。企業名・製品名は各社の商標です。</div></div>`;
  h += `<div class="notice hint">${NOTICE_HTML}<p><a href="novelize/">事例を読む</a>　<a href="data/">研究・分析用データ</a></p></div>`;
  return h;
}

document.getElementById("right").addEventListener("click", e => {
  if (toggleMore(e)) return;
  if (e.target.closest("[data-desel]")) { S.sel = null; render(); return; }
  if (e.target.closest("[data-forces]")) { openForces(); return; }
  const go = e.target.closest("[data-go]");
  const ad = e.target.closest("[data-adopt]");
  const iv = e.target.closest("[data-if]");
  if (ad) {
    const sel = S.sel, ck = sel.split(":")[0], src = ad.dataset.adopt, layer = src.split(":")[1];
    ifMut(ck).adopt[layer] = src;
    render();
    return;
  }
  if (iv) {
    const [ck, layer] = S.sel.split(":");
    const m = ifMut(ck), k = iv.dataset.if;
    const toggle = (o) => { if (o[layer]) delete o[layer]; else o[layer] = 1; };
    if (k === "rm") toggle(m.rm);
    else if (k === "cost") toggle(m.cost);
    else if (k === "va+" || k === "va-") { m.va[layer] = (m.va[layer] || 0) + (k === "va+" ? 1 : -1); if (!m.va[layer]) delete m.va[layer]; }
    else if (k === "in" || k === "out") {
      const f = document.getElementById(k === "in" ? "ifInSel" : "ifOutSel").value;
      const o = k === "in" ? m.addIn : m.addOut;
      o[layer] = (o[layer] || []).concat(f).slice(-4);
    }
    else if (k === "clear") {
      delete S.ifs[S.decade][ck];
      const blk = byDecade[S.decade].find(c => chainKey(c) === ck);
      if (!blk || !blk.blocks.some(b => b.layer === layer)) S.sel = null;
    }
    render();
    return;
  }
  if (go && !e.target.closest("button")) {
    const key = go.dataset.go;
    S.sel = key; focusFresh = true;
    render(true);
    scrollToKey(key);
    if (!document.getElementById("forces").hidden) { openForces(); document.getElementById("forces").scrollTop = 0; }
  }
});

// 転換点そのものを識別し、同じブロックの異なる出来事も区別する。
const novelizeInfo = e => NOVELIZE_MAP[JSON.stringify([e.company, e.year, e.segment, e.layer, e.title])] || null;
// URLには転換点IDを一つだけ記録。通常のブロック選択では古いIDを消す。
function setEventURL(ref) {
  const url = new URL(location.href);
  if (ref) url.searchParams.set("event", ref);
  else if (url.searchParams.has("event")) url.searchParams.delete("event");
  else return;
  if (url.href !== location.href) {
    try { history.replaceState(history.state, "", url); } catch (e) { /* ローカル閲覧等でURL更新不可でも描画する */ }
  }
}
// ---------- 下の帯：転換点 ----------
function renderEvents(evs) {
  const el = document.getElementById("events");
  const list = evs.slice().sort((a, b) => a.year - b.year);
  el.innerHTML = `<button class="lab" data-launch="1" title="全年代の転換点を縦に並べて開く" aria-haspopup="dialog">産業の転換点 <span class="d">${S.decade}</span> ⧉</button>` + (list.length ? list.map(e =>
    `<span class="ev" data-ev="${EVENTS.findIndex(x => x.e === e)}" title="${esc(e.note || e.title)}"><span class="y">${e.year}</span><span class="mv" style="color:${MOVE_COLOR[e.move]}">${e.dir < 0 ? "−" : ""}${MOVE[e.move].glyph}</span> ${esc(COMP[e.company].name)}：${esc(e.title)}</span>`).join("")
    : `<span class="hint">この年代の転換点はまだ入っていません。</span>`);
}
document.getElementById("events").addEventListener("click", e => {
  if (e.target.closest("[data-launch]")) { toggleLauncher(); return; }
  const ev = e.target.closest("[data-ev]");
  if (ev) jumpToEvent(+ev.dataset.ev);
});

// 転換点へ移る：年代を切り替え、企業を表示に戻し、ブロックを選ぶ。
// 5つの力を見ている間は、背後の描画面を移したうえで、移った先のブロックの5つの力へ切り替える（閉じるとそのブロックの位置にいる）。
// 切り出し・撤退でその年代にブロックが残っていないときは、同じ事業の近い階層のブロックを選ぶ
let novelizeSelection = null;
function jumpTo(decade, key, info = null) {
  const [ck, layer] = key.split(":");
  const inForces = !document.getElementById("forces").hidden;
  closeSheets();
  S.decade = decade;
  const ch = effChains(decade).find(c => c.ck === ck);
  const dist = b => Math.abs(LAYERS.indexOf(b.layer) - LAYERS.indexOf(layer));
  const hit = ch && ch.blocks.slice().sort((a, b) => dist(a) - dist(b))[0];
  S.sel = hit ? hit.key : null; focusFresh = true;
  novelizeSelection = hit && info ? {decade, key: hit.key, ...info} : null;
  render(true);
  showDecade();
  if (hit) scrollToKey(hit.key);
  if (!inForces) return;
  if (hit) { openForces(); document.getElementById("forces").scrollTop = 0; } else closeForces();
}

// ---------- 転換点ランチャー（全年代を縦に並べた独立のポップアップ） ----------
const EVENTS = DATA.events.map(e => ({e, key: `${e.company}.${e.segment}:${e.layer}`, info: novelizeInfo(e)})).sort((a, b) => a.e.year - b.e.year);
let launched = null;   // 最後に押した項目 {i, decade, sel}
const launcher = document.getElementById("launcher");
function buildLauncher() {
  document.getElementById("launcherList").innerHTML = DATA.decades.map(d => {
    const items = EVENTS.map((x, i) => ({...x, i})).filter(x => x.e.decade === d);
    return items.length ? `<h4 data-ldec="${d}">${d}<span>${items.length} 件</span></h4>` + items.map(({e, i}) =>
      `<button class="lev" data-li="${i}" title="${esc(e.note || e.title)}"><span class="y">${e.year}</span><span class="mv" style="color:${MOVE_COLOR[e.move]}">${e.dir < 0 ? "−" : ""}${MOVE[e.move].glyph}</span><span class="tx"><b>${esc(COMP[e.company].name)}</b>${esc(e.title)}</span></button>`).join("") : "";
  }).join("");
  document.getElementById("launcherCount").textContent = `全 ${EVENTS.length} 件`;
  loadTri().then(j => { if (j) launcher.querySelectorAll(".lev").forEach(b => b.classList.toggle("has-tri", triList(j, +b.dataset.li).length > 0)); });
}
function markLauncher() {
  if (launcher.hidden) return;
  const on = launched && launched.decade === S.decade && launched.sel === S.sel ? launched.i : -1;
  launcher.querySelectorAll(".lev").forEach(b => b.classList.toggle("on", +b.dataset.li === on));
  launcher.querySelectorAll("h4").forEach(h => h.classList.toggle("on", h.dataset.ldec === S.decade));
}
function toggleLauncher() {
  launcher.hidden = !launcher.hidden;
  if (launcher.hidden) return;
  const list = document.getElementById("launcherList");
  if (!list.firstChild) buildLauncher();
  markLauncher();
  const h = list.querySelector(`[data-ldec="${S.decade}"]`);   // いまの年代から読み始める
  const first = h && h.nextElementSibling;
  if (first) list.scrollTop = first.offsetTop - h.offsetHeight;
  clampLauncher();
}
// 画面の外へ出ないように収める（動かしていないときは CSS の既定位置のまま）
function clampLauncher() {
  if (launcher.hidden || !launcher.style.left) return;
  const r = launcher.getBoundingClientRect();
  launcher.style.left = Math.max(0, Math.min(innerWidth - r.width, r.left)) + "px";
  launcher.style.top = Math.max(0, Math.min(innerHeight - r.height, r.top)) + "px";
}
document.getElementById("launcherClose").addEventListener("click", () => { launcher.hidden = true; });
document.getElementById("launcherList").addEventListener("click", e => {
  const b = e.target.closest("[data-li]");
  if (!b) return;
  jumpToEvent(+b.dataset.li);
});
function jumpToEvent(i) {
  const x = EVENTS[i];
  if (!x) return;
  jumpTo(x.e.decade, x.key, x.info);
  launched = {i, decade: S.decade, sel: S.sel};
  markLauncher();
}

// ---------- 技術創出事例分析（https://github.com/TOFU77/semi-innov-triangle）の図 ----------
// 右パネルの説明の下に、選んだ事業のこの年代の転換点につながる開発事例を出す。
// 対応表も図も先方の JSON が持ち、読めないとき・対応が無いときは何も出さない。
const TRI_URL = "https://tofu77.github.io/semi-innov-triangle/embed/valuechain.json";
let triData = null;
function loadTri() {
  if (!triData) triData = fetch(TRI_URL).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(j => { if (j.schema !== 1) throw new Error("schema"); return j; });
  return triData.catch(() => { triData = null; return null; });
}
const triList = (j, i) => (j.links[EVENTS[i]?.info?.ref] || []).filter(x => j.cases[x.id]);
async function showTri(box, evs) {
  const now = novelizeSelection?.ref, j = await loadTri();
  if (!j || !box.isConnected) return;   // 待つ間に別のブロックへ移っていたら捨てる
  // 押した転換点の事例を先に、その開発そのものを扱う事例を関連より先に。同じ事例は一度だけ
  const all = evs.flatMap(e => { const i = EVENTS.findIndex(x => x.e === e), ref = EVENTS[i].info?.ref; return triList(j, i).map(x => ({...x, e, ref})); });
  const rank = x => (x.ref === now ? 0 : 2) + (x.relation === "primary" ? 0 : 1);
  const list = all.sort((a, b) => rank(a) - rank(b)).filter((x, n, a) => a.findIndex(y => y.id === x.id) === n);
  if (!list.length) return;
  let n = 0;
  const draw = () => {
    const x = list[n], c = j.cases[x.id], q = `?case=${encodeURIComponent(x.ref)}`, head = x.relation === "primary" ? "技術創出事例分析" : "関連する開発";
    box.setAttribute("aria-label", head);
    box.innerHTML = `<div class="tri-h"><h4>${head}</h4>${list.length > 1 ? `<button data-go="-1" aria-label="前の図">‹</button><span aria-live="polite">${n + 1} / ${list.length}</span><button data-go="1" aria-label="次の図">›</button>` : ""}<button class="tri-x" aria-label="閉じる">×</button></div>
      <button class="tri-open" aria-label="${esc(c.title)}の図を大きく見る">${c.svg}<span>${esc(c.title)}</span><i>図を開く</i></button>
      <div class="tri-b"><div class="sub">${x.e.year} ${esc(x.e.title)}</div>${c.svg}<b>${esc(c.title)}</b><div class="sub">${esc(c.org)}<br>${esc(c.period)}</div><p>${esc(c.summary)}</p>
      <div class="tri-l"><a href="${esc(j.site)}${x.id}/${q}" target="_blank" rel="noopener">解説を読む</a><a href="${esc(j.site)}${q}&amp;focus=${x.id}" target="_blank" rel="noopener">全事例を比較</a></div></div>`;
    box.querySelectorAll("[data-go]").forEach(b => b.onclick = () => {
      const d = +b.dataset.go;
      n = (n + d + list.length) % list.length; draw();
      box.querySelector(`[data-go="${d}"]`).focus({preventScroll: true});
    });
    // 幅の狭いスマホの右パネルでは小さな見出しだけを置き、押すと手前に大きく開く
    box.querySelector(".tri-open").onclick = () => { box.classList.add("open"); box.querySelector(".tri-x").focus(); };
    box.querySelector(".tri-x").onclick = () => { box.classList.remove("open"); box.querySelector(".tri-open").focus(); };
  };
  draw();
  box.hidden = false;
}
(() => {   // 見出しをつかんで動かす
  const head = document.getElementById("launcherHead");
  let d = null;
  head.addEventListener("pointerdown", e => {
    if (e.target.closest("button,a")) return;
    const r = launcher.getBoundingClientRect();
    d = {x: e.clientX - r.left, y: e.clientY - r.top};
    head.setPointerCapture(e.pointerId);
  });
  head.addEventListener("pointermove", e => {
    if (!d) return;
    launcher.style.left = (e.clientX - d.x) + "px"; launcher.style.top = (e.clientY - d.y) + "px";
    launcher.style.right = launcher.style.bottom = "auto";
    clampLauncher();
  });
  ["pointerup", "pointercancel"].forEach(t => head.addEventListener(t, () => { d = null; }));
  window.addEventListener("resize", clampLauncher);
})();

// ブロックが描画面の見えている範囲（列見出しと行ラベルを除く）に収まっているか
function inView(key) {
  const g = svg.querySelector(`[data-key="${CSS.escape(key)}"]`);
  if (!g) return true;
  const wrap = document.getElementById("wrap"), r = (g.querySelector(".body") || g).getBoundingClientRect(), w = wrap.getBoundingClientRect();
  return r.top >= w.top + HEADH && r.bottom <= w.bottom && r.left >= w.left + GUT - 1 && r.left < w.left + wrap.clientWidth;
}
function scrollToKey(key) {
  const g = svg.querySelector(`[data-key="${CSS.escape(key)}"]`);
  if (!g) return;
  const wrap = document.getElementById("wrap");
  const r = (g.querySelector(".body") || g).getBoundingClientRect(), wr = wrap.getBoundingClientRect();
  // 見えている範囲：上は列見出し、左は行ラベル、スマホで開いているランチャーの下を除く
  const top = wr.top + HEADH, left = wr.left + GUT;
  const bottom = MQ.matches && !launcher.hidden ? Math.min(wr.bottom, launcher.getBoundingClientRect().top) : wr.bottom;
  const right = wr.left + wrap.clientWidth;
  // 横は、はみ出しているときだけ動かす
  const dx = r.left < left || r.width > right - left ? r.left - left - 8 : r.right > right ? r.right - right + 16 : 0;
  wrap.scrollTo({top: wrap.scrollTop + r.top + r.height / 2 - (top + bottom) / 2, left: wrap.scrollLeft + dx, behavior: "smooth"});
}

// ---------- 描画面の操作 ----------
// マウスで空白を掴んで移動する。タッチはブラウザ標準のスクロールに任せる。
{
  const wrap = document.getElementById("wrap");
  let pan = null, suppressClick = false;
  const finish = () => {
    if (!pan) return;
    const id = pan.id;
    pan = null;
    wrap.classList.remove("panning");
    if (wrap.hasPointerCapture(id)) wrap.releasePointerCapture(id);
  };
  wrap.addEventListener("pointerdown", e => {
    if (pan) return;
    suppressClick = false;
    if (e.pointerType !== "mouse" || e.button !== 0 || !e.isPrimary) return;
    // ブロック・前年代の影・操作ボタン・行ラベルでは開始しない。
    if (!svg.contains(e.target) || e.target.closest(".blk, .ghost")) return;
    const r = wrap.getBoundingClientRect();
    if (e.clientY < r.top + HEADH || e.clientX < r.left + GUT) return;
    pan = {id: e.pointerId, x: e.clientX, y: e.clientY,
      left: wrap.scrollLeft, top: wrap.scrollTop, moved: false};
  });
  window.addEventListener("pointermove", e => {
    if (!pan || e.pointerId !== pan.id) return;
    if (!(e.buttons & 1)) { finish(); return; }
    const dx = e.clientX - pan.x, dy = e.clientY - pan.y;
    if (!pan.moved) {
      if (Math.hypot(dx, dy) < 5) return; // 空白の通常クリックと区別する
      pan.moved = suppressClick = true;
      wrap.setPointerCapture(e.pointerId);
      wrap.classList.add("panning");
    }
    e.preventDefault();
    wrap.scrollLeft = pan.left - dx;
    wrap.scrollTop = pan.top - dy;
  });
  ["pointerup", "pointercancel", "lostpointercapture"].forEach(type =>
    window.addEventListener(type, e => { if (pan && e.pointerId === pan.id) finish(); }));
  window.addEventListener("blur", finish);
  // ドラッグ後に出る click で、選択やハイライトを解除しない。
  wrap.addEventListener("click", e => {
    if (!suppressClick) return;
    suppressClick = false;
    e.preventDefault();
    e.stopPropagation();
  }, true);
}
svg.addEventListener("click", e => {
  const g = e.target.closest(".blk");
  S.sel = g ? (S.sel === g.dataset.key ? null : g.dataset.key) : null;
  focusFresh = true;
  render();
});
document.addEventListener("keydown", e => {
  if (e.key !== "Escape") return;
  const tri = document.querySelector(".tri-box.open .tri-x");
  if (tri) { tri.click(); return; }
  if (!document.getElementById("forces").hidden) { closeForces(); return; }
  if (!launcher.hidden) { launcher.hidden = true; return; }
  if (S.focus) S.focus = false; else S.sel = null;   // 1 回目で絞り込みを解き、2 回目で選択を外す
  render();
});

// ---------- 絞り込みボタン ----------
// 選んだブロックの右上に出し、3 秒で薄くする（消さない：マウスを載せると戻る）。
// 絞り込み中は描画面の上に帯を出し、いつでも「すべて表示」に戻せる。
let focusFresh = false;
function renderFocus(sel, pos, nRows) {
  const btn = document.getElementById("focusBtn"), bar = document.getElementById("focusBar"), grp = document.getElementById("focusGroup");
  const novel = document.getElementById("focusNovelize");
  if (!sel || !pos[sel.key]) { novelizeSelection = null; setEventURL(null); novel.hidden = true; grp.hidden = true; bar.hidden = true; return; }
  if (!novelizeSelection || novelizeSelection.decade !== S.decade || novelizeSelection.key !== sel.key) novelizeSelection = null;
  setEventURL(novelizeSelection?.ref);
  novel.hidden = !novelizeSelection;
  if (novelizeSelection) novel.href = "novelize/" + encodeURIComponent(novelizeSelection.chapter) + "/?event=" + encodeURIComponent(novelizeSelection.ref);
  const p = pos[sel.key];
  grp.hidden = false;
  grp.style.left = (p.x + p.w + 16) + "px";
  grp.style.top = Math.max(2, p.y - 26) + view.padT + "px";
  btn.textContent = S.focus ? "すべて表示に戻す" : "ハイライトだけに絞る";
  if (focusFresh) { grp.classList.remove("fade"); void grp.offsetWidth; grp.classList.add("fade"); focusFresh = false; }
  bar.hidden = !S.focus;
  if (S.focus) bar.innerHTML = `ハイライトだけを表示中（${nRows} 行）<button id="focusOff">すべて表示に戻す</button><span class="k">Esc</span>`;
}
document.getElementById("focusBtn").addEventListener("click", e => {
  e.stopPropagation();
  S.focus = !S.focus; focusFresh = true;
  render();
});
document.getElementById("focusBar").addEventListener("click", e => {
  if (!e.target.closest("#focusOff")) return;
  S.focus = false; focusFresh = true;
  render();
});

const tg = (id, k) => {
  const el = document.getElementById(id);
  el.checked = !!S[k];
  el.addEventListener("change", () => { S[k] = el.checked; render(); });
};
tg("tgCompact", "compact"); tg("tgMfg", "mfg"); tg("tgDiff", "diff"); tg("tgLinks", "links"); tg("tgTheme", "onlyTheme");
document.getElementById("btnIfReset").addEventListener("click", () => { delete S.ifs[S.decade]; render(); });

// ---------- 5つの力ビュー ----------
// 選んだ事業のチェーンを中央に縦に並べ、左にサプライヤ、右にカスタマー、上に競合、下に新規参入と代替（顧客の内製）を置く。
// 力の強さは「データにある相手の数」からの目安：相手が少ないほど、その相手の交渉力は強い。
function forcesModel(sel) {
  const chains = effChains(S.decade);
  const chain = chains.find(ch => ch.ck === sel.ck);
  const blocks = chain.blocks.filter(b => !b.ifRemoved);
  const prev = DATA.decades[DATA.decades.indexOf(S.decade) - 1];
  const prevKeys = new Set(prev ? byDecade[prev].flatMap(ch => ch.blocks.map(b => blockKey(chainKey(ch), b.layer))) : []);
  const internalIn = new Set(), internalOut = new Set();   // 社内でまかなっている口（隣のブロックとかみ合う）
  blocks.forEach((b, i) => {
    const nx = blocks[i + 1];
    if (nx && LAYERS.indexOf(nx.layer) === LAYERS.indexOf(b.layer) + 1 && nx.in[0] === b.out[0]) {
      internalOut.add(b.key + "|" + b.out[0]); internalIn.add(nx.key + "|" + nx.in[0]);
    }
  });
  const sup = {}, cus = {}, rivals = new Map(), seen = new Set();
  const ownThemes = b => (blocks[blocks.findIndex(x => x.key === b.key) - 1] || {}).themes || [];   // 自社の前の工程のテーマ
  [sel].forEach(b => {
    partnersOf(b, chains).forEach(p => {
      if (p.b.company === sel.company && p.b.ck === sel.ck) return;
      if (p.rival) { if (!rivals.has(p.b.key)) rivals.set(p.b.key, {p, at: b}); return; }
      if (!(p.linked || p.strong)) return;
      const ups = p.linked ? (p.linked.dir === "up" ? [p.linked.flow] : []) : p.up;
      const downs = p.linked ? (p.linked.dir === "down" ? [p.linked.flow] : []) : p.down;
      // 物質・装置は「何の」物質・装置かで分ける（相手ブロックの主テーマ）。EUV 露光のような独占が見えるように
      const gk = f => (f === "tool" || f === "mat") && p.b.themes && p.b.themes[0] ? f + "|" + p.b.themes[0] : f;
      // 部材として買うテーマ（メモリ・イメージセンサ・パワー半導体）は、テーマごとに別の束にする。複数を売る相手はそれぞれに載せる
      const mem = (b.buys || []).filter(t => sold(p.b).includes(t));
      const gks = f => f === "semi" && mem.length ? mem.map(t => f + "|" + t) : [gk(f)];
      ups.forEach(f => { const k = "u" + p.b.key + f + b.key; if (seen.has(k)) return; seen.add(k);
        gks(f).forEach(g => (sup[g] = sup[g] || []).push({p, at: b, flow: f,
          // 買うテーマの束は、自社の前の工程がそのテーマを作っているときだけ「社内でも賄う」（Mac のメモリは外から、トヨタのパワー半導体は内製も）
          internal: internalIn.has(b.key + "|" + f) && (!g.startsWith("semi|") || ownThemes(b).includes(g.split("|")[1]))})); });
      downs.forEach(f => { const k = "d" + p.b.key + f + b.key; if (seen.has(k)) return; seen.add(k);
        (cus[f] = cus[f] || []).push({p, at: b, flow: f, internal: internalOut.has(b.key + "|" + f)}); });
    });
  });
  // 社内の前後ブロックとかみ合う口は「社内」として載せる（外部の相手がいなくても空欄にしない）
  const iPrev = blocks.findIndex(b => b.key === sel.key);
  const pb = blocks[iPrev - 1], nb = blocks[iPrev + 1];
  const own = (b, f, at) => ({p: {b, linked: {dir: "", flow: f, note: "社内"}, shared: [], serves: [], score: 1000}, at, flow: f, internal: true, own: true});
  if (pb && internalIn.has(sel.key + "|" + sel.in[0])) {
    const ts = sel.in[0] === "semi" ? (sel.buys || []).filter(t => (pb.themes || []).includes(t)) : [];
    (ts.length ? ts.map(t => "semi|" + t) : [sel.in[0]]).forEach(g => (sup[g] = sup[g] || []).unshift(own(pb, sel.in[0], sel)));
  }
  if (nb && internalOut.has(sel.key + "|" + sel.out[0])) (cus[sel.out[0]] = cus[sel.out[0]] || []).unshift(own(nb, sel.out[0], sel));
  const sortL = a => a.sort((x, y) => (y.p.linked ? 1 : 0) - (x.p.linked ? 1 : 0) || y.p.score - x.p.score);
  Object.values(sup).forEach(sortL); Object.values(cus).forEach(sortL);
  const rv = [...rivals.values()].sort((x, y) => y.p.score - x.p.score);
  const entrants = rv.filter(r => prev && !prevKeys.has(r.p.b.key));
  // 代替：カスタマー（接続済み・有力候補）が、自社チェーンの中に同じ階層のブロックを持っている＝内製できる
  const subs = [], sseen = new Set();
  Object.values(cus).flat().filter(c => !c.own).forEach(c => {
    const own = chains.find(ch => ch.ck === c.p.b.ck);
    const same = own && own.blocks.find(x => x.layer === c.at.layer && !x.ifRemoved &&
      x.out[0] === c.at.out[0] && (x.themes || []).some(t => (c.at.themes || []).includes(t)) && (!x.kind || !c.at.kind || meets(x.kind, c.at.kind)));   // 同じ形の出力で、同じ大テーマのものを作っているときだけ
    if (same && !sseen.has(same.key)) { sseen.add(same.key); subs.push({b: same, cust: c.p.b, at: c.at}); }
  });
  // 力の強さ（目安）
  const lvl = (n, strongAt, midAt, inverse) => inverse ? (n <= strongAt ? 3 : n <= midAt ? 2 : 1) : (n >= strongAt ? 3 : n >= midAt ? 2 : 1);
  const uniq = arr => new Set(arr.filter(x => !x.own).map(x => x.p.b.company)).size;
  const supFlows = Object.entries(sup).filter(([f, a]) => !a.some(x => x.internal));
  const supMin = supFlows.length ? Math.min(...supFlows.map(([f, a]) => uniq(a))) : 99;
  const cusFlows = Object.entries(cus).filter(([f, a]) => !a.some(x => x.internal));
  const cusMin = cusFlows.length ? Math.min(...cusFlows.map(([f, a]) => uniq(a))) : 99;
  const power = {
    // 社内で賄える口しか無ければ、相手の交渉力は弱い
    sup: supFlows.length ? lvl(supMin, 1, 3, true) : (Object.keys(sup).length ? 1 : 0),
    cus: cusFlows.length ? lvl(cusMin, 2, 5, true) : (Object.keys(cus).length ? 1 : 0),
    riv: lvl(new Set(rv.map(r => r.p.b.company)).size, 5, 2),
    ent: lvl(new Set(entrants.map(r => r.p.b.company)).size, 2, 1),
    sub: lvl(new Set(subs.map(s => s.b.company)).size, 2, 1),
  };
  return {chain, blocks, sup, cus, rv, entrants, subs, power, supMin, cusMin};
}
const LV = ["—", "弱", "中", "強"];
// 六つの動きが 5 つの力のどこに効くか（考え方の表）
const MOVE_FORCE = {
  IN: ["供給者", "供給元や入力を増やし、特定のサプライヤへの依存を薄める（供給者の力を弱める）"],
  OUT: ["買い手", "売り先・出力を増やし、特定の顧客への依存を薄める（買い手の力を弱める）"],
  COST: ["競合・新規参入", "コスト優位で価格競争に備え、新規参入の壁を高くする"],
  VA: ["競合・買い手", "差別化で競合との正面衝突を避け、顧客に対する価格決定力を持つ"],
  OUTSOURCE: ["供給者", "工程を外に任せて身軽になる代わりに、その担い手への依存が生まれる（供給者の力が強まりうる）"],
  INSOURCE: ["供給者・代替", "外部が担っていた工程を取り込み、供給者の力を抑える。元の供給者にとっては代替の脅威になる"],
};
function namesOf(arr, n = 3) {
  const names = [...new Set(arr.map(b => COMP[b.company].name))];
  if (!names.length) return "";
  return names.slice(0, n).join("・") + (names.length > n ? " など" : "");
}
function moveExplain(e, m, sel) {
  const ext = groups => Object.values(groups).flat().filter(x => !x.own).sort((a, b) => (b.p.linked ? 1 : 0) - (a.p.linked ? 1 : 0)).map(x => x.p.b);
  const S_ = namesOf(ext(m.sup)), C_ = namesOf(ext(m.cus)), R_ = namesOf(m.rv.map(r => r.p.b)), E_ = namesOf(m.entrants.map(r => r.p.b)), Sb = namesOf(m.subs.map(x => x.b));
  const q = (t, alt) => t ? `${t}` : alt;
  // 前の年代との接続の差：取り込みで消えた供給元、切り出しで新しく現れた担い手
  const prevDec = DATA.decades[DATA.decades.indexOf(e.decade) - 1];
  const inLinks = dec => DATA.links.filter(l => l.decade === dec && l.to.split(":")[0] === sel.ck && l.from.split(".")[0] !== sel.company);
  const nowFrom = new Set(inLinks(e.decade).map(l => l.from.split(".")[0]));
  const prevFrom = new Set(prevDec ? inLinks(prevDec).map(l => l.from.split(".")[0]) : []);
  const gone = [...prevFrom].filter(cid => !nowFrom.has(cid)).map(cid => COMP[cid].name).join("・");
  const fresh = [...nowFrom].filter(cid => !prevFrom.has(cid)).map(cid => COMP[cid].name).join("・");
  const neg = e.dir < 0;
  const head = `<b>${e.year}　${esc(e.title)}</b>（${esc(MOVE[e.move].name)}${neg ? "の逆＝撤退・低下" : ""}）`;
  let body;
  switch (e.move) {
    case "IN": body = `供給者側に効く動きです。${q(S_ && `いま見えているサプライヤ（${S_}）`, "供給元")}への依存を分散し、供給者の力を弱めることを志向しています。`; break;
    case "OUT": body = neg
      ? `出力を絞る動きです。${q(R_ && `${R_}`, "競合")}との競争から退き、資源を別の事業へ移すことを意味します。`
      : `買い手側に効く動きです。${q(C_ && `${C_}`, "既存の顧客")}に加えて売り先を広げ、買い手の力を弱めることを志向しています。新しい市場では${q(R_ && `${R_}`, "既存の競合")}と競う局面も生まれます。`; break;
    case "COST": body = `競合と新規参入に効く動きです。${q(R_ && `${R_}`, "競合")}との価格競争に備え、${q(E_ && `新しく入ってきた${E_}`, "新規参入")}に対する壁を高くすることを志向しています。`; break;
    case "VA": body = neg
      ? `付加価値が下がる局面です。${q(R_ && `${R_}`, "競合")}に対する優位が薄れ、${q(C_ && `${C_}`, "顧客")}の交渉力が強まります。`
      : `競合と買い手に効く動きです。${q(R_ && `${R_}`, "競合")}との差別化で正面衝突を避け、${q(C_ && `${C_}`, "顧客")}に対する価格決定力を高めることを志向しています。`; break;
    case "OUTSOURCE": body = `供給者側に効く動きです。工程を外に任せて固定費を軽くする代わりに、${q(fresh && `新しく現れた担い手（${fresh}）`, q(S_ && `${S_}`, "外部の担い手"))}への依存が生まれ、供給者の力は強まりえます。`; break;
    case "INSOURCE": body = `供給者側と代替に効く動きです。${q(gone && `前の年代まで外部（${gone}）`, "外部")}が担っていた工程を取り込み、供給者の力を抑えることを志向しています。${q(R_ && `${R_}に対する差別化にもなり、`, "")}${q(gone && `${gone}から見れば代替の脅威です。`, "元の供給者から見れば代替の脅威です。")}`; break;
    default: body = "";
  }
  return `<span class="mk" style="color:${MOVE_COLOR[e.move]}">${e.dir < 0 ? "−" : ""}${MOVE[e.move].glyph}</span>${head}<br>${body}`;
}
function gauge(v) { return `<span class="gauge g${v}" title="目安：データにある相手の数から">${[1, 2, 3].map(i => `<i class="${i <= v ? "on" : ""}"></i>`).join("")}<b>${LV[v]}</b></span>`; }
function fcard(b, extra, cls, flow) {
  const c = COMP[b.company];
  const tip = `${c.name}｜${b.label}` + (extra ? `\n${extra.replace(/<[^>]+>/g, "")}` : "");
  return `<div class="fcard ${cls || ""}" data-fkey="${b.key}" data-fflow="${flow || ""}" style="--sw:${COLOR[b.company].sw}" title="${esc(tip)}">` +
    `<div class="fn">${esc(c.name)}</div><div class="fl">${esc(b.label)}</div>${extra ? `<div class="fx">${extra}</div>` : ""}</div>`;
}
// 多いときは先頭の n 件だけを出し、残りは「ほか ◯ 件」を押すと開く
const foldList = (cards, n) => cards.slice(0, n).join("") + (cards.length > n
  ? `<div class="frest" hidden>${cards.slice(n).join("")}</div><button class="fmore" data-fmore="${cards.length - n}" aria-expanded="false">ほか ${cards.length - n} 件を表示 ▾</button>` : "");
function toggleMore(e) {
  const more = e.target.closest("[data-fmore]");
  if (!more) return false;
  const rest = more.previousElementSibling, open = rest.hidden;
  rest.hidden = !open;
  more.setAttribute("aria-expanded", open);
  more.textContent = open ? "閉じる ▴" : `ほか ${more.dataset.fmore} 件を表示 ▾`;
  if (!open) more.scrollIntoView({block: "nearest"});
  return true;
}
function openForces() {
  if (!S.sel) return;
  const sel = effChains(S.decade).flatMap(c => c.blocks).find(b => b.key === S.sel);
  if (!sel) return;
  const m = forcesModel(sel), c = COMP[sel.company], sg = c.segments.find(x => x.id === sel.segment);
  const side = (groups, dir) => {
    const fl = Object.keys(groups);
    if (!fl.length) return `<div class="hint">データにある相手はいません。</div>`;
    return fl.sort((a, b) => new Set(groups[a].map(x => x.p.b.company)).size - new Set(groups[b].map(x => x.p.b.company)).size).map(gkey => {
      const [f, th] = gkey.split("|");
      const arr = groups[gkey], n = new Set(arr.filter(x => !x.own).map(x => x.p.b.company)).size, internal = arr.some(x => x.internal);
      return `<div class="fgroup"><div class="fgh">${flowSwatch(th && THEME[th].part ? "pw" : f, 14)}${esc(FLOW[f].name)}${th ? `<span class="th">${THEME[th].part ? "" : esc(th) + " "}${esc(THEME[th].name)}</span>` : ""}<span class="cnt ${n === 1 && !internal ? "mono" : ""}">外部 ${n} 社${n === 1 && !internal ? "（独占）" : ""}</span>${internal ? '<span class="tag">社内でも賄う</span>' : ""}</div>` +
        foldList(arr.map(x => x.own ? fcard(x.p.b, "社内の工程", "own " + dir, f) : fcard(x.p.b, x.p.linked ? (x.p.linked.note ? esc(x.p.linked.note) : "接続済み") : "候補（" + (x.p.shared.length ? themeText(x.p.shared) : "工程 " + x.p.serves.map(stepName).join("・")) + "）",
          (x.p.linked ? "linked" : "cand") + " " + dir, f) + `<i class="fanchor" data-to="${x.at.key}" data-from="${x.p.b.key}" data-flow="${f}" data-kind="${x.p.linked ? "real" : "cand"}" data-dir="${dir}"></i>`), 8) + `</div>`;
    }).join("");
  };
  // 中央：選んだブロックを主役に、自社の前後の工程（同じ事業の他ブロック、無ければ自社の別事業）を文脈として並べる。
  // 5つの力は選んだブロックひとつに対して数えるので、前後の工程には相手との出入りを出さない。
  const blockCard = (b, ctx, segName) => {
    const mv = DATA.events.filter(e => e.decade === S.decade && `${e.company}.${e.segment}:${e.layer}` === b.key);
    return `<div class="fblock ${b.key === sel.key ? "on" : ""} ${ctx ? "ctx" : ""}" data-ckey="${b.key}" ${ctx ? `data-fkey="${b.key}" title="この工程を中心に見る"` : ""} style="--fill:${COLOR[b.company].fill};--st:${COLOR[b.company].stroke}">` +
      `<div class="fbl"><span class="lay">${esc(LAYER[b.layer].name)}</span>${segName ? `<span class="sub">${esc(segName)}：</span>` : ""}${esc(b.label)}</div>` +
      (ctx ? "" : `<div class="fio"><span>${b.in.concat(b.power ? ["pw"] : []).map(f => flowSwatch(f, 12)).join("")}</span><span>→</span><span>${b.out.concat((b.sells || []).length ? ["pw"] : []).map(f => flowSwatch(f, 12)).join("")}</span></div>` +
      (mv.length ? `<div class="fmv">${mv.map(e => `<span style="color:${MOVE_COLOR[e.move]}">${e.dir < 0 ? "−" : ""}${MOVE[e.move].glyph}</span> ${e.year} ${esc(e.title)}`).join("<br>")}</div>` : "")) + `</div>`;
  };
  const ownAll = effChains(S.decade).flatMap(ch => ch.blocks.filter(b => !b.ifRemoved && b.company === sel.company));
  const center = LAYERS.map(layer => {
    const b = m.blocks.find(x => x.layer === layer);
    if (b) return blockCard(b, b.key !== sel.key);
    // 並置の事業（standalone：互いに前後の工程にならない、独立した事業）は、前後の工程として並べない
    const alone = id => c.segments.find(z => z.id === id).standalone;
    const other = alone(sel.segment) ? [] : ownAll.filter(x => x.layer === layer && x.ck !== sel.ck && !alone(x.segment));
    return other.map(x => blockCard(x, true, c.segments.find(z => z.id === x.segment).name)).join("");
  }).filter(Boolean).join(`<div class="fjoint">⇣</div>`);
  const el = document.getElementById("forces");
  el.innerHTML = `<div class="fhead"><div><b>5つの力で見る</b>　${esc(c.name)}｜${esc(sg.name)}｜${S.decade}</div><button class="pclose fclose" aria-label="閉じる">×</button></div>
    <div class="fgrid">
      <section class="fz ftop"><h5>競合（同じ形）${gauge(m.power.riv)}<span class="cnt">${new Set(m.rv.map(r => r.p.b.company)).size} 社</span></h5><div class="frow">${foldList(m.rv.map(r => fcard(r.p.b, "", "rival")), 12) || '<div class="hint">データにある競合はいません。</div>'}</div></section>
      <section class="fz fleft"><h5>サプライヤ（供給者の力）${gauge(m.power.sup)}</h5>${side(m.sup, "up")}</section>
      <section class="fz fcenter"><h5>選んだブロック<span class="cnt">（薄い枠は自社の前後の工程。押すとその工程で見る）</span></h5>${center}${(() => {
        // 選んだブロックに戦略のマークがあるときだけ、その解説を小さな角丸の吹き出しで添える
        const evs2 = DATA.events.filter(e => e.decade === S.decade && `${e.company}.${e.segment}:${e.layer}` === sel.key);
        return evs2.length ? `<div class="fcallouts">${evs2.map(e => `<div class="fcallout" style="--mc:${MOVE_COLOR[e.move]}">${moveExplain(e, m, sel)}</div>`).join("")}</div>` : "";
      })()}</section>
      <section class="fz fright"><h5>カスタマー（買い手の力）${gauge(m.power.cus)}</h5>${ownUseNote(sel)}${side(m.cus, "down")}</section>
      <div class="fbots"><section class="fz fbot1"><h5>新規参入の脅威 ${gauge(m.power.ent)}<span class="cnt">前の年代に無かった競合</span></h5><div class="frow">${m.entrants.map(r => fcard(r.p.b, "", "rival")).join("") || '<div class="hint">この年代に新しく入った競合はいません。</div>'}</div></section>
      <section class="fz fbot2"><h5>代替の脅威（顧客の内製）${gauge(m.power.sub)}</h5><div class="frow">${m.subs.map(s2 => fcard(s2.b, "同じ階層を自社でも持つ", "sub")).join("") || '<div class="hint">顧客が同じ階層を内製している例はありません。</div>'}</div></section></div>
    </div>
    <svg class="flines" id="flines"></svg>
    <div class="fnote">力の強さは、データに載っている企業の範囲での目安です（相手が少ないほど、その相手の交渉力は強い）。カードを押すと、その企業のブロックを選びます。</div>`;
  el.hidden = false;
  document.body.classList.add("forces-open");
  requestAnimationFrame(drawForceLines);
}
function drawForceLines() {
  const el = document.getElementById("forces"), svgL = document.getElementById("flines");
  if (!svgL || el.hidden) return;
  const R = el.getBoundingClientRect();
  svgL.setAttribute("width", el.scrollWidth); svgL.setAttribute("height", el.scrollHeight);
  const out = [];
  el.querySelectorAll(".fanchor").forEach(a => {
    const card = a.previousElementSibling, blk = el.querySelector(`.fblock[data-ckey="${CSS.escape(a.dataset.to)}"]`);
    if (!card || !blk || !card.offsetParent) return;   // 畳んでいるカードには線を引かない
    const rc = card.getBoundingClientRect(), rb = blk.getBoundingClientRect();
    const up = a.dataset.dir === "up";
    const x1 = (up ? rc.right : rc.left) - R.left + el.scrollLeft, y1 = rc.top + rc.height / 2 - R.top + el.scrollTop;
    const x2 = (up ? rb.left : rb.right) - R.left + el.scrollLeft, y2 = rb.top + Math.min(22, rb.height / 2) - R.top + el.scrollTop;
    const dx = Math.abs(x2 - x1) * .5;
    out.push(`<path d="M${x1},${y1} C${x1 + (up ? dx : -dx)},${y1} ${x2 + (up ? -dx : dx)},${y2} ${x2},${y2}" stroke="${FLOW[a.dataset.flow].color}" ${a.dataset.kind === "cand" ? 'stroke-dasharray="5 4" opacity=".55"' : 'opacity=".85"'} stroke-width="1.6" fill="none"/>`);
  });
  svgL.innerHTML = out.join("");
}
function closeForces() {
  const el = document.getElementById("forces");
  el.hidden = true; el.innerHTML = "";
  document.body.classList.remove("forces-open");
}
document.getElementById("forcesBtn").addEventListener("click", e => { e.stopPropagation(); openForces(); });
document.getElementById("forces").addEventListener("click", e => {
  if (e.target.closest(".fclose")) { closeForces(); return; }
  if (toggleMore(e)) { drawForceLines(); return; }
  const card = e.target.closest("[data-fkey]");
  if (card) {
    const key = card.dataset.fkey;
    S.sel = key; focusFresh = true;
    render();
    if (!inView(key)) scrollToKey(key);   // 閉じたときに、移った先のブロックが見えているようにする
    openForces();
  }
});
window.addEventListener("resize", () => requestAnimationFrame(drawForceLines));

// ---------- スマホ：左パネルとスイッチは「絞り込み」、見方は「見方」に入れる ----------
function placeToggles() {
  const tg = document.querySelector(".toggles");
  if (MQ.matches) document.getElementById("leftPane").insertBefore(tg, document.getElementById("coSearch"));
  else document.querySelector(".top").appendChild(tg);
  if (!MQ.matches) document.body.classList.remove("m-left", "m-help");
}
const closeSheets = () => document.body.classList.remove("m-left", "m-help");
document.getElementById("btnFilter").addEventListener("click", () => { document.body.classList.remove("m-help"); document.body.classList.toggle("m-left"); });
document.getElementById("btnHelp").addEventListener("click", () => { document.body.classList.remove("m-left"); document.body.classList.toggle("m-help"); });
["scrim", "leftClose", "helpClose"].forEach(id => document.getElementById(id).addEventListener("click", closeSheets));
document.getElementById("helpBody").innerHTML = legendHTML();
MQ.addEventListener("change", () => { placeToggles(); render(); });
placeToggles();

// URLの指定を保存済み状態より優先し、転換点タップと同じ経路で表示する。
const initialRef = new URLSearchParams(location.search).get("event");
const initialEvent = initialRef ? EVENTS.findIndex(x => x.info?.ref === initialRef) : -1;
if (initialEvent >= 0) jumpToEvent(initialEvent);
else { render(); showDecade(); }
})();
