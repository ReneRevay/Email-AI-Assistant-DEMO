Feature: Test that the email assistant answers

  @SC-013-01 @R-SendScheduledTestEmails @R-VerifyTestResponsesWithinTheDefinedTimeLimit
  Scenario: A test reply in time passes the test
    Given the system section contains the reply to the monitoring test email
    When the monitoring sends a monitoring test email
    And the test reply with the expected text arrives after 20 seconds
    Then the test has passed
    And no failure alert is sent

  @SC-013-02 @R-VerifyTestResponsesWithinTheDefinedTimeLimit @R-NotifyStaffOfDetectedFailures
  Scenario: A missing test reply fails the test
    Given the system section contains the reply to the monitoring test email
    When the monitoring sends a monitoring test email
    And no test reply arrives within 45 seconds
    Then the test has failed
    And a failure alert says that test emails are not answered

  @SC-013-03 @R-VerifyTestResponsesWithinTheDefinedTimeLimit
  Scenario: A test reply with a different text fails the test
    Given the system section contains the reply to the monitoring test email
    When the monitoring sends a monitoring test email
    And a test reply with a different text arrives after 20 seconds
    Then the test has failed
