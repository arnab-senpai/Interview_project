class Csv:
    def render(self, rows):
        return "\n".join(",".join(row) for row in rows)


class Lines:
    def render(self, rows):
        return "\n".join(" | ".join(row) for row in rows)


class Folder:
    def __init__(self):
        self.files = []

    def deliver(self, text):
        self.files.append(text)


class Everywhere:
    def __init__(self, places):
        self.places = places

    def deliver(self, text):
        for place in self.places:
            place.deliver(text)


class ReportJob:
    def __init__(self, format, place):
        self.format = format
        self.place = place

    def run(self, rows):
        self.place.deliver(self.format.render(rows))
