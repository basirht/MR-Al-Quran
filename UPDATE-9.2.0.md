# 9.2.0 — Triple Mushaf (private build)

Overlay this source ZIP onto the existing 9.1.9 repository. Do not remove existing `app/src/main/assets/indopak` or change signing. Keep the two original QUL bundles (`qul-bundle.zip` and `qul-bundle (2).zip`, or equivalent filenames beginning with `qul-bundle`) in Downloads. Run:

```
python tools/prepare_mushafs920.py ~/storage/downloads
python tools/release_preflight.py
```

The preparation script checks the exact SHA-256 of both bundles, SQLite integrity, complete ordered word/verse coverage, DOCX page/line counts, and pinned generated asset hashes. It writes only `app/src/main/assets/mushafs920`. Commit the generated assets along with the source overlay to the existing **private** repository. The font is already present in the original `indopak` assets; the supplied Taj font is byte-identical. No fonts or QUL archives are included in this source ZIP. Do not publish the assets or APK without verifying the relevant distribution permissions.

Settings → Reading → Mushaf Edition, or reader overflow → Mushaf Edition. Qudratullah (610 pages), Taj Company (847 pages), Gaba (1890 pages). The app stores page and anchor per edition and keeps bookmarks keyed by surah/ayah. Existing audio/translation/verse mode and page actions are reused; translations/audio may require downloads. Only one alternate navigation index and three page objects are cached. Original page counts include shorter introductory/final pages. New line data preserves the original DOCX paragraphs with DB word-range mapping; non-centered lines are right-aligned, not fully justified. Decorative headings are app UI, not facsimile print layouts. Gaba's DB has only one explicit basmallah row (surah 2); for surahs 3–114 except 9, the app adds the original 1:1 basmallah without the verse marker within the heading, not as a mapped line. Source differences (27 Taj lines and 2 Gaba lines) are flagged before the page and recorded in the generated indexes with both texts. Original Qudratullah differences at 27:21 and 59:13 remain. Expert review is necessary; integrity checks are not religious-text certification.

Digital Khatt remains preview-only: Gaba DOCX uses the original Nastaleeq script, and the supplied Digital Khatt DB has a bare end-of-ayah mark at 1:1. Its script/font pairing and display need review before enabling. No other new font activated. Android compilation and on-device rendering/interaction tests are not performed here. Existing signing workflow only changes the artifact version.
