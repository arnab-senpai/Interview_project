from datetime import datetime, time, timedelta

from notifier.quiet import QuietHours, allowed_from

from .helpers import NOON, NotifierTest


class HiddenTest(NotifierTest):
    def test_only_sms_texts_are_cut(self):
        for channel in ("sms", "email"):
            self.notifier.remind(self.customer(channel), "news", "x" * 200, NOON)
        self.notifier.worker.run(NOON)
        lengths = {c: len(self.providers[c].sent[0][1]) for c in ("sms", "email") if self.providers[c].sent}
        self.assertEqual(lengths, {"sms": 160, "email": 200})

    def test_a_job_that_gives_up_has_failed(self):
        self.providers["push"].down = True
        job = self.notifier.remind(self.customer("push"), "rent", "Rent is due", NOON)
        self.run_until_empty(NOON)
        self.assertEqual((job.status, len(job.errors)), ("FAILED", 3))

    def test_the_waits_double(self):
        self.providers["push"].down = True
        self.notifier.remind(self.customer("push"), "rent", "Rent is due", NOON)
        self.assertEqual(self.run_until_empty(NOON), [0, 1, 3], "a try at once, after 1 minute, and 2 minutes after that")

    def test_another_error_fails_without_a_second_try(self):
        self.providers["push"].broken = ValueError("bad address")
        job = self.notifier.remind(self.customer("push"), "rent", "Rent is due", NOON)
        self.run_until_empty(NOON)
        self.assertEqual((job.status, self.providers["push"].calls), ("FAILED", 1))

    def test_a_new_day_starts_at_midnight(self):
        asha = self.customer("push")
        self.notifier.remind(asha, "water", "Drink water", datetime(2027, 1, 11, 23, 50))
        self.assertIsNotNone(self.notifier.remind(asha, "water", "Drink water", datetime(2027, 1, 12, 0, 10)))
        self.assertIsNone(self.notifier.remind(asha, "water", "Drink water", datetime(2027, 1, 12, 9, 0)))

    def test_quiet_hours_after_midnight(self):
        night = QuietHours(time(22, 0), time(7, 0))
        self.assertEqual(allowed_from(night, "sms", datetime(2027, 1, 12, 3, 0)), datetime(2027, 1, 12, 7, 0))

    def test_quiet_hours_within_one_day(self):
        nap = QuietHours(time(13, 0), time(15, 0))
        self.assertEqual(allowed_from(nap, "push", datetime(2027, 1, 11, 14, 0)), datetime(2027, 1, 11, 15, 0))
        self.assertEqual(allowed_from(nap, "push", datetime(2027, 1, 11, 23, 0)), datetime(2027, 1, 11, 23, 0))

    def test_the_edges_of_quiet_hours(self):
        night = QuietHours(time(22, 0), time(7, 0))
        self.assertEqual(allowed_from(night, "push", datetime(2027, 1, 11, 22, 0)), datetime(2027, 1, 12, 7, 0))
        self.assertEqual(allowed_from(night, "push", datetime(2027, 1, 12, 7, 0)), datetime(2027, 1, 12, 7, 0))

    def test_email_is_never_quiet(self):
        night = QuietHours(time(22, 0), time(7, 0))
        late = datetime(2027, 1, 11, 23, 0)
        self.assertEqual(allowed_from(night, "email", late), late)
        self.assertEqual(allowed_from(None, "push", late + timedelta(hours=1)), late + timedelta(hours=1))
