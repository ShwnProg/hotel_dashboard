# Hotel Booking Data Analytics

## Remaining evidence before submission

- [ ] Title page. Add the proponents, course and section, instructor and submission date.
- [ ] Section IX. No implemented slowly changing dimension update was established from the project files. The report skips IX. Add the actual script, before and after records, and an explanation of how history is handled once a demonstration exists.
- [ ] Section X. The five statements ran against hotel_dw using MySQL Connector/Python. Figures 2 to 6 display formatted copies of those results. To meet the guide's execution screenshot requirement, run the blocks in sql/Hotel_Booking_OLAP_Queries.sql individually in MySQL Workbench and capture the editor and result grid together.
- [ ] Section XVI. Add the original dataset publisher and URL if available. The CSV supplies neither a verified source URL nor currency. Software home pages are included as identifiers. External links were not independently tested.
- [ ] Confirm upload identity. The uploaded Workbench file could not be opened directly. The local source/scehma-design.mwb has the same filename and size of 20,899 bytes. Its SHA-256 is 4A9AB62E7B7C3AFD14343A061F44681631F489EB2626B6B12C23D8B840FFDF3C. Check against the uploaded copy if it was revised separately.
- [ ] Check Word pagination after completing the title page. The DOCX passed structural checks. Word automation was unavailable, so the PDF was separately rendered from the same content and visually reviewed.

## Verified work

- [x] Sections I to III. Reporting problems, project scope and users.
- [x] Sections IV and V. All 29 source fields, record reconciliation and quality checks. Revenue outliers retained.
- [x] Sections VI to VIII. Compared local Workbench columns, types, primary keys and 18 foreign keys with the warehouse. Editable SVG and PNG in diagrams.
- [x] Section X. Five read-only OLAP queries executed. Figures use sql/0.png through sql/4.png in query order.
- [x] Sections XI and XII. Eight business questions and four live Streamlit page captures. Full-resolution originals are in screenshots.
- [x] Sections XIII to XV. Fifteen indicators, eight answers and related recommendations. Supporting read-only statements in sql/Findings.sql.
- [x] All 13 project unit tests passed. The source code, original models, data and database were left unchanged.
