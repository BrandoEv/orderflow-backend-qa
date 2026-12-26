@OF-104 @API14 @SQL18
Feature: Idempotent order submission
  Scenario: A customer retries the same order after a timeout
    Given SKU-100 has 17 units available
    When customer C-101 creates one SKU-100 with idempotency key "retry-order"
    And submits the identical request with the same key
    Then the second response returns the same order ID and HTTP 200
    And the database contains exactly one new order
    And inventory has decreased by exactly one unit
