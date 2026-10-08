#!/usr/bin/env python3
"""contract_rules_n.py - Lane D-N transparent rule set (no ML) that labels an 8-K as a CUSTOMER-CONTRACT event.

Input: the text of one document (the primary 8-K for Item 1.01 filings; the 8-K body or its EX-99 press release for
Item 7.01/8.01 announcements found by the full-text sweep). Output: a dict with label, class, direction, counterparty,
value, term, confidence and the named rule hits, so every decision can be audited by a human.

Decision order (first match wins), applied to the Item 1.01 section (plus the items it incorporates by reference) or to
the lead of a press release:
  R1 customer warrant   a warrant whose vesting is tied to the counterparty's purchases/payments (Amazon-AAOI/ALAB,
                        OpenAI-AMD pattern) -> contract, class supply
  R2 lead contract      a contract phrase in the deal sentences (the first sentences with "entered into", "signed",
                        "awarded", ...) and no exclusion phrase there -> contract
  R3 lead exclusion     an exclusion phrase (credit, securities, M&A, employment, indemnification, governance,
                        settlement, office lease) in the deal sentences and no contract phrase -> excluded
  R4 lead conflict      both in the deal sentences -> whichever appears first; a tie goes to excluded
  R5 body vote          neither in the deal sentences -> contract if the section has contract phrases and no exclusion
                        phrases (or at least twice as many), excluded if the reverse, else unclassified
Then direction: seller (the filer provides goods/services/capacity/power) vs buyer (the filer procures); a contract with
buyer direction is relabelled 'procurement' (not a customer-contract event). Class precedence when several contract
phrases hit: capacity > power > supply > customer > other.
Confidence: high = R1, or R2 with seller direction, a counterparty (named or described) and not an amendment; medium =
other seller-direction contracts (R4/R5, amendments, no counterparty); low = direction unknown (in development review
about half of these were the filer buying). The layer-N features count high and medium only.
"""
import html as _html
import re

# ------------------------------------------------------------------ text
_BLOCK = re.compile(r"(?i)<br\s*/?>|</(?:p|div|tr|li|h\d|table|center|font)>")


def html_to_text(raw) -> str:
    s = raw.decode("utf-8", "ignore") if isinstance(raw, (bytes, bytearray)) else str(raw)
    s = re.sub(r"(?is)<(script|style|head|ix:header|xbrli?:[a-z]+)\b.*?</\1>", " ", s)
    s = re.sub(r"(?is)<div[^>]*display:\s*none[^>]*>.*?</div>", " ", s)
    s = _BLOCK.sub("\n", s)
    s = re.sub(r"(?i)</t[dh]>", " ", s)
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    s = _html.unescape(s).replace("\xa0", " ").replace("​", " ")
    s = s.replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'")
    s = s.replace("–", "-").replace("—", "-")
    s = re.sub(r"[ \t\r\f\v]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    return s.strip()


_HEAD = re.compile(r"(?im)^[ \"]*item\s*(\d{1,2})\s*\.\s*(\d{2})\b\.?(?!\s*(?:of|hereof|above|below|and|to|in|is|,|\)))")
_HEAD_ANY = re.compile(r"(?i)\bitem\s*(\d{1,2})\s*\.\s*(\d{2})\b\.?\s*(?=[A-Z])")


def item_sections(text: str) -> dict:
    """{item code: section text} from each item heading to the next heading. Headings are 'Item x.xx' at a line start;
    when a document has none (run-in layout), any 'Item x.xx' followed by a capitalised title is used."""
    heads = [(m.start(), f"{int(m.group(1))}.{m.group(2)}") for m in _HEAD.finditer(text)]
    if not any(c in ("1.01", "7.01", "8.01") for _, c in heads):
        heads = [(m.start(), f"{int(m.group(1))}.{m.group(2)}") for m in _HEAD_ANY.finditer(text)
                 if not re.match(r"(?i)\s*of\s", text[m.end():m.end() + 4])]
    out = {}
    for k, (pos, code) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(text)
        sec = text[pos:end]
        sig = re.search(r"(?i)\n\s*SIGNATURES?\b", sec)
        if sig:
            sec = sec[:sig.start()]
        if code not in out or len(sec) > len(out[code]):
            out[code] = sec
    return out


_ABBR = re.compile(r"\b(Inc|Corp|Co|Ltd|L\.P|LP|N\.A|No|Nos|U\.S|S\.A|Mr|Ms|Dr|St|Jr|Sr|LLC|L\.L\.C|plc|N\.V|B\.V|S\.p\.A|A\.G|S\.E|approx|vs|e\.g|i\.e|etc)\.")


_INITIAL = re.compile(r"\b([A-Z])\.(?=\s?[A-Z])")   # J.P. Morgan, U.S. Bank: initials do not end a sentence


def sentences(text: str):
    t = _ABBR.sub(lambda m: m.group(1).replace(".", "\x00") + "\x00", text.replace("\n", " "))
    t = _INITIAL.sub(lambda m: m.group(1) + "\x00", t)
    parts = re.split(r"(?<=[.;])\s+(?=[A-Z\"(])", t)
    return [p.replace("\x00", ".").strip() for p in parts if p.strip()]


DEAL_VERB = re.compile(r"(?i)\b(?:entered into|enter into|entering into|executed|signed|signing|agreed to|awarded|"
                       r"received (?:a|an|the)?\s*(?:purchase )?orders?|selected|amended|amendment|extended|expanded|"
                       r"announc(?:ed|es|ing) (?:that|a|an|the)|issued to|committed to)\b")

# ------------------------------------------------------------------ lexicons (name, regex); every hit is reported
CONTRACT = [
    ("capacity", "colocation", r"\bco-?location\b"),
    ("capacity", "hosting agreement/services", r"\bhosting (?:agreement|services|contract|arrangement|capacity)"),
    ("capacity", "data center lease", r"\bdata ?cent(?:er|re) leases?\b|\bdata ?cent(?:er|re) lease agreements?"),
    ("capacity", "lease of MW / data center", r"\blease[sd]?\b[^.;]{0,120}?(?:\bMW\b|megawatts?|critical IT|\bdata ?cent(?:er|re)s?\b)"),
    ("capacity", "MW of IT load", r"\b(?:MW|megawatts?)\b[^.;]{0,40}?\bIT (?:load|capacity)|\bcritical IT\b"),
    ("capacity", "cloud/compute capacity", r"\b(?:cloud computing|compute|computing|GPU|AI|HPC) (?:capacity|infrastructure capacity)\b|"
                                            r"\breserved capacity\b|\bGPU (?:infrastructure|cloud|clusters?|services)\b"),
    ("capacity", "cloud services agreement", r"\bcloud (?:services?|computing) agreements?"),
    ("capacity", "AI infrastructure / compute agreement", r"\b(?:AI|HPC|GPU|compute|cloud|digital) infrastructure (?:agreements?|contracts?|leases?|services)\b|"
                                                          r"\b(?:AI|GPU) cloud (?:agreements?|contracts?|services|platform)\b|\bcompute (?:agreements?|contracts?)\b"),
    ("power", "power purchase agreement", r"\b(?:virtual )?power purchase agreements?\b|\bV?PPAs?\b"),
    ("power", "energy/electricity supply", r"\b(?:energy|electricity|electric|power) (?:supply|sales?|services|purchase|offtake) (?:agreement|contract)s?\b"),
    ("power", "power offtake", r"\boff-?take\b[^.;]{0,60}?\b(?:power|energy|electricity|MW|megawatts?)\b|\b(?:power|energy|electricity)\b[^.;]{0,40}?\boff-?take"),
    ("power", "tolling / capacity purchase", r"\btolling agreement|\bcapacity purchase agreement|\bresource adequacy"),
    ("supply", "supply agreement", r"(?<!collaboration and )(?<!clinical )(?<!trial )\b(?:master |long[- ]term |exclusive |strategic |multi-?year )?supply (?:and purchase )?agreements?\b|\bpurchase and supply agreement"),
    ("supply", "long-term agreement", r"\blong[- ]term (?:purchase |sales? |supply )?agreements?\b|\bLTAs?\b"),
    ("supply", "offtake agreement", r"\boff-?take (?:agreement|contract)s?\b"),
    ("supply", "take-or-pay", r"\btake[- ]or[- ]pay\b"),
    ("supply", "product purchase agreement", r"\b(?:product|equipment|wafer|module|component|material|system|unit|vehicle|turbine|transformer|chip|GPU|server)s? (?:purchase|sales?) agreements?\b"),
    ("supply", "purchase order", r"\bpurchase orders?\b"),
    ("supply", "volume purchase / capacity reservation", r"\bvolume purchase agreement|\bcapacity reservation|\bprepayment agreement|\bcapacity commitment"),
    ("supply", "manufacturing agreement", r"\b(?:contract )?manufacturing (?:services |supply )?agreement"),
    ("customer", "master services agreement", r"\bmaster services agreements?|\bMSA\b"),
    ("customer", "statement of work", r"\bstatements? of work\b|\bSOW\b"),
    ("customer", "order form", r"\border forms?\b"),
    ("customer", "services agreement", r"\b(?:professional |managed |engineering |technical |construction |EPC |maintenance |operations and maintenance |O&M )?services agreements?\b"),
    ("customer", "EPC contract", r"\bengineering, procurement,? and construction|\bEPC (?:contract|agreement)s?"),
    ("customer", "contract award", r"\bawarded\b[^.;]{0,60}?\bcontract|\bcontract award|\btask order|\bIDIQ\b"),
    ("customer", "customer / master purchase agreement", r"\b(?:customer|client) agreements?|\bmaster (?:purchase|sales?) agreements?"),
    ("other", "collaboration / development", r"\b(?:joint )?(?:collaboration|development|co-development) agreements?|\bstrategic (?:collaboration|alliance|partnership)|"
                                             r"\bclinical (?:trial )?(?:collaboration and )?supply agreements?|\bcollaboration and supply agreements?"),
    ("other", "license", r"\blicen[cs](?:e|ing) agreements?"),
    ("other", "distribution / reseller", r"(?<!separation and )\b(?:distribution|distributor|reseller|resale|marketing|teaming) agreements?"),
    ("other", "framework / MOU / LOI", r"\bframework agreements?|\bmemorandum of understanding|\bletter of intent|\bMOU\b|\bLOI\b|\bterm sheet"),
]
EXCLUDE = [
    ("credit", "credit / loan", r"\bcredit agreements?|\bcredit facilit|\bloan agreements?|\bterm loans?\b|\brevolving\b|\bline of credit|"
                                r"\bdelayed draw|\blenders?\b|\badministrative agent|\bfacility agreement|\bloan and security|"
                                r"\bpromissory notes?|\bborrow(?:er|ers|ing|ings)\b|\bbridge (?:loan|facility)|\bletters? of credit|"
                                r"\bfinance agreement|\bdebt financing|\bsenior secured debt|\baggregate principal amount|\bprincipal amount of|"
                                r"\b(?:project|construction|project-level|equity|bridge) financing\b"),
    ("credit", "notes / indenture", r"\bindentures?\b|\bnote purchase agreement|\bsenior (?:secured |unsecured )?notes|\bconvertible (?:senior )?notes|"
                                    r"\bnotes due\b|\bdebentures?\b|\bcommercial paper"),
    ("credit", "security / guarantee / hedge", r"\bsecuriti[sz]ation|\breceivables (?:purchase|financing)|\bswap (?:agreement|transaction)|\bforbearance|"
                                               r"\bguarant(?:y|ee) agreement|\bsecurity agreement|\bpledge agreement|\bintercreditor|\bfinancing agreement|"
                                               r"\brepurchase agreement|\bcapped call"),
    ("securities", "securities offering", r"\bunderwriting agreement|\bunderwriters?\b|\bsecurities purchase agreement|\bequity distribution agreement|"
                                          r"\bat[- ]the[- ]market|\bsales agreement\b|\bplacement agen|\bprivate placement|\bregistered direct|"
                                          r"\bsubscription agreement|\bregistration rights|\bpre-?funded|\bpublic offering|\bexchange agreement|"
                                          r"\bequity purchase (?:agreement|facility)|\bstandby equity|\bforward sale agreements?|"
                                          r"\bdistribution agreement\b[^;]{0,250}?\b(?:shares|common stock|sales agents?|forward purchasers?)\b|\bsales agents?\b|"
                                          r"\bnet proceeds\b|\bthe Offering\b|\bprepaid advance|\bequity line|\bcommitted equity|\bunit purchase agreement|\bpreferred (?:equity|units?|stock) (?:investment|purchase|financing)|\bpurchase commitment (?:of|by) (?:the )?investor|\bpurchase agreement\b[^.;]{0,100}?\b(?:shares|notes|securities|debentures|preferred stock)\b"),
    ("mna", "merger / acquisition", r"\bmerger agreement|\bplan of merger|\bbusiness combination|\basset purchase agreement|"
                                    r"\b(?:membership|equity|partnership) interests? purchase agreement|\bshare purchase agreement|\bstock purchase agreement|"
                                    r"\bpurchase and sale agreement|\bsale and purchase agreement|\bshare and unit purchase|\btender offer|\barrangement agreement|\bcontribution agreement|"
                                    r"\btransition services agreement|\bto acquire (?:all|substantially all)|\bacquisition of (?:all|substantially all)|"
                                    r"\bseparation and distribution agreement|\btax matters agreement|\bemployee matters agreement|\bspin-?off\b|"
                                    r"\b(?:will|to|agreed to) acquire\b[^.;]{0,100}?\b(?:business|facilit(?:y|ies)|assets|subsidiar|operations)\b|"
                                    r"\b(?:sale|divestiture|disposition) of (?:the |its |our )?(?:\w+ ){0,4}?(?:business|segment|division|assets|facility|subsidiary)\b|"
                                    r"\b(?:to|will|agrees? to|agreed to) acquire (?-i:[A-Z])|\bcomplete[sd]? (?:the |its )?acquisition\b|\bacquisition of (?-i:[A-Z][a-z]+)"),
    ("investment", "investment / JV / holder agreements", r"\binvestment agreements?|\bjoint venture agreements?|\b(?:stockholders|shareholders|investor rights) agreements?|"
                                                          r"\bnon-?competition agreements?|\b(?:limited liability company|LLC|operating|limited partnership) agreements?|"
                                                          r"\bjoint venture\b|\b(?-i:JV)\b|\bequity investment|\bstrategic investment|\binvest(?:s|ed)? \$"),
    ("related", "related-party / management", r"\b(?:management|administrative|omnibus|shared|sponsor) services agreements?|\bmanagement agreement\b|"
                                              r"\brelated[- ]part(?:y|ies)\b|\bexternal manager|\bbuying agency"),
    ("employment", "employment / severance", r"\bemployment agreements?|\boffer letter|\bseverance|\bseparation (?:agreement|and release)|"
                                             r"\bretention (?:agreement|award|bonus)|\bchange[- ]in[- ]control|\bconsulting agreements?|"
                                             r"\bexecutive (?:officer|chairman)|\bchief (?:executive|financial|operating|technology|accounting) officer"),
    ("indemnification", "indemnification", r"\bindemnification agreements?"),
    ("governance", "governance", r"\bcooperation agreements?|\b(?:voting|support|nomination|standstill) agreements?|\brights agreements?|\bstockholder rights plan"),
    ("settlement", "settlement / litigation", r"\bsettlement agreements?|\bsettle(?:d|ment) (?:of )?(?:the )?(?:litigation|lawsuit|claims)|"
                                              r"\b(?:legal|administrative) (?:and administrative )?disputes|\blitigation\b|\blawsuits?\b|\bpatent infringement|"
                                              r"\brelease (?:the other party |each other )?from (?:any |all )?claims"),
    ("lessee", "office lease / sublease", r"\b(?:office|headquarters|corporate) (?:space|lease|facility)|\bsublease"),
]
_C = [(cls, name, re.compile(rx, re.I if name not in ("MSA", "SOW") else 0)) for cls, name, rx in CONTRACT]
_X = [(cat, name, re.compile(rx, re.I)) for cat, name, rx in EXCLUDE]
# acronyms must stay case-sensitive
for i, (cls, name, rx) in enumerate(_C):
    if any(a in rx.pattern for a in (r"\bMSA\b", r"\bSOW\b", r"\bLTAs?\b", r"\bMOU\b", r"\bLOI\b", r"\bIDIQ\b", r"\bV?PPAs?\b", r"\bMW\b")):
        _C[i] = (cls, name, re.compile(rx.pattern.replace(r"\bMSA\b", r"\b(?-i:MSA)\b").replace(r"\bSOW\b", r"\b(?-i:SOW)\b")
                                       .replace(r"\bLTAs?\b", r"\b(?-i:LTAs?)\b").replace(r"\bMOU\b", r"\b(?-i:MOU)\b")
                                       .replace(r"\bLOI\b", r"\b(?-i:LOI)\b").replace(r"\bIDIQ\b", r"\b(?-i:IDIQ)\b")
                                       .replace(r"\bV?PPAs?\b", r"\b(?-i:V?PPAs?)\b"), re.I))
CLASS_ORDER = ["capacity", "power", "supply", "customer", "other"]
CUSTOMER_WARRANT = re.compile(r"(?i)\bwarrant\b[^;]{0,600}?\bvest(?:s|ed|ing)?\b[^;]{0,400}?\b(?:purchases?|payments?|spend|orders?)\b"
                              r"[^;]{0,120}?\b(?:by|of|from)\b")
AMENDMENT = re.compile(r"(?i)\b(?:amendment|amended and restated|amends|extension)\b")


ACRONYM_NEEDS = {"MSA": r"(?i)master services? agreement", "SOW": r"(?i)statements? of work", "LTA": r"(?i)long[- ]term (?:\w+ )?agreement",
                 "LTAs": r"(?i)long[- ]term (?:\w+ )?agreement", "PPA": r"(?i)power purchase", "PPAs": r"(?i)power purchase",
                 "VPPA": r"(?i)power purchase", "VPPAs": r"(?i)power purchase"}


def hits(text, lex, context=None):
    """All lexicon matches as (pos, class, name, text). An acronym (MSA, SOW, LTA, PPA) counts only when its expansion
    appears in the context (a 'Prepaid Advance Agreement (PPA)' is not a power purchase agreement)."""
    ctx = context if context is not None else text
    out = []
    for cls, name, rx in lex:
        for m in rx.finditer(text):
            need = ACRONYM_NEEDS.get(m.group(0).strip())
            if need and not re.search(need, ctx):
                continue
            out.append((m.start(), cls, name, m.group(0)))
    return sorted(out)


DECISIVE = ("settlement", "mna", "investment", "related")


# ------------------------------------------------------------------ parties, value, term
LARGE = [  # (group, regex on a party name or nearby text); kept in docs/FEATURES_N.md
    ("hyperscaler", r"\bMicrosoft\b|\bAmazon\b|\bAWS\b|\bAmazon Web Services\b|\bGoogle\b|\bAlphabet\b|\bMeta Platforms\b|\bMeta\b|\bFacebook\b|\bOracle\b"),
    ("hyperscaler_unnamed", r"\bhyperscalers?\b|\binvestment[- ]grade (?:hyperscaler|tenant|customer|counterparty)|\bFortune (?:10|50|100)\b"),
    ("ai_lab", r"\bOpenAI\b|\bAnthropic\b|\bxAI\b|\bX\.AI\b"),
    ("big_tech", r"\bApple\b|\bTesla\b|\bNVIDIA\b|\bNvidia\b|\bCoreWeave\b"),
    ("telco", r"\bAT&T\b|\bVerizon\b|\bT-Mobile\b|\bSprint\b|\bComcast\b|\bCharter Communications\b|\bLumen\b|\bCenturyLink\b|\bDISH\b|\bEchoStar\b|\bVodafone\b|\bDeutsche Telekom\b"),
    ("utility", r"\bNextEra\b|\bFlorida Power (?:&|and) Light\b|\bDuke Energy\b|\bSouthern Company\b|\bGeorgia Power\b|\bAlabama Power\b|\bDominion Energy\b|"
                r"\bAmerican Electric Power\b|\bAEP\b|\bExelon\b|\bCommonwealth Edison\b|\bXcel Energy\b|\bEntergy\b|\bPacific Gas (?:&|and) Electric\b|\bPG&E\b|"
                r"\bSouthern California Edison\b|\bEdison International\b|\bSempra\b|\bSan Diego Gas\b|\bConsolidated Edison\b|\bCon Edison\b|\bNational Grid\b|"
                r"\bPPL\b|\bFirstEnergy\b|\bAmeren\b|\bDTE\b|\bConsumers Energy\b|\bEvergy\b|\bWEC Energy\b|\bConstellation\b|\bVistra\b|"
                r"\bTennessee Valley Authority\b|\bTVA\b|\bArizona Public Service\b|\bPacifiCorp\b|\bNV Energy\b|\bAvangrid\b|\bEversource\b|\bCenterPoint\b|\bOncor\b"),
]
_LARGE = [(g, re.compile(rx)) for g, rx in LARGE]
BANKS = re.compile(r"(?i)\b(?:J\.\s?P\.\s?Morgan|JPMorgan|Goldman,? Sachs|Morgan Stanley|Barclays|BofA|Bank of America|Merrill Lynch|Citigroup|Citibank|"
                   r"Wells Fargo|RBC|Credit Suisse|UBS|Deutsche Bank|Jefferies|Stifel|Cowen|B\. Riley|Cantor|BMO|Mizuho|MUFG|SMBC|KeyBanc|KeyBank|"
                   r"TD Securities|Raymond James|Piper|Oppenheimer|Roth Capital|Canaccord|H\.C\. Wainwright|Maxim Group|ThinkEquity|A\.G\.P\.|Needham|"
                   r"William Blair|Truist|SunTrust|Scotia|CIBC|Evercore|Lazard|BNP Paribas|Societe Generale|HSBC|Regions|PNC|U\.S\. Bank|Fifth Third|"
                   r"Huntington|Citizens Bank|Capital One|Santander|ING|Natixis|Credit Agricole|Northland|Craig-Hallum|Lake Street|Ladenburg|"
                   r"Alliance Global|EF Hutton|Benchmark|D\.A\. Davidson|Baird|Janney|Siebert|Loop Capital|Academy Securities|Drexel Hamilton|"
                   r"BTIG|Macquarie|Nomura|Daiwa|BNY Mellon|Bank of New York|Wilmington Trust|Computershare|Citadel|Yorkville|YA II|Lincoln Park|"
                   r"Keystone Capital|Tumim|GEM Global|White Lion|Aspire Capital|Alumni Capital|Arena Investors|Streeterville|Hudson Bay|"
                   r"Armistice|Iroquois|Sabby|Anson|Lind Global|Ionic Ventures|CVI Investments)\b")
BACKSTOP_CTX = re.compile(r"(?i)backstop|guarant|on behalf of|affiliate|parent|subsidiary of|end[- ]user|ultimate customer|tenant")

_NAME = r"[A-Z][A-Za-z0-9&.,'\-/ ]{1,90}?"
_STOP = r"(?=\s*\(|,\s*(?:a|an|the|which|who|as|its)\s|\s+(?:to|for|pursuant|under|that|which|whereby|regarding|relating|in connection|on|effective|dated|and the Company)\b|[.;:]|$)"
CP_PATTERNS = [
    ("and_X_entered", re.compile(r"\band\s+(" + _NAME + r")\s*\(\s*\"[^\"]{1,40}\"\s*\)\s*(?:have\s+|has\s+)?(?:entered into|executed|signed)")),
    ("with_X", re.compile(r"(?:entered into|executed|signed|agreement|lease|contract|order|amendment)[^.;]{0,260}?\bwith\s+(?:a subsidiary of\s+|an affiliate of\s+)?(" + _NAME + r")" + _STOP)),
    ("between_and_X", re.compile(r"\b(?:by and )?(?:between|among)\s+[^;]{2,160}?\s+and\s+(" + _NAME + r")" + _STOP)),
    ("issued_to_X", re.compile(r"\b(?:issued|granted|sold) to\s+(" + _NAME + r")" + _STOP)),
    ("to_X", re.compile(r"\b(?:provide|supply|sell|deliver|lease|host)\b[^.;]{0,100}?\bto\s+(" + _NAME + r")" + _STOP)),
]
UNNAMED = re.compile(r"(?i)\b(?:a|an|one of the|its|our)\s+((?:(?:leading|large|major|new|existing|U\.S\.[- ]based|US[- ]based|global|"
                     r"Fortune \d+|investment[- ]grade|high[- ]investment[- ]grade|top|tier[- ]1|multinational)\s+)*(?:hyperscalers?|cloud (?:service )?providers?|"
                     r"technology compan(?:y|ies)|customers?|tenants?|utilit(?:y|ies)|automakers?|OEMs?|semiconductor compan(?:y|ies)))")
_BAD_CP = re.compile(r"(?i)^(?:the |a |an )?(?:securities and exchange commission|exchange commission|commission|sec|nasdaq|nyse|internal revenue|company|registrant|borrower|lenders?|agent|parent|purchaser|seller|buyer|investors?|holders?|"
                     r"agreement|lease|contract|exhibit|item|section|form|board|directors?|stockholders?|shareholders?|certain|such|each|its|their|"
                     r"respect|effect|regard|reference|this|these|all|any|one|two|three|its affiliates|the terms|terms)\b")
_ORG_SUFFIX = re.compile(r"\b(?:Inc|Corp|Corporation|Company|Co|LLC|L\.L\.C|Ltd|Limited|LP|L\.P|plc|PLC|N\.V|B\.V|GmbH|AG|S\.A|SE|Holdings|Group|Partners|Trust|Authority|Platforms|Technologies)\b\.?")


def clean_party(s: str) -> str:
    s = re.sub(r"\s+", " ", s or "").strip(" ,;:-\"'")
    s = re.sub(r"^(?:the|its|a|an)\s+", "", s, flags=re.I)
    s = re.sub(r",?\s*(?:a|an)\s+[A-Z][a-z]+ (?:corporation|limited liability company|company|partnership)$", "", s)
    s = s.strip(" ,;")
    if re.search(r"\b(?:Inc|Corp|Co|Ltd|Bhd|Pte|L\.P|N\.V|S\.A|S\.p\.A|A\.G|L\.L\.C|N\.A|B\.V)$", s):
        s += "."
    return s


def _is_self(name, filer):
    n = name.lower()
    if re.search(r"(?i)\b(?:subsidiar|the company|registrant|our|we)\b", n):
        return True
    if filer:
        toks = [t for t in re.findall(r"[a-z0-9]+", filer.lower()) if t not in ("inc", "corp", "corporation", "co", "ltd", "the", "holdings", "group", "llc", "plc", "company", "technologies", "international")]
        if toks and toks[0] in re.findall(r"[a-z0-9]+", n)[:3]:
            return True
    return False


ALIAS_DEF = re.compile(r"(" + _NAME + r")\s*\(\s*(?:the\s+|each,?\s+an?\s+|together,?\s+the\s+|collectively,?\s+the\s+|as\s+)?\"([^\"]{1,40})\"\s*\)")
ROLE_WORDS = re.compile(r"(?i)^(?:the\s+)?(?:parent|warrantholder|holder|customer|tenant|supplier|licensee|licensor|landlord|lessee|lessor|"
                        r"counterparty|investor|purchaser|buyer|seller|vendor|offtaker|client|provider|contractor|partner)s?$")


def alias_map(section: str) -> dict:
    out = {}
    for m in ALIAS_DEF.finditer(section[:8000]):
        name, alias = clean_party(m.group(1)), m.group(2).strip()
        name = re.split(r"(?i)\b(?:with|and|between|among|by|to|of|on|that|from)\s+(?=[A-Z])", name)[-1] if not name.lower().startswith(("a ", "an ")) else name
        if alias and alias not in out and name:
            out[alias] = name
    return out


def resolve_alias(cand: str, amap: dict) -> str:
    for _ in range(3):
        c = cand.strip()
        if c in amap:
            cand = amap[c]
            continue
        m = re.search(r"(?i)subsidiary of\s+(.+)$", c)
        if m:
            cand = clean_party(m.group(1))
            continue
        break
    return clean_party(cand)


def find_counterparty(lead: str, section: str, filer: str):
    amap = alias_map(section)
    for txt in (lead, section[:2500]):
        for pname, rx in CP_PATTERNS:
            for m in rx.finditer(txt):
                cand = resolve_alias(clean_party(m.group(1)), amap)
                if ROLE_WORDS.match(cand):
                    continue
                pre = txt[max(0, m.start(1) - 90):m.start(1)].lower()
                own_sub = re.search(r"(?:its|our|the company's|wholly[- ]owned|indirect|direct)\s+(?:\w+\s+){0,2}subsidiar(?:y|ies)\s*,?\s*$", pre[-60:])
                if len(cand) < 2 or _BAD_CP.match(cand) or _is_self(cand, filer) or own_sub:
                    continue
                if not (_ORG_SUFFIX.search(cand) or any(rx2.search(cand) for _, rx2 in _LARGE) or len(cand.split()) <= 4):
                    continue
                return cand, pname
    m = UNNAMED.search(lead) or UNNAMED.search(section[:2500])
    if m:
        return "unnamed " + m.group(1).lower(), "unnamed"
    return None, None


def large_group(counterparty, section, filer=""):
    own = filer.lower()
    for m in ALIAS_DEF.finditer(section[:8000]):   # the filer's defined subsidiaries count as own names
        post = section[m.end():m.end() + 160].lower()
        if re.search(r"subsidiar(?:y|ies) of (?:the company|" + re.escape((re.findall(r"[a-z0-9&]+", own) or ["the company"])[0]) + ")", post) \
                or re.search(r"\b(?:the )?\"?company\"?$", m.group(2).lower()):
            own += " " + m.group(1).lower() + " " + m.group(2).lower()
    if counterparty:
        for g, rx in _LARGE:
            m = rx.search(counterparty)
            if m and m.group(0).lower() not in own:
                return g, "counterparty"
    for g, rx in _LARGE:  # backstop / parent / end user named near the deal
        for m in rx.finditer(section[:4000]):
            if m.group(0).lower() in own:
                continue
            ctx = section[max(0, m.start() - 200):m.end() + 200]
            if BACKSTOP_CTX.search(ctx):
                return g, "backstop/parent"
    return None, None


_AMT = re.compile(r"(?i)(?:US)?\$\s?(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s*(billion|million|thousand|bn|mm|mn|m|b)?\b")
VALUE_CUE = re.compile(r"(?i)contract(?:ed)? value|total value|aggregate|total of|in total|combined|committed to pay|commit(?:ment|ted)|revenue|"
                       r"payments?|purchases?|worth|valued at|value of|minimum|backlog|orders?|award|consideration|\brent\b|fees|"
                       r"expected to generate|contract(?:ed)? revenue|total contract|over the (?:initial )?term|through (?:20\d\d|the)")
VALUE_STRONG = re.compile(r"(?i)contract(?:ed)? value|total value|total contract|aggregate|committed to pay|contracted revenue|total of|in total|combined")
VALUE_BAD = re.compile(r"(?i)\bloans?\b|credit|\bnotes?\b|facilit|borrow|offering|per share|exercise price|capital expenditure|capex|financ|"
                       r"proceeds|\bdebt\b|interest|par value|invest|equity|valuation|market cap|warrant shares|\bpenalt|liquidated damages|"
                       r"termination fee|breakup|purchase price of the|net loss|net income|cash and cash")


def amounts(section: str):
    out = []
    for m in _AMT.finditer(section):
        num = float(m.group(1).replace(",", ""))
        unit = (m.group(2) or "").lower()
        mult = {"billion": 1e3, "bn": 1e3, "b": 1e3, "million": 1.0, "mm": 1.0, "mn": 1.0, "m": 1.0, "thousand": 1e-3}.get(unit)
        if mult is None:
            mult = 1e-6  # raw dollars
        usd_m = num * mult
        if usd_m < 1.0:
            continue
        sent_start = max(section.rfind(". ", 0, m.start()), section.rfind("\n", 0, m.start()), m.start() - 220)
        pre = section[max(0, sent_start):m.start()]
        post = section[m.end():m.end() + 60]
        out.append({"usd_m": usd_m, "pos": m.start(), "pre": pre, "post": post,
                    "cue": bool(VALUE_CUE.search(pre) or VALUE_CUE.search(post[:40])),
                    "strong": bool(VALUE_STRONG.search(pre[-160:])),
                    "bad": bool(VALUE_BAD.search(pre[-90:]) or VALUE_BAD.search(post[:35])),
                    "up_to": bool(re.search(r"(?i)up to(?: approximately| a total of| an aggregate of)?\s*$", pre[-40:])),
                    "option": bool(OPTION_PRE.search(pre[-110:]) or OPTION_POST.search(post[:70]))})
    return out


OPTION_PRE = re.compile(r"(?i)renewals?\b|extension options?|options? to extend|if (?:all )?(?:the )?(?:renewal |extension )?options|potential(?:ly)?\b|"
                        r"could (?:reach|exceed|grow)|pipeline")
OPTION_POST = re.compile(r"(?i)^\W*(?:\w+\s+){0,3}?(?:including|with|assuming|if)\s+(?:all\s+)?(?:the\s+)?(?:renewal|extension|option)")


def disclosed_value(section: str):
    """Largest qualifying dollar amount in USD millions (a contract-value cue nearby, no financing cue). Amounts listed
    as (i) ... (ii) ... in one sentence are summed (two leases, two orders)."""
    am = [a for a in amounts(section) if a["cue"] and not a["bad"]]
    if not am:
        return None, None
    base = [a for a in am if not a["option"]]   # the base-term value wins over with-renewals / potential figures
    am = base or am
    strong = [a for a in am if a["strong"]]
    pool = strong or am
    best = max(pool, key=lambda a: a["usd_m"])
    # (i)/(ii) enumeration in the sentence holding the best amount -> sum the qualifying amounts of that sentence
    s0 = max(section.rfind(". ", 0, best["pos"]), 0)
    s1 = section.find(". ", best["pos"])
    s1 = len(section) if s1 < 0 else s1
    sent = section[s0:s1]
    if re.search(r"\(i\)", sent) and re.search(r"\(ii\)", sent):
        same = [a for a in am if s0 <= a["pos"] <= s1]
        if len(same) >= 2:
            return round(sum(a["usd_m"] for a in same), 3), "sum"
    return round(best["usd_m"], 3), ("up_to" if best["up_to"] else "stated")


_NUMW = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
         "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
         "eighteen": 18, "nineteen": 19, "twenty": 20, "twenty-five": 25, "thirty": 30, "forty": 40}
_TERM = [
    re.compile(r"(?i)\b(?:[a-z\-]+\s*)?\(?(\d{1,2}(?:\.\d)?)\)?[- ]year\b[^.;]{0,40}?\bterm|\bterm\b[^.;]{0,60}?\(?(\d{1,2}(?:\.\d)?)\)?[- ]?years?\b"),
    re.compile(r"(?i)\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|twenty-five|thirty|forty)[- ]year\b[^.;]{0,40}?\b(?:term|agreement|lease|contract|deal|commitment)"),
    re.compile(r"(?i)\bterm of (?:approximately |up to )?(?:[a-z\-]+\s*)?\(?(\d{1,2}(?:\.\d)?)\)?\s*years?"),
    re.compile(r"(?i)\b(\d{2,3})[- ]month (?:initial |base )?term|\bterm of (?:approximately )?(\d{2,3}) months"),
    re.compile(r"(?i)\b(\d{1,2})[- ]year (?:[a-z\-]+ ){0,3}(?:lease|agreement|contract|PPA|deal|commitment|order)s?\b"),
]


def term_years(section: str, filed_year=None):
    for k, rx in enumerate(_TERM):
        m = rx.search(section)
        if not m:
            continue
        g = next((x for x in m.groups() if x), None)
        if g is None:
            continue
        v = _NUMW.get(g.lower()) if not re.match(r"\d", g) else float(g)
        if v is None:
            continue
        if k == 3:
            v = v / 12.0
        if 0.5 <= v <= 40:
            return float(v)
    if filed_year:
        m = re.search(r"(?i)\b(?:term|committed|commitment|through|until)\b(?:[^.;]|\.(?=\d)){0,100}?\bthrough (?:[A-Z][a-z]+ \d{1,2}, )?(20\d\d)\b", section)
        if m:
            v = int(m.group(1)) - int(filed_year)
            if 1 <= v <= 40:
                return float(v)
    return None


# ------------------------------------------------------------------ direction
_SELL_T = [
    r"\b(?:{S})\b(?:\s*\([^)]{{0,60}}\))?\s+(?:\w+\s+){{0,2}}?(?:will|shall|agreed to|agrees to|has agreed to|is to|would|is required to)\s+(?:provide|supply|sell|deliver|manufacture|host|lease|license)\b",
    r"\b(?:purchases?|orders?|payments?|spend)\b[^.;]{{0,60}}?\bby (?:or on behalf of )?(?!(?:{S})\b)(?-i:[A-Z\"])",
    r"\b(?:to be )?(?:paid|payable) by (?!(?:{S})\b)(?-i:[A-Z])|\bcommitted to pay (?:{S})\b|\bpay (?:{S})\b|\bfrom (?:{S})\b|\bcustomer of (?:{S})\b|\b(?:{S})'s? customer|\bour customer|"
    r"\bis a (?:new |key |significant |major |large |existing )?customer\b|\bto purchase\b[^.;]{{0,80}}?\bfrom (?:{S})\b",
    r"\blease\b[^.;]{{0,140}}?\bto (?!(?:{S})\b)(?-i:[A-Z])",
    r"\b(?:provide|supply|sell|host)\b[^.;]{{0,120}}?\bto (?!(?:{S})\b)(?-i:[A-Z])",
    r"\b(?:{S}) (?:will|shall|is entitled to|expects to) receive\b",
    r"\bto host (?!(?:{S})\b)(?-i:[A-Z])|\bto deliver\b[^.;]{{0,120}}?\b(?:MW|megawatts?|capacity|infrastructure)\b",
    r"\blease\b[^.;]{{0,200}}?\b(?:at|on) (?:{S})'s?\b[^.;]{{0,60}}?\b(?:data ?cent(?:er|re)|campus|facility|site)s?\b",
    r"\b(?:selected|chosen|awarded) (?:{S})\b|\b(?:{S}) (?:was|has been|have been) (?:awarded|selected|chosen)",
]
_BUY_T = [
    r"\b(?:{S})\b(?:\s*\([^)]{{0,60}}\))?\s+(?:\w+\s+){{0,2}}?(?:will|shall|agreed to|agrees to|has agreed to|is to|would|is required to)\s+(?:purchase|buy|procure|acquire|lease from|license from)\b",
    r"\b(?:suppl(?:y|ied|ies)|sell|sold|provided?|deliver(?:y|ed|s)?|construct|build)\b[^.;]{{0,100}}?\bto (?:{S})\b",
    r"\b(?:to be )?(?:paid|payable) by (?:{S})\b|\b(?:{S})(?:'s)?\b[^.;]{{0,60}}?\bpurchases\b",
    r"\b(?:{S})\b[^.;]{{0,40}}?\b(?:entered into|signed|executed) (?:an? |the )?(?:\w+ ){{0,3}}?agreements? to (?:purchase|buy|acquire|procure)\b",
    r"\b(?:{S}) (?:will|shall) pay\b|\bminimum purchase (?:commitment|obligation)s? of (?:{S})\b",
    r"\b(?:{S})\b(?:\s*\([^)]{{0,60}}\))?\s+(?:\w+\s+){{0,2}}?(?:will|shall|agreed to|agrees to|has agreed to|is to|would)\s+pay\b",
    r"\b(?:purchases?|orders?)\b[^.;]{{0,80}}?\bby (?:{S})\b",
    r"\bpurchase (?:of )?(?:up to |approximately )?[\d,]+\s+(?:\w+\s+){{0,4}}?(?:miners|units|machines|servers|GPUs|turbines|transformers|vehicles|modules)\b",
    r"\bhost(?:s|ing)? (?:the |our |its |certain of )?(?:(?:{S})'s )?(?:\w+\s+){{0,2}}?(?:miners|machines|servers|equipment)\b(?![^.;]{{0,40}}\b(?:of|for) (?:its|their) customers)",
]
ROLE = re.compile(r"\(\s*[^()\"]{0,40}?(?:\"[^\"()]{0,30}\"[^()\"]{0,12})?\"?\s*(Customer|Buyer|Purchaser|Tenant|Lessee|Licensee|Offtaker|Off-taker|Client|Subscriber|Owner|"
                  r"Supplier|Seller|Vendor|Landlord|Lessor|Licensor|Manufacturer|Contractor|Provider|Service Provider)s?(?: Group)?\s*\"?[^()]{0,12}\)")
SELL_ROLES = {"customer", "buyer", "purchaser", "tenant", "lessee", "licensee", "offtaker", "off-taker", "client", "subscriber", "owner"}
_GENERIC_TOK = {"inc", "corp", "corporation", "co", "ltd", "the", "holdings", "group", "llc", "plc", "company", "technologies",
                "international", "energy", "power", "systems", "global", "american", "national", "first", "new", "united", "general"}


def self_names(section: str, filer: str):
    """Ways the filer refers to itself: 'the Company', we/us, the first distinctive token of its name, and defined
    aliases of the filer or of its subsidiaries ("Akela", "Sirius Radio", "Owner")."""
    names = {"the Company", "we", "us", "the Registrant", "Registrant"}
    toks = [t for t in re.findall(r"[A-Za-z0-9]+", filer or "") if t.lower() not in _GENERIC_TOK and len(t) > 2]
    if toks:
        names.add(toks[0] if not toks[0].isupper() else toks[0])
        names.add(toks[0].capitalize())
    for m in ALIAS_DEF.finditer(section[:8000]):
        full, alias = m.group(1), m.group(2).strip()
        pre = section[max(0, m.start() - 10):m.end() + 160].lower()
        if (toks and re.search(r"(?i)\b" + re.escape(toks[0]) + r"\b", full)) or re.search(r"(?:wholly[- ]owned|indirect|direct)?\s*subsidiar(?:y|ies) of (?:the company|" +
                                                                    (re.escape(toks[0].lower()) if toks else "the company") + ")", pre):
            if 1 < len(alias) <= 40 and not ROLE_WORDS.match(alias):
                names.add(alias)
    return sorted(names, key=len, reverse=True)


_SUBJ = r"\b(?-i:{C})\b(?:\s*\([^)]{{0,60}}\))?(?:,? (?:or|and) (?:one or more of )?its affiliates)?\s+(?:\w+\s+){{0,2}}?"
_CP_SELL_T = [  # counterparty as the subject: it buys / pays -> the filer sells
    _SUBJ + r"(?:will|shall|agreed to|agrees to|has agreed to|is to|committed to|has committed to|has initially committed to)\s+(?:purchase|buy|pay|procure|acquire|order)\b",
]
_CP_BUY_T = [   # counterparty as the subject: it provides / hosts / gets paid -> the filer buys
    _SUBJ + r"(?:will|shall|agreed to|agrees to|has agreed to|is to)\s+(?:provide|supply|sell|deliver|perform|manufacture|construct|build|host)\b",
    _SUBJ + r"(?:will|shall) receive (?:a |an |the )?(?:\w+ )?(?:fees?|payments?|consideration)\b",
    r"\bwith (?-i:{C})\b[^.;]{{0,100}}?\bfor the (?:supply|manufacture|provision|fabrication|delivery|construction|design|purchase by (?:us|the Company)) of\b",
    r"\bpurchase (?:price )?(?:of|for) (?-i:{C})(?:'s)? (?:products|equipment|engines|units|services)\b|\bby (?-i:{C})\b,? and delivery to\b",
    r"\b(?:purchase[sd]?|buy|bought|procure[sd]?|order(?:ed|s)?)\b[^.;]{{0,100}}?\bfrom (?-i:{C})\b",
    r"\b(?-i:{C})\b[^.;]{{0,40}}?\b(?:to|will|shall) (?:manufacture|produce|fabricate|design|develop|build|construct) (?:\w+ ){{0,4}}?(?:for|on behalf of) (?:us|the Company)\b",
    r"\bwhich will (?:host|provide|supply|manufacture|construct)\b",
]


def cp_names(cp, section):
    if not cp or cp.startswith("unnamed"):
        return []
    out = {cp}
    for m in ALIAS_DEF.finditer(section[:8000]):
        if clean_party(m.group(1)).endswith(cp) or cp.endswith(clean_party(m.group(1))):
            out.add(m.group(2).strip())
    tok = [t for t in re.findall(r"[A-Za-z0-9]+", cp) if t.lower() not in _GENERIC_TOK and len(t) > 2]
    if tok:
        out.add(tok[0])
    return sorted((x for x in out if len(x) > 1 and not ROLE_WORDS.match(x)), key=len, reverse=True)


def self_alt(names):
    """Regex alternation of self names; the pronouns stay lower-case only (US = United States, not 'us')."""
    return "|".join([re.escape(x) for x in names if x not in ("we", "us")] + ["(?-i:we|us)"])


def direction(section: str, filer: str, cp=None, alias_src=None):
    sn = self_names(alias_src or section, filer)
    S = self_alt(sn)
    s = sum(len(re.findall(p.format(S=S), section, re.I)) for p in _SELL_T)
    b = sum(len(re.findall(p.format(S=S), section, re.I)) for p in _BUY_T)
    cn = [x for x in cp_names(cp, alias_src or section) if x not in sn]
    if cn:
        C = "|".join(re.escape(x) for x in cn)
        s += sum(len(re.findall(p.format(C=C), section, re.I)) for p in _CP_SELL_T)
        b += sum(len(re.findall(p.format(C=C), section, re.I)) for p in _CP_BUY_T)
    else:
        b += len(re.findall(_CP_BUY_T[2].format(C="x"), section, re.I))
    self_rx = re.compile(r"(?i)\b(?:" + S + r"|subsidiar(?:y|ies))\b")
    for m in ROLE.finditer(section):
        role = m.group(1).lower()
        pre = section[max(0, m.start() - 90):m.start()]
        post = section[m.end():m.end() + 220]
        cp_is_customer = role in SELL_ROLES
        if self_rx.search(pre[-70:]) or re.search(r"(?i)subsidiar(?:y|ies) of (?:" + S + r")\b", post):
            cp_is_customer = not cp_is_customer
        if cp_is_customer:
            s += 2
        else:
            b += 2
    if s > b:
        return "seller", s, b
    if b > s:
        return "buyer", s, b
    return "unknown", s, b


# ------------------------------------------------------------------ classify
def deal_lead(section: str, max_sent=3, max_chars=1200):
    out = []
    for snt in sentences(section):
        if DEAL_VERB.search(snt):
            out.append(snt)
            if len(out) >= max_sent or sum(len(x) for x in out) > max_chars:
                break
    return " ".join(out)[:max_chars]


def scope_text(text: str, mode: str):
    """mode 'i101': the Item 1.01 section plus items it incorporates by reference; else ('pr'): the 7.01/8.01 section
    (8-K body) or the first 3,000 characters (press release exhibit)."""
    secs = item_sections(text)
    if mode == "i101" and "1.01" in secs:
        sec = secs["1.01"]
        refs = set(re.findall(r"(?i)\bItem\s*(\d\.\d\d)\b", sec)) - {"1.01", "9.01"}
        for r in sorted(refs):
            if r in secs and len(sec) < 4000:
                sec += "\n" + secs[r]
        return sec, "item1.01"
    for code in ("8.01", "7.01", "1.01"):
        if code in secs and len(secs[code]) > 200:
            return secs[code][:6000], f"item{code}"
    t = text[:20000]
    m = re.search(r"(?i)\bFOR IMMEDIATE RELEASE\b", t[:1500])
    if m:
        t = t[m.end():]
    return t[:5000], "doc"


def items_of(items):
    return {x.strip() for x in str(items or "").split(",") if x.strip()}


def pick_class(hs):
    """capacity > power > supply > the first of customer / other in text order."""
    found = [h[1] for h in hs]
    for c in ("capacity", "power", "supply"):
        if c in found:
            return c
    return next((c for c in found if c in ("customer", "other")), None)


STRONG_DEAL = re.compile(r"(?i)\b(?:entered into|enters(?: into)?|entering into|signed|signs|signing|executed|executes|awarded|wins|won|"
                         r"selected|secures|secured|expand(?:s|ed|ing)? (?:its |their |our )?(?:\w+ ){0,3}?(?:relationship|agreement|partnership|contract)|"
                         r"announc(?:e|ed|es|ing)\b[^.;]{0,80}?\b(?:agreements?|contracts?|leases?|partnership|orders?|deal|expansion|extension|award))\b")
DECK = re.compile(r"(?i)company overview|investor (?:presentation|day|update)|corporate presentation|monthly (?:update|operations)|"
                  r"(?:production|operations|operational|business) updates?\b|announces (?:\w+ )?(?:\d{4} )?(?:updates|results)|"
                  r"letter to (?:stock|share)holders|fireside|conference call|earnings")


RETRO = re.compile(r"(?i)\babout (?-i:[A-Z])|forward-looking|risks? and uncertainties|cautionary|could cause|previously (?:announced|disclosed|reported)|"
                   r"\boriginally\b|remains? in (?:effect|place)|continues? to\b|no assurance|\battempting to\b|\b(?:intends?|plans?|seeks?|seeking|hopes?) to\b|"
                   r"\b(?:may|would|could) enter\b|\bpotential (?:customers?|agreements?|contracts?)\b")


def pr_lead(sec: str, filed_year=None):
    """Press release / 8-K body: sentences (first 4,000 characters) holding a strong deal verb AND a contract phrase;
    boilerplate (About, forward-looking, risk) and retrospective sentences (previously announced, an earlier year) are skipped."""
    out = []
    ss = sentences(sec[:4000])
    for i, snt in enumerate(ss):
        if RETRO.search(snt):
            continue
        yrs = [int(y) for y in re.findall(r"\b(19\d\d|20\d\d)\b", snt)]
        if filed_year and yrs and max(yrs) < int(filed_year):   # only earlier years mentioned: a retrospective sentence
            continue
        if not STRONG_DEAL.search(snt):
            continue
        nxt = ss[i + 1] if i + 1 < len(ss) and not RETRO.search(ss[i + 1]) else ""
        if any(rx.search(snt) for _, _, rx in _C):
            out.append(snt)
        elif nxt and any(rx.search(nxt) for _, _, rx in _C):   # the deal sentence names the parties, the next one the MW / service
            out.append(snt + " " + nxt)
        if len(out) >= 3:
            break
    return " ".join(out)[:1500]


def classify(text: str, mode: str = "i101", filer: str = "", filed_year=None, items: str = "") -> dict:
    sec, where = scope_text(text, mode)
    if mode == "i101":
        lead = deal_lead(sec)
    else:  # announcements: decks / monthly updates are not deal announcements; the lead must pair a deal verb with a contract phrase
        lead = "" if (where == "doc" and DECK.search(sec[:250])) else pr_lead(sec, filed_year)
    ch_lead, xh_lead = hits(lead, _C, sec), hits(lead if mode == "i101" else (lead + " \n " + sec[:400]), _X, sec)
    ch_sec, xh_sec = hits(sec, _C), hits(sec, _X)
    rule, label, cls, excl = None, "unclassified", None, None
    cw = CUSTOMER_WARRANT.search(sec)
    if cw and not any(h[1] in ("mna",) for h in xh_lead):
        rule, label, cls = "R1 customer warrant", "contract", "supply"
    elif ch_lead and not xh_lead:
        rule, label = "R2 lead contract", "contract"
    elif xh_lead and not ch_lead:
        rule, label, excl = "R3 lead exclusion", "excluded", xh_lead[0][1]
    elif ch_lead and xh_lead and any(h[1] in DECISIVE for h in xh_lead):
        dec = next(h[1] for h in xh_lead if h[1] in DECISIVE)
        rule, label, excl = f"R4 lead conflict ({dec} decisive)", "excluded", dec
    elif ch_lead and xh_lead:
        if ch_lead[0][0] < xh_lead[0][0]:
            rule, label = "R4 lead conflict (contract first)", "contract"
        else:
            rule, label, excl = "R4 lead conflict (exclusion first)", "excluded", xh_lead[0][1]
    elif mode != "i101":
        rule = "P1 no deal sentence" if not lead else "R5 no decision"
    else:
        nc, nx = len(ch_sec), len(xh_sec)
        if nc and (nx == 0 or nc >= 2 * nx):
            rule, label = "R5 body vote (contract)", "contract"
        elif nx and (nc == 0 or nx >= 2 * nc):
            rule, label, excl = "R5 body vote (exclusion)", "excluded", xh_sec[0][1]
        else:
            rule = "R5 no decision"
    if label == "contract" and cls is None:
        cls = pick_class(ch_lead if rule.startswith(("R2", "R4")) else ch_sec)
        if cls == "supply" and re.search(r"(?i)\b(?:MW|megawatts?|electric(?:ity)?|energy supply|power supply|kilowatt)\b", lead or sec[:1500]) \
                and not re.search(r"(?i)\b(?:fuel cells?|turbines?|transformers?|engines?|generators?|batter(?:y|ies)|modules?|panels?)\b", lead or sec[:1500]):
            cls = "power"
    cp, cp_rule = find_counterparty(lead or sec[:1500], sec, filer)
    # R6 financing counterparty: a bank / broker as agent, underwriter or lender -> securities / credit, not a customer
    if label == "contract" and (BANKS.search(cp or "") or BANKS.search(lead[:400]) or re.search(r"(?i)\bas (?:sales |placement |administrative |collateral )?(?:agents?|"
                                                                       r"representatives?|underwriters?|forward (?:purchasers?|sellers?))\b", lead[:700])):
        rule, label, excl, cls = "R6 bank/agent counterparty", "excluded", "securities", None
    # R0 item code: an acquisition/disposition completed in the same 8-K (Item 2.01) with M&A language -> M&A
    if label == "contract" and "2.01" in items_of(items):
        rule, label, excl, cls = "R0 item 2.01 (acquisition/disposition completed)", "excluded", "mna", None
    grp, grp_src = large_group(cp, sec, filer)
    first = next((x for x in sentences(lead) if DEAL_VERB.search(x)), "") if lead else ""
    dirn, s_score, b_score = direction(first, filer, cp, sec) if first else ("unknown", 0, 0)
    if dirn == "unknown" and lead:   # the first deal sentence is silent: the deal sentences, then the section
        dirn, s_score, b_score = direction(lead, filer, cp, sec)
    if dirn == "unknown":
        dirn, s_score, b_score = direction(sec, filer, cp)
    if label == "contract" and dirn == "buyer" and rule != "R1 customer warrant":
        label = "procurement"
    amend = bool(AMENDMENT.search(lead[:400])) if lead else False
    val, vkind = disclosed_value(sec) if label == "contract" else (None, None)
    term = term_years(sec, filed_year) if label == "contract" else None
    conf = None
    if label == "contract":   # unknown direction was ~50% procurement in development review -> low (kept, not counted in N_)
        if dirn == "seller" or rule.startswith("R1"):
            conf = "high" if (rule.startswith(("R1", "R2")) and cp and not amend) else "medium"
        else:
            conf = "low"
    fmt = lambda hs: "; ".join(f"{c}:{n}" for _, c, n, _ in hs[:8])  # noqa: E731
    return {"label": label, "cls": cls, "excl": excl, "rule": rule, "direction": dirn, "dir_scores": f"{s_score}/{b_score}",
            "counterparty": cp, "cp_rule": cp_rule, "cp_group": grp, "cp_group_src": grp_src, "large": grp is not None,
            "value_usd_m": val, "value_kind": vkind, "term_years": term, "amendment": amend, "confidence": conf,
            "hits_lead_contract": fmt(ch_lead), "hits_lead_exclude": fmt(xh_lead),
            "n_contract_sec": len(ch_sec), "n_exclude_sec": len(xh_sec), "scope": where,
            "lead": (lead or sec[:400])[:600]}
