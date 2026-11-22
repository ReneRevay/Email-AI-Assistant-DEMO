Feature: View the current rules

  @SC-001-01 @R-ProvideAStaffMaintenanceInterface
  Scenario: A receptionist reads the current rules
    Given the rule set contains a room price for the room type "one-bedroom"
    And a receptionist is logged in
    When the receptionist asks for the current rules
    Then the receptionist sees the room price for "one-bedroom" with its last modifier and time

  @SC-001-02 @R-OnlyAuthorizedStaffMayModifyHotelReferenceData
  Scenario: Nobody can read rules without logging in
    Given the rule set contains rules
    And the user is not logged in
    When the user asks for the current rules
    Then no rule is shown
    And the user is asked to log in

  @SC-001-03 @R-ProtectSystemSection
  Scenario: The system section is never shown
    Given the rule set contains a system section with the reply to the monitoring test email
    And a manager is logged in
    When the manager asks for the current rules
    Then the reply to the monitoring test email is not among the shown information
