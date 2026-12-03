class Parent:
    def __init__(self,test):
        print(test)
        self.p = 5

    def child(self):
        self.child1 = Child1(self)
        self.child2 = Child2(self)

class Child1:
    def __init__(self, parent):
        super().__init__(parent)

        parent.p += 5

class Child2:
    def __init__(self, parent):
        super().__init__(parent)

        print(self.p)

Parent = Parent("buh")
Parent.child()