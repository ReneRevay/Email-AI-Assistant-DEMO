Feature: Change a rule

  @SC-003-01 @R-MaintainBasePricesAndPricingRules
  Scenario: The manager changes opening hours
    Given the opening hours of the reception are 07:00 to 22:00
    And the manager "manager1" is logged in
    When the manager changes the opening hours of the reception to 06:00 to 23:00
    Then the rule set contains the opening hours 06:00 to 23:00 for the reception
    And the rule shows "manager1" as last modifier with the time of the change
    And the change history contains the old and the new opening hours

  @SC-003-02 @R-MaintainBasePricesAndPricingRules
  Scenario: A rule changed meanwhile is not overwritten
    Given the manager "manager1" has loaded the room price for "one-bedroom"
    And the manager "manager2" has since changed the room price for "one-bedroom"
    When "manager1" saves a new room price for "one-bedroom"
    Then the change of "manager1" is not saved
    And "manager1" is told that "manager2" changed the rule meanwhile and when

  @SC-003-03 @R-MaintainBasePricesAndPricingRules
  Scenario: An event cannot end before it starts
    Given the event "Music festival" lasts from 4 May to 6 May
    And the manager is logged in
    When the manager changes the end date of "Music festival" to 2 May
    Then the change is not saved
    And the manager is told that the end date must not be before the start date

  @SC-003-04 @R-ProtectSystemSection
  Scenario: The system section cannot be changed by any user
    Given the rule set contains a system section with the reply to the monitoring test email
    And the manager is logged in
    When the manager tries to change the reply to the monitoring test email
    Then the system section stays unchanged
    And the change history has no new entry

  @SC-003-05 @R-MaintainBasePricesAndPricingRules
  Scenario: The category of a rule cannot change
    Given the rule set contains the service "breakfast"
    And the manager is logged in
    When the manager tries to change the service "breakfast" into hotel information
    Then the rule stays a service
    And the manager is told to delete the rule and create a new one instead
