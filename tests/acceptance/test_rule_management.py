"""Acceptance tests: run the approved scenarios from spec/stories/features/*.feature against the Backend API."""

import json
from datetime import date, datetime, timezone

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

scenarios("US-001.feature", "US-002.feature", "US-003.feature", "US-004.feature", "US-005.feature",
          "US-006.feature")

MANAGER = "manager1"
RECEPTIONIST = "reception1"
SETUP = "setup"
MONTHS = {name: number for number, name in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
     "November", "December"], start=1)}


def event_date(text: str) -> str:
    day, month = text.split()
    return date(2027, MONTHS[month], int(day)).isoformat()


class World:
    def __init__(self, client_for, settings):
        self.client_for = client_for
        self.settings = settings
        self.response = None
        self.history_before = None
        self.loaded = {}

    @property
    def setup(self):
        return self.client_for(SETUP)

    def create(self, **content):
        response = self.setup.post("/api/rules", json=content)
        assert response.status_code == 201, response.text
        return response.json()

    def rules(self, category):
        return self.setup.get("/api/rules", params={"category": category}).json()

    def find(self, category, key, value):
        return next((rule for rule in self.rules(category) if rule[key] == value), None)

    def history(self):
        return self.setup.get("/api/change-history-entries").json()

    def pricing(self):
        return self.setup.get("/api/pricing-settings").json()

    def system_section(self):
        self.pricing()  # the rule set file is created on first access
        return json.loads(self.settings.rules_file.read_text(encoding="utf-8"))["system"]

    def act(self, username, method, path, **kwargs):
        self.history_before = len(self.history())
        self.response = self.client_for(username).request(method, path, **kwargs)
        return self.response

    def problem(self, status):
        assert self.response.status_code == status, self.response.text
        assert self.response.headers["content-type"].startswith("application/problem+json")
        return self.response.json()

    def broken_rules(self):
        return {error["businessRule"] for error in self.problem(422)["errors"]}


@pytest.fixture
def world(client_for, settings):
    return World(client_for, settings)


def recent(timestamp: str) -> bool:
    moment = datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return abs((datetime.now(timezone.utc) - moment).total_seconds()) < 60


# --- Given ---

@given(parsers.parse('the rule set contains a room price for the room type "{room}"'))
def room_price_exists(world, room):
    world.create(category="room_price", roomType=room, basePricePerNightEur=90)


@given("the rule set contains rules")
def some_rules(world):
    world.create(category="hotel_information", title="Parking", text="Free parking behind the hotel.")


@given("the rule set contains a system section with the reply to the monitoring test email")
def system_section_exists(world):
    world.system_before = world.system_section()
    assert world.system_before["monitoringTestReply"]


@given(parsers.parse('the rule set has no room price for the room type "{room}"'))
def no_room_price(world, room):
    assert world.find("room_price", "roomType", room) is None


@given(parsers.parse('the opening hours of the {subject} are {start} to {end}'))
def opening_hours_exist(world, subject, start, end):
    world.create(category="opening_hours", appliesTo=subject, days=["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
                 fromTime=start, toTime=end)


@given(parsers.parse('the manager "{user}" has loaded the room price for "{room}"'))
def room_price_loaded(world, user, room):
    rule = world.find("room_price", "roomType", room) or world.create(
        category="room_price", roomType=room, basePricePerNightEur=90)
    world.loaded[user] = world.client_for(user).get(f"/api/rules/{rule['id']}").json()


@given(parsers.parse('the manager "{user}" has since changed the room price for "{room}"'))
def room_price_changed_since(world, user, room):
    rule = world.find("room_price", "roomType", room)
    response = world.client_for(user).put(f"/api/rules/{rule['id']}", json={
        "category": "room_price", "roomType": room, "basePricePerNightEur": 99, "version": rule["version"]})
    assert response.status_code == 200, response.text


@given(parsers.parse('the event "{name}" lasts from {start} to {end}'))
def event_exists(world, name, start, end):
    world.create(category="event", name=name, startDate=event_date(start), endDate=event_date(end))


@given(parsers.parse('the rule set contains the service "{name}"'))
def service_exists(world, name):
    world.create(category="service", name=name, available=True)


@given(parsers.parse('the manager "{user}" changed the room price for "{room}" from {old:d} EUR to {new:d} EUR'))
def room_price_changed(world, user, room, old, new):
    rule = world.create(category="room_price", roomType=room, basePricePerNightEur=old)
    response = world.client_for(user).put(f"/api/rules/{rule['id']}", json={
        "category": "room_price", "roomType": room, "basePricePerNightEur": new, "version": rule["version"]})
    assert response.status_code == 200, response.text


@given(parsers.parse("the maximum event price increase is {percent:d} percent"))
def increase_is(world, percent):
    current = world.pricing()
    world.setup.put("/api/pricing-settings", json={
        "eventPricingWindowDays": current["eventPricingWindowDays"], "maximumEventPriceIncreasePercent": percent,
        "version": current["version"]}).raise_for_status()


@given(parsers.parse("the event pricing window is {days:d} days"))
def window_is(world, days):
    current = world.pricing()
    world.setup.put("/api/pricing-settings", json={
        "eventPricingWindowDays": days,
        "maximumEventPriceIncreasePercent": current["maximumEventPriceIncreasePercent"],
        "version": current["version"]}).raise_for_status()


@given("a new rule set has been created")
def new_rule_set(world):
    assert world.history() == [] and world.pricing()["lastModifiedBy"] is None  # created at startup, never changed


@given(parsers.parse('the manager "{user}" is logged in'))
def named_manager_logged_in(world, user):
    world.client_for(user)


@given("the manager is logged in")
@given("a manager is logged in")
def manager_logged_in(world):
    world.client_for(MANAGER)


@given("a receptionist is logged in")
def receptionist_logged_in(world):
    world.client_for(RECEPTIONIST)


@given("the user is not logged in")
def not_logged_in(world):
    world.client_for(None)


# --- When ---

@when("the receptionist asks for the current rules")
def receptionist_reads_rules(world):
    world.act(RECEPTIONIST, "GET", "/api/rules")


@when("the user asks for the current rules")
def anonymous_reads_rules(world):
    world.act(None, "GET", "/api/rules")


@when("the manager asks for the current rules")
def manager_reads_rules(world):
    world.act(MANAGER, "GET", "/api/rules")


@when(parsers.parse('the manager adds a room price of {price:d} EUR per night for "{room}"'))
def manager_adds_price(world, price, room):
    world.act(MANAGER, "POST", "/api/rules", json={"category": "room_price", "roomType": room,
                                                    "basePricePerNightEur": price})


@when(parsers.parse('the receptionist tries to add a service "{name}"'))
def receptionist_adds_service(world, name):
    world.act(RECEPTIONIST, "POST", "/api/rules", json={"category": "service", "name": name, "available": True})


@when(parsers.parse("the manager changes the opening hours of the {subject} to {start} to {end}"))
def manager_changes_hours(world, subject, start, end):
    rule = world.find("opening_hours", "appliesTo", subject)
    world.act(MANAGER, "PUT", f"/api/rules/{rule['id']}", json={
        **{key: rule[key] for key in ("category", "appliesTo", "days")},
        "fromTime": start, "toTime": end, "version": rule["version"]})


@when(parsers.parse('"{user}" saves a new room price for "{room}"'))
def stale_save(world, user, room):
    loaded = world.loaded[user]
    world.act(user, "PUT", f"/api/rules/{loaded['id']}", json={
        "category": "room_price", "roomType": room, "basePricePerNightEur": 120, "version": loaded["version"]})


@when(parsers.parse('the manager changes the end date of "{name}" to {end}'))
def manager_changes_end_date(world, name, end):
    rule = world.find("event", "name", name)
    world.act(MANAGER, "PUT", f"/api/rules/{rule['id']}", json={
        "category": "event", "name": name, "startDate": rule["startDate"], "endDate": event_date(end),
        "version": rule["version"]})


@when("the manager tries to change the reply to the monitoring test email")
def manager_changes_system_section(world):
    world.act(MANAGER, "PUT", "/api/rules/system", json={
        "category": "hotel_information", "title": "monitoringTestReply", "text": "changed", "version": 1})


@when(parsers.parse('the manager tries to change the service "{name}" into hotel information'))
def manager_changes_category(world, name):
    rule = world.find("service", "name", name)
    world.act(MANAGER, "PUT", f"/api/rules/{rule['id']}", json={
        "category": "hotel_information", "title": name, "text": "Breakfast is served daily.",
        "version": rule["version"]})


@when(parsers.parse('the manager deletes the service "{name}"'))
def manager_deletes_service(world, name):
    rule = world.find("service", "name", name)
    world.act(MANAGER, "DELETE", f"/api/rules/{rule['id']}", params={"version": rule["version"]})


@when(parsers.parse('the receptionist tries to delete the service "{name}"'))
def receptionist_deletes_service(world, name):
    rule = world.find("service", "name", name)
    world.act(RECEPTIONIST, "DELETE", f"/api/rules/{rule['id']}", params={"version": rule["version"]})


@when("the receptionist asks for the change history")
def receptionist_reads_history(world):
    world.act(RECEPTIONIST, "GET", "/api/change-history-entries")


@when(parsers.parse("the manager sets the event pricing window to {days:d} days and the maximum event price "
                    "increase to {percent:d} percent"))
def manager_sets_pricing(world, days, percent):
    world.act(MANAGER, "PUT", "/api/pricing-settings", json={
        "eventPricingWindowDays": days, "maximumEventPriceIncreasePercent": percent,
        "version": world.pricing()["version"]})


@when(parsers.parse("the manager sets the maximum event price increase to {percent:d} percent"))
def manager_sets_increase(world, percent):
    current = world.pricing()
    world.act(MANAGER, "PUT", "/api/pricing-settings", json={
        "eventPricingWindowDays": current["eventPricingWindowDays"], "maximumEventPriceIncreasePercent": percent,
        "version": current["version"]})


@when(parsers.parse("the manager sets the event pricing window to {days:d} days"))
def manager_sets_window(world, days):
    current = world.pricing()
    world.act(MANAGER, "PUT", "/api/pricing-settings", json={
        "eventPricingWindowDays": days,
        "maximumEventPriceIncreasePercent": current["maximumEventPriceIncreasePercent"],
        "version": current["version"]})


@when("anyone logged in asks for the pricing settings")
def anyone_reads_pricing(world):
    world.act(RECEPTIONIST, "GET", "/api/pricing-settings")


# --- Then ---

@then(parsers.parse('the receptionist sees the room price for "{room}" with its last modifier and time'))
def sees_room_price(world, room):
    assert world.response.status_code == 200
    rule = next(rule for rule in world.response.json() if rule.get("roomType") == room)
    assert rule["lastModifiedBy"] == SETUP and recent(rule["lastModifiedAt"])


@then("no rule is shown")
def no_rule_shown(world):
    assert "rules" not in world.problem(401) and not isinstance(world.response.json(), list)


@then("the user is asked to log in")
def asked_to_log_in(world):
    assert "Log in" in world.problem(401)["detail"]


@then("the reply to the monitoring test email is not among the shown information")
def system_reply_hidden(world):
    assert world.response.status_code == 200
    assert world.system_section()["monitoringTestReply"] not in world.response.text
    assert "monitoringTestReply" not in world.response.text


@then(parsers.parse('the rule set contains the room price of {price:d} EUR for "{room}"'))
def contains_room_price(world, price, room):
    assert world.find("room_price", "roomType", room)["basePricePerNightEur"] == price


@then(parsers.parse('the rule shows "{user}" as last modifier with the time of creation'))
@then(parsers.parse('the rule shows "{user}" as last modifier with the time of the change'))
def shows_last_modifier(world, user):
    rule = world.response.json()
    assert rule["lastModifiedBy"] == user and recent(rule["lastModifiedAt"])


@then(parsers.parse('the change history contains one entry for this creation by "{user}"'))
def history_has_creation(world, user):
    entries = [entry for entry in world.history() if entry["ruleId"] == world.response.json()["id"]]
    assert [(entry["action"], entry["changedBy"]) for entry in entries] == [("created", user)]


@then("the room price is not saved")
def room_price_not_saved(world):
    world.problem(422)
    assert world.rules("room_price") == []


@then("the manager is told that the price must be greater than 0")
def told_price(world):
    assert "BR-002" in world.broken_rules()


@then("the change history has no new entry")
def no_new_history(world):
    assert len(world.history()) == world.history_before


@then("the service is not saved")
def service_not_saved(world):
    assert world.rules("service") == []


@then("the receptionist is told that only the manager may change rules")
def told_only_manager(world):
    assert "Only the manager" in world.problem(403)["detail"]


@then(parsers.parse("the rule set contains the opening hours {start} to {end} for the {subject}"))
def contains_hours(world, start, end, subject):
    rule = world.find("opening_hours", "appliesTo", subject)
    assert (rule["fromTime"], rule["toTime"]) == (start, end)


@then("the change history contains the old and the new opening hours")
def history_has_hours(world):
    entry = world.history()[0]
    assert entry["action"] == "updated"
    assert (entry["oldValue"]["fromTime"], entry["oldValue"]["toTime"]) == ("07:00", "22:00")
    assert (entry["newValue"]["fromTime"], entry["newValue"]["toTime"]) == ("06:00", "23:00")


@then(parsers.parse('the change of "{user}" is not saved'))
def stale_change_not_saved(world, user):
    world.problem(409)
    assert world.find("room_price", "roomType", world.loaded[user]["roomType"])["basePricePerNightEur"] == 99


@then(parsers.parse('"{user}" is told that "{other}" changed the rule meanwhile and when'))
def told_changed_meanwhile(world, user, other):
    problem = world.problem(409)
    assert problem["changedBy"] == other and recent(problem["changedAt"])


@then("the change is not saved")
def event_change_not_saved(world):
    world.problem(422)
    assert world.rules("event")[0]["endDate"] == event_date("6 May")


@then("the manager is told that the end date must not be before the start date")
def told_end_date(world):
    assert "BR-004" in world.broken_rules()


@then("the system section stays unchanged")
def system_unchanged(world):
    world.problem(404)
    assert world.system_section() == world.system_before


@then("the rule stays a service")
def stays_service(world):
    world.problem(422)
    assert world.find("service", "name", "breakfast") is not None
    assert world.rules("hotel_information") == []


@then("the manager is told to delete the rule and create a new one instead")
def told_category_fixed(world):
    errors = world.problem(422)["errors"]
    assert errors[0]["businessRule"] == "BR-015" and "delete the rule" in errors[0]["message"]


@then(parsers.parse('the rule set no longer contains the service "{name}"'))
def service_gone(world, name):
    assert world.response.status_code == 204
    assert world.find("service", "name", name) is None


@then(parsers.parse('the change history contains the deletion by "{user}" with the last value of "{name}"'))
def history_has_deletion(world, user, name):
    entry = world.history()[0]
    assert (entry["action"], entry["changedBy"], entry["oldValue"]["name"], entry["newValue"]) == (
        "deleted", user, name, None)


@then(parsers.parse('the rule set still contains the service "{name}"'))
def service_still_there(world, name):
    assert world.find("service", "name", name) is not None


@then(parsers.parse('the receptionist sees that "{user}" changed the room price for "{room}" from {old:d} EUR to '
                    '{new:d} EUR and when'))
def sees_history(world, user, room, old, new):
    assert world.response.status_code == 200
    entry = next(entry for entry in world.response.json() if entry["action"] == "updated")
    assert entry["changedBy"] == user and recent(entry["changedAt"])
    assert entry["oldValue"]["roomType"] == room
    assert (entry["oldValue"]["basePricePerNightEur"], entry["newValue"]["basePricePerNightEur"]) == (old, new)


@then(parsers.parse("the pricing settings contain {days:d} days and {percent:d} percent for all events"))
def pricing_contains(world, days, percent):
    assert world.response.status_code == 200
    current = world.pricing()
    assert (current["eventPricingWindowDays"], current["maximumEventPriceIncreasePercent"]) == (days, percent)


@then(parsers.parse("the maximum event price increase stays {percent:d} percent"))
def increase_stays(world, percent):
    world.problem(422)
    assert world.pricing()["maximumEventPriceIncreasePercent"] == percent


@then("the manager is told that the increase must be between 0 and 100 percent")
def told_increase(world):
    assert "BR-003" in world.broken_rules()


@then(parsers.parse("the event pricing window stays {days:d} days"))
def window_stays(world, days):
    world.problem(422)
    assert world.pricing()["eventPricingWindowDays"] == days


@then("the manager is told that the window must be a whole number of days from 0 to 365")
def told_window(world):
    assert "BR-013" in world.broken_rules()


@then(parsers.parse("the event pricing window is {days:d} days"))
def window_now(world, days):
    assert world.response.status_code == 200
    assert world.response.json()["eventPricingWindowDays"] == days


@then(parsers.parse("the maximum event price increase is {percent:d} percent"))
def increase_now(world, percent):
    assert world.response.json()["maximumEventPriceIncreasePercent"] == percent
