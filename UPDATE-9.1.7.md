# 9.1.7 — compilation fix

Fix the undefined `page` variable in the non-Indo-Pak Mushaf reader (MainActivity.java line 531). Use `wanted`, the current Uthmani page number, and its 604-page range for the accessibility label. Remove the redundant label override. The separate 610-page Indo-Pak reader remains unchanged. All 9.1.6 font options, font fetching, package ID, and signing verification remain unchanged. Version code 84.
