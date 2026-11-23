Feature: Reliable mailbox handling

  @SC-010-01 @R-AnswerStandardInquiriesAutomatically
  Scenario: A handled email is not handled again
    Given an inquiry email from the configured sender was already answered automatically
    And the email has been marked as unread again
    When the email assistant checks the mailbox
    Then the guest receives no second reply

  @SC-010-02 @R-AnswerStandardInquiriesAutomatically
  Scenario: Emails from other senders are not touched
    Given an unread email from another sender asks "When can I check in?"
    When the email assistant checks the mailbox
    Then the sender receives no reply
    And the email stays unread without a label

  @SC-010-03 @R-EscalateRequestsRequiringHumanReview
  Scenario: The AI service is unavailable
    Given an unread inquiry email from the configured sender asks "When can I check in?"
    And the AI service is unavailable
    When the email assistant checks the mailbox
    Then the guest receives no reply
    And the inquiry email stays unread without a label

  @SC-010-04 @R-EscalateRequestsRequiringHumanReview
  Scenario: After three failed attempts the email is left for staff
    Given an unread inquiry email from the configured sender asks "When can I check in?"
    And the AI service was unavailable at the last 2 mailbox checks
    And the AI service is unavailable
    When the email assistant checks the mailbox
    Then the guest receives no reply
    And the inquiry email stays unread with the label "Needs review"
    And the handling is recorded as an escalation because the AI service was unavailable
