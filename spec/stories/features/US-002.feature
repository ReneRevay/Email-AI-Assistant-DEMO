Feature: Create a rule

  @SC-002-01 @R-MaintainBasePricesAndPricingRules @R-RecordInformationChangeHistory
  Scenario: The manager adds a valid room price
    Given the rule set has no room price for the room type "two-bedroom"
    And the manager "manager1" is logged in
    When the manager adds a room price of 120 EUR per night for "two-bedroom"
    Then the rule set contains the room price of 120 EUR for "two-bedroom"
    And the rule shows "manager1" as last modifier with the time of creation
    And the change history contains one entry for this creation by "manager1"

  @SC-002-02 @R-MaintainBasePricesAndPricingRules
  Scenario: A negative room price is rejected
    Given the manager is logged in
    When the manager adds a room price of -50 EUR per night for "two-bedroom"
    Then the room price is not saved
    And the manager is told that the price must be greater than 0
    And the change history has no new entry

  @SC-002-03 @R-OnlyAuthorizedStaffMayModifyHotelReferenceData
  Scenario: A receptionist cannot add rules
    Given a receptionist is logged in
    When the receptionist tries to add a service "sauna"
    Then the service is not saved
    And the receptionist is told that only the manager may change rules
