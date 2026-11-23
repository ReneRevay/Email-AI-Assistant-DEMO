Feature: Correct prices in answers

  Background:
    Given the base price of a one-bedroom room is 89 EUR per night
    And the event "Music festival" lasts from 4 May to 6 May
    And the event pricing window is 21 days and the maximum event price increase is 20 percent

  @SC-008-01 @R-AIAdjustedPricesMustNeverSupersetStaffBasePrices
  Scenario: Outside the event pricing period the base price is quoted
    Given today is 2 March
    And an unread inquiry email from the configured sender asks for the price of a one-bedroom room for the night of 10 March
    When the email assistant checks the mailbox
    Then the guest receives a reply that quotes 89 EUR per night

  @SC-008-02 @R-AIAdjustedPricesMustNeverSupersetStaffBasePrices
  Scenario: During the event pricing period the full increase is quoted
    Given today is 20 April
    And an unread inquiry email from the configured sender asks for the price of a one-bedroom room for the night of 5 May
    When the email assistant checks the mailbox
    Then the guest receives a reply that quotes 106.80 EUR per night

  @SC-008-04 @R-AIAdjustedPricesMustNeverSupersetStaffBasePrices
  Scenario: An event night asked about too early is quoted at the base price
    Given today is 2 March
    And an unread inquiry email from the configured sender asks for the price of a one-bedroom room for the night of 5 May
    When the email assistant checks the mailbox
    Then the guest receives a reply that quotes 89 EUR per night

  @SC-008-05 @R-AIAdjustedPricesMustNeverSupersetStaffBasePrices
  Scenario: A night outside the event is quoted at the base price even shortly before the event
    Given today is 20 April
    And an unread inquiry email from the configured sender asks for the price of a one-bedroom room for the night of 10 May
    When the email assistant checks the mailbox
    Then the guest receives a reply that quotes 89 EUR per night

  @SC-008-03 @R-AIAdjustedPricesMustNeverSupersetStaffBasePrices @R-EscalateRequestsRequiringHumanReview
  Scenario: A reply with a wrong price is not sent
    Given today is 2 March
    And an unread inquiry email from the configured sender asks for the price of a one-bedroom room for the night of 10 March
    And the prepared reply quotes 120 EUR per night
    When the email assistant checks the mailbox
    Then the guest receives no reply
    And the inquiry email stays unread with the label "Needs review"
    And the handling is recorded as an escalation because of a wrong price
