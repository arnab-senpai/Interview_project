from datetime import datetime, time

from notifier.quiet import QuietHours

from .helpers import NotifierTest

NIGHT = QuietHours(time(22, 0), time(7, 0))


class QuietTest(NotifierTest):
    def test_a_push_at_night_waits_until_morning(self):
        self.notifier.remind(self.customer("push", NIGHT), "rent", "Rent is due", datetime(2027, 1, 11, 23, 30))
        self.assertEqual(self.notifier.queue.next_time(), datetime(2027, 1, 12, 7, 0))

    def test_a_push_in_the_day_goes_at_once(self):
        noon = datetime(2027, 1, 11, 12, 0)
        self.notifier.remind(self.customer("push", NIGHT), "rent", "Rent is due", noon)
        self.assertEqual(self.notifier.queue.next_time(), noon)
