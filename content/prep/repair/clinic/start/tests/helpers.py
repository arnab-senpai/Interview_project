import tempfile
import unittest
from pathlib import Path

from clinic.db import Database
from clinic.service import Clinic

DAY = "2027-01-11"


class ClinicTest(unittest.TestCase):
    """A clinic with three patients and an empty calendar, in a database file of its own."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = str(Path(folder.name) / "clinic.db")
        self.clinic = Clinic(Database(self.path))
        self.asha = self.clinic.register("Asha Rao", "111")
        self.ravi = self.clinic.register("Ravi Kumar", "222")
        self.meera = self.clinic.register("Meera D'Souza", "333")

    def names(self, doctor="Dr Iyer", day=DAY):
        return [row["patient"] for row in self.clinic.day_list(doctor, day)]
