class Car:
    def __init__(self, floor):
        self.floor = floor
        self.up = True
        self.inside = set()     # floors, pressed in the lift
        self.outside = set()    # (floor, up), pressed beside a door
        self.visited = []       # where the door was opened

    def stops_here(self):
        wanted_outside = (self.floor, self.up) in self.outside
        return self.floor in self.inside or wanted_outside

    def open_door(self):
        self.visited.append(self.floor)
        self.inside.discard(self.floor)
        self.outside.discard((self.floor, self.up))

    def floors(self):
        return self.inside | {floor for floor, up in self.outside}

    def ahead(self):
        if self.up:
            return any(floor > self.floor for floor in self.floors())
        return any(floor < self.floor for floor in self.floors())

    def tick(self):
        if not self.floors():
            return
        if self.stops_here():
            self.open_door()
        elif self.ahead():
            self.floor += 1 if self.up else -1
        else:
            self.up = not self.up
