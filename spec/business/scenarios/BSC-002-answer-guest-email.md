# BSC-002 A guest asks about breakfast and a room price (approved by Rene Revay, 2026-11-23)

**Who starts it:** a guest (SH-Customer) by sending an inquiry email.

**Situation:** The rule set contains the breakfast opening hours, the base price of a one-bedroom room (89 EUR) and
the music festival 4–6 May with an event pricing window of 21 days and a maximum increase of 20 %.

**What happens:**

1. On 2 March a guest writes in Slovak: "When is breakfast served and how much is a one-bedroom room per night?"
2. Within a minute the email assistant reads the email, prepares a reply from the rule set in Slovak and checks
   the quoted price: 89 EUR per night, as no event pricing period applies.
3. The reply is sent, the guest's email is marked as read and the handling is recorded.
4. A second guest asks: "Do you have a free double room on 5 May?" The email assistant does not answer: the email
   stays unread with the label "Needs review", and a receptionist answers it manually.

**Expected result:** The standard question is answered within minutes with confirmed information only; the
availability question waits for staff.

**Related:** R-AnswerStandardInquiriesAutomatically, R-UseVerifiedHotelInformation,
R-EscalateRequestsRequiringHumanReview, R-AIAdjustedPricesMustNeverSupersetStaffBasePrices,
BP-ProcessCustomerHotelInquiries, BS-HotelInquiryAnsweringService. The dates and values are an example.
