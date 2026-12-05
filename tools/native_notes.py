"""Add native Word source notes to newly authored reports using OOXML."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as ET
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PKG='http://schemas.openxmlformats.org/package/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'
def node(tag,**attrs):
 el=ET.Element('{'+W+'}'+tag)
 for k,v in attrs.items():el.set('{'+W+'}'+k,str(v))
 return el

def text_run(parent,text,sup=False):
 run=node('r')
 if sup:
  props=node('rPr');props.append(node('vertAlign',val='superscript'));run.append(props)
 tx=node('t');tx.set('{http://www.w3.org/XML/1998/namespace}space','preserve');tx.text=text;run.append(tx);parent.append(run)
 return run

def add_notes(path,entries):
 path=Path(path)
 with ZipFile(path) as z:parts={name:z.read(name) for name in z.namelist()}
 doc=ET.fromstring(parts['word/document.xml']);rels=ET.fromstring(parts['word/_rels/document.xml.rels']);types=ET.fromstring(parts['[Content_Types].xml'])
 notes=ET.Element('{'+W+'}footnotes',nsmap={'w':W,'r':R});note_rels=ET.Element('{'+PKG+'}Relationships',nsmap={None:PKG})
 for ident,kind,sep in [(-1,'separator','separator'),(0,'continuationSeparator','continuationSeparator')]:
  n=node('footnote',id=ident,type=kind);p=node('p');r=node('r');r.append(node(sep));p.append(r);n.append(p);notes.append(n)
 for ident,(marker,citation,title,url) in enumerate(entries,1):
  matches=doc.xpath('//w:t[text()=$marker]',namespaces={'w':W},marker=marker)
  if len(matches)!=1:raise ValueError(f'Expected one citation marker: {marker}')
  tx=matches[0];run=tx.getparent();run.remove(tx);pr=run.find('{'+W+'}rPr')
  if pr is None:pr=node('rPr');run.insert(0,pr)
  pr.append(node('vertAlign',val='superscript'));run.append(node('footnoteReference',id=ident))
  n=node('footnote',id=ident);p=node('p');pr=node('pPr');pr.append(node('pStyle',val='FootnoteText'));p.append(pr)
  r=node('r');rpr=node('rPr');rpr.append(node('vertAlign',val='superscript'));r.append(rpr);r.append(node('footnoteRef'));p.append(r);text_run(p,' ')
  if title in citation:
   before,after=citation.split(title,1);text_run(p,before)
   link=ET.SubElement(p,'{'+W+'}hyperlink');link.set('{'+R+'}id',f'noteLink{ident}');text_run(link,title)
   ET.SubElement(note_rels,'{'+PKG+'}Relationship',Id=f'noteLink{ident}',Type=R+'/hyperlink',Target=url,TargetMode='External');text_run(p,after)
  else:text_run(p,citation+' '+url)
  n.append(p);notes.append(n)
 used={el.get('Id') for el in rels};i=1
 while f'rId{i}' in used:i+=1
 ET.SubElement(rels,'{'+PKG+'}Relationship',Id=f'rId{i}',Type=R+'/footnotes',Target='footnotes.xml')
 ET.SubElement(types,'{'+CT+'}Override',PartName='/word/footnotes.xml',ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml')
 for name,tree in [('word/document.xml',doc),('word/_rels/document.xml.rels',rels),('[Content_Types].xml',types),('word/footnotes.xml',notes),('word/_rels/footnotes.xml.rels',note_rels)]:parts[name]=ET.tostring(tree,encoding='UTF-8',xml_declaration=True,standalone=True)
 temp=path.with_suffix('.writing.docx')
 with ZipFile(temp,'w',ZIP_DEFLATED) as z:
  for name,content in parts.items():z.writestr(name,content)
 temp.replace(path)
