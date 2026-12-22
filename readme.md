# oicen-corpus-parchment-1150-1450

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24891727.svg)](https://doi.org/10.5281/zenodo.24891727)

This repository contains Old Icelandic/Norse manuscripts and fragments (AM, GKS, Holm; 1150-1450) automatically transcribed with [OICEN-HTR](https://doi.org/10.5281/zenodo.23018274) (v1.0). Transcription quality varies considerably.

The easiest way to use the corpus is to download the Excel sheet containing the text lines extracted from the PAGEXMLs: [textlines.xslx](https://github.com/NKCZ/oicen-corpus-parchment-1150-1450/raw/refs/heads/main/TextLinesData/textlines.xlsx?download=).

The results can also be viewed in a dedicated image and transcription viewer: [OICEN Corpus Viewer](https://nkcz.github.io/oicen-corpus-viewer/).

## Corpus

The temporal scope is 1150 up to, but not including, 1450, based on the `date_mid_average` field in the [ONP JSON data](https://onp.ku.dk/data/m).

The repository contains parchment manuscripts from AM, GKS, and Holm.

Images for AM and GKS are from Handrit and Sprogsamlinger.dk. If the mss. were available in both image providers, preference was given to Handrit.

Images for Holm are from manuscripta.se.

| Source | Manuscript folders | Images |
|---|---:|---:|
| Handrit | 255 | 14,726 |
| Sprogsamlinger.dk | 88 | 6,136 |
| manuscripta.se (Holm) | 32 | 5,041 |
| **Total** | **375** | **25,903** |

The following mss. are not included:

- Mss. for which MENOTA, EAE, or EMROON editions are available (with exceptions).

- Mss. unavailable in the three image providers:

  AM 1056 I 4to, AM 1056 III 4to, AM 1056 IV 4to, AM 1056 VII 4to, AM 315 g fol, AM 567 XIV gamma 4to, AM 567 XIX gamma 4to, AM 567 XVII gamma 4to, AM 921 II 4to, AM 921 IV 1 4to, AM 921 IV 2 4to, AM 921 V 4to, GKS 1154 fol, and GKS 1347 4to.

  GKS 1154 fol is also available through [kb.dk](https://permalink.kb.dk/permalink/2006/manus/3/dan/).

## Methodology

- Segmentation (layout, baselines, and line masks): OICEN-SEG (v0.1).
- HTR: [OICEN-HTR (CATMuS; v1.0)](https://doi.org/10.5281/zenodo.23018274).
- Post-HTR correction: none (yet).

## Folder Structure

```text
Collection/
└── Manuscript A/
    ├── oicen_catmus/  # HTR results
       └── image_filename.xml  # PAGEXML
TextLinesData/
└── *.xlsx, *.csv, and *.parquet  # Dataset files
```

### Handrit example

```text
Handrit/
└── AM 1 e beta I fol/
    └── oicen_catmus/
       ├── AM02-0001-e-beta-I-0001r.xml
       ├── ...
       └── AM02-0001-e-beta-I-0006v.xml
```

## Collection names

| Repository folder | Provider |
|---|---|
| `Handrit` | Handrit |
| `Sprogsamlinger` | Sprogsamlinger.dk |
| `Holm` | manuscripta.se |

## Manuscript-folder names

For Handrit and manuscripta.se, folder names follow the ONP manuscript index. However, format terms are `fol`, `4to`, `8vo`, and `12mo`.

For Sprogsamlinger, folder names follow the manuscript name used by Sprogsamlinger.dk.


- Manuscript: AM 595 b 4to
- Sprogsamlinger URL: <https://sprogsamlinger.ku.dk/q.php?p=ds/hjem/mapper/10267>
- Folder name: `AM 595 b 4to`

## PAGE XML names

### 1. Handrit

For Handrit, the filename is the page surface ID used in the Handrit TEI-XML manuscript description.

- Manuscript and page: `AM 1 e beta I fol 1r`
- Handrit surface ID: `AM02-0001-e-beta-I-0001r`
- PAGE XML filename: `AM02-0001-e-beta-I-0001r.xml`
- Corresponding image: `AM02-0001-e-beta-I-0001r.jpg`

```xml
<Page imageFilename="AM02-0001-e-beta-I-0001r.jpg"
      imageWidth="8372"
      imageHeight="9502">
```

### 2. Sprogsamlinger

For Sprogsamlinger, the filename is based on the manuscript name and the final image ID from the provider URL.

- Manuscript and page: `AM 595 b 4to 1-5`
- Image URL: `https://sprogsamlinger.ku.dk/projects/sprogsamlinger/ds-img.php?rotate=0&path=billeder/Arnamagnæansk/AM håndskrifter/AM 4to/AM 595 b 4to/1-5/håndskriftskode_AM 595 b 4to_1-5_801266_.jpg`
- PAGE XML filename: `håndskriftskode_AM 595 b 4to_1-5_801266_.xml`
- Corresponding image: `håndskriftskode_AM 595 b 4to_1-5_801266_.jpg`

```xml
<Page imageFilename="håndskriftskode_AM 595 b 4to_1-5_801266_.jpg"
      imageWidth="4768"
      imageHeight="6016">
```

### 3. manuscripta.se (Holm)

For manuscripta.se, the filename consists of the ONP-index name and the IIIF page label.

- Manuscript: `Holm perg 1 fol`
- IIIF page label: `f. 1r`
- PAGE XML filename: `Holm perg 1 fol_f. 1r.xml`
- Corresponding image: `Holm perg 1 fol_f. 1r.jpg`

```xml
<Page imageFilename="Holm perg 1 fol_f. 1r.jpg"
      imageWidth="7114"
      imageHeight="9275">
```

## Notes

- Sprogsamlinger contains duplicate images that differ only in brightness. These have not yet been de-duplicated.
- The image named in the PAGE XML `imageFilename` attribute must match the associated image filename exactly.
- Transcription quality varies considerably. Although quality correlates with the confidence measure, the measure is strongly model-dependent, so a high confidence value does not always indicate a good transcription.

## Use cases

### 1. eScriptorium

The PAGE XML files and their associated images can be uploaded directly to [eScriptorium](https://escriptorium.readthedocs.io/en/latest/).

### 2. TextLinesData

The TextLinesData contains text lines extracted from the PAGE XML files.

Available files:

- `TextLinesData/textlines.csv`
- `TextLinesData/textlines.xlsx`
- `TextLinesData/textlines.parquet`

The main columns are:

| Column | Description |
|---|---|
| `source_file` | Relative path to the source PAGE XML file |
| `collection` | `Handrit`, `Sprogsamlinger`, or `Holm` |
| `manuscript_folder` | Manuscript folder name |
| `page_id` | Image/page filename identifier |
| `textline_id` | Unique text-line identifier |
| `conf` | HTR confidence score for the text line |
| `text` | Transcribed text |

Example row:

```text
source_file=Holm/Holm perg 7 4to/oicen_catmus/Holm perg 7 4to_f. 57r.xml
collection=Holm
manuscript_folder=Holm perg 7 4to
page_id=Holm perg 7 4to_f. 57r.jpg
textline_id=_2c5db42b-34e6-4cde-948d-eca84631f920
conf=0.9211
text=⁊ ok hallb͛u .ꝺ. úílꝼſ o arga . hͦ vͬ ſẏſꞇ͛ halbıarn̅ h alꝼꞇrollz ı hrapnıſﬅo ꝼoður
```

Example loading with pandas:

```python
import pandas as pd

textlines = pd.read_parquet("textlines.parquet")
print(textlines.head())
```

- Text lines before filtering empty or near-empty lines: 1,273,908
- Text lines after filtering lines shorter than one character: 1,259,635
- Approximate number of words: 14,955,104
- Approximate number of characters: 65,447,777

Text lines by average word confidence:

| Threshold | Count |
|---|---:|
| >0.95 | 5,044 |
| >0.90 | 16,724 |
|>=0.80 | 23,503 |
| <0.80 | 2,289 |

Manuscripts by average confidence:

| Threshold | Count |
|---|---:|
| >0.95 | 22 |
| >0.90 | 133 |
| >=0.80 | 288 |
| <0.80 | 86 |

<!--### 3. GlyphData

The GlyphData contains glyphs information extracted from the PAGE XML files.

<!-- out-dated
- 40,162,930 glyphs after excluding trivial empty or blank-space glyphs
- Confidence >0.95: 26,019,670
- Confidence >0.90: 29,033,391
- Confidence >=0.80: 32,207,671
- Confidence <0.80: 7,952,816-->

## License

The license of the corpus is [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

Images are not distributed in this repository. They remain subject to the licensing terms of the respective image providers.

## Citation

Github repository snapshot:

```bibtex
@dataset{czindrity2026oicenGithub,
  author = {Czindrity, N. K.},
  title  = {oicen-corpus-parchment-1150-1450},
  year   = {2026},
  note   = {Github repository snapshot}
}
```

For the official releases, check the versions under the <a href="https://github.com/NKCZ/oicen-corpus-parchment-1150-1450/releases">Releases tab</a> and the citation suggestion in the <a href="https://zenodo.org/record/24891727">Zenodo record</a> (preferred citation).

```bibtex
@dataset{czindrity2026oicenCorpus,
  author  = {Czindrity, N. K.},
  title   = {oicen-corpus-parchment-1150-1450: Corpus of HTR-Transcribed Old Icelandic/Norse Manuscripts and Fragments from 1150 up to 1450},
  year    = {2026},
  version = {0.1},
  url     = {https://doi.org/10.5281/zenodo.24891727},
  note    = {Zenodo release}
}
```
