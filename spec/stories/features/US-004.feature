Feature: Delete a rule

  @SC-004-01 @R-MaintainBasePricesAndPricingRules @R-RecordInformationChangeHistory
  Scenario: The manager deletes a service that is no longer offered
    Given the rule set contains the service "gym"
    And the manager "manager1" is logged in
    When the manager deletes the service "gym"
    Then the rule set no longer contains the service "gym"
    And the change history contains the deletion by "manager1" with the last value of "gym"

  @SC-004-02 @R-OnlyAuthorizedStaffMayModifyHotelReferenceData
  Scenario: A receptionist cannot delete rules
    Given the rule set contains the service "gym"
    And a receptionist is logged in
    When the receptionist tries to delete the service "gym"
    Then the rule set still contains the service "gym"
    And the receptionist is told that only the manager may change rules
