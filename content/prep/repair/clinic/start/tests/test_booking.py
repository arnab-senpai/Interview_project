from clinic.service import BookingError

from .helpers import DAY, ClinicTest


class BookingTest(ClinicTest):
    def test_the_same_slot_is_refused(self):
        self.clinic.book("Dr Iyer", self.asha, f"{DAY} 10:00")
        with self.assertRaises(BookingError):
            self.clinic.book("Dr Iyer", self.ravi, f"{DAY} 10:15")

    def test_another_doctor_is_free(self):
        self.clinic.book("Dr Iyer", self.asha, f"{DAY} 10:00")
        self.assertTrue(self.clinic.book("Dr Khan", self.ravi, f"{DAY} 10:00"))

    def test_back_to_back(self):
        self.clinic.book("Dr Iyer", self.asha, f"{DAY} 10:00")
        self.assertTrue(self.clinic.book("Dr Iyer", self.ravi, f"{DAY} 10:30"))

    def test_a_cancelled_appointment_leaves_the_list(self):
        booked = self.clinic.book("Dr Iyer", self.asha, f"{DAY} 11:00")
        self.assertEqual(self.clinic.cancel(booked)["status"], "CANCELLED")
        self.assertEqual(self.names(), [])

    def test_an_unknown_booking_cannot_be_cancelled(self):
        with self.assertRaises(BookingError):
            self.clinic.cancel(99)


class DayListTest(ClinicTest):
    def test_afternoon_in_order(self):
        self.clinic.book("Dr Iyer", self.ravi, f"{DAY} 16:00")
        self.clinic.book("Dr Iyer", self.asha, f"{DAY} 14:00")
        self.assertEqual(self.clinic.day_list("Dr Iyer", DAY), [
            {"at": f"{DAY} 14:00", "patient": "Asha Rao"}, {"at": f"{DAY} 16:00", "patient": "Ravi Kumar"}])

    def test_the_early_shift(self):
        self.clinic.book("Dr Iyer", self.asha, f"{DAY} 05:00")
        self.assertEqual(self.names(), ["Asha Rao"])


class SearchTest(ClinicTest):
    def test_part_of_a_name(self):
        self.assertEqual(self.clinic.search("kum"), ["Ravi Kumar"])

    def test_a_name_with_an_apostrophe(self):
        self.assertEqual(self.clinic.search("D'Souza"), ["Meera D'Souza"])


class WaitingTest(ClinicTest):
    def test_the_first_person_waiting_gets_the_slot(self):
        booked = self.clinic.book("Dr Iyer", self.asha, f"{DAY} 11:00")
        self.clinic.wait("Dr Iyer", self.ravi, DAY)
        self.clinic.wait("Dr Iyer", self.meera, DAY)
        self.assertIsNotNone(self.clinic.cancel(booked)["moved_up"])
        self.assertEqual(self.clinic.day_list("Dr Iyer", DAY), [{"at": f"{DAY} 11:00", "patient": "Ravi Kumar"}])
