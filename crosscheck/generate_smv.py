import os

SMV_TEMPLATE = """-- MASS Takeover CPN Model - nuXmv Translation
-- Configuration: {CONFIG_NAME}
-- OC_ACTIVE: {OC_ACTIVE}
-- FALLBACK_COVERS_COMMS_DOWN: {FALLBACK_COVERS_COMMS_DOWN}

MODULE main
VAR
  phase : {{S0, S1, S2, S3, FB, MRC}};
  hold_as : 0..1;
  hold_ro : 0..1;
  hold_oc : 0..1;
  valid_as : 0..1;
  valid_ro : 0..1;
  valid_oc : 0..1;
  comms : 0..1;
  receiver : {{none, AS, RO, OC}};
  record : {{empty, pending}};
  ack : {{no, yes}};
  risk : {{R0, R1, R2}};

  fire : {{
    TR1_initiate, TR2_verify, TR3a_record_ack, TR3b_commit,
    TR4_reject_abort, TR5_expedited, TR6_fallback, TR7_mrc,
    e_fault_AS, e_fail_RO, e_fail_OC, e_comms_loss, e_risk_up, e_risk_down,
    idle
  }};

DEFINE
  oc_active := {OC_ACTIVE};
  fallback_covers_comms_down := {FALLBACK_COVERS_COMMS_DOWN};

  holders := hold_as + hold_ro + hold_oc;
  
  holder_AS := (hold_as = 1);
  holder_RO := (hold_ro = 1);
  holder_OC := (hold_oc = 1);
  
  as_valid := (valid_as = 1);
  ro_valid := (valid_ro = 1 & comms = 1);
  oc_valid := (valid_oc = 1);
  
  holder_valid := 
    (holder_AS & as_valid) |
    (holder_RO & ro_valid) |
    (holder_OC & oc_valid);
    
  switch_needed := (holder_AS | holder_RO | holder_OC) & !holder_valid;
  
  el_AS := as_valid & !holder_AS;
  el_RO := ro_valid & !holder_RO;
  el_OC := oc_valid & !holder_OC & oc_active;
  
  pref_from_AS := el_RO ? RO : (el_OC ? OC : none);
  pref_from_RO := el_OC ? OC : (el_AS ? AS : none);
  pref_from_OC := el_AS ? AS : (el_RO ? RO : none);
  
  preferred_receiver := 
    holder_AS ? pref_from_AS :
    (holder_RO ? pref_from_RO :
    (holder_OC ? pref_from_OC : none));
    
  no_receiver := (preferred_receiver = none);
  
  receiver_valid := 
    (receiver = AS & as_valid) |
    (receiver = RO & ro_valid) |
    (receiver = OC & oc_valid);
    
  fallback_context := switch_needed | ((phase = S1 | phase = S2) & !receiver_valid);
  fallback_covers := fallback_covers_comms_down | (comms = 1);
  
  next_from_AS := (receiver = RO & el_OC) ? OC : none;
  next_from_RO := (receiver = OC & el_AS) ? AS : none;
  next_from_OC := (receiver = AS & el_RO) ? RO : none;
  
  next_cand := 
    holder_AS ? next_from_AS :
    (holder_RO ? next_from_RO :
    (holder_OC ? next_from_OC : none));
    
  next_cand_exists := (next_cand != none);

  -- Guards
  en_TR1 := (phase = S0) & switch_needed & !no_receiver;
  en_TR2 := (phase = S1) & receiver_valid;
  en_TR3a := (phase = S2) & receiver_valid;
  en_TR3b := (phase = S3) & (record = pending) & (ack = yes);
  en_TR4 := (phase = S1 | phase = S2) & !receiver_valid & (holder_valid | next_cand_exists);
  en_TR5 := (phase = S0 | phase = S1 | phase = S2) & (risk = R2) & oc_valid & oc_active & fallback_context;
  en_TR6 := (phase = S0 | phase = S1 | phase = S2) & fallback_context & no_receiver & fallback_covers;
  en_TR7 := (phase = FB);
  
  en_e_fault_AS := (phase = S0 | phase = S1 | phase = S2) & (valid_as = 1);
  en_e_fail_RO  := (phase = S0 | phase = S1 | phase = S2) & (valid_ro = 1);
  en_e_fail_OC  := (phase = S0 | phase = S1 | phase = S2) & (valid_oc = 1);
  en_e_comms_loss := (phase = S0 | phase = S1 | phase = S2) & (comms = 1);
  en_e_risk_up := (phase = S0 | phase = S1 | phase = S2) & (risk = R0 | risk = R1);
  en_e_risk_down := (phase = S0 | phase = S1 | phase = S2) & (risk = R1 | risk = R2);

  any_enabled := en_TR1 | en_TR2 | en_TR3a | en_TR3b | en_TR4 | en_TR5 | en_TR6 | en_TR7 |
                 en_e_fault_AS | en_e_fail_RO | en_e_fail_OC | en_e_comms_loss | en_e_risk_up | en_e_risk_down;

  protocol_owed := (phase = S1 | phase = S2 | phase = S3) | (phase = S0 & switch_needed);
  any_protocol_enabled := en_TR1 | en_TR2 | en_TR3a | en_TR3b | en_TR4 | en_TR5 | en_TR6 | en_TR7;

INVAR
  (fire = TR1_initiate -> en_TR1) &
  (fire = TR2_verify -> en_TR2) &
  (fire = TR3a_record_ack -> en_TR3a) &
  (fire = TR3b_commit -> en_TR3b) &
  (fire = TR4_reject_abort -> en_TR4) &
  (fire = TR5_expedited -> en_TR5) &
  (fire = TR6_fallback -> en_TR6) &
  (fire = TR7_mrc -> en_TR7) &
  (fire = e_fault_AS -> en_e_fault_AS) &
  (fire = e_fail_RO -> en_e_fail_RO) &
  (fire = e_fail_OC -> en_e_fail_OC) &
  (fire = e_comms_loss -> en_e_comms_loss) &
  (fire = e_risk_up -> en_e_risk_up) &
  (fire = e_risk_down -> en_e_risk_down) &
  (fire = idle <-> !any_enabled);

ASSIGN
  init(phase) := S0;
  init(hold_as) := 1;
  init(hold_ro) := 0;
  init(hold_oc) := 0;
  init(valid_as) := 1;
  init(valid_ro) := 1;
  init(valid_oc) := 1;
  init(comms) := 1;
  init(receiver) := none;
  init(record) := empty;
  init(ack) := no;
  init(risk) := R0;

  next(phase) := case
    fire = TR1_initiate : S1;
    fire = TR2_verify : S2;
    fire = TR3a_record_ack : S3;
    fire = TR3b_commit : S0;
    fire = TR4_reject_abort & holder_valid : S0;
    fire = TR4_reject_abort & !holder_valid : S1;
    fire = TR5_expedited : S3;
    fire = TR6_fallback : FB;
    fire = TR7_mrc : MRC;
    TRUE : phase;
  esac;

  next(receiver) := case
    fire = TR1_initiate : preferred_receiver;
    fire = TR3b_commit : none;
    fire = TR4_reject_abort & holder_valid : none;
    fire = TR4_reject_abort & !holder_valid : next_cand;
    fire = TR5_expedited : OC;
    fire = TR6_fallback : none;
    TRUE : receiver;
  esac;

  next(record) := case
    fire = TR3a_record_ack : pending;
    fire = TR3b_commit : empty;
    fire = TR5_expedited : pending;
    fire = TR6_fallback : empty;
    TRUE : record;
  esac;

  next(ack) := case
    fire = TR3a_record_ack : yes;
    fire = TR3b_commit : no;
    fire = TR5_expedited : yes;
    fire = TR6_fallback : no;
    TRUE : ack;
  esac;

  next(hold_as) := case
    fire = TR3b_commit & holder_AS : 0;
    fire = TR3b_commit & receiver = AS : 1;
    TRUE : hold_as;
  esac;

  next(hold_ro) := case
    fire = TR3b_commit & holder_RO : 0;
    fire = TR3b_commit & receiver = RO : 1;
    TRUE : hold_ro;
  esac;

  next(hold_oc) := case
    fire = TR3b_commit & holder_OC : 0;
    fire = TR3b_commit & receiver = OC : 1;
    TRUE : hold_oc;
  esac;

  next(valid_as) := case
    fire = e_fault_AS : 0;
    TRUE : valid_as;
  esac;

  next(valid_ro) := case
    fire = e_fail_RO : 0;
    TRUE : valid_ro;
  esac;

  next(valid_oc) := case
    fire = e_fail_OC : 0;
    TRUE : valid_oc;
  esac;

  next(comms) := case
    fire = e_comms_loss : 0;
    TRUE : comms;
  esac;

  next(risk) := case
    fire = e_risk_up & risk = R0 : R1;
    fire = e_risk_up & risk = R1 : R2;
    fire = e_risk_down & risk = R2 : R1;
    fire = e_risk_down & risk = R1 : R0;
    TRUE : risk;
  esac;

-- ----------------------------------------------------------------------
-- Properties (Section 10 translated to CTL/LTL)
-- ----------------------------------------------------------------------

-- SC-1 single holder
CTLSPEC NAME SC_1 := AG (holders <= 1)

-- SC-2 completeness of assignment
CTLSPEC NAME SC_2 := AG ((phase = S0 | phase = S1 | phase = S2 | phase = S3) -> holders >= 1)

-- SC-3 admissible assignment
CTLSPEC NAME SC_3 := AG (fire = TR3b_commit -> receiver_valid)

-- SC-4 release-guard legality, opening handshake
-- Every edge that decreases any hold field is a TR3b_commit edge.
LTLSPEC NAME SC_4_as := G ((hold_as = 1 & X(hold_as = 0)) -> fire = TR3b_commit)
LTLSPEC NAME SC_4_ro := G ((hold_ro = 1 & X(hold_ro = 0)) -> fire = TR3b_commit)
LTLSPEC NAME SC_4_oc := G ((hold_oc = 1 & X(hold_oc = 0)) -> fire = TR3b_commit)

-- SC-5 switch initiation on loss of validity
CTLSPEC NAME SC_5 := AG ((phase = S0 & switch_needed) -> (en_TR1 | en_TR6))

-- SC-6 handshake progress and deadlock freedom
CTLSPEC NAME SC_6 := AG !(protocol_owed & !any_protocol_enabled)

-- SC-8 fallback reachability and minimal risk condition as home marking
CTLSPEC NAME SC_8_FB := AG (phase != MRC -> EF (phase = FB))
CTLSPEC NAME SC_8_MRC := AG EF (phase = MRC)

-- SC-10 acknowledgement-synchronised transition, closing handshake
CTLSPEC NAME SC_10 := AG (fire = TR3b_commit -> (phase = S3 & record = pending & ack = yes))
"""

configs = {
    'B0': ('TRUE', 'TRUE'),
    'B1': ('FALSE', 'TRUE'),
    'B2': ('TRUE', 'FALSE'),
    'B3': ('FALSE', 'FALSE'),
}

for name, (oc, fallback) in configs.items():
    content = SMV_TEMPLATE.format(
        CONFIG_NAME=name,
        OC_ACTIVE=oc,
        FALLBACK_COVERS_COMMS_DOWN=fallback
    )
    with open(f"d:\\桌面文件\\代码库\\MASS-Takeover-CPN-Model\\crosscheck\\mass_takeover_{name}.smv", "w") as f:
        f.write(content)

print("Generated SMV files.")
