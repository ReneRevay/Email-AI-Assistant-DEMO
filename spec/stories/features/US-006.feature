Feature: Set event pricing

  @SC-006-01 @R-MaintainBasePricesAndPricingRules
  Scenario: The manager sets the event pricing
    Given the manager is logged in
    When the manager sets the event pricing window to 21 days and the maximum event price increase to 20 percent
    Then the pricing settings contain 21 days and 20 percent for all events

  @SC-006-02 @R-MaintainBasePricesAndPricingRules
  Scenario: An increase above 100 percent is rejected
    Given the maximum event price increase is 20 percent
    And the manager is logged in
    When the manager sets the maximum event price increase to 150 percent
    Then the maximum event price increase stays 20 percent
    And the manager is told that the increase must be between 0 and 100 percent

  @SC-006-03 @R-MaintainBasePricesAndPricingRules
  Scenario: A pricing window longer than a year is rejected
    Given the event pricing window is 21 days
    And the manager is logged in
    When the manager sets the event pricing window to 400 days
    Then the event pricing window stays 21 days
    And the manager is told that the window must be a whole number of days from 0 to 365

  @SC-006-04 @R-MaintainBasePricesAndPricingRules
  Scenario: A new rule set allows no price increase
    Given a new rule set has been created
    When anyone logged in asks for the pricing settings
    Then the event pricing window is 0 days
    And the maximum event price increase is 0 percent
