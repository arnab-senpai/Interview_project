_ROWS = [["name", "km"], ["Asha", "12"]]

def _same(got, want):
    assert got == want, f"Got {got!r}, expected {want!r}"

def test_two_formats():
    """The same rows as CSV and as lines"""
    _same(Csv().render(_ROWS), "name,km\nAsha,12")
    _same(Lines().render(_ROWS), "name | km\nAsha | 12")

def test_into_a_folder():
    """Two reports go into one folder, in order"""
    folder = Folder()
    ReportJob(Csv(), folder).run(_ROWS)
    ReportJob(Lines(), folder).run([["x"]])
    _same(folder.files, ["name,km\nAsha,12", "x"])

def test_everywhere():
    """One report goes to three places, two of them inside another list"""
    a, b, c = Folder(), Folder(), Folder()
    ReportJob(Csv(), Everywhere([a, Everywhere([b, c])])).run([["x"]])
    _same([a.files, b.files, c.files], [["x"]] * 3)

def test_our_own_parts():
    """A format and a place that your code has never seen"""
    class Count:
        def render(self, rows):
            return f"{len(rows)} rows"
    class Printer:
        paper = ""
        def deliver(self, text):
            self.paper += text
    printer = Printer()
    ReportJob(Count(), printer).run(_ROWS)
    _same(printer.paper, "2 rows")
