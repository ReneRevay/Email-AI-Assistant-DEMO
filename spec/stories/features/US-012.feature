Feature: Check that the email assistant is alive

  @SC-012-01 @R-CheckHostAvailabilityPeriodically
  Scenario: A living email assistant causes no alert
    Given the email assistant answers status checks
    And its last successful mailbox check was 10 seconds ago
    When the monitoring makes two status checks
    Then no failure alert is sent

  @SC-012-02 @R-CheckHostAvailabilityPeriodically @R-NotifyStaffOfDetectedFailures
  Scenario: An email assistant that does not answer twice causes one alert
    Given the email assistant does not answer status checks
    When the monitoring makes two status checks
    Then exactly one failure alert is sent to the alert recipient
    And the alert says that the email assistant is not available and since when

  @SC-012-03 @R-CheckEmailServiceAvailability
  Scenario: An email assistant that no longer checks the mailbox causes an alert
    Given the email assistant answers status checks
    And its last successful mailbox check was 2 minutes ago
    When the monitoring makes two status checks
    Then exactly one failure alert is sent to the alert recipient
    And the alert says that the email assistant does not check the mailbox

  @SC-012-04 @R-CheckHostAvailabilityPeriodically
  Scenario: A single missed status check causes no alert
    Given the email assistant does not answer the next status check
    And it answers again afterwards with a recent mailbox check
    When the monitoring makes two status checks
    Then no failure alert is sent
