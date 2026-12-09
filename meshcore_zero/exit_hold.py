"""Physical Esc hold, independent of key-repeat rate."""
import math
import time

class ExitHold:
    def __init__(self, clock=time.monotonic):
        self.clock=clock
        self.started=None

    def press(self):
        if self.started is None:self.started=self.clock()

    def cancel(self):self.started=None

    def elapsed(self):
        return 0 if self.started is None else max(0,self.clock()-self.started)

    def ready(self):return self.started is not None and self.elapsed()>=3

    def visible(self):return self.started is not None and self.elapsed()>=.35

    def revision(self):
        return (max(1,math.ceil(3-self.elapsed())),min(30,int(self.elapsed()*10))) if self.visible() else None
