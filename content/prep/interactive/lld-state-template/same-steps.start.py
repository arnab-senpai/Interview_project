class Report:
    def build(self, stays):
        pass


class TextReport(Report):
    def head(self):
        return "Revenue"

    def line(self, plate, fee):
        return f"{plate}: {fee}"

    def end(self, total):
        return f"Total: {total}"


class CsvReport(Report):
    pass
