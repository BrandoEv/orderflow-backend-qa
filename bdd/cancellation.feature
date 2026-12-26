@OF-105 @API17 @SQL17 @ES10
Feature: Cancellation consistency
  Scenario: Cancel a pending order
    Given order OF-1001 is pending with two SKU-100 units
    When the owning customer cancels it
    Then PostgreSQL stores CANCELLED
    And stock is restored by two units
    And the Elasticsearch document shows CANCELLED instead of PENDING
