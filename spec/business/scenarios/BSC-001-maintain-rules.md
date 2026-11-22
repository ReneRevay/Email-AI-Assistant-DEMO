# BSC-001 Manager updates prices for an upcoming festival (approved by Rene Revay, 2026-11-22)

**Who starts it:** the hotel manager (ACT-Manager, role ROLE-ResponseRuleAdministrator).

**Situation:** A music festival takes place near the hotel from 4 to 6 May. Today is 10 April. Guests already
ask about rooms for that weekend, and the email assistant should be allowed to raise prices moderately.

**What happens:**

1. The manager logs in to the rule configuration interface and sees the current rules by category.
2. The manager adds the event "Music festival", 4–6 May, with a short description.
3. The manager checks the pricing settings: event pricing window 21 days, maximum event price increase 20 %.
4. The system checks the event (end date not before start date) and saves it. The event shows the manager as
   last modifier, and the change history gets a new entry.
5. The receptionist later opens the rules, sees the festival and the pricing settings, but cannot change them.

**Expected result:** From 13 April (21 days before 4 May) until 6 May the email assistant may quote room prices
up to 20 % above the base price; before and after that period it quotes the base price. The change is traceable
in the change history.

**Related:** R-MaintainBasePricesAndPricingRules, R-OnlyAuthorizedStaffMayModifyHotelReferenceData,
R-RecordInformationChangeHistory, R-AIAdjustedPricesMustNeverSupersetStaffBasePrices, BP-MaintainHotelReferenceInformation,
BS-RuleManagementService. The values 21 days and 20 % are an example, not approved settings.
