from dataclasses import dataclass

# Section 8: The four configurations

@dataclass(frozen=True)
class Config:
    oc_active: bool
    fallback_covers_comms_down: bool

B0 = Config(oc_active=True, fallback_covers_comms_down=True)
B1 = Config(oc_active=False, fallback_covers_comms_down=True)
B2 = Config(oc_active=True, fallback_covers_comms_down=False)
B3 = Config(oc_active=False, fallback_covers_comms_down=False)
