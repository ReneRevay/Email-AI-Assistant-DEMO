Feature: Tell staff about failures without flooding them

  @SC-014-01 @R-NotifyStaffOfDetectedFailures
  Scenario: A lasting failure is reported once
    Given an availability failure has been reported to the alert recipient
    When the email assistant still does not answer at the next 5 status checks
    Then no further failure alert is sent

  @SC-014-02 @R-NotifyStaffOfDetectedFailures
  Scenario: Staff learn that the failure ended
    Given an availability failure has been reported to the alert recipient
    When the email assistant answers the next status check with a recent mailbox check
    Then the alert recipient receives a message that the email assistant is available again

  @SC-014-03 @R-NotifyStaffOfDetectedFailures
  Scenario: An alert that cannot be sent is logged
    Given the monitoring sender's mailbox cannot send emails
    And the email assistant does not answer status checks
    When the monitoring makes two status checks
    Then the failure is written to the monitoring log
    And the monitoring keeps checking
