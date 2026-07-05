from dataclasses import replace
from .marking import Marking
from .config import Config
from .colors import *

# Section 6: Environment events

class EnvironmentEvent:
    def __init__(self, name: str):
        self.name = name
        self.kind = 'environment'

    def enabled(self, m: Marking, c: Config) -> bool:
        raise NotImplementedError

    def fire(self, m: Marking, c: Config) -> Marking:
        raise NotImplementedError

class EFaultAS(EnvironmentEvent):
    def __init__(self): super().__init__('e_fault_AS')
    def enabled(self, m: Marking, c: Config) -> bool:
        return m.phase in {S0, S1, S2} and m.valid_as == 1
    def fire(self, m: Marking, c: Config) -> Marking:
        return replace(m, valid_as=0)

class EFailRO(EnvironmentEvent):
    def __init__(self): super().__init__('e_fail_RO')
    def enabled(self, m: Marking, c: Config) -> bool:
        return m.phase in {S0, S1, S2} and m.valid_ro == 1
    def fire(self, m: Marking, c: Config) -> Marking:
        return replace(m, valid_ro=0)

class EFailOC(EnvironmentEvent):
    def __init__(self): super().__init__('e_fail_OC')
    def enabled(self, m: Marking, c: Config) -> bool:
        return m.phase in {S0, S1, S2} and m.valid_oc == 1
    def fire(self, m: Marking, c: Config) -> Marking:
        return replace(m, valid_oc=0)

class ECommsLoss(EnvironmentEvent):
    def __init__(self): super().__init__('e_comms_loss')
    def enabled(self, m: Marking, c: Config) -> bool:
        return m.phase in {S0, S1, S2} and m.comms == 1
    def fire(self, m: Marking, c: Config) -> Marking:
        return replace(m, comms=0)

class ERiskUp(EnvironmentEvent):
    def __init__(self): super().__init__('e_risk_up')
    def enabled(self, m: Marking, c: Config) -> bool:
        return m.phase in {S0, S1, S2} and m.risk in {R0, R1}
    def fire(self, m: Marking, c: Config) -> Marking:
        new_risk = R1 if m.risk == R0 else R2
        return replace(m, risk=new_risk)

class ERiskDown(EnvironmentEvent):
    def __init__(self): super().__init__('e_risk_down')
    def enabled(self, m: Marking, c: Config) -> bool:
        return m.phase in {S0, S1, S2} and m.risk in {R1, R2}
    def fire(self, m: Marking, c: Config) -> Marking:
        new_risk = R1 if m.risk == R2 else R0
        return replace(m, risk=new_risk)

ENVIRONMENT_EVENTS = [
    EFaultAS(),
    EFailRO(),
    EFailOC(),
    ECommsLoss(),
    ERiskUp(),
    ERiskDown()
]
