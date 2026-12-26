# Jira + Xray Cloud test management

## Setup (requires your Jira/Xray account)
1. Create a Jira project (example key OF). Import or create the ten stories using docs/user-stories.csv. Keep External ID as a label or description field; actual Jira keys will be generated.
2. Open Xray Test Case Importer, upload test-case-import.csv, select comma delimiter, map Issue Id, Summary, Test Type, Action, Data, and Result. Requirement ID is a reference column: link each imported Test to the matching actual Story via docs/traceability.csv. Review field mapping and preview before completing import. Import availability depends on your Jira/Xray plan.
3. Create a Test Plan: OrderFlow Release 1.0. Create a Test Execution and organize API, SQL, Elastic and Cloud UI tests. Import the two cloud cases separately from docs/cloud-ui-cases.csv if you want them in the Xray execution.
4. Fill xray/test-key-map.csv with the actual generated Xray Test issue keys. Never guess them. The CSV includes the 60 automated core checks.
5. Generate JUnit results using scripts/run_suite.py with the selected stack. Dry-run mapping:
   ```bash
   python3 xray/import_results.py run-output/orderflow.xml --project OF
   ```
6. To upload real outcomes, set XRAY_CLIENT_ID and XRAY_CLIENT_SECRET securely in your shell using API keys from Xray Global Settings. Run with --submit only after verifying mapping:
   ```bash
   python3 xray/import_results.py run-output/orderflow.xml --project OF --submit
   ```
   For an existing Test Execution, add --execution-key OF-123 using its actual key. The script does not import skipped cases as passed, rejects missing mapping on submit, and never prints tokens.
7. Attach relevant raw logs or CI artifacts, link the seeded defects to the failed tests, retest fixed mode in a separate execution, and review the requirements traceability report.

This project supplies import-ready artifacts and a real API client, not a claim that a hosted Jira tenant has already been populated. Import mapping may vary by your Xray edition; CSV is test case design, while XML/result import records actual automated runs.

Official Xray documentation: https://docs.getxray.app/space/XRAYCLOUD/44565892/REST%2BAPI and https://www.getxray.app/test-management/
