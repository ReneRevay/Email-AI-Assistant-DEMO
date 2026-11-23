# BSC-003 The email assistant stops answering (approved by Rene Revay, 2026-11-23)

**Who starts it:** nobody – the monitoring runs on its own (BE-AvailabilityCheckDue, BE-DailyFunctionalTestDue).

**Situation:** The email assistant answers guests; the monitoring checks it every 30 seconds and sends a test email
every 60 seconds.

**What happens:**

1. At 10:00 the email assistant's container stops.
2. The status checks at 10:00:15 and 10:00:45 get no answer. After the second one, the receptionist receives a
   failure alert: "The email assistant is not available since 10:00:15 – no answer to the status check."
3. The test email sent at 10:01 gets no reply within 45 seconds; a response failure starts, and a second alert says
   that test emails are not answered.
4. No further alerts follow while the container is down.
5. At 10:20 the container runs again. The next status check and the next test pass; staff receive two messages that
   the email assistant is available and answers again.

**Expected result:** Staff know within about a minute that guests are not being answered automatically, can answer
emails manually meanwhile, and know when the email assistant works again.

**Related:** R-CheckHostAvailabilityPeriodically, R-CheckEmailServiceAvailability, R-SendScheduledTestEmails,
R-VerifyTestResponsesWithinTheDefinedTimeLimit, R-NotifyStaffOfDetectedFailures,
BP-MonitorEmailServiceAvaibilityAndResponseCapability, BS-ServiceMonitoringAndAlertingService. Times are an example.
