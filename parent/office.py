"""Fixed, blank OOXML downloads. No profile, file, clock or request data.

ECMA-376 parts 1 (WordprocessingML, SpreadsheetML and PresentationML),
2 (Open Packaging Conventions) and 4 (transitional namespaces).
https://ecma-international.org/publications-and-standards/standards/ecma-376/
"""
from io import BytesIO
from zipfile import ZipFile, ZipInfo

SCHEMA = "http://schemas.openxmlformats.org"
REL = SCHEMA + "/officeDocument/2006/relationships"
MIME = "application/vnd.openxmlformats-officedocument."


def _links(*targets):
    # Internal paths relative to the part that owns the relationships.
    items = "".join(f'<Relationship Id="rId{i}" Type="{REL}/{kind}" Target="{path}"/>'
                    for i, (kind, path) in enumerate(targets, 1))
    return f'<Relationships xmlns="{SCHEMA}/package/2006/relationships">{items}</Relationships>'


def _package(parts, links):
    """First part is the main document. All names and XML are local constants."""
    types = "".join(f'<Override PartName="/{path}" ContentType="{MIME}{kind}+xml"/>'
                    for path, (kind, _) in parts.items())
    manifest = (f'<Types xmlns="{SCHEMA}/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                f'{types}</Types>')
    data = BytesIO()
    with ZipFile(data, "w") as archive:
        # ZipInfo uses a fixed date. Store these small XML parts without compression.
        archive.writestr(ZipInfo("[Content_Types].xml"), manifest)
        archive.writestr(ZipInfo("_rels/.rels"), _links(("officeDocument", next(iter(parts)))))
        for path, (_, xml) in parts.items():
            archive.writestr(ZipInfo(path), xml)
        for path, xml in links.items():
            archive.writestr(ZipInfo(path), xml)
    return data.getvalue()


def _document():
    body = (f'<w:document xmlns:w="{SCHEMA}/wordprocessingml/2006/main">'
            '<w:body><w:p/><w:sectPr/></w:body></w:document>')
    return _package({"word/document.xml": ("wordprocessingml.document.main", body)}, {})


def _workbook():
    ns = SCHEMA + "/spreadsheetml/2006/main"
    book = (f'<workbook xmlns="{ns}" xmlns:r="{REL}"><sheets>'
            '<sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>')
    sheet = f'<worksheet xmlns="{ns}"><sheetData/></worksheet>'
    return _package({
        "xl/workbook.xml": ("spreadsheetml.sheet.main", book),
        "xl/worksheets/sheet1.xml": ("spreadsheetml.worksheet", sheet),
    }, {"xl/_rels/workbook.xml.rels": _links(("worksheet", "worksheets/sheet1.xml"))})


def _theme():
    # A slide master needs a colour scheme, both font families and three
    # entries in each style list, even when there are no shapes on the slide.
    palette = dict(dk1="142D28", lt1="FFFFFF", dk2="305149", lt2="FAF7EE",
                   accent1="115750", accent2="A84709", accent3="506BA2", accent4="74527E",
                   accent5="755C20", accent6="536743", hlink="135498", folHlink="662F85")
    colors = "".join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in palette.items())
    fonts = '<a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/>'
    fill = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    lines = "".join(f'<a:ln w="{width}">{fill}</a:ln>' for width in (6350, 12700, 19050))
    effect = '<a:effectStyle><a:effectLst/></a:effectStyle>'
    return (f'<a:theme xmlns:a="{SCHEMA}/drawingml/2006/main" name="Plain"><a:themeElements>'
            f'<a:clrScheme name="Plain">{colors}</a:clrScheme>'
            f'<a:fontScheme name="Plain"><a:majorFont>{fonts}</a:majorFont>'
            f'<a:minorFont>{fonts}</a:minorFont></a:fontScheme>'
            f'<a:fmtScheme name="Plain"><a:fillStyleLst>{fill * 3}</a:fillStyleLst>'
            f'<a:lnStyleLst>{lines}</a:lnStyleLst><a:effectStyleLst>{effect * 3}</a:effectStyleLst>'
            f'<a:bgFillStyleLst>{fill * 3}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>')


def _presentation():
    ns = f'xmlns:p="{SCHEMA}/presentationml/2006/main" xmlns:r="{REL}"'
    deck = (f'<p:presentation {ns}>'
            '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
            '<p:sldIdLst><p:sldId id="256" r:id="rId2"/></p:sldIdLst>'
            '<p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/>'
            '</p:presentation>')
    empty = ('<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/>'
             '<p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/></p:spTree></p:cSld>')
    master = (f'<p:sldMaster {ns}>{empty}'
              '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" hlink="hlink" folHlink="folHlink" '
              'accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" '
              'accent5="accent5" accent6="accent6"/>'
              '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
              '</p:sldMaster>')
    return _package({
        "ppt/presentation.xml": ("presentationml.presentation.main", deck),
        "ppt/slides/slide1.xml": ("presentationml.slide", f'<p:sld {ns}>{empty}</p:sld>'),
        "ppt/slideLayouts/layout.xml": ("presentationml.slideLayout",
                                        f'<p:sldLayout {ns} type="blank">{empty}</p:sldLayout>'),
        "ppt/slideMasters/master.xml": ("presentationml.slideMaster", master),
        "ppt/theme/theme.xml": ("theme", _theme()),
    }, {
        "ppt/_rels/presentation.xml.rels": _links(("slideMaster", "slideMasters/master.xml"),
                                                  ("slide", "slides/slide1.xml")),
        "ppt/slides/_rels/slide1.xml.rels": _links(("slideLayout", "../slideLayouts/layout.xml")),
        "ppt/slideLayouts/_rels/layout.xml.rels": _links(("slideMaster", "../slideMasters/master.xml")),
        "ppt/slideMasters/_rels/master.xml.rels": _links(("slideLayout", "../slideLayouts/layout.xml"),
                                                        ("theme", "../theme/theme.xml")),
    })


DOWNLOADS = {
    "/office/blank.docx": ("blank.docx", MIME + "wordprocessingml.document", _document),
    "/office/blank.xlsx": ("blank.xlsx", MIME + "spreadsheetml.sheet", _workbook),
    "/office/blank.pptx": ("blank.pptx", MIME + "presentationml.presentation", _presentation),
}
