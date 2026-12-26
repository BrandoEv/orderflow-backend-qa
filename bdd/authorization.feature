@OF-102 @API08 @ES09
Feature: Customer data isolation
  Scenario: Customer cannot read another customer's order
    Given customer C-101 is authenticated
    When the customer requests order OF-1002
    Then the API returns HTTP 403 FORBIDDEN
    And search results contain only C-101 orders
