class ReaderProxy:
    def __init__(self, make):
        self.real = make()        # logs in at once, needed or not

    def read(self, photo):
        return self.real.read(photo)
