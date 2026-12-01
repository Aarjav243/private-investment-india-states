# Builds report/Private_Investment_Report.docx from the results. Run from the project folder,
# after code/01 to 04:  python -I -X utf8 report/make_report.py
import csv, os, statistics as st
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

read = lambda f: list(csv.DictReader(open(f, encoding="utf-8-sig")))
P = read(os.path.expanduser("~/cmie_data/panel.csv"))
FE = read("results/fe_results.csv")
OUT = read("results/outlier_results.csv")
GMM = read("results/gmm_results.csv")
MAIN, LOG, WIDE, FAC = (
    "main: 19 states",
    "check: log investment",
    "check: 30 places",
    "check: factory (RBI Table 130)",
)
NAME = {
    "size": "Economy size (log real GSDP)",
    "prod": "Factory value added per person (log)",
    "capex": "State capital outlay (% GSDP)",
    "credit": "Bank credit (% GSDP)",
    "wage": "Factory pay per person (log)",
    "deficit": "Gross fiscal deficit (% GSDP)",
    "road": "Road density (log)",
    "power": "Power per person (log)",
    "growth": "Real GSDP growth (%)",
}


def row(test, v, rows=FE):
    r = [r for r in rows if r["test"] == test and r["variable"] == v]
    assert len(r) == 1, (test, v)
    return r[0]


def f(test, v, k, rows=FE):
    return float(row(test, v, rows)[k])


ranked = lambda test: [
    r["variable"]
    for r in sorted([r for r in FE if r["test"] == test], key=lambda r: int(r["rank"]))
]
order = ranked(MAIN)

main = [r for r in P if r["main19"] == "TRUE"]
used = [r for r in main if int(r["year"]) >= 2005]
inv = [float(r["invest"]) for r in used]

# The text below states findings in words; stop if the numbers no longer support them.
assert order[:2] == ["size", "prod"] and len(inv) == 285
assert [v for v in order if f(MAIN, v, "p_wild") < 0.05] == ["prod"]
assert 0.05 <= f(MAIN, "size", "p_wild") < 0.10
assert all(f(LOG, v, "p_wild") > 0.10 for v in order)
for t in (WIDE, FAC):
    assert [v for v in order if f(t, v, "p_wild") < 0.05] == ["prod"]
loo = [r for r in OUT if r["test"].startswith("without ")]
lv = {v: [r for r in loo if r["variable"] == v] for v in order}
assert all(float(r["coef"]) < 0 for r in lv["size"]) and all(
    float(r["coef"]) > 0 for r in lv["prod"]
)
assert all(
    float(r["p_wild"]) >= 0.05
    for v in order
    if v not in ("size", "prod")
    for r in lv[v]
)
assert all(int(r["instruments"]) > 19 for r in GMM)
prod_sig = sum(float(r["p_wild"]) < 0.05 for r in lv["prod"])
size_sig = sum(float(r["p_wild"]) < 0.05 for r in lv["size"])
prod_lost = [r["test"][8:] for r in lv["prod"] if float(r["p_wild"]) >= 0.05]
rng = lambda v, k: (min(float(r[k]) for r in lv[v]), max(float(r[k]) for r in lv[v]))

# ---------- figures ----------
BLUE = "#1F4E79"
years = list(range(2004, 2020))
share = [
    100
    * sum(float(r["completed_rs_million"]) for r in main if int(r["year"]) == y)
    / sum(float(r["gsdp"]) / 10 for r in main if int(r["year"]) == y)
    for y in years
]
fig, ax = plt.subplots(figsize=(6.3, 2.9))
ax.plot(range(len(years)), share, marker="o", color=BLUE)
ax.set_xticks(
    range(len(years)),
    [f"{y}-{(y + 1) % 100:02d}" for y in years],
    rotation=60,
    fontsize=8,
)
ax.set_ylabel("% of combined GSDP", fontsize=9)
ax.set_ylim(0)
ax.tick_params(axis="y", labelsize=8)
ax.grid(axis="y", alpha=0.3)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("report/fig1_trend.png", dpi=200)
plt.close(fig)

states = sorted({r["state"] for r in main})
avg = sorted(
    ((st.mean(float(r["invest"]) for r in used if r["state"] == s), s) for s in states)
)
fig, ax = plt.subplots(figsize=(6.3, 3.9))
ax.barh([s for _, s in avg], [a for a, _ in avg], color=BLUE)
ax.set_xlabel(
    "Average private completed projects, % of GSDP, 2005-06 to 2019-20", fontsize=9
)
ax.tick_params(labelsize=8)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("report/fig2_states.png", dpi=200)
plt.close(fig)

fig, ax = plt.subplots(figsize=(6.3, 3.5))
for i, v in enumerate(order[::-1]):
    e, c, se = f(MAIN, v, "effect"), f(MAIN, v, "coef"), f(MAIN, v, "se")
    half = 2.101 * se * abs(e / c)  # t critical value, 18 degrees of freedom
    ax.errorbar(e, i, xerr=half, fmt="o", color=BLUE, capsize=3)
ax.set_yticks(range(len(order)), [NAME[v] for v in order[::-1]], fontsize=8)
ax.axvline(0, color="grey", lw=1)
ax.tick_params(axis="x", labelsize=8)
ax.set_xlabel(
    "Change in investment (% of GSDP)\nfor a one standard deviation rise", fontsize=9
)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("report/fig3_effects.png", dpi=200)
plt.close(fig)

# ---------- document ----------
doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21)
sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(2.5)
for name, size in (
    ("Normal", 11),
    ("Title", 18),
    ("Heading 1", 14),
    ("Heading 2", 12),
    ("Caption", 10),
):
    s = doc.styles[name]
    s.font.name = "Times New Roman"
    s.font.size = Pt(size)
    s.font.color.rgb = RGBColor(0, 0, 0)
    rf = s.element.get_or_add_rPr().get_or_add_rFonts()
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        rf.attrib.pop(qn(a), None)
    rf.set(qn("w:eastAsia"), "Times New Roman")
    if name.startswith(("Heading", "Caption", "Title")):
        s.font.bold = True
        s.font.italic = False
for border in doc.styles["Title"].element.pPr.findall(qn("w:pBdr")):
    border.getparent().remove(border)  # drops the template's blue line under the title
doc.styles["Normal"].paragraph_format.space_after = Pt(6)
doc.styles["Normal"].paragraph_format.line_spacing = 1.15
# page number in the footer
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fld = OxmlElement("w:fldSimple")
fld.set(qn("w:instr"), "PAGE")
fp._p.append(fld)

H = lambda t, n=1: doc.add_heading(t, n)


def T(t, just=True):
    p = doc.add_paragraph(t)
    if just:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


B = lambda items: [doc.add_paragraph(i, style="List Bullet") for i in items]


def table(caption, head, rows, widths, note=None):
    c = doc.add_paragraph(caption, style="Caption")
    c.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(head))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(head):
        t.rows[0].cells[i].text = h
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            cells[i].text = str(v)
    mark = OxmlElement("w:tblHeader")
    t.rows[0]._tr.get_or_add_trPr().append(mark)
    for k, tr in enumerate(t.rows):
        tr._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for i, cell in enumerate(tr.cells):
            cell.width = Cm(widths[i])
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.keep_with_next = k < len(t.rows) - 1 or bool(note)
                for run in p.runs:
                    run.font.size = Pt(9)
                    run.bold = k == 0
    if note:
        n = doc.add_paragraph()
        r = n.add_run(note)
        r.font.size = Pt(9)
        r.italic = True
    else:
        doc.add_paragraph()


def figure(file, caption, note=None):
    doc.add_picture(file, width=Cm(15))
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    cap = doc.add_paragraph(caption, style="Caption")
    cap.paragraph_format.keep_with_next = bool(note)
    if note:
        r = doc.add_paragraph().add_run(note)
        r.font.size = Pt(9)
        r.italic = True


n2 = lambda x: f"{x:.2f}"
n3 = lambda x: f"{x:.3f}"
pw = lambda t, v: n3(f(t, v, "p_wild"))

t = doc.add_heading(
    "What Drives Private Investment in India? Evidence from Major States", 0
)
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
for line in (
    "Macro 3 group project",
    "Group members: ______________________________",
    "Course: ______________________________",
    "December 2026",
):
    doc.add_paragraph(line).alignment = WD_ALIGN_PARAGRAPH.CENTER

H("Summary")
T(
    f"This report asks which state-level conditions go together with private investment in India. We use "
    f"the value of private projects completed in each of 19 major states, from the CMIE CapEx database, as a "
    f"share of state output (GSDP). The outcome years are 2005-06 to 2019-20 (285 observations). Seven causes, "
    f"measured by nine variables, enter with a one-year lag in a regression with state and year fixed effects."
)
T(
    f"The evidence is weak for most causes. Only labour productivity in factories, measured as net value added "
    f"per person engaged, has a positive link that is statistically significant at the 5 per cent level "
    f"(wild bootstrap p = {pw(MAIN, 'prod')}). A rise of one standard deviation goes with "
    f"{n2(f(MAIN, 'prod', 'effect'))} percentage points of GSDP more investment. The size of the state economy "
    f"has the largest estimated effect ({n2(f(MAIN, 'size', 'effect'))} points), but it is negative, only "
    f"borderline significant (p = {pw(MAIN, 'size')}), and may partly arise from how the outcome is built. "
    f"Government capital outlay, the fiscal deficit, bank credit, growth, power, roads and factory pay show "
    f"no clear link. Even the productivity result does not survive every check, so we treat it as suggestive "
    f"evidence and not as proof of cause."
)

H("1. Introduction")
T(
    "Investment builds the capacity that future growth depends on. Most studies of private investment in India "
    "look at the country as a whole. Yet states differ greatly, and several possible levers, such as capital "
    "spending, borrowing, power supply and roads, are partly in the hands of state governments. In our data, "
    "five states (Gujarat, Maharashtra, Andhra Pradesh including Telangana, Karnataka and Tamil Nadu) account "
    "for about half (51 per cent) of the all-India value of private projects completed, 2004-05 to 2019-20."
)
T(
    "Our question is: what drives private investment in India, judging from the major states? We give one "
    "average answer across states. We do not estimate a separate answer for each state."
)

H("2. What earlier studies find")
T(
    "National studies disagree on whether public investment helps or hurts private investment. Mitra (2006), "
    "using a structural vector autoregression on annual data for 1969 to 2005, finds that government investment "
    "crowded out private investment. Bahal, Raissi and Tulin (2015) find crowding out over 1950-2012 but "
    "crowding in when the sample starts after 1980. Chhibber and Kalloor (2016) find that the public capital "
    "stock, the real exchange rate, the output gap and credit to the private sector are the key determinants "
    "over 1980-81 to 2013-14."
)
T(
    "Sahoo and Bishnoi (2021), using quarterly data for 2004-05 to 2019-20, link private investment to demand, "
    "public investment, the fiscal deficit, the cost of capital, financial development, business confidence "
    "and uncertainty. Their results on fiscal policy are mixed: in their private investment models the fiscal "
    "deficit has a positive effect and public investment a negative one. Khundrakpam and Jain (2012) find that "
    "credit is one of the important channels through which monetary policy affects output. Singh and "
    "Chakraborty (2026) find that firms invest less when the effective corporate tax rate is higher."
)
T(
    "State-level work is more limited. Mallick (2013) studies 15 states from 1993-94 to 2004-05 and explains "
    "private investment by infrastructure, the gross fiscal deficit, market size and labour productivity. "
    "Bishnoi (2021) studies corporate investment in 16 states from 1999 to 2017, with attention to financial "
    "conditions. Our sample starts where Mallick's ends."
)

H("3. Data")
H("3.1 Investment", 2)
T(
    "The outcome is the cost of private sector projects completed in a state during a financial year (CMIE "
    "CapEx, Flow of Investments, projects completed, ownership: private sector), divided by the state's GSDP at "
    "current prices. CapEx follows individual projects. It does not measure all private spending, for example "
    "small purchases of machinery or most household construction. A project is also counted in the year it is "
    "completed, although the money was spent over earlier years."
)
B(
    [
        "Projects spanning several states (9.9 per cent of the total value) cannot be assigned to a state and "
        "are left out. The 19 states hold 87.8 per cent of the all-India private total.",
        "Telangana is added to Andhra Pradesh in all years, so that the unit stays the same.",
        "A blank entry is read as no completed project (zero). This affects Assam in 2005-06 and 2019-20 and "
        "Bihar in 2009-10 within the estimation years.",
    ]
)
H("3.2 The seven causes", 2)
table(
    "Table 1. Causes, measures, expected signs and sources",
    ["Cause", "Measure", "Expected", "RBI Handbook table"],
    [
        [
            "1. Government capital spending",
            "Capital outlay, % of GSDP",
            "+ (open)",
            "174",
        ],
        ["2. Fiscal deficit", "Gross fiscal deficit, % of GSDP", "-", "164"],
        [
            "3. Bank credit",
            "Credit by scheduled commercial banks at the following end-March, % of GSDP",
            "+",
            "156",
        ],
        ["4. State economy", "Log of real GSDP; real GSDP growth", "+", "21, 22"],
        ["5. Electricity", "Log of power available per person", "+", "138"],
        ["6. Roads", "Log of road length per 100 sq km", "+", "146"],
        [
            "7. Wages and productivity",
            "Log of total emoluments and of net value added, each per person engaged "
            "in factories",
            "pay -, productivity +",
            "123, 124, 127",
        ],
    ],
    [3.6, 6.8, 2.4, 2.8],
)
T(
    "Interest rates and the corporate tax rate are the same in every state in a given year. They cannot be "
    "ranked across states; the year effects absorb them."
)
H("3.3 How the series were joined", 2)
B(
    [
        "GSDP is published on two price bases. For years before 2011-12 we use the 2004-05 base series from the "
        "RBI Handbook 2015-16, scaled for each state by the ratio of the two series in 2011-12. Growth for 2004-05 "
        "comes from the 1999-00 base.",
        "Where Andhra Pradesh and Telangana are reported separately, we add them. For power per person we average "
        "the two, weighted by their 2014-15 populations.",
        "Land area for road density is derived from 2011 Census population and density. Because it does not change "
        "over time, the state effects absorb it and it cannot affect the estimates.",
        "Factory pay and value added are in current rupees. Year effects remove price changes common to all "
        "states, but not differences in inflation between states.",
    ]
)
H("3.4 A first look", 2)
T(
    f"Across the 285 observations, completed private investment averages {n2(st.mean(inv))} per cent of GSDP, "
    f"with a median of {n2(st.median(inv))} per cent and a maximum of {n2(max(inv))} per cent (Gujarat, "
    f"2008-09). The gap between the average and the median shows that a few very large projects create spikes."
)
figure(
    "report/fig1_trend.png",
    "Figure 1. Private completed projects in the 19 states, 2004-05 to 2019-20",
    "Source: CMIE CapEx and RBI; authors' calculations.",
)
figure(
    "report/fig2_states.png",
    "Figure 2. Average completed private investment by state",
    "Source: CMIE CapEx and RBI; authors' calculations.",
)
UNIT = {"invest": "Private completed investment (% GSDP)", **NAME}
rows = []
for v in ["invest"] + order:
    src = used if v == "invest" else [r for r in main if int(r["year"]) <= 2018]
    x = [float(r[v]) for r in src]
    assert len(x) == 285
    rows.append([UNIT[v], n2(st.mean(x)), n2(st.stdev(x)), n2(min(x)), n2(max(x))])
table(
    "Table 2. Summary statistics, 19 states",
    ["Variable", "Mean", "Std. dev.", "Min.", "Max."],
    rows,
    [7.4, 2, 2, 2, 2],
    "Investment: 2005-06 to 2019-20. Causes: 2004-05 to 2018-19. Logs are natural logs.",
)
T(
    "Some source series have visible breaks, which we keep as published: power per person in Andhra Pradesh "
    "rises from 1,003 to 1,718 kilowatt-hours in 2011-12, and road length changes by more than 30 per cent in "
    "a single year 14 times, in nine of the states."
)

H("4. Method")
T("For state i and year t we estimate:")
p = doc.add_paragraph(
    "Investment(i,t) = a(i) + d(t) + b1 X1(i,t-1) + ... + b9 X9(i,t-1) + e(i,t)"
)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.runs[0].italic = True
T(
    "Here a(i) is a state effect, which removes anything about a state that stays fixed, such as location or "
    "history. d(t) is a year effect, which removes events that hit all states together, such as the 2008 "
    "financial crisis, demonetisation, the Goods and Services Tax or changes in the policy rate. Each state is "
    "therefore compared with its own past, relative to other states in the same year. The causes are lagged "
    "one year, which reduces, but does not remove, the problem that investment can itself change the causes."
)
T(
    "Errors are clustered by state. Because 19 clusters are few, ordinary clustered p-values can be too "
    "optimistic, so we rely on wild cluster bootstrap p-values (Cameron, Gelbach and Miller, 2008), with the "
    "null hypothesis imposed, Webb six-point weights and 9,999 replications."
)
T(
    "To rank the causes, we multiply each coefficient by the standard deviation of that variable after state "
    "and year effects are removed. The result is the change in investment, in percentage points of GSDP, that "
    "goes with a typical within-state movement of the cause. We rank by the absolute size of this number. A "
    "rank describes the size of an estimate, not how certain it is."
)

H("5. Results")
rows = [
    [
        str(i),
        NAME[v],
        f"{f(MAIN, v, 'coef'):.3f}",
        f"{f(MAIN, v, 'se'):.3f}",
        f"{f(MAIN, v, 'effect'):+.3f}",
        n3(f(MAIN, v, "p_clustered")),
        pw(MAIN, v),
    ]
    for i, v in enumerate(order, 1)
]
table(
    "Table 3. Main results: private completed investment (% GSDP), 19 states",
    [
        "Rank",
        "Cause (lagged one year)",
        "Coef.",
        "Std. error",
        "Effect",
        "p (clustered)",
        "p (wild)",
    ],
    rows,
    [1.1, 5.4, 1.7, 1.7, 1.7, 1.9, 1.5],
    "285 observations, state and year effects. Effect: change in percentage points of GSDP for a one "
    "standard deviation rise within a state.",
)
figure(
    "report/fig3_effects.png",
    "Figure 3. Estimated effects with 95 per cent confidence intervals",
    "Intervals use clustered standard errors. They can differ from the bootstrap evidence; for economy size "
    "they look more certain than the bootstrap supports.",
)
T(
    f"Productivity. Higher value added per person engaged in factories is followed by more private investment "
    f"(effect {f(MAIN, 'prod', 'effect'):+.2f} points, p = {pw(MAIN, 'prod')}). The sign matches our "
    f"expectation and agrees with the importance Mallick (2013) gives to labour productivity. The effect is "
    f"modest in absolute terms but not small next to a median investment rate of {n2(st.median(inv))} per cent "
    f"of GSDP."
)
T(
    f"Size of the economy. A larger real GSDP is followed by a lower investment rate (effect "
    f"{f(MAIN, 'size', 'effect'):+.2f} points, p = {pw(MAIN, 'size')}). This is the opposite of what we "
    f"expected. It should not be read as large markets repelling investment. GSDP is also in the denominator of "
    f"the outcome, and GSDP moves slowly from year to year, so a state whose output has recently risen tends to "
    f"show a lower ratio unless projects rise just as fast. State effects also mean that the estimate compares "
    f"a state with itself over time, not large states with small ones."
)
T(
    f"Government capital outlay and the fiscal deficit. Neither is statistically distinguishable from zero "
    f"(p = {pw(MAIN, 'capex')} and {pw(MAIN, 'deficit')}). The estimated signs (negative for capital outlay, "
    f"positive for the deficit) differ from our expectations, but the data cannot support either crowding in "
    f"or crowding out at the state level."
)
T(
    f"Bank credit, factory pay, roads, power and growth. Credit has the expected positive sign "
    f"(p = {pw(MAIN, 'credit')}). Factory pay is positive, against expectation (p = {pw(MAIN, 'wage')}), "
    f"perhaps because pay also reflects skills. Roads and power are positive but close to zero, and growth is "
    f"close to zero. None of these is significant. This does not show that they have no effect; with 19 states "
    f"the estimates are too imprecise to say."
)

H("6. How firm are the results?")
H("6.1 Other measures and samples", 2)
rows = []
for v in order:
    rows.append(
        [NAME[v]]
        + [f"{f(tt, v, 'coef'):.3f} ({pw(tt, v)})" for tt in (MAIN, LOG, WIDE, FAC)]
    )
nobs = {tt: row(tt, "size")["n"] for tt in (MAIN, LOG, WIDE, FAC)}
rows.append(["Observations"] + [nobs[tt] for tt in (MAIN, LOG, WIDE, FAC)])
rows.append(
    ["States and territories"]
    + [row(tt, "size")["states"] for tt in (MAIN, LOG, WIDE, FAC)]
)
table(
    "Table 4. Alternative tests: coefficient (wild bootstrap p-value)",
    ["Cause", "Main", "Log of investment", "Wider sample", "Factory investment"],
    rows,
    [5.4, 2.5, 2.7, 2.5, 2.7],
    "Log: log(1 + value of completed projects, Rs million). Factory: gross fixed capital formation in all "
    "factories (RBI Table 130), % of GSDP. Coefficients in the log column are on a different scale.",
)
B(
    [
        f"Log of investment. Using the log of the amount instead of the share of GSDP, nothing is significant, "
        f"and the productivity coefficient turns negative (p = {pw(LOG, 'prod')}). This is the clearest warning "
        f"against reading much into the main result. The three zero cases in the estimation years also weigh "
        f"heavily on a log measure.",
        f"Wider sample. We planned 30 states and union territories. One, Mizoram, lacks earlier factory data, so "
        f"29 remain, with {nobs[WIDE]} observations. Productivity stays positive and significant "
        f"(p = {pw(WIDE, 'prod')}); size stays negative but is not significant.",
        f"Factory investment. With RBI factory investment as the outcome, productivity is again positive "
        f"(p = {pw(FAC, 'prod')}) and size negative (p = {pw(FAC, 'size')}). This series includes government "
        f"factories as well as private ones. It also comes from the same survey as our productivity measure, so "
        f"the two may share measurement errors. It is -0.71 per cent of GSDP for Odisha in 2018-19, a negative "
        f"value that we keep as published.",
    ]
)
H("6.2 Extreme values", 2)
cap = [r for r in OUT if r["test"].startswith("investment capped")]
c99, c95 = "investment capped at percentile 99", "investment capped at percentile 95"
T(
    f"We re-ran the main test 19 times, leaving out one state each time. Size is negative in every run and "
    f"ranks first or second; its coefficient lies between {rng('size', 'coef')[0]:.2f} and "
    f"{rng('size', 'coef')[1]:.2f}, but it is significant at 5 per cent in only {size_sig} runs. Productivity "
    f"is positive in every run and significant in {prod_sig} of 19; it loses significance when "
    f"{', '.join(prod_lost[:-1])} or {prod_lost[-1]} is left out (largest p = {rng('prod', 'p_wild')[1]:.3f}). "
    f"No other variable becomes significant in any run. We also limited the largest investment values to the "
    f"99th and then the 95th percentile. The productivity p-value is then {n3(f(c99, 'prod', 'p_wild', OUT))} "
    f"and {n3(f(c95, 'prod', 'p_wild', OUT))}, and the size p-value {n3(f(c99, 'size', 'p_wild', OUT))} and "
    f"{n3(f(c95, 'size', 'p_wild', OUT))}."
)
H("6.3 Lagged investment (System GMM)", 2)
ni = sorted({int(r["instruments"]) for r in GMM})
a1 = sorted({float(r["ar1_p"]) for r in GMM})
T(
    f"Investment may depend on its own past. We therefore added last year's investment and used System GMM "
    f"(Blundell and Bond, 1998), after removing year averages and collapsing the instruments. Even so, the "
    f"model uses {ni[0]} to {ni[-1]} instruments for only 19 states, and its weighting matrix cannot be "
    f"inverted in the usual way. The expected first-order correlation test is also not significant "
    f"(p = {a1[0]:.2f} to {a1[-1]:.2f}). Too many instruments make the usual validity test unreliable "
    f"(Roodman, 2009). The results, shown in the appendix, differ sharply from the main test: power and pay "
    f"appear positive, while size and productivity vanish. We regard this method as unreliable for our data "
    f"and do not base any conclusion on it. It does, however, show that the findings depend on the method."
)

H("7. Discussion")
T(
    "The main lesson is that the commonly named state-level levers do not show a clear year-to-year link with "
    "completed private investment in this sample. Several reasons are possible. Completed projects reflect "
    "decisions made years earlier, so a one-year lag may be too short. Investment is lumpy, with a few very "
    "large projects. Fixed effects remove all lasting differences between states, which may be where "
    "infrastructure and finance matter most. And 19 states give limited statistical power."
)
T(
    "The productivity link is the most consistent finding: it is positive and significant in the main, wider "
    "and factory tests. But we tested nine variables, so one result near the 5 per cent level could arise by "
    f"chance. A strict adjustment for nine tests would require p below 0.006, which the main result "
    f"(p = {pw(MAIN, 'prod')}) does not meet. It also weakens or disappears in the log test, in some "
    f"leave-one-state-out runs and under System GMM."
)
T(
    "For state policy, the evidence is consistent with the view that investors respond to how productive "
    "existing industry is. It does not tell us which policy would raise productivity, and it does not show "
    "that spending on capital, power or roads is ineffective."
)

H("8. Limits")
B(
    [
        "The results are associations, not proof of cause. Lagging the causes does not rule out reverse or "
        "common influences.",
        "CMIE CapEx tracks projects, not all private investment, and projects spanning several states are "
        "left out.",
        "The answer is an average over major states, each counting about equally, not a statement about any one "
        "state or about India's total.",
        "The factory comparison covers registered factories only and includes government factories.",
        "GSDP combines two price bases; road data end in 2020; the sample stops before the COVID-19 period.",
        "Value added and pay come from factories only and say nothing about farms or services.",
    ]
)

H("9. Conclusion")
T(
    f"Across 19 major states from 2005-06 to 2019-20, we find no strong and stable driver of private "
    f"investment among the seven causes tested. Labour productivity in factories has the most consistent "
    f"positive link, but it is fragile. The size of the state economy ranks first by magnitude with a negative "
    f"sign that is probably partly mechanical. Better answers would need a measure of investment recorded when "
    f"money is spent, longer lags and a longer sample."
)

H("References")
refs = [
    "Bahal, G., Raissi, M. and Tulin, V. (2015). Crowding-out or crowding-in? Public and private investment in "
    "India. IMF Working Paper WP/15/264.",
    "Bishnoi, A. (2021). Drivers of corporate domestic investment: regional analysis for India. Global Business "
    "and Economics Review, 24(2), 147-165.",
    "Blundell, R. and Bond, S. (1998). Initial conditions and moment restrictions in dynamic panel data models. "
    "Journal of Econometrics, 87(1), 115-143.",
    "Cameron, A. C., Gelbach, J. B. and Miller, D. L. (2008). Bootstrap-based improvements for inference with "
    "clustered errors. Review of Economics and Statistics, 90(3), 414-427.",
    "Centre for Monitoring Indian Economy. CapEx database, Flow of Investments (accessed November 2026).",
    "Chhibber, A. and Kalloor, A. (2016). Reviving private investment in India: determinants and policy levers. "
    "NIPFP Working Paper No. 181.",
    "Khundrakpam, J. K. and Jain, R. (2012). Monetary policy transmission in India: a peep inside the black box. "
    "RBI Working Paper Series (DEPR) 11/2012.",
    "Mallick, J. (2013). Private investment in India: regional patterns and determinants. Annals of Regional "
    "Science, 51(2), 515-536.",
    "Mitra, P. (2006). Has government investment crowded out private investment in India? American Economic "
    "Review, 96(2), 337-341.",
    "Reserve Bank of India (2016). Handbook of Statistics on Indian States 2015-16.",
    "Reserve Bank of India (2025). Handbook of Statistics on Indian States 2024-25. Underlying sources include "
    "the Annual Survey of Industries (MoSPI).",
    "Roodman, D. (2009). A note on the theme of too many instruments. Oxford Bulletin of Economics and "
    "Statistics, 71(1), 135-158.",
    "Sahoo, P. and Bishnoi, A. (2021). Investment slowdown in India: role of fiscal-monetary policy and "
    "economic uncertainty. IEG Working Paper No. 439.",
    "Singh, S. and Chakraborty, I. (2026). Tax policy and corporate investment: evidence from Indian firm-level "
    "panel data. Institute of Economic Growth working paper.",
]
for r in refs:
    p = doc.add_paragraph(r)
    p.paragraph_format.left_indent = Cm(1)
    p.paragraph_format.first_line_indent = Cm(-1)
    p.paragraph_format.space_after = Pt(2)

H("Appendix")
H("A. System GMM estimates", 2)
G = {(r["instrument_lags"], r["variable"]): r for r in GMM}
lags = ["2:2", "2:3", "2:4"]
cell = lambda l, v: f"{float(G[l, v]['coef']):.3f} ({float(G[l, v]['p']):.3f})"
rows = [["Investment, previous year"] + [cell(l, "lag(invest, 1)") for l in lags]]
rows += [[NAME[v]] + [cell(l, v) for l in lags] for v in order]
for label, k in (
    ("Instruments", "instruments"),
    ("Hansen p", "hansen_p"),
    ("AR(1) p", "ar1_p"),
    ("AR(2) p", "ar2_p"),
):
    rows.append(
        [label]
        + [
            G[l, "size"][k] if k == "instruments" else n3(float(G[l, "size"][k]))
            for l in lags
        ]
    )
table(
    "Table A1. System GMM: coefficient (p-value). Not relied upon",
    ["Variable", "Lag 2", "Lags 2-3", "Lags 2-4"],
    rows,
    [6.4, 3.1, 3.1, 3.1],
)
H("B. Replication", 2)
T(
    "All estimates come from R (packages fixest and plm). The scripts run in this order: 01_cmie.R, "
    "02_panel.R, check_panel.R, 03_models.R, 04_checks.R. A separate re-reading of the source files and a "
    "separate re-estimation of the fixed effects regressions reproduced the data and results. The CMIE data "
    "are licensed and are not distributed with the code.",
    just=False,
)

doc.save("report/Private_Investment_Report.docx")
print("saved report/Private_Investment_Report.docx")
print("loo size", rng("size", "coef"), size_sig, "prod sig", prod_sig, prod_lost)
