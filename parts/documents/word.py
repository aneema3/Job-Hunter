"""6.3 Writes the same blocks as a Word file. A .docx is a ZIP of text files, so nothing has to be installed."""
import importlib.util, os, sys, zipfile
from base import places
from xml.sax.saxutils import escape, quoteattr
_s = importlib.util.spec_from_file_location(__name__ + '_layout', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'layout.py')); L = importlib.util.module_from_spec(_s); sys.modules[_s.name] = L; _s.loader.exec_module(L)
NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'; HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'; OFF = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
tw = lambda pt: int(round(pt * 20)) # Word counts in twentieths of a point

def save(B, level, out, title='Resume'):
    s = L.LEVELS[level]; z, line, g = s['size'], s['size'] * s['line'], s['gap']; links = []; width = tw((8.5 - 2 * L.EDGE['side']) * 72)
    def run(t, b=False, more=''): return f'<w:r><w:rPr>{"<w:b/>" if b else ""}{more}</w:rPr><w:t xml:space="preserve">{escape(t)}</w:t></w:r>'
    def runs(R):
        out = ''
        for t, b, u in R:
            x = run(t, b)
            if u: links.append(u); x = f'<w:hyperlink r:id="L{len(links)}">{x}</w:hyperlink>'
            out += x
        return out
    para = lambda inner, props='': f'<w:p><w:pPr>{props}</w:pPr>{inner}</w:p>'; gap = lambda before, after=0, l=line: f'<w:spacing w:before="{tw(before)}" w:after="{tw(after)}" w:line="{tw(l)}" w:lineRule="exact"/>'; body, was = [], ''
    for b in B:
        k = b[0]
        if k == 'name': body.append(para(run(b[1]), '<w:pStyle w:val="Title"/>'))
        elif k == 'tag': body.append(para(run(b[1], True), gap(g * .15, g * .3) + '<w:jc w:val="center"/>'))
        elif k == 'contact': body.append(para(''.join((run('  |  ') if n else '') + runs([(t, False, u)]) for n, (t, u) in enumerate(b[1])), '<w:pStyle w:val="Contact"/>'))
        elif k == 'head': body.append(para(run(b[1]), '<w:pStyle w:val="Heading1"/>'))
        elif k == 'row': body.append(para(runs(b[1]) + (f'<w:r><w:tab/></w:r>{run(b[2])}' if b[2] else ''), f'<w:keepNext/><w:tabs><w:tab w:val="right" w:pos="{width}"/></w:tabs>' + gap(0 if was == 'head' else g * .35)))
        elif k == 'para': body.append(para(runs(b[1])))
        elif k == 'bullet': body.append(para(runs(b[1]), '<w:pStyle w:val="ListBullet"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>'))
        elif k == 'gap': body.append(para(''))
        else: raise ValueError(k)
        was = k
    e = L.EDGE; doc = f'{HEAD}<w:document {NS}><w:body>{"".join(body)}<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="{tw(e["top"] * 72)}" w:right="{tw(e["side"] * 72)}" w:bottom="{tw((e["bottom"] - .3) * 72)}" w:left="{tw(e["side"] * 72)}" w:header="0" w:footer="0" w:gutter="0"/></w:sectPr></w:body></w:document>' # room for one more line than the PDF, as Word breaks lines a little differently
    half = lambda x: int(round(x * 2)); style = lambda i, n, p, r='', base='<w:basedOn w:val="Normal"/>': f'<w:style w:type="paragraph" w:styleId="{i}"{" w:default=" + chr(34) + "1" + chr(34) if i == "Normal" else ""}><w:name w:val="{n}"/>{base if i != "Normal" else ""}<w:qFormat/><w:pPr>{p}</w:pPr><w:rPr>{r}</w:rPr></w:style>'; sized = lambda x: f'<w:sz w:val="{half(x)}"/><w:szCs w:val="{half(x)}"/>'
    styles = f'{HEAD}<w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="{L.FONT}" w:hAnsi="{L.FONT}" w:cs="{L.FONT}"/>{sized(z)}<w:lang w:val="en-US"/></w:rPr></w:rPrDefault></w:docDefaults>' + style('Normal', 'Normal', gap(0), f'<w:rFonts w:ascii="{L.FONT}" w:hAnsi="{L.FONT}" w:cs="{L.FONT}"/>' + sized(z)) + style('Title', 'Title', gap(0, 0, z * 2.2) + '<w:jc w:val="center"/>', '<w:b/>' + sized(z * 1.8)) + style('Contact', 'Contact', gap(0) + '<w:jc w:val="center"/>', sized(z - 1)) + style('Heading1', 'heading 1', f'<w:keepNext/><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="777777"/></w:pBdr>{gap(g, g * .3)}<w:outlineLvl w:val="0"/>', '<w:b/><w:spacing w:val="12"/>') + style('ListBullet', 'List Bullet', '<w:ind w:left="280" w:hanging="200"/>') + '</w:styles>'
    num = f'{HEAD}<w:numbering {NS}><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="280" w:hanging="200"/></w:pPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>'
    rel = '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'; types = 'application/vnd.openxmlformats-officedocument.wordprocessingml.'
    F = {'[Content_Types].xml': f'{HEAD}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="{types}document.main+xml"/><Override PartName="/word/styles.xml" ContentType="{types}styles+xml"/><Override PartName="/word/numbering.xml" ContentType="{types}numbering+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>',
         '_rels/.rels': f'{HEAD}{rel}<Relationship Id="R1" Type="{OFF}officeDocument" Target="word/document.xml"/><Relationship Id="R2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>',
         'docProps/core.xml': f'{HEAD}<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{escape(L.clean(title))}</dc:title></cp:coreProperties>',
         'word/document.xml': doc, 'word/styles.xml': styles, 'word/numbering.xml': num,
         'word/_rels/document.xml.rels': f'{HEAD}{rel}<Relationship Id="S" Type="{OFF}styles" Target="styles.xml"/><Relationship Id="N" Type="{OFF}numbering" Target="numbering.xml"/>' + ''.join(f'<Relationship Id="L{n}" Type="{OFF}hyperlink" Target={quoteattr(u)} TargetMode="External"/>' for n, u in enumerate(links, 1)) + '</Relationships>'}
    try:
        with zipfile.ZipFile(out + '.tmp', 'w', zipfile.ZIP_DEFLATED) as x: [x.writestr(n, t) for n, t in F.items()]
        places.swap(out + '.tmp', out)
    finally:
        if os.path.exists(out + '.tmp'): os.remove(out + '.tmp')
