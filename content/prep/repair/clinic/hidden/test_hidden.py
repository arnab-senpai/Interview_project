from clinic.db import Database
from clinic.service import BookingError, Clinic

from .helpers import DAY, ClinicTest


class HiddenTest(ClinicTest):
    def test_a_slot_can_end_where_the_next_one_starts(self):
        self.clinic.book("Dr Iyer", self.asha, f"{DAY} 10:00")
        self.assertTrue(self.clinic.book("Dr Iyer", self.ravi, f"{DAY} 09:30"))

    def test_one_minute_of_overlap_is_refused(self):
        self.clinic.book("Dr Iyer", self.asha, f"{DAY} 10:00")
        for start in ("09:31", "10:29"):
            with self.assertRaises(BookingError):
                self.clinic.book("Dr Iyer", self.ravi, f"{DAY} {start}")

    def test_a_cancelled_slot_can_be_booked_after_a_restart(self):
        booked = self.clinic.book("Dr Iyer", self.asha, f"{DAY} 11:00")
        self.clinic.cancel(booked)
        again = Clinic(Database(self.path))
        self.assertTrue(again.book("Dr Iyer", self.ravi, f"{DAY} 11:00"))

    def test_a_search_cannot_reach_other_data(self):
        self.assertEqual(self.clinic.search("x' OR 1=1 --"), [])

    def test_a_late_appointment_stays_on_its_own_day(self):
        self.clinic.book("Dr Iyer", self.asha, f"{DAY} 23:30")
        self.clinic.book("Dr Iyer", self.ravi, "2027-01-12 00:30")
        self.assertEqual(self.names(), ["Asha Rao"])
        self.assertEqual(self.names(day="2027-01-12"), ["Ravi Kumar"])

    def test_the_person_who_moved_up_stops_waiting(self):
        booked = self.clinic.book("Dr Iyer", self.asha, f"{DAY} 11:00")
        self.clinic.wait("Dr Iyer", self.ravi, DAY)
        self.clinic.wait("Dr Iyer", self.meera, DAY)
        self.clinic.cancel(booked)
        self.assertEqual(self.clinic.waiting("Dr Iyer", DAY), [self.meera])

    def test_other_doctors_and_days_keep_waiting(self):
        booked = self.clinic.book("Dr Iyer", self.asha, f"{DAY} 11:00")
        self.clinic.wait("Dr Khan", self.ravi, DAY)
        self.clinic.wait("Dr Iyer", self.ravi, "2027-01-12")
        self.assertIsNone(self.clinic.cancel(booked)["moved_up"])
        self.assertEqual(self.clinic.waiting("Dr Khan", DAY), [self.ravi])

    def test_the_day_of_an_early_slot_is_the_day_in_india(self):
        booked = self.clinic.book("Dr Iyer", self.asha, f"{DAY} 05:00")
        self.clinic.wait("Dr Iyer", self.ravi, DAY)
        self.assertIsNotNone(self.clinic.cancel(booked)["moved_up"])
