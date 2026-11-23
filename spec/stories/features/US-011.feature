Feature: Answer the monitoring test email

  @SC-011-01 @R-AnswerMonitoringTestEmail
  Scenario: The monitoring test email gets the fixed reply without AI
    Given the system section contains the reply to the monitoring test email
    And an unread email from the monitoring sender with the subject "Email Assistant Monitoring Test Email" is in the inbox
    When the email assistant checks the mailbox
    Then the monitoring sender receives the reply to the monitoring test email unchanged
    And the AI service was not used
    And the test email is marked as read

  @SC-011-02 @R-AnswerMonitoringTestEmail
  Scenario: The test subject from an unknown sender is not answered
    Given an unread email from an unknown sender with the subject "Email Assistant Monitoring Test Email" is in the inbox
    When the email assistant checks the mailbox
    Then the sender receives no reply
    And the email stays unread without a label
