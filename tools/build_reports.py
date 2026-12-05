"""Build editable reports from saved evidence. Requires python-docx.
The PDF/PNG visual review uses the documents skill renderer, separately.
"""
from pathlib import Path
import json,subprocess,sys
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import pandas as pd
from native_notes import add_notes
from docx.enum.style import WD_STYLE_TYPE
ROOT=Path(__file__).resolve().parents[1];REPORTS=ROOT/'reports';REPORTS.mkdir(exist_ok=True)
E=ROOT/'evidence';R=ROOT/'results';B=R/'sampled_benchmark'
F=pd.read_csv(B/'fold_metrics.csv');LABELS=json.loads((R/'label_summary.json').read_text());REP=json.loads((R/'representation_summary.json').read_text());TOY=json.loads((E/'midterm_verification.json').read_text())
NAMES={'raw_sampled':'Uncompressed samples','pca':'PCA (10)','umap':'UMAP (10)'}
SOURCES={
'gf':('N. P. Gentile Fusillo et al., “A catalogue of white dwarfs in Gaia EDR3,” Monthly Notices of the Royal Astronomical Society 508 (2021): 3877–3896. Catalogue J/MNRAS/508/3877/maincat.','A catalogue of white dwarfs in Gaia EDR3','https://doi.org/10.1093/mnras/stab2672'),
'cv':('K. Inight et al., “A catalogue of cataclysmic variables from 20 yr of the Sloan Digital Sky Survey,” Monthly Notices of the Royal Astronomical Society 524 (2023): 4867–4899. Catalogue table A1.','A catalogue of cataclysmic variables from 20 yr of the Sloan Digital Sky Survey','https://doi.org/10.1093/mnras/stad2018'),
'mc':('M. Demleitner and R. Andrae, “Gaia DR3 RP/BP (XP) Monte Carlo sampled spectra,” GAVO Data Center. Service documentation describes ten coefficient-error realizations and a 400–800 nm grid with 10 nm spacing.','Gaia DR3 RP/BP (XP) Monte Carlo sampled spectra','https://dc.zah.uni-heidelberg.de/gaia/s3/sdl/info'),
'ids':('ESA, Gaia DR3 Documentation, section 16.1, “Gaia DR3 cross-match documentation,” Motivation: Gaia DR3 contains the same sources as Gaia EDR3.','Gaia DR3 cross-match documentation','https://gea.esac.esa.int/archive/documentation/GDR3/Catalogue_consolidation/chap_cu9dr2xm/sec_cu9dr2xm_motivation/')}

def new(title,subtitle):
 d=Document();sec=d.sections[0];sec.top_margin=sec.bottom_margin=Inches(1);sec.left_margin=sec.right_margin=Inches(1)
 for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Caption','Header','Footer','Footnote Text']:
  if name not in d.styles:continue
  st=d.styles[name];st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0)
  fonts=st.element.get_or_add_rPr().rFonts
  for attr in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:
   if qn('w:'+attr) in fonts.attrib:del fonts.attrib[qn('w:'+attr)]
  for attr in ['ascii','hAnsi','eastAsia','cs']:fonts.set(qn('w:'+attr),'Times New Roman')
 fn=d.styles.add_style('Footnote Text',WD_STYLE_TYPE.PARAGRAPH) if 'Footnote Text' not in d.styles else d.styles['Footnote Text'];fn.font.name='Times New Roman';fn.font.size=Pt(10);fn.paragraph_format.line_spacing=1;fn.paragraph_format.space_after=Pt(0)
 d.styles['Normal'].font.size=Pt(12);d.styles['Normal'].paragraph_format.line_spacing=1.1;d.styles['Normal'].paragraph_format.space_after=Pt(6)
 for name,size in [('Title',18),('Heading 1',15),('Heading 2',13),('Caption',10)]:d.styles[name].font.size=Pt(size)
 for name in ['Heading 1','Heading 2']:d.styles[name].paragraph_format.keep_with_next=True;d.styles[name].paragraph_format.space_before=Pt(10);d.styles[name].paragraph_format.space_after=Pt(6)
 for border in d.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):border.set(qn('w:val'),'nil')
 d.add_heading(title,0);d.add_paragraph(subtitle,'Subtitle');d.add_paragraph('Fatimatulzahra Badmos\nSenior Seminar II')
 footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
 field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
 d.core_properties.author='Fatimatulzahra Badmos';d.core_properties.title=title
 return d,[]
def p(d,t):return d.add_paragraph(t)
def heading(d,t):return d.add_heading(t,1)
def page(d,t):
 par=heading(d,t);par.paragraph_format.page_break_before=True
def note(d,notes,key,text):
 par=p(d,text);marker=f'[[FN{len(notes)+1}]]';par.add_run(marker);notes.append((marker,key));return par

def fig(d,path,caption,width=6.1):
 par=d.add_paragraph();par.paragraph_format.keep_with_next=True;par.alignment=WD_ALIGN_PARAGRAPH.CENTER;par.add_run().add_picture(str(path),width=Inches(width));cap=d.add_paragraph(caption,'Caption');cap.paragraph_format.keep_with_next=False

def code(d,text,caption):
 par=d.add_paragraph();par.paragraph_format.keep_together=True;par.paragraph_format.space_after=Pt(4)
 par.paragraph_format.line_spacing=1
 shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'F2F2F2');par._p.get_or_add_pPr().append(shade)
 run=par.add_run(text);run.font.name='Consolas';run.font.size=Pt(9)
 d.add_paragraph(caption,'Caption')
def table(d,headers,rows,widths=None):
 t=d.add_table(rows=1,cols=len(headers));t.style='Table Grid';t.autofit=False
 for i,x in enumerate(headers):t.rows[0].cells[i].text=str(x)
 repeat=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(repeat)
 for row in rows:
  cells=t.add_row().cells
  for i,x in enumerate(row):cells[i].text=str(x)
 for j,row in enumerate(t.rows):
  cant=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(cant)
  for i,cell in enumerate(row.cells):
   if widths:cell.width=Inches(widths[i])
   for par in cell.paragraphs:
    par.paragraph_format.space_after=Pt(3);par.paragraph_format.space_before=Pt(3);par.paragraph_format.line_spacing=1
    for run in par.runs:run.font.name='Times New Roman';run.font.size=Pt(10.5);run.bold=(j==0)
   if j==0:
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E7EDF2');cell._tc.get_or_add_tcPr().append(sh)
 return t

def metrics(d,task):
 q=F[(F.task==task)&(F.positive_training_fraction==1)]
 rows=[]
 for name in NAMES:
  h=q[q.representation==name];rows.append([NAMES[name]]+[f'{h[m].mean():.3f} ± {h[m].std():.3f}' for m in ['precision','recall','f1','average_precision']])
 table(d,['Representation','Precision','Recall','F1','AP'],rows)
 d.add_paragraph('Values are five-fold means ± sample standard deviations. AP denotes average precision, not trapezoidal precision-recall AUC. Classification threshold = 0.50. Full ROC-AUC values are provided in the CSV tables.','Caption')

def save(d,notes,name):
 target=REPORTS/name;d.save(target)
 if notes:add_notes(target,[(marker,*SOURCES[key]) for marker,key in notes])
 return target

def a5():
 d,n=new('A5 Midterm Progress Report','Spectral representation learning with Gaia XP data\nRevised account of the Weeks 1–7 milestone')
 heading(d,'1. Project overview')
 p(d,'My project asks how the representation of a Gaia XP spectrum affects supervised identification of accreting white dwarf binaries. I planned to compare uncompressed XP coefficients, principal component analysis (PCA), and Uniform Manifold Approximation and Projection (UMAP), while keeping the classifier and evaluation splits fixed. The goal is to determine whether compression preserves the information needed to identify a rare target class.')
 p(d,'At the midterm, I had defined the experiment and identified reusable code from my earlier unsupervised astronomy research. I had not yet completed a labeled supervised comparison. This revised report preserves that status. The verification illustrations were reproduced for this revision and are not presented as new astronomical findings or as evidence that the later experiments were already complete.')
 table(d,['Planned element','Purpose'],[['Stage 1: WD versus contaminant','Check data ingestion and evaluation on an easier task.'],['Stage 2: accreting binary task','Compare rare-class predictions using catalogue labels.'],['Controlled comparison','Same sources, same folds, same classifier; change representation.'],['Rare-class evaluation','Precision, recall, F1, ROC-AUC, and a precision-recall summary.']])
 fig(d,E/'workflow.png','Figure 1. Planned evaluation workflow. Representation fitting belongs inside the training fold; the diagram shows a proposed method, not completed midterm classification results.',4.1)
 page(d,'2. Work completed at the midterm')
 p(d,'I narrowed the project from exploratory structure finding to a supervised representation comparison. I specified a two-stage strategy, identified the Python tools, and planned how to keep the comparison fair. I also reviewed the earlier research pipeline to determine which source identifiers, spectral files, and coefficient-processing steps could be reused.')
 p(d,'The earlier research selected nearby white dwarf candidates from Gaia DR3. Its final notebook selection produced 2,010 candidates, including 2,003 with XP availability. It used parallax > 20 mas, −0.5 < BP−RP < 1.8, 10 < M_G < 15.5, and a photometric excess-factor condition. The final 2,003-source branch did not include the RUWE and parallax signal-to-noise cuts tested in another cell. These are inherited candidate-selection results, not new supervised class-project results.')
 fig(d,E/'prior_research_selection.png','Figure 2. Prior-research figure extracted from gaia_wd_testdata.ipynb, cell 9. The highlighted region documents the origin of the candidate sample; the highlighted objects are not independently confirmed accretors.',6.1)
 code(d,"bp_coeffs = table['bp_coefficients'][0]\nrp_coeffs = table['rp_coefficients'][0]\ncombined = np.concatenate([bp_coeffs, rp_coeffs])\nall_coeffs.append(combined)",'Code excerpt 1. Existing coefficient-loading code from the earlier research notebook, cell 24. This established a reusable ingestion step.')
 p(d,'I planned to fit preprocessing, PCA, and UMAP only on training sources. Any later resampling would also be restricted to the training fold. This prevents held-out data from influencing the learned representation.')
 page(d,'3. Evidence of progress')
 p(d,'Two small technical checks illustrate the planned implementation. The first uses a synthetic 120 × 12 matrix, standardizes its features, and reduces it to three PCA coordinates. It verifies array handling and PCA execution; it does not show performance on Gaia data.')
 code(d,"rng = np.random.default_rng(42)\nX = rng.normal(size=(120, 12))\nZ = StandardScaler().fit_transform(X)\nP = PCA(n_components=3, random_state=42).fit_transform(Z)\nprint(X.shape, P.shape)  # (120, 12), (120, 3)",'Code excerpt 2. Reproducible toy PCA check; saved numerical evidence is evidence/midterm_verification.json.')
 p(d,'The second check predicts every source as negative in a toy set with 10 positives and 190 negatives. Accuracy is 0.95 while positive-class precision, recall, and F1 are zero. This demonstrates why accuracy alone would be misleading for my rare-class task.')
 fig(d,E/'midterm_metrics.png','Figure 3. Synthetic class-imbalance check reproduced for the revised midterm report. This is a metric demonstration, not classifier performance on stars.',5.8)
 table(d,['Evidence','What it supports'],[['Earlier research notebook and Figure 2','Data-access and coefficient-processing foundation.'],['Workflow and evaluation specification','A controlled, leakage-aware experimental design.'],['Synthetic PCA and metric checks','Basic code-path and metric behavior only.'],['Supervised classification results','Not completed at A5.']])
 page(d,'4. Challenges and next steps')
 p(d,'The main challenge was implementation pace: I had a clearer experimental design than quantitative progress. The existing candidate sample also did not yet have independently prepared supervised labels. Selecting objects from a color-magnitude region is useful for building a candidate list, but that selection alone cannot establish the desired class labels.')
 note(d,n,'gf','My planned first label source was the Gentile Fusillo et al. white dwarf catalogue, which supplies white dwarf probabilities. Any threshold-based class labels would need to be described as probability-derived labels rather than spectroscopic confirmation.')
 note(d,n,'cv','For the rare-class stage, I planned to use published CV classifications and match them to Gaia sources. A suitable example is the Inight et al. SDSS CV catalogue. White-dwarf–main-sequence binarity by itself would not establish ongoing accretion.')
 heading(d,'5. Next steps after A5')
 for t in ['Audit the downloaded XML files and construct one consistent coefficient matrix with source identifiers.','Match published labels, document their provenance, and check the number of usable examples in each class.','Run one fixed classifier on the three representations using identical stratified folds.','Save held-out predictions, confusion matrices, and rare-class metrics; then reduce training positives in a controlled study.']:
  d.add_paragraph(t,'List Number')
 p(d,'The priority after midterm was a correct, reproducible minimum experiment. Candidate discovery and follow-up were stretch goals. A6 and A7 document later implementation milestones separately.')
 heading(d,'Evidence and assistance statement')
 p(d,'The supplied project contains the original-notebook provenance, the workflow figure, and reproduced verification checks. AI assistance was used for code review, technical explanation, and preparation of this revised report. Earlier research, synthetic checks, and later supervised experiments are identified separately.')
 return save(d,n,'A5_Midterm_Report_Revised.docx')

def a6():
 d,n=new('A6 Progress Report','Data audit, catalogue labels, and benchmark assembly')
 heading(d,'1. Project overview')
 p(d,'This milestone turns the midterm plan into a checked dataset and a documented labeling workflow. The project still aims to compare spectral representations using one fixed classifier. I first needed to establish what the inherited files contain, whether they can be processed consistently, and whether the sample provides both classes needed for supervised learning.')
 heading(d,'2. Work completed')
 p(d,'I created a separate supervised-project codebase and audited all 2,003 original XML files. The audit required one source row per file, 55 BP coefficients, 55 RP coefficients, finite coefficient and uncertainty values, nonnegative uncertainties, and unique source IDs. All files passed these structural checks. The resulting coefficient matrix has shape 2,003 × 110.')
 table(d,['Check','Measured result'],[['Files inspected','2,003'],['Unique valid source IDs','2,003'],['Features per source','55 BP + 55 RP = 110'],['Rejected files / reported structural issues','0'],['Scientific labels implied by audit','None; structural validity is not confirmation.']])
 fig(d,E/'audit_overview.png','Figure 1. Actual audit results for the original XML data. All spectra were retained; no PCA outlier rejection was applied.',5.8)
 page(d,'3. Code and execution evidence')
 code(d,"sid = str(int(d['source_id']))\nif sid in seen:\n    raise ValueError('Duplicate source_id')\nfor k, a in arrays.items():\n    if len(a) != 55 or not np.isfinite(a).all():\n        raise ValueError(f'Invalid {k}')\nseen.add(sid)\nvectors.append(np.r_[arrays['bp_coefficients'],\n                     arrays['rp_coefficients']])",'Code excerpt 1. Validation and feature construction from scripts/audit.py. Source IDs remain exact strings; features are stored separately.')
 code(d,'{\n  "files_found": 2003,\n  "valid_sources": 2003,\n  "issues": 0,\n  "feature_matrix_shape": [2003, 110],\n  "labels_supplied": false\n}','Output excerpt 1. Values from results/audit_summary.json, produced by the executed audit. “labels_supplied” describes the original archive before online label acquisition.')
 p(d,'The audit saved coefficients.npy and coefficients.csv, a source_manifest.csv linking each row to an original filename, and audit_issues.csv. These files make the input reproducible and allow later labels to be joined by source ID rather than by row order.')
 p(d,f'Unlabeled representation diagnostics also ran on the original matrix. The first three PCA components explained {REP["pca_first_3_variance"]:.2%} of standardized variance and the first ten explained {REP["pca_first_10_variance"]:.2%}. These diagnostics establish numerical execution, not rare-class prediction quality.')
 fig(d,R/'pca_variance.png','Figure 2. Cumulative PCA variance on the original 110-coefficient matrix. Full-sample diagnostics must not be reused as held-out classifier features.',5.3)
 page(d,'4. Catalogue matching and sample assembly')
 note(d,n,'gf','I retrieved the nearby portion of the Gentile Fusillo et al. catalogue and joined it to the original source manifest. The project uses Pwd ≥ 0.90 as a high-probability white dwarf label and Pwd < 0.10 for low-probability controls. The thresholds are explicit project choices; they are not confirmed physical classifications.')
 table(d,['Original-sample matching outcome','Count'],[['Matched to catalogue','1,998'],['High-probability WD candidates','1,967'],['Intermediate probability','31'],['No catalogue match','5'],['Low-probability controls in original sample','0']])
 p(d,'This showed why the original sample alone cannot support Stage 1: it contains no low-probability comparison sources under the selected thresholds. Unmatched objects were retained as unknown, not assigned negative labels.')
 note(d,n,'cv','I retrieved 507 published CV rows from Inight et al. and retained exact Gaia identifiers. After excluding tentative subtype labels and pre-polars, 318 sources remained for Gaia metadata queries; 73 had the continuous-XP availability flag. All 443 catalogue rows with valid Gaia IDs were excluded from the WD-control pool to reduce known overlap.')
 note(d,n,'mc','Continuous-coefficient downloads returned service errors. I therefore assembled a supplementary benchmark using the Heidelberg Monte Carlo sampled-XP service. It provides 41 flux bins from 400 to 800 nm. This is an explicit change of input representation, not a claim to have completed the original coefficient-based comparison.')
 p(d,'The supplementary benchmark contains 572 sources: 250 high-Pwd candidates, 249 low-Pwd controls, and 73 catalogue CVs. All requested sampled spectra were returned. The source-level input table and sample_overview.png are included in results/sampled_benchmark/.')
 page(d,'5. Challenges, evidence, and next steps')
 p(d,'The first challenge was separating prior work from current class-project progress. The original notebooks and candidate spectra were reused, but the new audit, source manifest, catalogue matching, and benchmark assembly were implemented as distinct steps. The prior research README was not modified.')
 p(d,'The second challenge was incomplete class coverage. Additional controls were selected from the first 1,000 catalogue rows satisfying parallax > 5 mas and Pwd < 0.10, filtered for XP availability, shuffled with seed 42, and limited to 250. One overlapping CV identifier was excluded, leaving 249. This is a convenience sample; it is not representative of the full sky or the nearby-star population.')
 p(d,'The third challenge was spectrum retrieval. Gaia metadata queries succeeded, but the original spectrum endpoint returned errors and an alternative raw-coefficient mirror also failed. The project preserves raw-download code and an issue log. The sampled-spectrum benchmark allows a supervised experiment to proceed without mislabeling sampled flux as original coefficients.')
 table(d,['Evidence location','Purpose'],[['scripts/audit.py','Original XML validation and matrix export.'],['results/audit_summary.json','Executed audit counts.'],['results/catalogue_matches.csv','Source-level probability matches.'],['data/catalogues/','Cached published labels and Gaia metadata.'],['results/sampled_benchmark/data_summary.json','Input grid, counts, provenance, and limitations.']])
 heading(d,'6. Next steps')
 p(d,'Train the same random forest on uncompressed sampled flux, PCA, and UMAP with identical five-fold splits. Fit scaling and dimensionality reduction only on each training fold. Save fold metrics and out-of-fold predictions, examine confusion matrices, and reduce only the training CV examples while holding the test folds fixed. The original 110-coefficient comparison remains a separate goal after raw retrieval is restored.')
 p(d,'AI assistance was used to implement and execute the audit and acquisition scripts and to prepare this report. All counts and figures in this report are computed from the supplied files or cached online catalogue responses.')
 return save(d,n,'A6_Progress_Report_Evidence.docx')

def a7():
 d,n=new('A7 Progress Report','Supervised benchmark, evaluation, and training-positive scarcity')
 heading(d,'1. Project overview')
 p(d,'I completed a supplementary supervised comparison using real Gaia sampled spectra and published catalogue labels. The experiment compares 41 uncompressed flux samples, ten PCA components, and ten UMAP coordinates using the same random forest and the same held-out folds. It provides quantitative evidence while the original 110-coefficient acquisition remains incomplete.')
 note(d,n,'mc','The supplementary inputs come from the Heidelberg Monte Carlo sampled-XP service: 41 bins from 400 to 800 nm at 10 nm spacing. They are not the original XP basis coefficients. The result therefore answers a narrower sampled-spectrum representation question.')
 heading(d,'2. Work completed')
 table(d,['Experiment','Data and positive class'],[['Stage 1 probability-label benchmark','499 sources: 250 high-Pwd WD candidates (positive), 249 low-Pwd controls.'],['Stage 2 CV benchmark','323 sources: 73 catalogue CVs (positive), 250 high-Pwd WD-candidate controls.'],['Training-positive scarcity','Retain 100%, 50%, or 25% of each training fold’s CV examples; hold test folds fixed.']])
 p(d,'Every spectrum was normalized by its own L2 norm, then standardized using training-fold statistics. The classifier was a 200-tree random forest with balanced class weights, seed 42, and a 0.50 probability threshold. Five stratified folds were shared across representations. PCA and UMAP both used ten dimensions; UMAP used 15 neighbors, minimum distance 0.1, 200 epochs, and no target labels during embedding.')
 p(d,'A total of 60 fitted models were evaluated: 15 for Stage 1 and 45 for Stage 2 across the three training-positive fractions. Each source appears once in a held-out fold for each representation and training-fraction condition. These are 60 fitted models, not 60 independent datasets.')
 page(d,'3. Code and validation evidence')
 code(d,"def stable_l2(X):\n    norms = np.linalg.norm(X, axis=1, keepdims=True)\n    if not np.isfinite(norms).all() or (norms <= 0).any():\n        raise ValueError('Invalid spectrum norm')\n    return X / norms",'Code excerpt 1. Numerical normalization used in scripts/run_sampled_benchmark.py. This avoids treating tiny but valid physical fluxes as zero vectors.')
 code(d,"def fit(self, X, y=None):\n    # Configure the unsupervised UMAP mapper here.\n    self.mapper_.fit(X)  # Never forward training labels.\n    assert not self.mapper_._supervised\n    return self",'Code excerpt 2. Condensed excerpt from the UnsupervisedUMAP wrapper. sklearn forwards y to intermediate pipeline steps; this wrapper explicitly ignores it.')
 p(d,'I caught and fixed a numerical issue during validation: a generic near-zero normalization tolerance did not consistently normalize spectra in very small SI flux units. The final implementation divides by each nonzero norm directly. A unit test verifies that [3, 4] scaled by 10⁻¹⁹ and by 10⁻¹⁴ both normalize to [0.6, 0.8]. I also wrapped UMAP so sklearn’s forwarded y cannot create a supervised embedding. A regression test and a runtime assertion verify label isolation. The benchmark was rerun after both corrections; only the corrected run is reported.')
 table(d,['Validation check','Outcome'],[['Tiny-flux normalization','Passed'],['Zero-spectrum rejection','Passed'],['Unique source groups and paired test folds','Passed'],['Finite probabilities between 0 and 1','Passed'],['Runtime train/test disjointness and scaler counts','Verified during every fit']])
 p(d,'Evidence is saved in tests/test_scientific_checks.py, results/test_results.txt, validation_checks.json, experiment_config.json, fold_metrics.csv, and heldout_predictions.csv. The five unit tests passed; runtime assertions provide additional fold-level checks.')
 page(d,'4. Supervised results')
 p(d,'Stage 1: high- versus low-white-dwarf-probability labels. PCA achieved the highest mean F1 in this particular configuration. Because the labels themselves are catalogue probabilities, this is a proxy-label benchmark rather than a spectroscopically confirmed WD classification test.')
 metrics(d,'stage1_wd_proxy')
 p(d,'Stage 2: catalogue CVs versus WD-candidate controls. Uncompressed sampled flux and PCA were effectively tied on mean F1. The difference is much smaller than fold-to-fold variability, so the experiment does not establish a reliable winner between them.')
 metrics(d,'stage2_cv_benchmark')
 fig(d,B/'stage2_cv_benchmark_curves.png','Figure 1. Out-of-fold precision-recall and ROC curves for the full-training CV benchmark. Curves pool held-out predictions; the tables summarize fold means.',6.1)
 page(d,'5. Training-positive scarcity results')
 p(d,'I retained all negative training examples and progressively reduced only the CV training examples. Positive counts were approximately 58–59 per fold at full data, 29 at half data, and 14 at one-quarter data. The held-out class distribution and source assignments stayed unchanged. This measures training-positive scarcity, not performance at different real-world population prevalences.')
 table(d,['CV training fraction','Samples: recall','PCA: recall','UMAP: recall'],[[f'{v:.0%}']+[f'{F[(F.task=="stage2_cv_benchmark")&(F.positive_training_fraction==v)&(F.representation==name)].recall.mean():.3f}' for name in NAMES] for v in [1,.5,.25]])
 fig(d,B/'training_scarcity.png','Figure 2. CV recall as training positives are reduced. Error bars show sample standard deviations across five folds; they are not confidence intervals.',5.8)
 p(d,'Recall fell for every representation as training CV examples were removed. At 25%, the uncompressed sampled representation retained the highest mean recall in this run. UMAP had lower recall under all three training conditions. These statements apply to the tested settings and convenience sample; they do not establish a general ranking of the algorithms.')
 page(d,'6. Challenges and next steps')
 note(d,n,'cv','CV labels are taken from published, non-tentative classifications in Inight et al.; tentative subtype entries and pre-polars were excluded. The remaining positive sample is small and reflects the selection of the SDSS catalogue and XP availability.')
 note(d,n,'gf','The comparison WD objects have high catalogue white dwarf probabilities and are not in the Inight catalogue. They are candidate controls, not independently proven non-accreting systems. The low-Pwd Stage 1 controls are also probability-derived rather than confirmed negatives.')
 p(d,'The catalogue groups differ in distance, brightness, and survey selection. Source-level random folds do not eliminate that domain shift. Per-source normalization reduces amplitude differences but does not remove every selection effect. The benchmark prevalence is 73/323 = 22.6%, much higher than a rare-target all-sky search; its precision and average precision should not be transferred directly to such a search.')
 p(d,'The experiment fixes one classifier and one embedding configuration. UMAP performed worse here, but a wider training-only parameter search could change that result. Five fold scores are not independent population replications. No formal significance claim is made, and no new accretor candidates are claimed.')
 heading(d,'7. Next steps')
 p(d,'For the final report, summarize the original plan, the actual implemented workflow, the supervised findings, and the scope adjustment from coefficients to sampled spectra. Preserve all scripts, labels, predictions, and figures in GitHub. Future technical work should restore continuous-coefficient retrieval, improve control labels and survey matching, and repeat evaluation on an external sample.')
 p(d,'AI assistance supported implementation, debugging, execution, and report preparation. Reported scores come from the corrected, executed benchmark; neither synthetic labels nor invented results were used for these scientific tables.')
 return save(d,n,'A7_Progress_Report_Evidence.docx')

def a8():
 d,n=new('A8 Final Project Report','Spectral representation comparison in Gaia XP data\nImplemented benchmark, results, and remaining limitations')
 heading(d,'1. Project goal and initial plan')
 p(d,'I initially planned to identify rare accreting white dwarf binaries using Gaia XP spectra and to measure how spectral representation affects a fixed classifier. The proposal compared raw XP coefficients, PCA compression, and UMAP coordinates. It also proposed a preliminary WD-versus-contaminant stage, an accreting-binary stage, and a study of performance as positive training examples become scarce.')
 p(d,'The completed work includes a structural audit of the 2,003 inherited spectra, a 110-coefficient feature matrix, published-catalogue matching, and a reproducible supervised benchmark with held-out evaluation. The principal adjustment was data access: continuous-coefficient downloads for new labeled sources failed, so the executed supervised benchmark uses 41 sampled flux bins. The original coefficient-based supervised comparison remains incomplete. This report distinguishes that limitation from the useful completed sampled-spectrum experiment.')
 table(d,['Original objective','Achieved outcome'],[['Audit and reuse existing Gaia data','Completed: 2,003 valid spectra and a 2,003 × 110 coefficient matrix.'],['Acquire catalogue labels','Completed for a documented convenience benchmark.'],['Raw coefficients versus PCA versus UMAP','Coefficient diagnostics completed; supervised comparison executed on sampled flux instead.'],['Rare-class evaluation','Completed on 73 catalogue CVs and 250 candidate controls.'],['Positive-class reduction study','Completed for training-positive scarcity at fixed test folds.'],['New candidate discovery','Not attempted; no discovery claim.']])
 page(d,'2. Data preparation and catalogue labels')
 p(d,'The inherited research selected nearby Gaia DR3 white dwarf candidates using parallax > 20 mas and a color-magnitude region. Its 2,003 original XP XML files each contain 55 BP and 55 RP coefficients. Every file passed checks for row count, coefficient and uncertainty length, finite values, nonnegative uncertainties, and duplicate source IDs. No source was removed as a PCA outlier.')
 note(d,n,'gf','The Gentile Fusillo et al. catalogue matched 1,998 of the 2,003 sources. Of these, 1,967 had Pwd ≥ 0.90 and 31 had intermediate probability; five original sources were unmatched. None met Pwd < 0.10. Therefore, the original sample did not provide a low-probability negative class, and unmatched sources were never treated as negatives.')
 note(d,n,'cv','The Inight et al. catalogue provided published CV classifications. Of 507 catalogue rows, 443 had valid Gaia identifiers. After excluding tentative subtype classifications and pre-polars, 318 were queried in Gaia metadata and 73 had XP availability. Exact Gaia identifiers were retained for the join. WD controls exclude all valid identifiers in that CV catalogue, including tentative entries.')
 note(d,n,'ids','The EDR3-labelled catalogue identifiers were joined to DR3 source identifiers because Gaia EDR3 and DR3 share the source list. This does not justify identifier equality for unrelated Gaia release pairs such as DR2 and DR3.')
 table(d,['Benchmark group','N','Label interpretation'],[['High-Pwd nearby WD candidates','250','Probability-derived candidate controls; not confirmed non-accretors.'],['Low-Pwd comparison sources','249','Probability-derived Stage 1 negative examples.'],['Published catalogue CVs','73','Non-tentative, non-PREP catalogue positives.']])
 p(d,'The 250 WD candidates were sampled with seed 42. Low-Pwd sources came from a capped catalogue query with parallax > 5 mas and were filtered for XP availability, randomized, and capped at 250. One CV overlap was excluded, leaving 249. The resulting benchmark is a convenience sample, not a population census.')
 page(d,'3. Scope adjustment and feature construction')
 note(d,n,'mc','Gaia continuous-coefficient spectrum requests and a raw-coefficient mirror returned errors. The accessible Heidelberg service supplies Monte Carlo sampled XP fluxes on a common grid of 41 bins from 400 to 800 nm. All 572 requested benchmark sources returned finite 41-element flux and error arrays. The benchmark uses these flux samples, not the original basis coefficients.')
 fig(d,B/'sample_overview.png','Figure 1. Sample composition and median L2-normalized sampled spectral shapes. Different group selection functions remain a potential confound.',6.1)
 p(d,'I normalized each source by its own Euclidean (L2) norm to reduce overall flux-amplitude differences. StandardScaler was then fitted within each training fold. A generic near-zero normalization tolerance initially mishandled tiny physical flux values; I replaced it with direct division by a verified nonzero norm, added a regression test, and reran the experiment. Only the corrected run is included in the results.')
 code(d,"def stable_l2(X):\n    norms = np.linalg.norm(X, axis=1, keepdims=True)\n    if not np.isfinite(norms).all() or (norms <= 0).any():\n        raise ValueError('Invalid spectrum norm')\n    return X / norms",'Code excerpt 1. Final source-level normalization. It learns no cross-source statistics and is followed by training-fold standardization.')
 p(d,'“Uncompressed samples” in the result tables means the full 41-bin normalized input with no dimensionality reduction. It does not mean 110 unmodified Gaia coefficients. PCA and UMAP each reduce that same 41-bin input to ten features.')
 page(d,'4. Experimental design and reproducibility')
 p(d,'Stage 1 compares 250 high-Pwd candidates with 249 low-Pwd controls; Stage 2 compares 73 CVs with 250 WD-candidate controls. For each task I used five stratified folds with seed 42. Every representation uses exactly the same held-out source assignments. PCA and UMAP are fitted only on training data; UMAP receives no class labels during embedding.')
 table(d,['Setting','Value'],[['Classifier','Random forest, 200 trees, balanced class weights, seed 42.'],['Decision threshold','0.50, fixed before evaluating held-out folds.'],['Representations','41 uncompressed bins; 10 PCA components; 10 UMAP dimensions.'],['UMAP configuration','15 neighbors; min_dist 0.1; 200 epochs; seed 42.'],['Preprocessing','Per-source exact L2 normalization, then fold-fitted StandardScaler.'],['Metrics','Precision, recall, F1, ROC-AUC, average precision, confusion matrices.'],['Scarcity conditions','100%, 50%, 25% of training CVs; fixed test folds and training negatives.']])
 code(d,"steps = [('normalize', FunctionTransformer(stable_l2)),\n         ('scale', StandardScaler())]\n# Add PCA or UMAP here; leave full samples for the baseline.\nsteps.append(('classifier', RandomForestClassifier(\n    n_estimators=200, class_weight='balanced',\n    random_state=42, n_jobs=2)))\npipeline = Pipeline(steps)\npipeline.fit(X[training_indices], y[training_indices])",'Code excerpt 2. Condensed pipeline structure. The executable implementation is scripts/run_sampled_benchmark.py; transforms are fitted inside each fold.')
 p(d,'The implementation saves per-fold metrics, out-of-fold source probabilities, input labels, configuration, package versions, and run logs. Runtime assertions verify disjoint train/test source IDs and the number of observations seen by the scaler. Five unit tests passed, including the tiny-flux regression check, a UMAP label-isolation test, and matched fold assignments across representations.')
 page(d,'5. Key results')
 p(d,'Stage 1: probability-label benchmark. PCA achieved mean F1 0.959 compared with 0.940 for uncompressed samples and 0.840 for UMAP. These are results against catalogue-probability labels; they do not independently validate stellar classifications.')
 metrics(d,'stage1_wd_proxy')
 p(d,'Stage 2: CV benchmark. Uncompressed samples and PCA had almost identical mean F1: 0.803 and 0.800. Their mean recall was about 0.698 and 0.699. UMAP had lower mean recall, about 0.435, and mean F1 0.575 under the fixed configuration. The small F1 difference between the first two representations is not evidence of a statistically reliable winner.')
 metrics(d,'stage2_cv_benchmark')
 fig(d,B/'stage2_cv_benchmark_confusion.png','Figure 2. Pooled out-of-fold confusion matrices for the full-training CV benchmark. Class 1 = catalogue CV; class 0 = WD-candidate control. Every source contributes once per representation.',6.1)
 p(d,'Precision-recall and ROC curves are included in the repository along with fold-level ROC-AUC and average precision. Pooled curves and confusion matrices describe the combined held-out predictions; they are not additional independent test sets.')
 page(d,'6. Training scarcity and interpretation')
 fig(d,B/'training_scarcity.png','Figure 3. Reducing CV training examples lowers recall. Error bars represent fold standard deviations, not confidence intervals.',5.9)
 table(d,['Training CV fraction','Uncompressed recall','PCA recall','UMAP recall'],[[f'{v:.0%}']+[f'{F[(F.task=="stage2_cv_benchmark")&(F.positive_training_fraction==v)&(F.representation==name)].recall.mean():.3f}' for name in NAMES] for v in [1,.5,.25]])
 p(d,'At one-quarter of the training positives, recall was approximately 0.314 for uncompressed samples, 0.263 for PCA, and 0.108 for UMAP. All methods lost recall. With fewer examples, high precision can coexist with low recall because a fixed 0.50 threshold makes the classifier more conservative. This experiment does not change the test prevalence; it measures scarcity of labeled training examples.')
 p(d,'The practical finding is that PCA compressed the sampled inputs with little loss of mean full-training CV F1 in this benchmark, while the tested UMAP configuration performed worse. Uncompressed samples retained more mean recall at the smallest training fraction. Neither finding establishes a universal representation ranking.')
 p(d,'The positive CV sample is small and survey selected. WD controls are candidate labels, not confirmed non-accreting objects. Random source folds do not remove differences in distance, brightness, or catalogue selection. The benchmark CV fraction is 22.6%, so precision and average precision should not be transferred directly to a much rarer all-sky search. No new accreting systems were discovered or validated.')
 page(d,'7. Achievements, future plans, and conclusion')
 p(d,'The project advanced from a methodological plan to a working, documented experiment. It now includes audited original data, catalogue joins, cached sampled spectra, three representation pipelines, paired held-out evaluation, a training-positive scarcity study, and code-level validation. The strongest remaining gap relative to the proposal is the raw-coefficient supervised comparison for the newly labeled sources.')
 p(d,'Future work should first restore the continuous-XP download route and repeat the experiment with the original 110 coefficients on the same labeled sources. It should then replace or verify proxy control labels, match survey selection and brightness distributions more carefully, evaluate on an external sample, and explore embedding dimensions or classifier thresholds using training-only validation. A real-prevalence experiment and follow-up candidate analysis would come after those steps.')
 p(d,'My conclusion is limited but useful: for this sampled-XP convenience benchmark, PCA and the uncompressed spectral baseline had similar mean CV F1, and both outperformed the tested UMAP setting. Representation choice mattered, but the data selection, labels, threshold, and amount of positive training data also constrained performance. A stronger claim about accretor discovery requires additional validation.')
 heading(d,'Evidence index')
 table(d,['Project location','Evidence'],[['scripts/ and tests/','Executable acquisition, preprocessing, evaluation, and checks.'],['results/sampled_benchmark/','Feature-label table, fold metrics, predictions, figures, and configuration.'],['data/catalogues/','Published-catalogue responses and Gaia metadata.'],['evidence/','Workflow, earlier-research provenance, and reproduced midterm checks.'],['docs/','Methodology, limitations, and GitHub upload instructions.']])
 heading(d,'Assistance and source attribution')
 p(d,'AI assistance was used for implementation, debugging, execution, and drafting. Scientific labels came from the cited catalogues; the executed supervised experiment did not use synthetic labels. Earlier research and reproduced toy checks are identified separately. The original research files and their license are preserved as provenance, and the source catalogues and Gaia-derived data are acknowledged in the repository.')
 return save(d,n,'A8_Final_Report.docx')
if __name__=='__main__':
 for fn in [a5,a6,a7,a8]:print(fn())
