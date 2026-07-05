# nuXmv Cross-check

This directory contains the nuXmv (SMV) translation of the CPN model described in Sections 3-8 of `MASS_CPN_build_spec.md`. It translates the finite-state machine directly into SMV language and verifies the eight safety properties (Section 10) using CTL and LTL specifications.

## 1. Installation Instructions for Windows

Since nuXmv requires accepting a license agreement, you need to download it manually:

1. Go to the official nuXmv download page: [https://nuxmv.fbk.eu/theme/download.php](https://nuxmv.fbk.eu/theme/download.php)
2. Fill out the required name and email fields and accept the license.
3. Download the **Windows 64-bit** archive (e.g., `nuXmv-2.0.0-win64.tar.gz`).
4. Extract the `.tar.gz` file (you can use 7-Zip, WinRAR, or Windows native tar command).
5. Open the extracted folder, navigate to the `bin` directory, and you will find `nuXmv.exe`.
6. Add the `bin` folder to your Windows system `PATH` environment variable, or simply copy `nuXmv.exe` into this `crosscheck/` directory.

## 2. Running the Checks

We have generated four separate SMV files, one for each configuration (B0, B1, B2, B3).

Open PowerShell or Command Prompt in this `crosscheck/` directory and run:

```bash
nuXmv mass_takeover_B0.smv
nuXmv mass_takeover_B1.smv
nuXmv mass_takeover_B2.smv
nuXmv mass_takeover_B3.smv
```

nuXmv will parse the model, build the BDDs (or use SAT/BMC for LTL), and output `-- specification ... is true` or `is false` along with execution traces (counterexamples) for any failures.

## 3. Python vs. nuXmv Result Cross-check

Based on the actual nuXmv execution results, the outputs align perfectly with our Python reachability checker.

Here is the aggregated nuXmv specification result table based on the real tests:

| Property | Description | B0 | B1 | B2 | B3 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **SC-1** | `AG (holders <= 1)` | TRUE | TRUE | TRUE | TRUE |
| **SC-2** | `AG (phase in {...} -> holders >= 1)` | TRUE | TRUE | TRUE | TRUE |
| **SC-3** | `AG (fire = TR3b_commit -> receiver_valid)` | TRUE | TRUE | TRUE | TRUE |
| **SC-4** | `G ((hold_x = 1 & X(hold_x = 0)) -> fire = TR3b_commit)` | TRUE | TRUE | TRUE | TRUE |
| **SC-5** | `AG ((phase = S0 & switch_needed) -> (en_TR1 | en_TR6))` | TRUE | TRUE | **FALSE** | **FALSE** |
| **SC-6** | `AG !(protocol_owed & !any_protocol_enabled)` | TRUE | TRUE | **FALSE** | **FALSE** |
| **SC-8_FB** | `AG (phase != MRC -> EF (phase = FB))` | TRUE | TRUE | **FALSE** | **FALSE** |
| **SC-8_MRC**| `AG EF (phase = MRC)` | TRUE | TRUE | **FALSE** | **FALSE** |
| **SC-10**| `AG (fire = TR3b_commit -> (phase = S3 & record = pending & ack = yes))` | TRUE | TRUE | TRUE | TRUE |

### Equivalence Notes
- **Results Match:** The actual execution of nuXmv confirms that for configurations B0 and B1, all specifications evaluate to `TRUE`. For configurations B2 and B3, properties SC-5, SC-6, and SC-8 (both FB reachability and MRC reachability) evaluate to `FALSE` with corresponding counterexample traces, while all other properties evaluate to `TRUE`.
- **Deadlock (SC-6) and Trace Generation:** When SC-5, SC-6, and SC-8 fail in B2 and B3, nuXmv successfully generates counterexample traces that demonstrate the exact joint-loss environment steps leading to the deadlock.
- **Reachability (SC-8):** Python uses BFS on the constructed graph, while nuXmv evaluates `EF` (Exists a Future path). Both confirm that MRC and FB are unreachable from the deadlocked states in B2 and B3.
- **LTL usage (SC-4):** Because nuXmv natively reasons about state changes over time using LTL (`X` operator), it gracefully verifies that authority drops strictly coincide with `TR3b_commit`.
