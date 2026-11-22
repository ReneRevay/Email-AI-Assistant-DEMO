Feature: Read the change history

  @SC-005-01 @R-RecordInformationChangeHistory
  Scenario: A receptionist reads who changed a price
    Given the manager "manager1" changed the room price for "one-bedroom" from 90 EUR to 95 EUR
    And a receptionist is logged in
    When the receptionist asks for the change history
    Then the receptionist sees that "manager1" changed the room price for "one-bedroom" from 90 EUR to 95 EUR and when
