class Report:
    def build(self, stays):
        lines = [self.head()]
        total = 0
        for plate, fee, paid in stays:
            if not paid or plate.startswith("STAFF"):
                continue
            lines.append(self.line(plate, fee))
            total += fee
        lines.append(self.end(total))
        return "\n".join(lines)


class TextReport(Report):
    def head(self):
        return "Revenue"

    def line(self, plate, fee):
        return f"{plate}: {fee}"

    def end(self, total):
        return f"Total: {total}"


class CsvReport(Report):
    def head(self):
        return "plate,fee"

    def line(self, plate, fee):
        return f"{plate},{fee}"

    def end(self, total):
        return f"total,{total}"
