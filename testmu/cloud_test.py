"""Real TestMu AI Selenium sessions. Requires active account and tunnel. No mock statuses."""
import os, sys, unittest
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
class CloudUI(unittest.TestCase):
    def setUp(self):
        browser=os.getenv("TESTMU_BROWSER","chrome").lower()
        factories={"chrome":webdriver.ChromeOptions,"firefox":webdriver.FirefoxOptions,"edge":webdriver.EdgeOptions,"safari":webdriver.SafariOptions}
        options=factories[browser]()
        options.set_capability("browserVersion",os.getenv("TESTMU_VERSION","latest"))
        options.set_capability("platformName",os.getenv("TESTMU_PLATFORM","Windows 11" if browser!="safari" else "macOS Sonoma"))
        options.set_capability("LT:Options",{
           "user":os.environ["LT_USERNAME"],"accessKey":os.environ["LT_ACCESS_KEY"],
           "build":os.getenv("TESTMU_BUILD","OrderFlow QA cloud regression"),
           "name":self._testMethodName,"tunnel":True,"tunnelName":os.getenv("LT_TUNNEL_NAME","orderflow"),
           "w3c":True,"network":True,"console":True,"visual":True,"video":True})
        self.driver=webdriver.Remote(command_executor="https://hub.lambdatest.com/wd/hub",options=options)
        self.addCleanup(self.driver.quit)
        self.wait=WebDriverWait(self.driver,25)
        self.driver.get(os.getenv("TESTMU_BASE_URL","http://localhost:8080"))
        self.wait.until(EC.text_to_be_present_in_element((By.ID,"summary"),"orders found"))
    def test_UI01_search_and_detail(self):
        Select(self.driver.find_element(By.ID,"status")).select_by_visible_text("SHIPPED")
        self.driver.find_element(By.CSS_SELECTOR("#searchform button")).click()
        self.wait.until(EC.text_to_be_present_in_element((By.ID,"summary"),"1 orders found"))
        self.driver.find_element(By.XPATH,"//button[text()='View OF-1002']").click()
        self.wait.until(EC.text_to_be_present_in_element((By.ID,"detail-status"),"SHIPPED"))
        self.assertEqual(self.driver.find_element(By.ID,"detail-id").text,"OF-1002")
    def test_UI02_customer_scope(self):
        Select(self.driver.find_element(By.ID,"role")).select_by_value("demo-customer-101")
        self.wait.until(EC.text_to_be_present_in_element((By.ID,"summary"),"2 orders found"))
        rows=self.driver.find_elements(By.CSS_SELECTOR,"#results tr")
        self.assertEqual(len(rows),2)
        self.assertTrue(all("C-101" in r.text for r in rows))
if __name__=="__main__":
    if not os.getenv("LT_USERNAME") or not os.getenv("LT_ACCESS_KEY"):
        raise SystemExit("TestMu credentials required. Cloud tests not executed.")
    unittest.main(verbosity=2)
