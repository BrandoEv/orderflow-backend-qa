# TestMu AI (formerly LambdaTest) — genuine cloud testing

Run this only with your own account and a local, synthetic OrderFlow instance. It is not a second platform: LambdaTest is now TestMu AI. No cloud account or credentials were available during project construction.

1. Start the app with the full Compose stack, or the lightweight mode for UI practice. Ensure fixed mode and reset fixtures before cloud tests (curl -X POST -H 'Authorization: Bearer demo-admin' http://127.0.0.1:8080/api/test/reset).
2. Sign into TestMu AI and obtain the access key there. Do not put either secret in Git, screenshots, or chat.
3. Download and unzip the official tunnel binary matching your Mac architecture: https://www.testmuai.com/support/docs/test-locally-hosted-websites-with-selenium/
4. Set credentials in your local shell without writing them to source files. Start the named tunnel:
   ```bash
   ./LT --user "$LT_USERNAME" --key "$LT_ACCESS_KEY" --tunnelName orderflow
   ```
5. Separate terminal (same credentials):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r testmu/requirements.txt
   TESTMU_BROWSER=chrome TESTMU_PLATFORM="Windows 11" python testmu/cloud_test.py
   TESTMU_BROWSER=firefox TESTMU_PLATFORM="Windows 11" python testmu/cloud_test.py
   TESTMU_BROWSER=edge TESTMU_PLATFORM="Windows 11" python testmu/cloud_test.py
   TESTMU_BROWSER=safari TESTMU_PLATFORM="macOS Sonoma" python testmu/cloud_test.py
   ```
   Exact browser/OS coverage depends on your plan and current TestMu capability generator. Set TESTMU_VERSION if required.
6. Check the real session dashboard, record session links, and attach network/console/video evidence to your Xray execution. Results are not pre-populated. Stop the tunnel after testing.

Reference: https://www.testmuai.com/support/docs/selenium-automation-capabilities/


## Test Manager (separate capability within TestMu AI)
Import test-manager-import.csv in Test Manager using CSV field mapping: Title, Folder Name, Preconditions, Manual Steps, Expected Outcomes, Priority, Tags. Preview the 62 distinct titles and resolve any mapping or plan-specific field differences before committing. Create a run named OrderFlow fixed-stack release candidate, assign cases, and record actual execution with evidence. Keep the Xray/Jira run as the authoritative test-management record and use Test Manager as independent practice or a synced workspace; don't count the same executed tests twice. Import has not been performed.

Official guide: https://www.testmuai.com/support/docs/csv-import/
