Feature: Availability questions go to staff

  @SC-009-01 @R-EscalateRequestsRequiringHumanReview
  Scenario: A question about a free room is left for staff
    Given an unread inquiry email from the configured sender asks "Do you have a free double room on 5 May?"
    When the email assistant checks the mailbox
    Then the guest receives no reply
    And the inquiry email stays unread with the label "Needs review"
    And the handling is recorded as an escalation because it asks about availability
