Feature: Automatic answer to a guest

  @SC-007-01 @R-AnswerStandardInquiriesAutomatically @R-UseVerifiedHotelInformation
  Scenario: A question covered by the rule set is answered automatically
    Given the rule set says that check-in is from 14:00
    And an unread inquiry email from the configured sender asks "When can I check in?"
    When the email assistant checks the mailbox
    Then the guest receives a reply that check-in is from 14:00
    And the reply says that it was generated automatically and is signed "Hotel Tilia"
    And the inquiry email is marked as read
    And the handling is recorded as an automatic reply

  @SC-007-02 @R-AnswerStandardInquiriesAutomatically
  Scenario: The reply is in the guest's language
    Given the rule set says that check-in is from 14:00
    And an unread inquiry email from the configured sender asks in Slovak "Od kedy je možný check-in?"
    When the email assistant checks the mailbox
    Then the guest receives a reply in Slovak

  @SC-007-03 @R-UseVerifiedHotelInformation @R-EscalateRequestsRequiringHumanReview
  Scenario: A question not covered by the rule set is left for staff
    Given the rule set says nothing about airport transfers
    And an unread inquiry email from the configured sender asks "Do you offer an airport transfer?"
    When the email assistant checks the mailbox
    Then the guest receives no reply
    And the inquiry email stays unread with the label "Needs review"
    And the handling is recorded as an escalation with its reason
