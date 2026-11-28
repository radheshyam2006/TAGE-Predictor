const fs = require('fs');
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, AlignmentType, WidthType, ShadingType, BorderStyle, VerticalAlign } = require('docx');
const C = JSON.parse(fs.readFileSync('claims.json', 'utf8'));
const PENDING = C.mode === 'pending';
const FONT = 'Arial', SZ = 19;              // 9.5 pt body
const W = 9864;                             // A4 content width in DXA (1.8 cm margins)

const t = (text, o = {}) => new TextRun({ text, font: FONT, size: o.size || SZ, bold: o.bold, italics: o.italics });
const P = (runs, o = {}) => new Paragraph({ children: Array.isArray(runs) ? runs : [t(runs)], alignment: o.align || AlignmentType.JUSTIFIED,
  spacing: { before: o.before || 0, after: o.after === undefined ? 70 : o.after, line: o.line || 245 }, keepNext: o.keepNext, keepLines: o.keepLines });
const H = (text) => new Paragraph({ children: [t(text, { size: 22, bold: true })], spacing: { before: 120, after: 50 }, keepNext: true });
const B = (s) => t(s, { bold: true }), I = (s) => t(s, { italics: true });

const border = { style: BorderStyle.SINGLE, size: 4, color: '999999' };
const borders = { top: border, bottom: border, left: border, right: border };
function cell(text, w, o = {}) {
  return new TableCell({ width: { size: w, type: WidthType.DXA }, borders, columnSpan: o.span, verticalAlign: VerticalAlign.CENTER,
    shading: o.head ? { fill: 'E8E8E8', type: ShadingType.CLEAR, color: 'auto' } : (o.hi ? { fill: 'FBE5E5', type: ShadingType.CLEAR, color: 'auto' } : undefined),
    margins: { top: 25, bottom: 25, left: 50, right: 50 },
    children: [new Paragraph({ alignment: o.left ? AlignmentType.LEFT : AlignmentType.CENTER, spacing: { before: 0, after: 0 }, children: [t(text, { size: 16, bold: o.head || o.bold })] })] });
}
function table(widths, rows) { return new Table({ width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths, rows }); }
const img = (file, wpx, hpx) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 40, after: 0 }, keepNext: true,
  children: [new ImageRun({ type: 'png', data: fs.readFileSync(file), transformation: { width: wpx, height: hpx }, altText: { title: file, description: file, name: file } })] });
const cap = (s) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 20, after: 80 }, children: [t(s, { size: 16, italics: true })] });

// ---- survey table
const sw = [1500, 2900, 2900, 2564];
const survey = table(sw, [
  new TableRow({ children: ['Predictor', 'Table index', 'History', 'Tags'].map((s, i) => cell(s, sw[i], { head: true })) }),
  ...[['bimodal', 'PC', 'none', 'no'], ['gshare', 'PC XOR global history', 'one fixed length', 'no'], ['TAGE', 'PC and folded history, per table', 'several, geometric lengths', 'yes, partial']]
    .map(r => new TableRow({ children: r.map((s, i) => cell(s, sw[i])) }))]);

// ---- E1 table
const ew = [1100, 1450, 1450, 1450, 1471, 1471, 1472];
const e1 = table(ew, [
  new TableRow({ children: ['Storage', 'bimodal MPKI', 'gshare MPKI', 'TAGE MPKI', 'bimodal IPC', 'gshare IPC', 'TAGE IPC'].map((s, i) => cell(s, ew[i], { head: true })) }),
  ...C.e1_rows.map(r => new TableRow({ children: r.map((s, i) => cell(s, ew[i], { hi: i === 3 || i === 6, bold: i === 3 || i === 6 })) }))]);

// ---- E2/E3 table
const lw = 1224, cw = 616; const widths = [lw, ...Array(14).fill(cw)]; widths[14] = W - lw - cw * 13;
const sets = [5, 5, 4];
const head1 = new TableRow({ children: [cell('MPKI, 16 KB', widths[0], { head: true }), cell('Tagged tables', cw * 5, { head: true, span: 5 }), cell('Longest length', cw * 5, { head: true, span: 5 }), cell('Shortest length', W - lw - cw * 10, { head: true, span: 4 })] });
const labels = ['1', '2', '3', '4', '6', '20', '60', '130', '300', '600', '2', '5', '10', '20'];
const head2 = new TableRow({ children: [cell('', widths[0], { head: true }), ...labels.map((s, i) => cell(s, widths[i + 1], { head: true }))] });
const names = { perlbench: 'perlbench', gcc: 'gcc', gobmk: 'gobmk', avg: 'average' };
const rows2 = ['perlbench', 'gcc', 'gobmk', 'avg'].map(k => new TableRow({ children: [cell(names[k], widths[0], { left: true, bold: k === 'avg' }), ...C.t2[k].map((s, i) => cell(s, widths[i + 1], { bold: k === 'avg' }))] }));
const t2 = table(widths, [head1, head2, ...rows2]);

const body = [
  new Paragraph({ children: [t('Implementing and Evaluating a Simplified TAGE Branch Predictor in ChampSim', { size: 30, bold: true })], alignment: AlignmentType.CENTER, spacing: { after: 40 } }),
  new Paragraph({ children: [t('Khyathi Basireddy, [teammate name]  |  IIIT Hyderabad  |  28 November 2026', { size: 17 })], alignment: AlignmentType.CENTER, spacing: { after: 100 } }),

  H('1. Introduction'),
  P('A CPU guesses the direction of every conditional branch before it is known, so that it can keep fetching instructions. A wrong guess flushes the pipeline, so predictor accuracy limits performance. We implement a simplified TAGE predictor (a base predictor plus 4 tagged tables) in the ChampSim simulator, compare it with bimodal and gshare on three SPEC CPU2006 traces, and measure how the total storage, the number of tables and the history lengths affect the ChampSim overall branch MPKI (mispredictions of all branch types per 1000 instructions) and IPC (instructions per cycle).'),

  H('2. Survey: from bimodal to TAGE'),
  P([B('Bimodal'), t(' uses one table of 2-bit saturating counters indexed by the branch address. It is cheap and good for biased branches, but it has no history and cannot capture correlation between branches. '), B('gshare'), t(' (McFarling, 1993) XORs the address with the global history (the outcomes of the last n branches) to index one counter table. It captures correlation, but every branch shares one history length and, without tags, unrelated branches can alias onto the same counter.')], { after: 60 }),
  survey,
  P([B('TAGE'), t(' (Seznec and Michaud, 2006) rests on three ideas. '), I('(1) Geometric history lengths: '), t('a tagless bimodal base table T0 is backed by tagged tables T1 to TM, each indexed with a different history length L(i) growing geometrically, L(i) = int(a^(i-1) L(1) + 0.5). Short histories train quickly and long ones capture distant correlation, so few tables cover a wide range (the paper uses 5, 15, 44, 130 for 5 components). '), I('(2) Partial tags: '), t('an entry holds a 3-bit counter, a partial tag and a useful counter u, and a table predicts only when its tag matches. This reduces aliasing and replaces the adder tree of O-GEHL and neural predictors. '), I('(3) Longest match wins: '), t('the matching table with the longest history is the provider, and the next match (or T0) gives the alternate prediction.')], { before: 70 }),
  P([I('Update and allocation. '), t('The provider\'s counter is updated, and u rises when the provider was right and the alternate wrong. New entries are allocated only on a misprediction, in a table with longer history than the provider, among entries with u = 0, with a weak counter on the correct side. The 2006 paper found that aging the useful counters was needed. The 2011 paper uses a single u bit with a global reset when allocations keep failing, allocates up to 3 or 4 entries per misprediction in large predictors, and uses a 4-bit counter to decide whether to trust the alternate over a weak, newly allocated provider (USE_ALT_ON_NA).')]),
  P([I('Reported results. '), t('At equal storage TAGE beat O-GEHL, the best adder-tree predictor of the time, by about 0.2 misp/KI (2.61 against 2.83 at 64 Kbit), a 128 Kbit TAGE matched a 512 Kbit O-GEHL, and more than 8 components gave no significant gain. The 2011 paper makes TAGE cheaper to build (silent updates are over 90% of updates, and 4-way interleaved single-port banks cut memory area about 3.3 times) and adds side predictors: an Immediate Update Mimicker, a loop predictor and statistical correctors, one using local history. We implement the 2006 structure only.')]),

  H('3. Implementation'),
  P([t('The predictor uses ChampSim\'s interface: '), t('predict_branch', { italics: true }), t(' looks up the tables and '), t('last_branch_result', { italics: true }), t(' updates them with the real outcome. The default has a base table of 8192 2-bit counters and 4 tagged tables of 1024 entries; an entry is a 9-bit tag, a 3-bit signed counter and a 2-bit useful counter (14 bits). The history lengths are 5, 15, 44, 130. A table is indexed by the PC XOR a fold of the global history, and the tag is the PC XOR two folds of it, so a 130-bit history fits a 10-bit index; the folds are updated incrementally.')]),
  P('The longest-history table whose tag matches is the provider, and the base table answers when none matches. On update, the provider\'s counter (or the base counter) moves toward the outcome; its u counter rises when it was right and the alternate wrong, and falls in the opposite case. On a misprediction, the first longer-history table whose entry has u = 0 gets a new entry (weak counter, u = 0); if none is free, the u counters of the candidates are decremented. All u counters are halved every 2^18 updates. The 2006 paper (Section 3.2.2) instead favors the shorter of two eligible tables probabilistically (twice as likely) and alternately clears the most- and least-significant columns of the u bits every 256K branches, whereas our simplified version picks the first eligible table and halves the u counters every 2^18 updates. We did not implement USE_ALT_ON_NA, multi-entry allocation, path history or the side predictors.'),
  P('Zero-tag initialization is a deliberate simplification: an untouched entry starts with tag 0 and there is no valid bit, so a computed tag of 0 can match an entry that was never allocated. This keeps the entry format and the storage accounting unchanged; its effect on MPKI was not measured.'),
  P('All parameters (tables, history lengths, table sizes, tag width) are set by environment variables, so one binary runs every experiment. This extends the team\'s first version and gives identical results to it at default settings: all 24 TAGE runs of its experiments were reproduced exactly.'),
  P([B('Equal storage and training policy. '), t('All three predictors train on every branch passed to the predictor, whatever its type, as ChampSim\'s built-in predictors do; gshare updates its counter with the old history and then shifts the outcome into the history exactly once. Storage counts the predictor tables only (counters, tags, u bits; history registers are excluded for every predictor). Bimodal and gshare use 2^n 2-bit counters, gshare with an n-bit history. For a given budget TAGE gets about 1/8 in the base table (as in the paper\'s Table 2) and the rest is split evenly over the tagged tables, with sizes rounded down to a power of two (16 KB gives an 8192-entry base and four 2048-entry tables; the default configuration is 9 KB).')]),

  H('4. Experimental setup'),
  P([t('We used ChampSim commit '), t('5f0be14a12f81baec35583dd4721afa654e93981', { italics: true }), t(' and three SPEC CPU2006 integer traces from the DPC-3 set: 400.perlbench-41B, 403.gcc-16B and 445.gobmk-17B. Each run uses 5 million warmup and 20 million measured instructions, with ChampSim\'s default core except a mispredict penalty of 15 cycles (the default of 1 hides most of the cost of a misprediction). The metric is the ChampSim overall branch MPKI. Each setting was run once, and averages are arithmetic means over the three traces. '), B('E1: '), t('bimodal, gshare and TAGE (4 tagged tables) at 4, 8, 16, 32 and 64 KB. '), B('E2: '), t('1, 2, 3, 4 and 6 tagged tables at a 16 KB budget, lengths spread geometrically from 5 to 130. '), B('E3: '), t('at 4 tables and 16 KB, longest length 20, 60, 130, 300 or 600 (shortest 5) and shortest length 2, 10 or 20 (longest 130). Table sizes are powers of two, so the 3- and 6-table runs of E2 use ' + C.kb_uneq + ' KB of the ' + C.kb_full + ' KB, while the 1-, 2- and 4-table runs use all ' + C.kb_full + ' KB.')]),

  H('5. Results'),
  P(PENDING ? [B(C.e1_lead)] : [B('Equal storage (E1). '), t(C.e1_lead)], { keepNext: true }),
  e1,
  cap('Table 1. Average ChampSim overall branch MPKI (lower is better) and IPC (higher is better) at equal storage.' + (PENDING ? ' Baseline columns pending the rerun.' : '')),
  img('fig1.png', 640, 213),
  cap('Figure 1. ChampSim overall branch MPKI against predictor storage for each trace.' + (PENDING ? ' Baselines pending the rerun.' : '')),
  P(C.e1_detail),
  P([B('Number of tables (E2) and history lengths (E3). '), t(C.p_e2)], { keepNext: true }),
  P(C.p_e3, { keepNext: true }),
  t2,
  cap(C.cap_t2),
  img('fig2.png', 640, 213),
  cap('Figure 2. Overall branch MPKI relative to the default configuration (1.0): (a) number of tagged tables (hollow markers: 3 and 6 tables use ' + C.kb_uneq + ' KB, the others ' + C.kb_full + ' KB), (b) longest and (c) shortest history length.'),

  H('6. Conclusions and limitations'),
  P(C.conc1 + ' ' + C.conc2 + (PENDING ? '' : ' The direction of these results agrees with the papers: TAGE beats single-history predictors at equal storage and benefits from several tables with different history lengths.')),
  P([I('Limitations. '), t('We used three SPEC integer traces of 20 million measured instructions and ran each setting once, so differences of a few percent should not be ranked. Our bimodal and gshare are size-adjustable versions written for this study; they train on every branch like TAGE and ChampSim\'s built-ins but hash the index differently, so their numbers differ from the built-in ones. Storage excludes the history registers, and power-of-two sizes leave the 3- and 6-table runs at ' + C.kb_uneq + ' KB. Our TAGE omits USE_ALT_ON_NA, multi-entry allocation, path history and the side predictors, and we ran no experiments on tag width, the update policy or zero-tag initialization, so what Section 2 says about the first three comes from the papers. IPC depends on the mispredict penalty (15 cycles here).')]),

  H('References'),
  P('[1] A. Seznec and P. Michaud, "A case for (partially) tagged geometric history length branch prediction," J. Instruction-Level Parallelism, vol. 8, 2006.  [2] A. Seznec, "A new case for the TAGE branch predictor," Proc. MICRO, 2011.  [3] S. McFarling, "Combining branch predictors," DEC WRL TN-36, 1993.  [4] N. Gober et al., "The Championship Simulator: Architectural Simulation for Education and Competition," 2022.', { align: AlignmentType.LEFT }),
];

const doc = new Document({ styles: { default: { document: { run: { font: FONT, size: SZ } } } },
  sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 964, bottom: 964, left: 1021, right: 1021 } } }, children: body }] });
Packer.toBuffer(doc).then(b => { fs.writeFileSync('../TAGE_report.docx', b); console.log('written ../TAGE_report.docx (' + C.mode + ' mode)'); });
