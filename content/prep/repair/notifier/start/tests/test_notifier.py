from datetime import timedelta

from notifier.queue import Job, JobQueue

from .helpers import NOON, NotifierTest


class ChannelTest(NotifierTest):
    def test_each_channel_uses_its_own_provider(self):
        for channel in ("sms", "email", "push"):
            self.notifier.remind(self.customer(channel), "rent", "Rent is due", NOON)
        self.assertEqual(self.notifier.worker.run(NOON), 3)
        self.assertEqual({c: len(p.sent) for c, p in self.providers.items()}, {"sms": 1, "email": 1, "push": 1})


class RetryTest(NotifierTest):
    def test_a_provider_that_is_down_is_not_a_sent_message(self):
        self.providers["push"].down = True
        job = self.notifier.remind(self.customer("push"), "rent", "Rent is due", NOON)
        self.assertEqual(self.notifier.worker.run(NOON), 0)
        self.assertEqual(job.status, "WAITING")

    def test_it_is_sent_on_the_second_try(self):
        self.providers["push"].down = True
        job = self.notifier.remind(self.customer("push"), "rent", "Rent is due", NOON)
        self.notifier.worker.run(NOON)
        self.providers["push"].down = False
        self.assertEqual(self.notifier.worker.run(NOON + timedelta(minutes=1)), 1)
        self.assertEqual(job.status, "SENT")

    def test_three_tries_and_no_more(self):
        self.providers["push"].down = True
        self.notifier.remind(self.customer("push"), "rent", "Rent is due", NOON)
        self.run_until_empty(NOON)
        self.assertEqual(self.providers["push"].calls, 3)


class DailyTest(NotifierTest):
    def test_once_a_day(self):
        asha = self.customer("push")
        self.assertIsNotNone(self.notifier.remind(asha, "water", "Drink water", NOON))
        self.assertIsNone(self.notifier.remind(asha, "water", "Drink water", NOON + timedelta(hours=2)))

    def test_again_the_next_day(self):
        asha = self.customer("push")
        self.notifier.remind(asha, "water", "Drink water", NOON)
        self.assertIsNotNone(self.notifier.remind(asha, "water", "Drink water", NOON + timedelta(days=1)))


class QueueTest(NotifierTest):
    def test_a_job_waits_for_its_time(self):
        queue = JobQueue()
        queue.put(Job("push", "later", "x"), NOON + timedelta(hours=1))
        queue.put(Job("push", "now", "x"), NOON)
        self.assertEqual(queue.take_due(NOON).address, "now")
        self.assertIsNone(queue.take_due(NOON))
