# PC Build Advisor Prolog Knowledge Base Breakdown

Source: `backend/knowledge_base.pl`  
Prepared: December 8, 2026  
Specification references: [REFERENCES.md](REFERENCES.md)

The knowledge base stores PC components and their specifications, checks a selected build, estimates required PSU wattage, and selects budget prices from saved retail offers or historical sales. Facts describe the catalog. Rules derive answers from those facts. A compatible verdict means the implemented checks passed; other hardware and firmware requirements can still need verification.

## 1. File organization

The source begins with encoding and layout directives, followed by component groups, pricing records and price selection rules, cooling data, additional baseline specifications, radiator mounts, power estimates, compatibility checks, and full-build validation. Facts about a component may appear in different sections; Prolog uses them together regardless of their location.

The opening comment records manufacturer specification access on November 21, 2026. Retail observations have their own dates, primarily November 25–26, 2026. Completed sales retain separate historical dates. These are saved snapshots, not live stock or price checks.

## 2. How to read the Prolog syntax

| Syntax | Meaning |
| --- | --- |
| `% ...` and `/* ... */` | Line and block comments. |
| `:- encoding(utf8).` | Read the file using UTF-8. |
| `:- discontiguous name/arity.` | Allow clauses of a predicate to be separated by other predicates without layout warnings. This does not make the predicate dynamic. |
| `component/4` | A predicate named component with four arguments. Different arities are different predicates. |
| `ryzen_5_7600`, `am5`, `none` | Atoms: literal values. `none` means no selection. |
| `'AMD Ryzen 5 7600'` | A quoted atom; names, dates, and URLs use this notation. |
| `Cpu`, `Board`, `Result` | Variables. Reusing a variable requires its values to unify. |
| `_` | Anonymous variable: ignore this argument. Each occurrence is independent. |
| `Head :- Body.` | A rule: Head holds when Body succeeds. A fact has no rule body. |
| `,` and `;` | And / or. Parentheses group goals. |
| `Condition -> Then ; Else` | If-then-else. |
| `!` | Cut: commit to choices in this predicate and prevent later alternatives on backtracking. |
| `\+ Goal` | Negation as failure: Goal cannot be proven. This does not establish a missing real-world fact as false. |
| `=`, `==`, `\=` | Unification, identity without binding, and failure to unify. |
| `is`, `=<`, `>=`, `<`, `>` | Arithmetic evaluation and numeric comparisons. |
| `[A, B]`, `[]`, `[Head|Tail]` | Lists, an empty list, and a list with an explicit tail. |
| `m2(2280)`, `nvme(4, 4)` | Compound terms describing M.2 size and NVMe generation/lane count. |
| `build(...)`, `check(Name, Result)` | Structured input and output terms. |
| `setof/3`, `findall/3`, `last/2` | Collect sorted unique answers, collect all answers, and take the last list item. |
| `Store^Observed^Link^Goal` | Existential variables in setof: these variables do not split results into separate groups. |
| `Date-sale(...)`, `RatedW-Candidate` | Key/payload compound terms for sorting, rather than arithmetic subtraction. |
| `atom/1`, `number/1`, `var/1` | Check whether a value is an atom, a number, or an unbound variable. |
| `member/2`, `memberchk/2` | Enumerate list membership or commit to the first successful membership test. |

Use component IDs in queries. Most checks expect concrete IDs or dimensions; cuts and branching mean they should not be used as unrestricted generators of all compatible combinations. Catalog queries and `recommended_psu/4` can enumerate answers.

## 3. Compatibility checks

| Predicate | Behavior | Missing data |
| --- | --- | --- |
| `cpu_board_check(Cpu, Board, Result)` | Equal sockets pass; known unequal sockets fail. CPU series and BIOS support are not checked. | unknown |
| `memory_board_check(MemoryId, Board, Result)` | Resolve a kit's DDR type and call the four-argument version. | unknown |
| `memory_board_check(MemoryType, Ignored, Board, Result)` | Compare DDR generations. The second argument is ignored; capacity and speed are not checked. | unknown |
| `board_case_check(Board, Case, Result)` | Board form must be among the case's support facts. A case with support data that excludes the known board form fails. | unknown |
| `gpu_case_check(GpuIdOrLengthMm, Case, Result)` | Accept a GPU ID or numeric length. Length less than or equal to clearance passes. | unknown |
| `cooler_case_check(CoolerIdOrHeightMm, Case, Result)` | Air cooler: compare height. Liquid cooler: find any matching nominal radiator mount. Numeric input means air cooler height. | unknown |
| `cooler_cpu_check(Cooler, Cpu, Result)` | A common socket passes. If both have socket facts but none match, fail. Thermal capacity is not checked. | needs_verification |
| `storage_board_check(Drive, Board, Result)` | Require atom IDs and known drive/board storage facts, then check protocol and size. | unknown |
| `storage_connection_available(Form, Interface, SataPorts, NvmeSizes, SataM2Sizes)` | M.2 NVMe size must occur in the NVMe list; M.2 SATA size in the SATA list. A 2.5- or 3.5-inch SATA drive requires a positive SATA port count. | Succeeds or fails; no status output |
| `psu_wattage_check(Cpu, Gpu, Psu, Result)` | Compare rated wattage to the calculated requirement; return sufficient(W) or insufficient(W). | needs_verification |

Exact equality passes dimension checks: a 160 mm air cooler passes a recorded 160 mm limit. GPU width and thickness are ignored. Storage checks one drive without consuming slots or ports and does not check case bays, cables, PCIe generation, lane count, or lane sharing.

For liquid cooling, any recorded mount with the exact nominal size passes. If the case has `case_radiator_support_known/1` and no matching size, the result is incompatible. A larger mount size does not implicitly establish smaller-size support. Radiator and fan thickness, RAM/GPU interference, and simultaneous mount conflicts are not evaluated. The H5 Flow top 280 mm entry includes a low-profile-memory condition in a comment; the rule does not enforce it.

## 4. Power calculation and recommendations

```prolog
EstimatedDrawW is CpuW + GpuW + 100,
RecommendedW is ceiling(EstimatedDrawW * 1.2).
```

`estimated_system_power/4` looks up `cpu_power_for_estimate/2` and `gpu_power_for_estimate/2`, adds a fixed 100 W allowance, adds 20 percent headroom, and rounds up to a whole watt. AMD inputs use default TDP; Intel inputs use Maximum Turbo Power. The separate `cpu_tdp/2` facts are not used for this calculation. The RTX 4060 uses 120 W because the source comment says MSI lists 115 or 120 W and chooses 120.

For Ryzen 5 7600 and MSI RTX 4060 VENTUS 2X, draw is 65 + 120 + 100 = **285 W**. Required PSU wattage is ceiling(285 × 1.2) = **342 W**. The smallest sufficient catalog PSU is `seasonic_focus_gx_550`, rated 550 W.

`recommended_psu/4` enumerates adequate PSUs. `lowest_recommended_psu/4` sorts `RatedW-Candidate` pairs and selects the first: lowest adequate wattage, then component atom order on ties. It does not choose the cheapest PSU or check connectors, physical fit, transient loads, or manufacturer system recommendations. If power inputs or an adequate PSU are absent, the recommendation predicates produce no answer.

## 5. Pricing behavior

Prices are stored as integer minor units; all current records use USD, so 16999 represents $169.99. The three record types have distinct meanings:

| Record | Meaning |
| --- | --- |
| `component_price/5` | Saved retail amount, retailer, observation date, and URL. |
| `component_sold_price/6` | Historical exact-model sale amount, currency, date, condition, and URL. |
| `component_sold_market_estimate/7` | Model-family estimate with date, condition, sample count, and tracker URL. GPU medians are chip-family data rather than exact MSI variant prices. |

`cheapest_component_price/5` selects the smallest recorded retail amount. On equal amounts it prefers the newer observation date, then the last retailer/URL in Prolog term order. A newer higher price does not replace a cheaper older record.

`latest_component_sold_price/6` chooses the latest ISO date. Amount, currency, condition, and URL break same-date ties by term order. It does not average historical sales.

`component_budget_estimate/7` uses retail first (`current_retail`), then market estimate (`ebay_sold_market`), then latest exact sale (`ebay_sold`). Any retail fact suppresses both fallbacks; any market-estimate fact suppresses the exact-sale fallback. Market estimates sort by date, then sample count, then estimate payload. Sample count is not returned in the chosen budget estimate.

Retail budget output assigns currency `usd` and condition `available`. That label comes from the saved record and does not establish live stock. `component_price_status/2` requires a catalog component and returns `priced`, `sold_estimate` for either fallback, or `unverified`.

The rules do not refresh prices, expire old observations, convert currency, or calculate a full build total. Pricing has no effect on compatibility verdicts or the smallest-wattage PSU recommendation. Saved search/category URLs require rechecking before treating them as an actual offer.

The NH-U12S sale was the SE-AM4 bundle, described as the same cooler with an AM4-only bundle. The RTX 4090 SUPRIM and RX 7600 MECH peer-to-peer dates are seller confirmation post dates; amounts include shipping where the post says so. Historical sales are not current offers.

## 6. Full build validation

```prolog
build(Cpu, Board, Ram, Gpu, Cooler, Case, Psu)
build(Cpu, Board, Ram, Gpu, Cooler, Case, Psu, Storage)
```

`full_build_check/3` accepts either shape. The seven-part form delegates to the eight-part form with storage `none`. CPU, motherboard, memory, GPU, cooler, case, and PSU are required. Storage is optional only when it is exactly the atom `none`; unbound storage becomes a missing selection.

1. Construct category–ID pairs; selected storage comes before the seven required pairs.
2. `build_selection_issue/3` reports `missing` for an unbound value or `none`, and `invalid(Part)` for a value that is not an atom identifying a component in the correct category. A CPU ID supplied as a motherboard is invalid.
3. `findall/3` collects selection issues. If any exist, return only those issues and skip compatibility checks.
4. Otherwise `build_component_checks/9` returns `cpu_board`, `memory_board`, `board_case`, `gpu_case`, `cooler_cpu`, `cooler_case`, and `psu_wattage`, followed by `storage_board` when selected.
5. `build_verdict/2` applies the following precedence.

| Priority | Condition in results | Verdict |
| --- | --- | --- |
| 1 | missing | incomplete |
| 2 | incompatible, insufficient(_), or invalid(_) | incompatible |
| 3 | unknown or needs_verification | needs_verification |
| 4 | None of the above | compatible |

Missing takes precedence over invalid selections. A known incompatibility takes precedence over unknown specifications. The default verdict means directly calling `build_verdict([], V)` gives compatible; use the full-build wrapper for actual selections.

| Result term | Meaning |
| --- | --- |
| compatible | This check passed. |
| incompatible | A known mismatch was found. |
| unknown | Insufficient recorded data for the applicable check. |
| needs_verification | The applicable check cannot establish a result. |
| sufficient(W) | PSU meets required W; W is required wattage, not PSU rating. |
| insufficient(W) | PSU is below required W. |
| missing | Required selection is unbound or none. |
| invalid(Id) | Selection fails catalog/category validation. |

A selection issue looks like `check(selection(cpu), missing)`; a normal result looks like `check(cpu_board, compatible)`. Python's `PrologService.check_build` constructs the eight-part build, maps Python `None` to `none`, queries the wrapper, and decodes result terms for the interface. The Prolog file contains no UI or language-model calls.

## 7. Platform helpers and unused specifications

`motherboard_platform/2` declares AM4/DDR4, AM5/DDR5, and LGA1700 with either DDR4 or DDR5. `board_platform/3` joins a board's socket and memory facts directly. `platform_boards_for_cpu/2` finds boards sharing a CPU socket and having memory data. Neither helper consults `motherboard_platform/2` or checks BIOS support.

| Stored information | Current use |
| --- | --- |
| CPU sockets | Board and cooler socket checks. |
| CPU series, tier, and board-supported series | Grouping/reference; not CPU-board validation. |
| CPU TDP | Informational; separate CPU power facts feed the estimate. |
| RAM DDR generation | Memory validation. |
| RAM capacity, speed, CL, profiles; board maximum memory | Stored but not enforced. |
| GPU length | Case clearance. |
| GPU width, thickness, connector types/counts | Stored but not checked. |
| PSU wattage | Wattage validation and recommendations. |
| PSU form factor and length | Stored but not checked against the case. |
| Air cooler height and socket support | Case and CPU checks. |
| Liquid radiator class and case mounts | Nominal-size matching. |
| Actual radiator dimensions and special mount conditions | Do not produce thickness/interference validation. |
| Storage form, protocol, M.2 sizes, positive SATA port count | Single-drive connection validation. |
| Storage capacity and advertised PCIe link | Stored but not checked for performance/capacity needs. |
| Prices | Pricing queries, independently of compatibility. |

## 8. Example queries

From the project directory, run `swipl -q -s backend/knowledge_base.pl`. At its prompt, enter queries ending with a period. Press `;` for another answer when available.

```prolog
% List CPU catalog entries.
component(Id, cpu, Name, Manufacturer).

% Socket = am5, DDR = ddr5.
board_platform(msi_pro_b650s_wifi, Socket, DDR).

% Result = incompatible: AM4 versus AM5.
cpu_board_check(ryzen_5_5600, msi_pro_b650s_wifi, Result).

% Result = incompatible: DDR4 versus DDR5.
memory_board_check(corsair_vengeance_ddr4_32, msi_pro_b650s_wifi, Result).

% Result = incompatible: 336 mm exceeds 330 mm.
gpu_case_check(msi_rtx_4090_suprim, msi_mag_forge_112r, Result).

% Result = incompatible: no recorded 360 mm mount.
cooler_case_check(msi_mag_coreliquid_360r_v2, msi_mag_forge_112r, Result).

% Result = incompatible: no documented SATA M.2 size on this board.
storage_board_check(wd_blue_sa510_m2_1tb, msi_pro_b650s_wifi, Result).

% Draw = 285, Required = 342.
estimated_system_power(ryzen_5_7600, msi_rtx_4060_ventus_2x, Draw, Required).

% Psu = seasonic_focus_gx_550, Required = 342.
lowest_recommended_psu(ryzen_5_7600, msi_rtx_4060_ventus_2x, Psu, Required).

% Amount = 16999, Currency = usd, Kind = current_retail.
component_budget_estimate(ryzen_5_7600, Amount, Currency, Kind,
                          Date, Condition, URL).

% Verdict = compatible; all checks pass; PSU is sufficient(342).
full_build_check(
    build(ryzen_5_7600, msi_pro_b650s_wifi,
          corsair_vengeance_ddr5_32, msi_rtx_4060_ventus_2x,
          noctua_nh_u12a, msi_mag_forge_112r,
          seasonic_focus_gx_550, samsung_990_pro_2tb), Verdict, Checks).

% Verdict = incomplete; Checks = [check(selection(cpu), missing)].
full_build_check(
    build(none, msi_pro_b650s_wifi,
          corsair_vengeance_ddr5_32, msi_rtx_4060_ventus_2x,
          noctua_nh_u12a, msi_mag_forge_112r,
          seasonic_focus_gx_550), Verdict, Checks).
```

## 9. Extending the file

1. Check official specifications, add a unique `component/4` ID in the proper category, and leave unverified fields absent.
2. Add specification facts and manufacturer evidence in [REFERENCES.md](REFERENCES.md). Add discontiguous declarations when clauses are separated.
3. Mark radiator support as known only when the recorded support set is adequate to reject nonmatching sizes. An incomplete marked list can create false incompatibilities.
4. Keep retail observations, exact sales, and family market estimates separate, with their dates and source URLs.
5. To enforce a new requirement, update checks and result assembly as needed; merely adding a specification fact does not add validation behavior.
6. Check passing and failing cases, absent specifications, and selection errors. Update the Python service/UI when introducing new result shapes or names.

## 10. Complete catalog and fact reference

The source contains 101 components and 681 fact clauses across 39 fact predicates. There are 23 derived predicate signatures. Every saved component specification and pricing record is reproduced below. A field absent from an entry has no corresponding fact; absence is not a zero value or a verified negative.

| Category | Components |
| --- | --- |
| cpu | 26 |
| motherboard | 13 |
| case | 9 |
| storage | 10 |
| memory | 10 |
| gpu | 10 |
| psu | 13 |
| cooler | 10 |

### Fact argument dictionary

| Predicate | Facts | Arguments in order |
| --- | --- | --- |
| `component/4` | 101 | Id, category, display name, manufacturer. |
| `cpu_socket/2` | 26 | CPU ID, socket. |
| `cpu_tdp/2` | 6 | CPU ID, explicitly recorded TDP in W. |
| `cpu_series/2` | 26 | CPU ID, processor generation/family. |
| `processor_tier/2` | 26 | CPU ID, market tier (i3/i5/i7/i9 or ryzen3/5/7/9). |
| `motherboard_platform/2` | 4 | Socket, DDR generation; platform declaration. |
| `motherboard_socket/2` | 13 | Board ID, socket. |
| `motherboard_form_factor/2` | 13 | Board ID, physical format. |
| `motherboard_memory/2` | 13 | Board ID, DDR generation. |
| `motherboard_storage/4` | 13 | Board ID, SATA port count, supported NVMe M.2 sizes, supported SATA M.2 sizes. Empty lists mean no documented slot of that protocol/size. |
| `storage_drive/4` | 10 | Drive ID, capacity GB, form factor, interface. m2(2280) means M.2 size 2280; nvme(Generation, Lanes) describes its advertised PCIe link. |
| `memory/4` | 10 | Kit ID, DDR generation, total kit capacity GB, transfer rate MT/s. |
| `memory_timing_cl/2` | 10 | Kit ID, CAS latency. |
| `memory_profile/2` | 10 | Kit ID, saved JEDEC/XMP/EXPO profile label. |
| `gpu_power_for_estimate/2` | 10 | GPU ID, power-estimation input W. |
| `gpu_power_connector/2` | 8 | GPU ID, connector type (no count in this predicate). |
| `gpu_dimensions_mm/4` | 10 | GPU ID, length, width, thickness in mm. |
| `gpu_power_connector_count/3` | 2 | GPU ID, connector type, explicit count. |
| `case_gpu_clearance_mm/2` | 9 | Case ID, maximum GPU length mm. |
| `case_cooler_clearance_mm/2` | 9 | Case ID, maximum air cooler height mm. |
| `case_form_factor_support/2` | 31 | Case ID, accepted motherboard format. |
| `psu_wattage/2` | 13 | PSU ID, rated wattage. |
| `psu_form_factor/2` | 13 | PSU ID, ATX/SFX format. |
| `psu_length_mm/2` | 13 | PSU ID, length mm. |
| `component_price/5` | 75 | Component ID, USD cents, retailer, observation date, source URL. |
| `component_sold_market_estimate/7` | 4 | Component ID, amount in minor units, currency, as-of date, condition, sample count, source URL. |
| `component_sold_price/6` | 30 | Component ID, amount in minor units, currency, sale date, condition, source URL. |
| `cooler_height_mm/2` | 7 | Cooler ID, air cooler height mm. |
| `cooler_type/2` | 10 | Cooler ID, air/liquid. |
| `cooler_socket_support/2` | 30 | Cooler ID, accepted CPU socket. |
| `cooler_radiator_size_mm/2` | 3 | Cooler ID, nominal radiator class mm. |
| `cooler_radiator_dimensions_mm/4` | 3 | Cooler ID, radiator length, width, thickness mm. |
| `motherboard_max_memory_gb/2` | 2 | Board ID, maximum RAM capacity in GB. |
| `motherboard_supported_cpu_series/2` | 5 | Board ID, supported processor family; informational. |
| `case_radiator_support_known/1` | 9 | Case ID: marker allowing a missing radiator size to be rejected. |
| `case_radiator_support/3` | 76 | Case ID, mounting position, nominal radiator size mm. |
| `cpu_power_for_estimate/2` | 26 | CPU ID, power input W; AMD default TDP or Intel Maximum Turbo Power. |
| `other_system_power_allowance_w/1` | 1 | Fixed allowance W for the rest of the computer. |
| `psu_headroom_factor/1` | 1 | Multiplier applied to estimated draw. |

### Global facts

| Predicate | Values |
| --- | --- |
| motherboard_platform | am4, ddr4 |
| motherboard_platform | am5, ddr5 |
| motherboard_platform | lga1700, ddr4 |
| motherboard_platform | lga1700, ddr5 |
| other_system_power_allowance_w | 100 |
| psu_headroom_factor | 1.2 |

### Processors

#### AMD Ryzen 5 7600

| Field | Stored value |
| --- | --- |
| ID | `ryzen_5_7600` |
| Manufacturer | amd |
| `cpu_socket/2` | am5 |
| `cpu_tdp/2` | 65 |
| `cpu_series/2` | ryzen_7000 |
| `processor_tier/2` | ryzen5 |
| `cpu_power_for_estimate/2` | 65 |

#### AMD Ryzen 5 5600

| Field | Stored value |
| --- | --- |
| ID | `ryzen_5_5600` |
| Manufacturer | amd |
| `cpu_socket/2` | am4 |
| `cpu_tdp/2` | 65 |
| `cpu_series/2` | ryzen_5000 |
| `processor_tier/2` | ryzen5 |
| `cpu_power_for_estimate/2` | 65 |

#### AMD Ryzen 5 9600X

| Field | Stored value |
| --- | --- |
| ID | `amd_ryzen_5_9600x` |
| Manufacturer | amd |
| `cpu_socket/2` | am5 |
| `cpu_tdp/2` | 65 |
| `cpu_series/2` | ryzen_9000 |
| `processor_tier/2` | ryzen5 |
| `cpu_power_for_estimate/2` | 65 |

#### AMD Ryzen 7 9700X

| Field | Stored value |
| --- | --- |
| ID | `amd_ryzen_7_9700x` |
| Manufacturer | amd |
| `cpu_socket/2` | am5 |
| `cpu_tdp/2` | 65 |
| `cpu_series/2` | ryzen_9000 |
| `processor_tier/2` | ryzen7 |
| `cpu_power_for_estimate/2` | 65 |

#### AMD Ryzen 9 9900X

| Field | Stored value |
| --- | --- |
| ID | `amd_ryzen_9_9900x` |
| Manufacturer | amd |
| `cpu_socket/2` | am5 |
| `cpu_series/2` | ryzen_9000 |
| `processor_tier/2` | ryzen9 |
| `cpu_power_for_estimate/2` | 120 |

#### AMD Ryzen 9 9950X

| Field | Stored value |
| --- | --- |
| ID | `amd_ryzen_9_9950x` |
| Manufacturer | amd |
| `cpu_socket/2` | am5 |
| `cpu_series/2` | ryzen_9000 |
| `processor_tier/2` | ryzen9 |
| `cpu_power_for_estimate/2` | 170 |

#### AMD Ryzen 5 7600X

| Field | Stored value |
| --- | --- |
| ID | `amd_ryzen_5_7600x` |
| Manufacturer | amd |
| `cpu_socket/2` | am5 |
| `cpu_series/2` | ryzen_7000 |
| `processor_tier/2` | ryzen5 |
| `cpu_power_for_estimate/2` | 105 |

#### AMD Ryzen 7 7800X3D

| Field | Stored value |
| --- | --- |
| ID | `amd_ryzen_7_7800x3d` |
| Manufacturer | amd |
| `cpu_socket/2` | am5 |
| `cpu_series/2` | ryzen_7000 |
| `processor_tier/2` | ryzen7 |
| `cpu_power_for_estimate/2` | 120 |

#### AMD Ryzen 9 7950X

| Field | Stored value |
| --- | --- |
| ID | `amd_ryzen_9_7950x` |
| Manufacturer | amd |
| `cpu_socket/2` | am5 |
| `cpu_series/2` | ryzen_7000 |
| `processor_tier/2` | ryzen9 |
| `cpu_power_for_estimate/2` | 170 |

#### AMD Ryzen 7 7700

| Field | Stored value |
| --- | --- |
| ID | `amd_ryzen_7_7700` |
| Manufacturer | amd |
| `cpu_socket/2` | am5 |
| `cpu_series/2` | ryzen_7000 |
| `processor_tier/2` | ryzen7 |
| `cpu_power_for_estimate/2` | 65 |

#### AMD Ryzen 5 5600X

| Field | Stored value |
| --- | --- |
| ID | `amd_ryzen_5_5600x` |
| Manufacturer | amd |
| `cpu_socket/2` | am4 |
| `cpu_series/2` | ryzen_5000 |
| `processor_tier/2` | ryzen5 |
| `cpu_power_for_estimate/2` | 65 |

#### AMD Ryzen 7 5800X3D

| Field | Stored value |
| --- | --- |
| ID | `amd_ryzen_7_5800x3d` |
| Manufacturer | amd |
| `cpu_socket/2` | am4 |
| `cpu_series/2` | ryzen_5000 |
| `processor_tier/2` | ryzen7 |
| `cpu_power_for_estimate/2` | 105 |

#### AMD Ryzen 3 4100

| Field | Stored value |
| --- | --- |
| ID | `amd_ryzen_3_4100` |
| Manufacturer | amd |
| `cpu_socket/2` | am4 |
| `cpu_tdp/2` | 65 |
| `cpu_series/2` | ryzen_4000 |
| `processor_tier/2` | ryzen3 |
| `cpu_power_for_estimate/2` | 65 |

#### AMD Ryzen 3 3100

| Field | Stored value |
| --- | --- |
| ID | `amd_ryzen_3_3100` |
| Manufacturer | amd |
| `cpu_socket/2` | am4 |
| `cpu_series/2` | ryzen_3000 |
| `processor_tier/2` | ryzen3 |
| `cpu_power_for_estimate/2` | 65 |

#### Intel Core i5-14600K

| Field | Stored value |
| --- | --- |
| ID | `intel_core_i5_14600k` |
| Manufacturer | intel |
| `cpu_socket/2` | lga1700 |
| `cpu_tdp/2` | 125 |
| `cpu_series/2` | intel_14th |
| `processor_tier/2` | i5 |
| `cpu_power_for_estimate/2` | 181 |

#### Intel Core i5-14600KF

| Field | Stored value |
| --- | --- |
| ID | `intel_core_i5_14600kf` |
| Manufacturer | intel |
| `cpu_socket/2` | lga1700 |
| `cpu_series/2` | intel_14th |
| `processor_tier/2` | i5 |
| `cpu_power_for_estimate/2` | 181 |

#### Intel Core i7-14700K

| Field | Stored value |
| --- | --- |
| ID | `intel_core_i7_14700k` |
| Manufacturer | intel |
| `cpu_socket/2` | lga1700 |
| `cpu_series/2` | intel_14th |
| `processor_tier/2` | i7 |
| `cpu_power_for_estimate/2` | 253 |

#### Intel Core i7-14700KF

| Field | Stored value |
| --- | --- |
| ID | `intel_core_i7_14700kf` |
| Manufacturer | intel |
| `cpu_socket/2` | lga1700 |
| `cpu_series/2` | intel_14th |
| `processor_tier/2` | i7 |
| `cpu_power_for_estimate/2` | 253 |

#### Intel Core i9-14900K

| Field | Stored value |
| --- | --- |
| ID | `intel_core_i9_14900k` |
| Manufacturer | intel |
| `cpu_socket/2` | lga1700 |
| `cpu_series/2` | intel_14th |
| `processor_tier/2` | i9 |
| `cpu_power_for_estimate/2` | 253 |

#### Intel Core i9-14900KF

| Field | Stored value |
| --- | --- |
| ID | `intel_core_i9_14900kf` |
| Manufacturer | intel |
| `cpu_socket/2` | lga1700 |
| `cpu_series/2` | intel_14th |
| `processor_tier/2` | i9 |
| `cpu_power_for_estimate/2` | 253 |

#### Intel Core i5-13600K

| Field | Stored value |
| --- | --- |
| ID | `intel_core_i5_13600k` |
| Manufacturer | intel |
| `cpu_socket/2` | lga1700 |
| `cpu_series/2` | intel_13th |
| `processor_tier/2` | i5 |
| `cpu_power_for_estimate/2` | 181 |

#### Intel Core i7-13700K

| Field | Stored value |
| --- | --- |
| ID | `intel_core_i7_13700k` |
| Manufacturer | intel |
| `cpu_socket/2` | lga1700 |
| `cpu_series/2` | intel_13th |
| `processor_tier/2` | i7 |
| `cpu_power_for_estimate/2` | 253 |

#### Intel Core i5-12600K

| Field | Stored value |
| --- | --- |
| ID | `intel_core_i5_12600k` |
| Manufacturer | intel |
| `cpu_socket/2` | lga1700 |
| `cpu_series/2` | intel_12th |
| `processor_tier/2` | i5 |
| `cpu_power_for_estimate/2` | 150 |

#### Intel Core i7-12700K

| Field | Stored value |
| --- | --- |
| ID | `intel_core_i7_12700k` |
| Manufacturer | intel |
| `cpu_socket/2` | lga1700 |
| `cpu_series/2` | intel_12th |
| `processor_tier/2` | i7 |
| `cpu_power_for_estimate/2` | 190 |

#### Intel Core i3-14100

| Field | Stored value |
| --- | --- |
| ID | `intel_core_i3_14100` |
| Manufacturer | intel |
| `cpu_socket/2` | lga1700 |
| `cpu_series/2` | intel_14th |
| `processor_tier/2` | i3 |
| `cpu_power_for_estimate/2` | 110 |

#### Intel Core i3-12100

| Field | Stored value |
| --- | --- |
| ID | `intel_core_i3_12100` |
| Manufacturer | intel |
| `cpu_socket/2` | lga1700 |
| `cpu_series/2` | intel_12th |
| `processor_tier/2` | i3 |
| `cpu_power_for_estimate/2` | 89 |

### Motherboards

#### MSI PRO B650-S WIFI

| Field | Stored value |
| --- | --- |
| ID | `msi_pro_b650s_wifi` |
| Manufacturer | msi |
| `motherboard_socket/2` | am5 |
| `motherboard_form_factor/2` | atx |
| `motherboard_memory/2` | ddr5 |
| `motherboard_storage/4` | 4, [2260, 2280, 22110], [] |
| `motherboard_max_memory_gb/2` | 256 |
| `motherboard_supported_cpu_series/2` | ryzen_7000 |
| `motherboard_supported_cpu_series/2` | ryzen_8000 |
| `motherboard_supported_cpu_series/2` | ryzen_9000 |

#### MSI B550M PRO-VDH WIFI

| Field | Stored value |
| --- | --- |
| ID | `msi_b550m_pro_vdh_wifi` |
| Manufacturer | msi |
| `motherboard_socket/2` | am4 |
| `motherboard_form_factor/2` | micro_atx |
| `motherboard_memory/2` | ddr4 |
| `motherboard_storage/4` | 4, [2242, 2260, 2280], [2242, 2260, 2280] |
| `motherboard_max_memory_gb/2` | 128 |
| `motherboard_supported_cpu_series/2` | ryzen_3000 |
| `motherboard_supported_cpu_series/2` | ryzen_5000 |

#### MSI MAG X870 TOMAHAWK WIFI

| Field | Stored value |
| --- | --- |
| ID | `msi_mag_x870_tomahawk` |
| Manufacturer | msi |
| `motherboard_socket/2` | am5 |
| `motherboard_form_factor/2` | atx |
| `motherboard_memory/2` | ddr5 |
| `motherboard_storage/4` | 4, [2260, 2280, 22110], [] |

#### MSI MPG X870E CARBON WIFI

| Field | Stored value |
| --- | --- |
| ID | `msi_x870e_carbon` |
| Manufacturer | msi |
| `motherboard_socket/2` | am5 |
| `motherboard_form_factor/2` | atx |
| `motherboard_memory/2` | ddr5 |
| `motherboard_storage/4` | 4, [2260, 2280, 22110], [] |

#### MSI B850 GAMING PLUS WIFI

| Field | Stored value |
| --- | --- |
| ID | `msi_b850_gaming_plus` |
| Manufacturer | msi |
| `motherboard_socket/2` | am5 |
| `motherboard_form_factor/2` | atx |
| `motherboard_memory/2` | ddr5 |
| `motherboard_storage/4` | 4, [2260, 2280, 22110], [] |

#### MSI MAG B650 TOMAHAWK WIFI

| Field | Stored value |
| --- | --- |
| ID | `msi_b650_tomahawk` |
| Manufacturer | msi |
| `motherboard_socket/2` | am5 |
| `motherboard_form_factor/2` | atx |
| `motherboard_memory/2` | ddr5 |
| `motherboard_storage/4` | 6, [2260, 2280, 22110], [] |

#### MSI MAG B550 TOMAHAWK

| Field | Stored value |
| --- | --- |
| ID | `msi_b550_tomahawk` |
| Manufacturer | msi |
| `motherboard_socket/2` | am4 |
| `motherboard_form_factor/2` | atx |
| `motherboard_memory/2` | ddr4 |
| `motherboard_storage/4` | 6, [2242, 2260, 2280, 22110], [2242, 2260, 2280, 22110] |

#### MSI MAG Z790 TOMAHAWK WIFI DDR4

| Field | Stored value |
| --- | --- |
| ID | `msi_z790_tomahawk_wifi_ddr4` |
| Manufacturer | msi |
| `motherboard_socket/2` | lga1700 |
| `motherboard_form_factor/2` | atx |
| `motherboard_memory/2` | ddr4 |
| `motherboard_storage/4` | 7, [2242, 2260, 2280, 22110], [2242, 2260, 2280] |

#### MSI Z790 GAMING PLUS WIFI

| Field | Stored value |
| --- | --- |
| ID | `msi_z790_gaming_plus` |
| Manufacturer | msi |
| `motherboard_socket/2` | lga1700 |
| `motherboard_form_factor/2` | atx |
| `motherboard_memory/2` | ddr5 |
| `motherboard_storage/4` | 6, [2242, 2260, 2280, 22110], [2242, 2260, 2280] |

#### MSI PRO Z790-P WIFI

| Field | Stored value |
| --- | --- |
| ID | `msi_z790_pro_p` |
| Manufacturer | msi |
| `motherboard_socket/2` | lga1700 |
| `motherboard_form_factor/2` | atx |
| `motherboard_memory/2` | ddr5 |
| `motherboard_storage/4` | 6, [2242, 2260, 2280, 22110], [2242, 2260, 2280] |

#### MSI B760 GAMING PLUS WIFI

| Field | Stored value |
| --- | --- |
| ID | `msi_b760_gaming_plus` |
| Manufacturer | msi |
| `motherboard_socket/2` | lga1700 |
| `motherboard_form_factor/2` | atx |
| `motherboard_memory/2` | ddr5 |
| `motherboard_storage/4` | 4, [2242, 2260, 2280, 22110], [2242, 2260, 2280] |

#### MSI PRO B760M-A WIFI DDR4

| Field | Stored value |
| --- | --- |
| ID | `msi_pro_b760m_a_wifi_ddr4` |
| Manufacturer | msi |
| `motherboard_socket/2` | lga1700 |
| `motherboard_form_factor/2` | micro_atx |
| `motherboard_memory/2` | ddr4 |
| `motherboard_storage/4` | 4, [2242, 2260, 2280], [2242, 2260, 2280] |

#### MSI MAG B660M MORTAR WIFI

| Field | Stored value |
| --- | --- |
| ID | `msi_b660m_mortar` |
| Manufacturer | msi |
| `motherboard_socket/2` | lga1700 |
| `motherboard_form_factor/2` | micro_atx |
| `motherboard_memory/2` | ddr5 |
| `motherboard_storage/4` | 6, [2242, 2260, 2280], [2242, 2260, 2280] |

### Memory kits

#### Corsair Vengeance DDR5 32GB (2x16GB), 6000 CL30, CMK32GX5M2B6000Z30

| Field | Stored value |
| --- | --- |
| ID | `corsair_vengeance_ddr5_32` |
| Manufacturer | corsair |
| `memory/4` | ddr5, 32, 6000 |
| `memory_timing_cl/2` | 30 |
| `memory_profile/2` | amd_expo_intel_xmp |

#### Corsair Vengeance DDR5 64GB (2x32GB), 6000 CL40, CMK64GX5M2D6000Z40

| Field | Stored value |
| --- | --- |
| ID | `corsair_vengeance_ddr5_64` |
| Manufacturer | corsair |
| `memory/4` | ddr5, 64, 6000 |
| `memory_timing_cl/2` | 40 |
| `memory_profile/2` | amd_expo_intel_xmp |

#### Corsair Dominator Titanium DDR5 32GB (2x16GB), 6000 CL30, CMP32GX5M2B6000Z30

| Field | Stored value |
| --- | --- |
| ID | `corsair_dominator_ddr5_32` |
| Manufacturer | corsair |
| `memory/4` | ddr5, 32, 6000 |
| `memory_timing_cl/2` | 30 |
| `memory_profile/2` | amd_expo_intel_xmp |

#### Crucial Pro DDR5 32GB (2x16GB), 5600 CL46, CP2K16G56C46U5

| Field | Stored value |
| --- | --- |
| ID | `crucial_pro_ddr5_32` |
| Manufacturer | crucial |
| `memory/4` | ddr5, 32, 5600 |
| `memory_timing_cl/2` | 46 |
| `memory_profile/2` | jedec |

#### Crucial Pro DDR5 64GB (2x32GB), 5600 CL46, CP2K32G56C46U5

| Field | Stored value |
| --- | --- |
| ID | `crucial_pro_ddr5_64` |
| Manufacturer | crucial |
| `memory/4` | ddr5, 64, 5600 |
| `memory_timing_cl/2` | 46 |
| `memory_profile/2` | jedec |

#### G.Skill Flare X5 DDR5 32GB (2x16GB), 6000 CL36, F5-6000J3648D16GX2-FX5

| Field | Stored value |
| --- | --- |
| ID | `gskill_flare_x5_ddr5_32` |
| Manufacturer | gskill |
| `memory/4` | ddr5, 32, 6000 |
| `memory_timing_cl/2` | 36 |
| `memory_profile/2` | amd_expo_intel_xmp |

#### G.Skill Trident Z5 DDR5 32GB (2x16GB), 6000 CL36, F5-6000J3636F16GX2-TZ5K

| Field | Stored value |
| --- | --- |
| ID | `gskill_trident_z5_ddr5_32` |
| Manufacturer | gskill |
| `memory/4` | ddr5, 32, 6000 |
| `memory_timing_cl/2` | 36 |
| `memory_profile/2` | amd_expo_intel_xmp |

#### Corsair Vengeance LPX DDR4 32GB (2x16GB), 3200 CL16, CMK32GX4M2E3200C16

| Field | Stored value |
| --- | --- |
| ID | `corsair_vengeance_ddr4_32` |
| Manufacturer | corsair |
| `memory/4` | ddr4, 32, 3200 |
| `memory_timing_cl/2` | 16 |
| `memory_profile/2` | intel_xmp_2 |

#### Crucial Pro DDR4 32GB (2x16GB), 3200 CL22, CP2K16G4DFRA32A

| Field | Stored value |
| --- | --- |
| ID | `crucial_pro_ddr4_32` |
| Manufacturer | crucial |
| `memory/4` | ddr4, 32, 3200 |
| `memory_timing_cl/2` | 22 |
| `memory_profile/2` | jedec |

#### G.Skill Ripjaws V DDR4 32GB (2x16GB), 3200 CL16, F4-3200C16D-32GVK

| Field | Stored value |
| --- | --- |
| ID | `gskill_ripjaws_v_ddr4_32` |
| Manufacturer | gskill |
| `memory/4` | ddr4, 32, 3200 |
| `memory_timing_cl/2` | 16 |
| `memory_profile/2` | intel_xmp_2 |

### Graphics cards

#### MSI GeForce RTX 4060 VENTUS 2X BLACK 8G

| Field | Stored value |
| --- | --- |
| ID | `msi_rtx_4060_ventus_2x` |
| Manufacturer | msi |
| `gpu_power_for_estimate/2` | 120 |
| `gpu_power_connector/2` | pcie_8pin |
| `gpu_dimensions_mm/4` | 199, 120, 41 |

#### MSI GeForce RTX 4070 SUPER 12G VENTUS 2X OC

| Field | Stored value |
| --- | --- |
| ID | `msi_rtx_4070_super_ventus` |
| Manufacturer | msi |
| `gpu_power_for_estimate/2` | 220 |
| `gpu_power_connector/2` | pcie_16pin |
| `gpu_dimensions_mm/4` | 242, 125, 43 |

#### MSI GeForce RTX 4070 Ti SUPER 16G VENTUS 2X OC

| Field | Stored value |
| --- | --- |
| ID | `msi_rtx_4070_ti_super` |
| Manufacturer | msi |
| `gpu_power_for_estimate/2` | 285 |
| `gpu_power_connector/2` | pcie_16pin |
| `gpu_dimensions_mm/4` | 242, 125, 51 |

#### MSI GeForce RTX 4080 SUPER 16G VENTUS 3X OC

| Field | Stored value |
| --- | --- |
| ID | `msi_rtx_4080_super` |
| Manufacturer | msi |
| `gpu_power_for_estimate/2` | 320 |
| `gpu_power_connector/2` | pcie_16pin |
| `gpu_dimensions_mm/4` | 322, 136, 62 |

#### MSI GeForce RTX 4090 SUPRIM X 24G

| Field | Stored value |
| --- | --- |
| ID | `msi_rtx_4090_suprim` |
| Manufacturer | msi |
| `gpu_power_for_estimate/2` | 480 |
| `gpu_power_connector/2` | pcie_16pin |
| `gpu_dimensions_mm/4` | 336, 142, 78 |

#### MSI GeForce RTX 5070 12G VENTUS 2X OC

| Field | Stored value |
| --- | --- |
| ID | `msi_rtx_5070_ventus` |
| Manufacturer | msi |
| `gpu_power_for_estimate/2` | 250 |
| `gpu_power_connector/2` | pcie_16pin |
| `gpu_dimensions_mm/4` | 236, 126, 50 |

#### MSI GeForce RTX 5080 16G VENTUS 3X OC

| Field | Stored value |
| --- | --- |
| ID | `msi_rtx_5080_ventus` |
| Manufacturer | msi |
| `gpu_power_for_estimate/2` | 360 |
| `gpu_power_connector/2` | pcie_16pin |
| `gpu_dimensions_mm/4` | 303, 121, 49 |

#### MSI Radeon RX 7600 MECH 2X CLASSIC 8G OC

| Field | Stored value |
| --- | --- |
| ID | `msi_rx_7600_mech` |
| Manufacturer | msi |
| `gpu_power_for_estimate/2` | 165 |
| `gpu_power_connector/2` | pcie_8pin |
| `gpu_dimensions_mm/4` | 235, 125, 47 |

#### Gigabyte Radeon RX 7800 XT GAMING OC 16G

| Field | Stored value |
| --- | --- |
| ID | `gigabyte_rx_7800xt_gaming` |
| Manufacturer | gigabyte |
| `gpu_power_for_estimate/2` | 263 |
| `gpu_dimensions_mm/4` | 302, 130, 56 |
| `gpu_power_connector_count/3` | pcie_8pin, 2 |

#### MSI Radeon RX 7900 XTX GAMING TRIO CLASSIC 24G

| Field | Stored value |
| --- | --- |
| ID | `msi_rx_7900xtx_gaming` |
| Manufacturer | msi |
| `gpu_power_for_estimate/2` | 355 |
| `gpu_dimensions_mm/4` | 325, 141, 56 |
| `gpu_power_connector_count/3` | pcie_8pin, 3 |

### Cases

#### MSI MAG FORGE 112R

| Field | Stored value |
| --- | --- |
| ID | `msi_mag_forge_112r` |
| Manufacturer | msi |
| `case_gpu_clearance_mm/2` | 330 |
| `case_cooler_clearance_mm/2` | 160 |
| `case_form_factor_support/2` | atx |
| `case_form_factor_support/2` | micro_atx |
| `case_form_factor_support/2` | mini_itx |
| `case_radiator_support_known/1` | Marker present |
| `case_radiator_support/3` | front, 120 |
| `case_radiator_support/3` | front, 140 |
| `case_radiator_support/3` | front, 240 |
| `case_radiator_support/3` | top, 120 |
| `case_radiator_support/3` | top, 240 |
| `case_radiator_support/3` | rear, 120 |

#### Corsair 4000D Airflow

| Field | Stored value |
| --- | --- |
| ID | `corsair_4000d_airflow` |
| Manufacturer | corsair |
| `case_gpu_clearance_mm/2` | 360 |
| `case_cooler_clearance_mm/2` | 170 |
| `case_form_factor_support/2` | atx |
| `case_form_factor_support/2` | micro_atx |
| `case_form_factor_support/2` | mini_itx |
| `case_radiator_support_known/1` | Marker present |
| `case_radiator_support/3` | front, 280 |
| `case_radiator_support/3` | front, 360 |
| `case_radiator_support/3` | top, 240 |
| `case_radiator_support/3` | top, 280 |
| `case_radiator_support/3` | rear, 120 |

#### Corsair 7000D Airflow

| Field | Stored value |
| --- | --- |
| ID | `corsair_7000d_airflow` |
| Manufacturer | corsair |
| `case_gpu_clearance_mm/2` | 450 |
| `case_cooler_clearance_mm/2` | 190 |
| `case_form_factor_support/2` | atx |
| `case_form_factor_support/2` | micro_atx |
| `case_form_factor_support/2` | mini_itx |
| `case_radiator_support_known/1` | Marker present |
| `case_radiator_support/3` | front, 420 |
| `case_radiator_support/3` | front, 480 |
| `case_radiator_support/3` | front, 120 |
| `case_radiator_support/3` | front, 240 |
| `case_radiator_support/3` | front, 360 |
| `case_radiator_support/3` | top, 360 |
| `case_radiator_support/3` | top, 420 |
| `case_radiator_support/3` | top, 120 |
| `case_radiator_support/3` | top, 240 |
| `case_radiator_support/3` | top, 280 |
| `case_radiator_support/3` | rear, 120 |
| `case_radiator_support/3` | rear, 140 |
| `case_radiator_support/3` | motherboard_tray, 420 |
| `case_radiator_support/3` | motherboard_tray, 480 |

#### NZXT H5 Flow

| Field | Stored value |
| --- | --- |
| ID | `nzxt_h5_flow` |
| Manufacturer | nzxt |
| `case_gpu_clearance_mm/2` | 410 |
| `case_cooler_clearance_mm/2` | 170 |
| `case_form_factor_support/2` | eatx |
| `case_form_factor_support/2` | atx |
| `case_form_factor_support/2` | micro_atx |
| `case_form_factor_support/2` | mini_itx |
| `case_radiator_support_known/1` | Marker present |
| `case_radiator_support/3` | top, 240 |
| `case_radiator_support/3` | top, 280 |
| `case_radiator_support/3` | front, 280 |
| `case_radiator_support/3` | front, 360 |

#### NZXT H7 Flow (2024)

| Field | Stored value |
| --- | --- |
| ID | `nzxt_h7_flow` |
| Manufacturer | nzxt |
| `case_gpu_clearance_mm/2` | 410 |
| `case_cooler_clearance_mm/2` | 185 |
| `case_form_factor_support/2` | eatx |
| `case_form_factor_support/2` | atx |
| `case_form_factor_support/2` | micro_atx |
| `case_form_factor_support/2` | mini_itx |
| `case_radiator_support_known/1` | Marker present |
| `case_radiator_support/3` | top, 240 |
| `case_radiator_support/3` | top, 280 |
| `case_radiator_support/3` | top, 360 |
| `case_radiator_support/3` | front, 240 |
| `case_radiator_support/3` | front, 360 |
| `case_radiator_support/3` | front, 420 |
| `case_radiator_support/3` | rear, 120 |
| `case_radiator_support/3` | rear, 140 |

#### Fractal Design Pop Air

| Field | Stored value |
| --- | --- |
| ID | `fractal_pop_air` |
| Manufacturer | fractal_design |
| `case_gpu_clearance_mm/2` | 405 |
| `case_cooler_clearance_mm/2` | 170 |
| `case_form_factor_support/2` | atx |
| `case_form_factor_support/2` | micro_atx |
| `case_form_factor_support/2` | mini_itx |
| `case_radiator_support_known/1` | Marker present |
| `case_radiator_support/3` | top, 120 |
| `case_radiator_support/3` | top, 240 |
| `case_radiator_support/3` | front, 120 |
| `case_radiator_support/3` | front, 240 |
| `case_radiator_support/3` | front, 280 |
| `case_radiator_support/3` | rear, 120 |

#### Fractal Design Meshify 2

| Field | Stored value |
| --- | --- |
| ID | `fractal_meshify_2` |
| Manufacturer | fractal_design |
| `case_gpu_clearance_mm/2` | 470 |
| `case_cooler_clearance_mm/2` | 185 |
| `case_form_factor_support/2` | eatx |
| `case_form_factor_support/2` | atx |
| `case_form_factor_support/2` | micro_atx |
| `case_form_factor_support/2` | mini_itx |
| `case_radiator_support_known/1` | Marker present |
| `case_radiator_support/3` | top, 120 |
| `case_radiator_support/3` | top, 140 |
| `case_radiator_support/3` | top, 240 |
| `case_radiator_support/3` | top, 280 |
| `case_radiator_support/3` | top, 360 |
| `case_radiator_support/3` | top, 420 |
| `case_radiator_support/3` | front, 120 |
| `case_radiator_support/3` | front, 140 |
| `case_radiator_support/3` | front, 240 |
| `case_radiator_support/3` | front, 280 |
| `case_radiator_support/3` | front, 360 |
| `case_radiator_support/3` | bottom, 120 |
| `case_radiator_support/3` | bottom, 140 |
| `case_radiator_support/3` | bottom, 240 |
| `case_radiator_support/3` | bottom, 280 |
| `case_radiator_support/3` | rear, 120 |

#### Lian Li LANCOOL 216

| Field | Stored value |
| --- | --- |
| ID | `lian_li_lancool_216` |
| Manufacturer | lian_li |
| `case_gpu_clearance_mm/2` | 392 |
| `case_cooler_clearance_mm/2` | 180.5 |
| `case_form_factor_support/2` | eatx |
| `case_form_factor_support/2` | atx |
| `case_form_factor_support/2` | micro_atx |
| `case_form_factor_support/2` | mini_itx |
| `case_radiator_support_known/1` | Marker present |
| `case_radiator_support/3` | front, 240 |
| `case_radiator_support/3` | front, 280 |
| `case_radiator_support/3` | front, 360 |
| `case_radiator_support/3` | top, 240 |
| `case_radiator_support/3` | top, 280 |
| `case_radiator_support/3` | top, 360 |
| `case_radiator_support/3` | bottom, 240 |

#### MSI MAG PANO 100R PZ

| Field | Stored value |
| --- | --- |
| ID | `msi_mag_pano_100r` |
| Manufacturer | msi |
| `case_gpu_clearance_mm/2` | 400 |
| `case_cooler_clearance_mm/2` | 166 |
| `case_form_factor_support/2` | atx |
| `case_form_factor_support/2` | micro_atx |
| `case_form_factor_support/2` | mini_itx |
| `case_radiator_support_known/1` | Marker present |
| `case_radiator_support/3` | top, 120 |
| `case_radiator_support/3` | top, 240 |
| `case_radiator_support/3` | top, 360 |
| `case_radiator_support/3` | rear, 120 |
| `case_radiator_support/3` | side, 120 |
| `case_radiator_support/3` | side, 240 |
| `case_radiator_support/3` | side, 360 |
| `case_radiator_support/3` | bottom, 120 |
| `case_radiator_support/3` | bottom, 240 |
| `case_radiator_support/3` | bottom, 360 |

### Power supplies

#### Seasonic FOCUS GX-750

| Field | Stored value |
| --- | --- |
| ID | `seasonic_focus_gx_750` |
| Manufacturer | seasonic |
| `psu_wattage/2` | 750 |
| `psu_form_factor/2` | atx |
| `psu_length_mm/2` | 140 |

#### Seasonic FOCUS GX-850

| Field | Stored value |
| --- | --- |
| ID | `seasonic_focus_gx_850` |
| Manufacturer | seasonic |
| `psu_wattage/2` | 850 |
| `psu_form_factor/2` | atx |
| `psu_length_mm/2` | 140 |

#### Seasonic FOCUS GX-1000

| Field | Stored value |
| --- | --- |
| ID | `seasonic_focus_gx_1000` |
| Manufacturer | seasonic |
| `psu_wattage/2` | 1000 |
| `psu_form_factor/2` | atx |
| `psu_length_mm/2` | 140 |

#### Seasonic FOCUS GX-550

| Field | Stored value |
| --- | --- |
| ID | `seasonic_focus_gx_550` |
| Manufacturer | seasonic |
| `psu_wattage/2` | 550 |
| `psu_form_factor/2` | atx |
| `psu_length_mm/2` | 140 |

#### Seasonic FOCUS GX-650

| Field | Stored value |
| --- | --- |
| ID | `seasonic_focus_gx_650` |
| Manufacturer | seasonic |
| `psu_wattage/2` | 650 |
| `psu_form_factor/2` | atx |
| `psu_length_mm/2` | 140 |

#### Corsair RM750e

| Field | Stored value |
| --- | --- |
| ID | `corsair_rm750e` |
| Manufacturer | corsair |
| `psu_wattage/2` | 750 |
| `psu_form_factor/2` | atx |
| `psu_length_mm/2` | 140 |

#### Corsair RM850x

| Field | Stored value |
| --- | --- |
| ID | `corsair_rm850x` |
| Manufacturer | corsair |
| `psu_wattage/2` | 850 |
| `psu_form_factor/2` | atx |
| `psu_length_mm/2` | 160 |

#### Corsair RM1000x

| Field | Stored value |
| --- | --- |
| ID | `corsair_rm1000x` |
| Manufacturer | corsair |
| `psu_wattage/2` | 1000 |
| `psu_form_factor/2` | atx |
| `psu_length_mm/2` | 180 |

#### be quiet! Pure Power 12 M 750W

| Field | Stored value |
| --- | --- |
| ID | `be_quiet_pure_power_12m_750` |
| Manufacturer | be_quiet |
| `psu_wattage/2` | 750 |
| `psu_form_factor/2` | atx |
| `psu_length_mm/2` | 160 |

#### MSI MPG A850G PCIE5

| Field | Stored value |
| --- | --- |
| ID | `msi_mpg_a850g_pcie5` |
| Manufacturer | msi |
| `psu_wattage/2` | 850 |
| `psu_form_factor/2` | atx |
| `psu_length_mm/2` | 150 |

#### MSI MPG A1000G PCIE5

| Field | Stored value |
| --- | --- |
| ID | `msi_mpg_a1000g_pcie5` |
| Manufacturer | msi |
| `psu_wattage/2` | 1000 |
| `psu_form_factor/2` | atx |
| `psu_length_mm/2` | 150 |

#### Corsair SF750 750W SFX

| Field | Stored value |
| --- | --- |
| ID | `corsair_sf750_sfx` |
| Manufacturer | corsair |
| `psu_wattage/2` | 750 |
| `psu_form_factor/2` | sfx |
| `psu_length_mm/2` | 100 |

#### Cooler Master V SFX Gold 850 ATX 3.1

| Field | Stored value |
| --- | --- |
| ID | `coolermaster_v_sfx_gold_850` |
| Manufacturer | cooler_master |
| `psu_wattage/2` | 850 |
| `psu_form_factor/2` | sfx |
| `psu_length_mm/2` | 100 |

### CPU coolers

#### Noctua NH-D15

| Field | Stored value |
| --- | --- |
| ID | `noctua_nh_d15` |
| Manufacturer | noctua |
| `cooler_height_mm/2` | 168 |
| `cooler_type/2` | air |
| `cooler_socket_support/2` | am5 |
| `cooler_socket_support/2` | am4 |
| `cooler_socket_support/2` | lga1700 |

#### Noctua NH-U12A

| Field | Stored value |
| --- | --- |
| ID | `noctua_nh_u12a` |
| Manufacturer | noctua |
| `cooler_height_mm/2` | 158 |
| `cooler_type/2` | air |
| `cooler_socket_support/2` | am5 |
| `cooler_socket_support/2` | am4 |
| `cooler_socket_support/2` | lga1700 |

#### Noctua NH-U12S

| Field | Stored value |
| --- | --- |
| ID | `noctua_nh_u12s` |
| Manufacturer | noctua |
| `cooler_height_mm/2` | 158 |
| `cooler_type/2` | air |
| `cooler_socket_support/2` | am5 |
| `cooler_socket_support/2` | am4 |
| `cooler_socket_support/2` | lga1700 |

#### Thermalright Peerless Assassin 120 SE

| Field | Stored value |
| --- | --- |
| ID | `thermalright_peerless_assassin_120_se` |
| Manufacturer | thermalright |
| `cooler_height_mm/2` | 155 |
| `cooler_type/2` | air |
| `cooler_socket_support/2` | am5 |
| `cooler_socket_support/2` | am4 |
| `cooler_socket_support/2` | lga1700 |

#### Thermalright Phantom Spirit 120 SE

| Field | Stored value |
| --- | --- |
| ID | `thermalright_phantom_spirit_120_se` |
| Manufacturer | thermalright |
| `cooler_height_mm/2` | 154 |
| `cooler_type/2` | air |
| `cooler_socket_support/2` | am5 |
| `cooler_socket_support/2` | am4 |
| `cooler_socket_support/2` | lga1700 |

#### DeepCool AK620

| Field | Stored value |
| --- | --- |
| ID | `deepcool_ak620` |
| Manufacturer | deepcool |
| `cooler_height_mm/2` | 160 |
| `cooler_type/2` | air |
| `cooler_socket_support/2` | am5 |
| `cooler_socket_support/2` | am4 |
| `cooler_socket_support/2` | lga1700 |

#### be quiet! Dark Rock Pro 5

| Field | Stored value |
| --- | --- |
| ID | `be_quiet_dark_rock_pro_5` |
| Manufacturer | be_quiet |
| `cooler_height_mm/2` | 168 |
| `cooler_type/2` | air |
| `cooler_socket_support/2` | am5 |
| `cooler_socket_support/2` | am4 |
| `cooler_socket_support/2` | lga1700 |

#### ARCTIC Liquid Freezer III 240

| Field | Stored value |
| --- | --- |
| ID | `arctic_liquid_freezer_iii_240` |
| Manufacturer | arctic |
| `cooler_type/2` | liquid |
| `cooler_socket_support/2` | am5 |
| `cooler_socket_support/2` | am4 |
| `cooler_socket_support/2` | lga1700 |
| `cooler_radiator_size_mm/2` | 240 |
| `cooler_radiator_dimensions_mm/4` | 277, 120, 38 |

#### Corsair iCUE H100i Elite Capellix XT

| Field | Stored value |
| --- | --- |
| ID | `corsair_h100i_elite_capellix_xt` |
| Manufacturer | corsair |
| `cooler_type/2` | liquid |
| `cooler_socket_support/2` | am5 |
| `cooler_socket_support/2` | am4 |
| `cooler_socket_support/2` | lga1700 |
| `cooler_radiator_size_mm/2` | 240 |
| `cooler_radiator_dimensions_mm/4` | 277, 120, 27 |

#### MSI MAG CORELIQUID 360R V2

| Field | Stored value |
| --- | --- |
| ID | `msi_mag_coreliquid_360r_v2` |
| Manufacturer | msi |
| `cooler_type/2` | liquid |
| `cooler_socket_support/2` | am5 |
| `cooler_socket_support/2` | am4 |
| `cooler_socket_support/2` | lga1700 |
| `cooler_radiator_size_mm/2` | 360 |
| `cooler_radiator_dimensions_mm/4` | 394, 120, 27 |

### Storage drives

#### Samsung 9100 PRO 2 TB (MZ-VAP2T0B)

| Field | Stored value |
| --- | --- |
| ID | `samsung_9100_pro_2tb` |
| Manufacturer | samsung |
| `storage_drive/4` | 2000, m2(2280), nvme(5, 4) |

#### Samsung 990 PRO 2 TB (MZ-V9P2T0B)

| Field | Stored value |
| --- | --- |
| ID | `samsung_990_pro_2tb` |
| Manufacturer | samsung |
| `storage_drive/4` | 2000, m2(2280), nvme(4, 4) |

#### Samsung 970 EVO Plus 1 TB (MZ-V7S1T0BW)

| Field | Stored value |
| --- | --- |
| ID | `samsung_970_evo_plus_1tb` |
| Manufacturer | samsung |
| `storage_drive/4` | 1000, m2(2280), nvme(3, 4) |

#### WD_BLACK SN850X 2 TB (WDS200T2X0E)

| Field | Stored value |
| --- | --- |
| ID | `wd_black_sn850x_2tb` |
| Manufacturer | western_digital |
| `storage_drive/4` | 2000, m2(2280), nvme(4, 4) |

#### Kingston NV3 1 TB (SNV3S/1000G)

| Field | Stored value |
| --- | --- |
| ID | `kingston_nv3_1tb` |
| Manufacturer | kingston |
| `storage_drive/4` | 1000, m2(2280), nvme(4, 4) |

#### WD Blue SA510 M.2 1 TB (WDS100T3B0B)

| Field | Stored value |
| --- | --- |
| ID | `wd_blue_sa510_m2_1tb` |
| Manufacturer | western_digital |
| `storage_drive/4` | 1000, m2(2280), sata |

#### Samsung 870 EVO 1 TB (MZ-77E1T0B)

| Field | Stored value |
| --- | --- |
| ID | `samsung_870_evo_1tb` |
| Manufacturer | samsung |
| `storage_drive/4` | 1000, inch_2_5, sata |

#### Samsung 870 QVO 2 TB (MZ-77Q2T0B)

| Field | Stored value |
| --- | --- |
| ID | `samsung_870_qvo_2tb` |
| Manufacturer | samsung |
| `storage_drive/4` | 2000, inch_2_5, sata |

#### Crucial BX500 1 TB (CT1000BX500SSD1)

| Field | Stored value |
| --- | --- |
| ID | `crucial_bx500_1tb` |
| Manufacturer | crucial |
| `storage_drive/4` | 1000, inch_2_5, sata |

#### Seagate BarraCuda 2 TB (ST2000DM008)

| Field | Stored value |
| --- | --- |
| ID | `seagate_barracuda_2tb` |
| Manufacturer | seagate |
| `storage_drive/4` | 2000, inch_3_5, sata |

## 11. Complete pricing snapshot

All amounts below are in USD major units for readability; the Prolog facts store cents. The URLs and dates are reproduced from the saved file. Historical sale and market-estimate amounts do not establish a current buyable offer.

### Retail observations

| ID | USD | Retailer | Observed | Source |
| --- | --- | --- | --- | --- |
| `ryzen_5_7600` | $169.99 | micro_center_us | 2026-11-25 | [Saved source](https://www.microcenter.com/product/674517/amd-ryzen-5-7600-raphael-am5-38ghz-6-core-boxed-processor-wraith-stealth-cooler-included?rd=1) |
| `ryzen_5_7600` | $278.56 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100006519+100&d=CPU%3A+AMD+Ryzen+5+7600) |
| `msi_rtx_5070_ventus` | $899.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/msi-rtx-5070-12g-ventus-2x-oc-geforce-rtx-5070-12gb-graphics-card-double-fans/p/N82E16814137943) |
| `corsair_vengeance_ddr5_32` | $599.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?d=corsair+vengeance+ddr5+32gb+6000+cl30) |
| `corsair_vengeance_ddr5_32` | $644.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100006650+100&d=corsair+vengeance+ddr5+32gb+6000+cl30) |
| `corsair_rm750e` | $89.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/corsair-rmx-series-atx-3-1-compatible-750-w-cybenetics-gold-power-supply-black-rm750e/p/N82E16817139339?Item=N82E16817139339) |
| `samsung_9100_pro_2tb` | $399.99 | micro_center_us | 2026-11-25 | [Saved source](https://www.microcenter.com/search/search_results.aspx?fq=brand%3ASamsung&osfs=false&osfs=true&storeid=175) |
| `samsung_9100_pro_2tb` | $399.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/samsung-2tb-9100-pro-nvme-2-0/p/N82E16820147903?Item=N82E16820147903) |
| `samsung_9100_pro_2tb` | $399.99 | best_buy_us | 2026-11-25 | [Saved source](https://www.bestbuy.com/product/samsung-9100-pro-2tb-internal-ssd-pcie-gen-5x4-nvme-speeds-up-to-14700-mb-s/6618928) |
| `kingston_nv3_1tb` | $139.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100006519+100&d=Kingston+NV3+1+TB+M.2-2280+PCIe+4.0+X4+NVME+Solid+State+Drive) |
| `ryzen_5_5600` | $144.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100006519&d=Ryzen) |
| `amd_ryzen_5_9600x` | $199.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100006519&d=Ryzen) |
| `amd_ryzen_9_9900x` | $379.00 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100007671+50001028+601350562+601350561+8000) |
| `amd_ryzen_9_9950x` | $549.00 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100007671+50001028+601350562+601350561+8000) |
| `amd_ryzen_7_7800x3d` | $345.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100007671+120002&d=Ryzen) |
| `amd_ryzen_7_5800x3d` | $349.00 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=601301402+100007671+601350562+601350561&d=AMD+Ryzen) |
| `amd_ryzen_5_5600x` | $159.00 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100007671+50001028+4131+601294614) |
| `amd_ryzen_5_7600x` | $169.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100+100007671&d=7000+series+amd+cpus&isdeptsrh=1) |
| `amd_ryzen_7_7700` | $199.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100+100007671&d=7000+series+amd+cpus&isdeptsrh=1) |
| `amd_ryzen_9_7950x` | $349.77 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100+100007671&d=7000+series+amd+cpus&isdeptsrh=1) |
| `intel_core_i9_14900k` | $459.00 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100+100007671&d=intel+cpus&isdeptsrh=1) |
| `intel_core_i7_12700k` | $297.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100+100007671&d=intel+cpus&isdeptsrh=1) |
| `intel_core_i3_12100` | $145.83 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100+100007671&d=lga+1700+processor&isdeptsrh=1) |
| `intel_core_i5_12600k` | $247.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100+100007671&d=lga+1700+processor&isdeptsrh=1) |
| `intel_core_i5_14600k` | $248.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?cm_sp=KeywordRelated-_-INFOCARD-_-i5-14600+intel-_-i5-14600&d=i5-14600) |
| `intel_core_i5_14600kf` | $232.08 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?cm_sp=KeywordRelated-_-INFOCARD-_-i5-14600+intel-_-i5-14600&d=i5-14600) |
| `intel_core_i7_14700k` | $390.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100007671+601295136&msockid=055c8f5c28b065223c13991129b96483) |
| `intel_core_i7_14700kf` | $359.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100007671+601295136&msockid=055c8f5c28b065223c13991129b96483) |
| `intel_core_i9_14900kf` | $469.99 | newegg_us | 2026-11-26 | [Saved source](https://www.newegg.com/intel-core-i9-14th-gen-core-i9-14900kf-raptor-lake-lga-1700-desktop-cpu-processor/p/N82E16819118464?item=N82E16819118464&source=region) |
| `intel_core_i5_13600k` | $268.09 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?d=i5-13600k+intel&page=1) |
| `intel_core_i7_13700k` | $446.97 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?d=%28Intel+Core+i7-13700K+-+Core+i7+13th+Gen+Raptor+Lake+16-Core+LGA+1700+125W+Intel+UHD+Graphics+770+Desktop+CPU+Processor+-+BX8071513700K&page=1) |
| `intel_core_i3_14100` | $149.14 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100007671+50001157+601295137) |
| `msi_b850_gaming_plus` | $168.99 | micro_center_us | 2026-11-25 | [Saved source](https://www.microcenter.com/search/search_results.aspx?fq=category%3AMotherboards%7C122%2Cbrand%3AAMD+OR+EKWB+OR+MSI&storeid=175) |
| `msi_b650_tomahawk` | $169.99 | micro_center_us | 2026-11-25 | [Saved source](https://www.microcenter.com/search/search_results.aspx?fq=category%3AMotherboards%7C122%2Cbrand%3AMSI&showfullsite=false&storeid=151) |
| `msi_b550m_pro_vdh_wifi` | $89.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/msi-b550m-pro-vdh-wifi-micro-atx-amd-motherboard-amd-b550-am4/p/N82E16813144331) |
| `msi_z790_gaming_plus` | $207.86 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?cm_sp=KeywordRelated-_-INFOCARD-_-msi+z490-_-msi+z790&d=msi+z790) |
| `msi_pro_b650s_wifi` | $143.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?d=MSI+PRO+B650-S+WIFI+ATX+AM5+Motherboard) |
| `msi_mag_x870_tomahawk` | $219.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/msi-mag-x870-tomahawk-wifi-atx-motherboard-amd-x870-am5/p/N82E16813144667?Item=N82E16813144667) |
| `msi_x870e_carbon` | $389.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/msi-mpg-x870e-carbon-wifi-atx-motherboard-amd-x870e-am5/p/N82E16813144666?Item=N82E16813144666) |
| `msi_z790_tomahawk_wifi_ddr4` | $288.97 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?cm_sp=KeywordRelated-_-INFOCARD-_-msi+z490-_-msi+z790&d=msi+z790) |
| `msi_z790_pro_p` | $198.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?cm_sp=KeywordRelated-_-INFOCARD-_-msi+z490-_-msi+z790&d=msi+z790) |
| `samsung_990_pro_2tb` | $389.99 | best_buy_us | 2026-11-25 | [Saved source](https://www.bestbuy.com/site/searchpage.jsp?id=pcat17071&st=samsung+990+pro+ssd+2tb) |
| `samsung_970_evo_plus_1tb` | $333.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100011693+50001077+600038497+600038493) |
| `samsung_870_evo_1tb` | $349.99 | best_buy_us | 2026-11-25 | [Saved source](https://www.bestbuy.com/site/hard-drives/internal-solid-state-drives/pcmcat1538498095184.c) |
| `corsair_vengeance_ddr5_64` | $1,029.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=120001&d=6000+ddr5+32+gb) |
| `gskill_flare_x5_ddr5_32` | $539.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=120001&d=6000+ddr5+32+gb) |
| `nzxt_h5_flow` | $94.99 | best_buy_us | 2026-11-25 | [Saved source](https://www.bestbuy.com/site/searchpage.jsp?browsedCategory=abcat0507006&cp=30&id=pcat17071&st=categoryid%24abcat0507006) |
| `nzxt_h7_flow` | $69.99 | best_buy_us | 2026-11-25 | [Saved source](https://www.bestbuy.com/site/searchpage.jsp?browsedCategory=abcat0507006&cp=30&id=pcat17071&st=categoryid%24abcat0507006) |
| `fractal_pop_air` | $110.81 | best_buy_us | 2026-11-25 | [Saved source](https://www.bestbuy.com/site/searchpage.jsp?browsedCategory=abcat0507006&cp=30&id=pcat17071&st=categoryid%24abcat0507006) |
| `lian_li_lancool_216` | $99.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100007583+4131+50001315+50001459+50001333+50001375+50001312+50002120+50060115+50001379+601438890+600545969+600546033) |
| `thermalright_peerless_assassin_120_se` | $47.90 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100168389&d=cpu+cooler&isdeptsrh=1&page=1) |
| `be_quiet_dark_rock_pro_5` | $79.90 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100168389&d=cpu+cooler&isdeptsrh=1&page=1) |
| `noctua_nh_u12a` | $119.95 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100006648+100&d=CPU+COOLER) |
| `wd_black_sn850x_2tb` | $379.00 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/western-digital-2tb-black-sn850x-nvme/p/20-250-247?Item=20-250-247) |
| `crucial_bx500_1tb` | $195.00 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100011693&d=crucial+bx500+1tb&isdeptsrh=1) |
| `seagate_barracuda_2tb` | $149.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/seagate-barracuda-st2000dm008-2tb-for-daily-computing-7200-rpm/p/N82E16822184773?Item=N82E16822184773) |
| `gigabyte_rx_7800xt_gaming` | $757.36 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100&d=gigabyte+radeon+rx+7800+xt+gaming+oc&page=1) |
| `msi_mag_forge_112r` | $79.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/msi-atx-mid-tower-mag-series-abs-plastic-spcc-steel-tempered-glass-computer-case-black-mag-forge-112r/p/N82E16811320053?Item=9SIC85KM769543) |
| `wd_blue_sa510_m2_1tb` | $178.00 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100&d=WD+Blue+SA510+1TB) |
| `corsair_4000d_airflow` | $104.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?d=corsair+4000d+airflow+mid-tower) |
| `corsair_7000d_airflow` | $269.99 | best_buy_us | 2026-11-25 | [Saved source](https://www.bestbuy.com/site/searchpage.jsp?browsedCategory=pcmcat1611176080563&id=pcat17071&qp=features_facet%3DFeatures~No+Assembly+Required&st=pcmcat1611176080563_categoryid%24abcat0507006) |
| `corsair_rm850x` | $146.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/corsair-rmx-series-atx-3-1-compatible-850-w-cybenetics-gold-power-supply-black-rm850x/p/N82E16817139333?item=N82E16817139333) |
| `msi_mpg_a850g_pcie5` | $89.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/msi-atx-atx-3-0-compatible-850-w-80-plus-gold-certified-power-supply-black-mpg-a850g-pcie5/p/N82E16817701017?Item=N82E16817701017) |
| `noctua_nh_d15` | $109.95 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/noctua-nh-d15/p/N82E16835608045?Description=noctura&cm_re=noctura-_-35-608-045-_-Product) |
| `arctic_liquid_freezer_iii_240` | $179.27 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100161348&d=arctic+240&isdeptsrh=1) |
| `corsair_dominator_ddr5_32` | $694.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100+100007611&d=Corsair+Dominator+Titanium+32GB+%282x16%29+DDR5-6000&isdeptsrh=1) |
| `msi_b660m_mortar` | $170.91 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100007627&d=MSI+MAG+B660M&isdeptsrh=1&page=1) |
| `msi_b760_gaming_plus` | $250.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/3C6-008M-003N2) |
| `crucial_pro_ddr5_32` | $559.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100&d=Crucial+Pro+DDR5+RAM+32GB+Kit) |
| `crucial_pro_ddr5_64` | $1,198.50 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?N=100&d=Crucial+Pro+DDR5+64GB+Kit) |
| `gskill_trident_z5_ddr5_32` | $559.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/g-skill-trident-z5-rgb-series-32gb-ddr5-6000-cas-latency-cl36-desktop-memory-black/p/N82E16820374351?Item=N82E16820374351) |
| `corsair_vengeance_ddr4_32` | $249.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?d=Corsair+Vengeance+LPX+DDR4+32GB+3200) |
| `crucial_pro_ddr4_32` | $265.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?d=Crucial+Pro+DDR4+32GB+3200) |
| `gskill_ripjaws_v_ddr4_32` | $229.99 | newegg_us | 2026-11-25 | [Saved source](https://www.newegg.com/p/pl?d=G.Skill+Ripjaws+V+DDR4+32GB+3200) |
| `msi_mag_pano_100r` | $99.99 | amazon_us | 2026-11-25 | [Saved source](https://pccase.live/cases/msi-mag-pano-100r-pz-project-zero-mid-tower) |

### Completed sales

| ID | USD | Currency | Date | Condition | Source |
| --- | --- | --- | --- | --- | --- |
| `samsung_870_qvo_2tb` | $160.00 | usd | 2026-09-08 | used | [Saved source](https://www.ebay.com/itm/188882499031) |
| `ryzen_5_5600` | $113.00 | usd | 2026-09-24 | used | [Saved source](https://www.ebay.com/itm/128084730774) |
| `ryzen_5_5600` | $105.00 | usd | 2026-09-22 | new | [Saved source](https://www.ebay.com/itm/287602634600) |
| `amd_ryzen_7_9700x` | $229.00 | usd | 2026-09-25 | used | [Saved source](https://www.ebay.com/itm/377520838119) |
| `amd_ryzen_7_9700x` | $259.99 | usd | 2026-09-22 | open_box | [Saved source](https://www.ebay.com/itm/227533078360) |
| `amd_ryzen_7_9700x` | $225.00 | usd | 2026-10-03 | used | [Saved source](https://www.ebay.com/itm/206595871485) |
| `amd_ryzen_3_4100` | $39.99 | usd | 2026-09-17 | used | [Saved source](https://www.ebay.com/itm/326869888014) |
| `msi_b550_tomahawk` | $99.99 | usd | 2026-10-08 | used | [Saved source](https://www.ebay.com/itm/920015272993) |
| `msi_b550_tomahawk` | $115.00 | usd | 2026-09-23 | new | [Saved source](https://www.ebay.com/itm/257735335740) |
| `msi_pro_b760m_a_wifi_ddr4` | $118.00 | usd | 2026-09-20 | open_box | [Saved source](https://www.ebay.com/itm/800682803215) |
| `msi_rtx_4060_ventus_2x` | $328.00 | usd | 2026-09-23 | used | [Saved source](https://www.ebay.com/itm/327366898922) |
| `msi_rtx_5080_ventus` | $1,498.00 | usd | 2026-10-15 | used | [Saved source](https://www.ebay.com/itm/366713342123) |
| `fractal_meshify_2` | $70.00 | usd | 2026-07-21 | used | [Saved source](https://www.ebay.ie/itm/257621402858) |
| `seasonic_focus_gx_750` | $64.79 | usd | 2026-09-24 | used | [Saved source](https://www.ebay.com/itm/800677231886) |
| `seasonic_focus_gx_850` | $74.99 | usd | 2026-10-02 | open_box | [Saved source](https://www.ebay.com/itm/318844479761) |
| `seasonic_focus_gx_1000` | $80.00 | usd | 2026-09-29 | used | [Saved source](https://www.ebay.com/itm/366690926105) |
| `seasonic_focus_gx_550` | $49.99 | usd | 2026-09-27 | used | [Saved source](https://www.ebay.com/itm/318844424556) |
| `seasonic_focus_gx_650` | $44.99 | usd | 2026-11-04 | used | [Saved source](https://www.ebay.com/itm/227587244875) |
| `corsair_rm1000x` | $99.95 | usd | 2026-09-24 | refurbished | [Saved source](https://www.ebay.com/itm/117055596432) |
| `msi_mpg_a1000g_pcie5` | $59.99 | usd | 2026-11-18 | used | [Saved source](https://www.ebay.com/itm/377628870169) |
| `coolermaster_v_sfx_gold_850` | $95.00 | usd | 2026-09-27 | open_box | [Saved source](https://www.ebay.com/itm/278412716223) |
| `deepcool_ak620` | $47.50 | usd | 2026-09-07 | new | [Saved source](https://www.ebay.com/itm/358692522821) |
| `corsair_h100i_elite_capellix_xt` | $34.99 | usd | 2026-09-10 | used | [Saved source](https://www.ebay.com/itm/336763659351) |
| `msi_mag_coreliquid_360r_v2` | $99.00 | usd | 2026-10-17 | open_box | [Saved source](https://www.ebay.com/itm/206147029357) |
| `amd_ryzen_3_3100` | $32.50 | usd | 2026-06-25 | used | [Saved source](https://www.ebay.com/itm/206369015332) |
| `be_quiet_pure_power_12m_750` | $72.95 | usd | 2026-08-21 | used | [Saved source](https://www.ebay.com/itm/257392819862) |
| `corsair_sf750_sfx` | $89.00 | usd | 2026-09-21 | used | [Saved source](https://www.ebay.com/itm/307184748420) |
| `noctua_nh_u12s` | $40.00 | usd | 2026-06-02 | used | [Saved source](https://www.ebay.com/itm/206114017220) |
| `msi_rtx_4090_suprim` | $1,850.00 | usd | 2025-09-30 | used | [Saved source](https://www.reddit.com/r/hardwareswap/comments/1nuet4l/usatx_h_msi_rtx_4090_suprim_x_24g_warranty_until/) |
| `msi_rx_7600_mech` | $220.00 | usd | 2024-03-13 | used | [Saved source](https://www.reddit.com/r/hardwareswap/comments/1bdj6s4/usacah_rtx_4090_7800_xt_4070_6800_xt_4060_ti_16gb/) |

### Sold market estimates

| ID | USD | Currency | As of | Condition | Samples | Source |
| --- | --- | --- | --- | --- | --- | --- |
| `msi_rtx_4070_super_ventus` | $713.00 | usd | 2026-11-25 | used | 51 | [Saved source](https://gpusold.com/gpu/rtx-4070-super) |
| `msi_rtx_4070_ti_super` | $1,000.00 | usd | 2026-11-25 | used | 55 | [Saved source](https://gpusold.com/gpu/rtx-4070-ti-super) |
| `msi_rtx_4080_super` | $1,312.00 | usd | 2026-11-25 | used | 27 | [Saved source](https://gpusold.com/gpu/rtx-4080-super) |
| `msi_rx_7900xtx_gaming` | $1,216.00 | usd | 2026-11-25 | used | 63 | [Saved source](https://gpusold.com/best/used-gpu-under-1500) |

## 12. Complete derived predicate reference

The following reference preserves every rule clause in source order within each predicate, including wrappers, fallback clauses, cuts, and tie-breaking logic. Sections 3–7 explain their behavior. In the source annotation `full_build_check(+Build, -Verdict, -Checks)`, plus means a supplied input and minus means a returned output; those are documentation conventions rather than executable operators here.

### board_platform/3

```prolog
board_platform(Board, Socket, MemoryType) :-
    motherboard_socket(Board, Socket), motherboard_memory(Board, MemoryType).
```

### platform_boards_for_cpu/2

```prolog
platform_boards_for_cpu(Cpu, Board) :-
    cpu_socket(Cpu, Socket), board_platform(Board, Socket, _).
```

### latest_component_sold_price/6

```prolog
latest_component_sold_price(Id, Amount, Currency, Date, Condition, URL) :-
    setof(SoldDate-sale(SoldAmount, SoldCurrency, SoldCondition, SoldURL),
          component_sold_price(Id, SoldAmount, SoldCurrency, SoldDate, SoldCondition, SoldURL),
          Sales),
    last(Sales, Date-sale(Amount, Currency, Condition, URL)).
```

### component_budget_estimate/7

```prolog
component_budget_estimate(Id, Amount, usd, current_retail, Date, available, URL) :-
    cheapest_component_price(Id, Amount, _, Date, URL).
component_budget_estimate(Id, Amount, Currency, ebay_sold_market, Date, Condition, URL) :-
    setof(AsOf-Count-estimate(Value, Unit, ItemCondition, Source),
          component_sold_market_estimate(Id, Value, Unit, AsOf, ItemCondition, Count, Source),
          Estimates),
    \+ component_price(Id, _, _, _, _),
    last(Estimates, Date-_-estimate(Amount, Currency, Condition, URL)).
component_budget_estimate(Id, Amount, Currency, ebay_sold, Date, Condition, URL) :-
    latest_component_sold_price(Id, Amount, Currency, Date, Condition, URL),
    \+ component_price(Id, _, _, _, _),
    \+ component_sold_market_estimate(Id, _, _, _, _, _, _).
```

### cheapest_component_price/5

```prolog
cheapest_component_price(Id, Cents, Retailer, Date, URL) :-
    setof(Amount, Store^Observed^Link^component_price(Id, Amount, Store, Observed, Link),
          [Lowest|_]),
    setof(OfferDate-OfferRetailer-OfferURL,
          component_price(Id, Lowest, OfferRetailer, OfferDate, OfferURL),
          Offers),
    last(Offers, Date-Retailer-URL),
    Cents = Lowest.
```

### component_price_status/2

```prolog
component_price_status(Id, Status) :-
    component(Id, _, _, _),
    (   component_price(Id, _, _, _, _)
    ->  SelectedStatus = priced
    ;   component_budget_estimate(Id, _, _, _, _, _, _)
    ->  SelectedStatus = sold_estimate
    ;   SelectedStatus = unverified
    ),
    Status = SelectedStatus.
```

### memory_board_check/3

```prolog
memory_board_check(MemoryId, Board, Result) :-
    (   atom(MemoryId), memory(MemoryId, Type, _, _)
    ->  memory_board_check(Type, _, Board, Result)
    ;   Result = unknown
    ).
```

### estimated_system_power/4

```prolog
estimated_system_power(Cpu, Gpu, EstimatedDrawW, RecommendedW) :-
    cpu_power_for_estimate(Cpu, CpuW),
    gpu_power_for_estimate(Gpu, GpuW),
    other_system_power_allowance_w(OtherW),
    psu_headroom_factor(Factor),
    EstimatedDrawW is CpuW + GpuW + OtherW,
    RecommendedW is ceiling(EstimatedDrawW * Factor).
```

### psu_wattage_check/4

```prolog
psu_wattage_check(Cpu, Gpu, Psu, sufficient(RequiredW)) :-
    estimated_system_power(Cpu, Gpu, _, RequiredW),
    psu_wattage(Psu, RatedW), RatedW >= RequiredW, !.
psu_wattage_check(Cpu, Gpu, Psu, insufficient(RequiredW)) :-
    estimated_system_power(Cpu, Gpu, _, RequiredW),
    psu_wattage(Psu, RatedW), RatedW < RequiredW, !.
psu_wattage_check(_, _, _, needs_verification).
```

### recommended_psu/4

```prolog
recommended_psu(Cpu, Gpu, Psu, RequiredW) :-
    estimated_system_power(Cpu, Gpu, _, RequiredW),
    psu_wattage(Psu, RatedW), RatedW >= RequiredW.
```

### lowest_recommended_psu/4

```prolog
lowest_recommended_psu(Cpu, Gpu, Psu, RequiredW) :-
    estimated_system_power(Cpu, Gpu, _, RequiredW),
    setof(RatedW-Candidate,
          (psu_wattage(Candidate, RatedW), RatedW >= RequiredW),
          [_-Psu|_]).
```

### cpu_board_check/3

```prolog
cpu_board_check(Cpu, Board, compatible) :-
    cpu_socket(Cpu, Socket), motherboard_socket(Board, Socket), !.
cpu_board_check(Cpu, Board, incompatible) :-
    cpu_socket(Cpu, CpuSocket), motherboard_socket(Board, BoardSocket),
    CpuSocket \= BoardSocket, !.
cpu_board_check(_, _, unknown).
```

### memory_board_check/4

```prolog
memory_board_check(MemoryType, _, Board, compatible) :-
    motherboard_memory(Board, MemoryType), !.
memory_board_check(MemoryType, _, Board, incompatible) :-
    motherboard_memory(Board, Supported), MemoryType \= Supported, !.
memory_board_check(_, _, _, unknown).
```

### board_case_check/3

```prolog
board_case_check(Board, Case, compatible) :-
    motherboard_form_factor(Board, Form), case_form_factor_support(Case, Form), !.
board_case_check(Board, Case, incompatible) :-
    motherboard_form_factor(Board, Form),
    case_form_factor_support(Case, _),
    \+ case_form_factor_support(Case, Form), !.
board_case_check(_, _, unknown).
```

### gpu_case_check/3

```prolog
gpu_case_check(GpuLengthMm, Case, compatible) :-
    number(GpuLengthMm), case_gpu_clearance_mm(Case, Limit), GpuLengthMm =< Limit, !.
gpu_case_check(GpuLengthMm, Case, incompatible) :-
    number(GpuLengthMm), case_gpu_clearance_mm(Case, Limit), GpuLengthMm > Limit, !.
gpu_case_check(GpuId, Case, Result) :-
    atom(GpuId), gpu_dimensions_mm(GpuId, LengthMm, _, _),
    gpu_case_check(LengthMm, Case, Result), !.
gpu_case_check(_, _, unknown).
```

### cooler_case_check/3

```prolog
cooler_case_check(CoolerId, Case, compatible) :-
    atom(CoolerId), cooler_type(CoolerId, air),
    cooler_height_mm(CoolerId, HeightMm),
    case_cooler_clearance_mm(Case, Limit), HeightMm =< Limit, !.
cooler_case_check(CoolerId, Case, incompatible) :-
    atom(CoolerId), cooler_type(CoolerId, air),
    cooler_height_mm(CoolerId, HeightMm),
    case_cooler_clearance_mm(Case, Limit), HeightMm > Limit, !.
cooler_case_check(CoolerId, Case, compatible) :-
    atom(CoolerId), cooler_type(CoolerId, liquid),
    cooler_radiator_size_mm(CoolerId, Size),
    case_radiator_support(Case, _, Size), !.
cooler_case_check(CoolerId, Case, incompatible) :-
    atom(CoolerId), cooler_type(CoolerId, liquid),
    cooler_radiator_size_mm(CoolerId, _),
    case_radiator_support_known(Case), !.
cooler_case_check(CoolerHeightMm, Case, compatible) :-
    number(CoolerHeightMm),
    case_cooler_clearance_mm(Case, Limit), CoolerHeightMm =< Limit, !.
cooler_case_check(CoolerHeightMm, Case, incompatible) :-
    number(CoolerHeightMm),
    case_cooler_clearance_mm(Case, Limit), CoolerHeightMm > Limit, !.
cooler_case_check(_, _, unknown).
```

### cooler_cpu_check/3

```prolog
cooler_cpu_check(Cooler, Cpu, compatible) :-
    cooler_socket_support(Cooler, Socket), cpu_socket(Cpu, Socket), !.
cooler_cpu_check(Cooler, Cpu, incompatible) :-
    cooler_socket_support(Cooler, _), cpu_socket(Cpu, _), !.
cooler_cpu_check(_, _, needs_verification).
```

### storage_board_check/3

```prolog
storage_board_check(Drive, Board, Result) :-
    (   atom(Drive), atom(Board),
        storage_drive(Drive, _, FormFactor, Interface),
        motherboard_storage(Board, SataPorts, NvmeSizes, SataM2Sizes)
    ->  (   storage_connection_available(FormFactor, Interface, SataPorts, NvmeSizes, SataM2Sizes)
        ->  Result = compatible
        ;   Result = incompatible
        )
    ;   Result = unknown
    ).
```

### storage_connection_available/5

```prolog
storage_connection_available(m2(Size), nvme(_, _), _, NvmeSizes, _) :-
    memberchk(Size, NvmeSizes).
storage_connection_available(m2(Size), sata, _, _, SataM2Sizes) :-
    memberchk(Size, SataM2Sizes).
storage_connection_available(inch_2_5, sata, SataPorts, _, _) :-
    SataPorts > 0.
storage_connection_available(inch_3_5, sata, SataPorts, _, _) :-
    SataPorts > 0.
```

### full_build_check/3

```prolog
full_build_check(build(Cpu, Board, Ram, Gpu, Cooler, Case, Psu), Verdict, Checks) :-
    full_build_check(build(Cpu, Board, Ram, Gpu, Cooler, Case, Psu, none), Verdict, Checks).
full_build_check(build(Cpu, Board, Ram, Gpu, Cooler, Case, Psu, Storage), Verdict, Checks) :-
    Required = [cpu-Cpu, motherboard-Board, memory-Ram, gpu-Gpu, cooler-Cooler, case-Case, psu-Psu],
    (   Storage == none
    ->  Selections = Required
    ;   Selections = [storage-Storage | Required]
    ),
    findall(check(selection(Category), Issue),
            (member(Category-Part, Selections), build_selection_issue(Category, Part, Issue)),
            Issues),
    (   Issues = []
    ->  build_component_checks(Cpu, Board, Ram, Gpu, Cooler, Case, Psu, Storage, Results)
    ;   Results = Issues
    ),
    build_verdict(Results, Verdict),
    Checks = Results.
```

### build_selection_issue/3

```prolog
build_selection_issue(_, Part, missing) :-
    (var(Part) ; Part == none), !.
build_selection_issue(Category, Part, invalid(Part)) :-
    \+ (atom(Part), component(Part, Category, _, _)).
```

### build_component_checks/9

```prolog
build_component_checks(Cpu, Board, Ram, Gpu, Cooler, Case, Psu, Storage, Checks) :-
    cpu_board_check(Cpu, Board, CpuBoard),
    memory_board_check(Ram, Board, RamBoard),
    board_case_check(Board, Case, BoardCase),
    gpu_case_check(Gpu, Case, GpuCase),
    cooler_cpu_check(Cooler, Cpu, CoolerCpu),
    cooler_case_check(Cooler, Case, CoolerCase),
    psu_wattage_check(Cpu, Gpu, Psu, Wattage),
    Checks = [check(cpu_board, CpuBoard), check(memory_board, RamBoard),
              check(board_case, BoardCase), check(gpu_case, GpuCase),
              check(cooler_cpu, CoolerCpu), check(cooler_case, CoolerCase),
              check(psu_wattage, Wattage) | StorageChecks],
    (   Storage == none
    ->  StorageChecks = []
    ;   storage_board_check(Storage, Board, StorageBoard),
        StorageChecks = [check(storage_board, StorageBoard)]
    ).
```

### build_verdict/2

```prolog
build_verdict(Checks, Verdict) :-
    (   memberchk(check(_, missing), Checks)
    ->  Verdict = incomplete
    ;   (memberchk(check(_, incompatible), Checks)
        ; memberchk(check(_, insufficient(_)), Checks)
        ; memberchk(check(_, invalid(_)), Checks))
    ->  Verdict = incompatible
    ;   (memberchk(check(_, unknown), Checks)
        ; memberchk(check(_, needs_verification), Checks))
    ->  Verdict = needs_verification
    ;   Verdict = compatible
    ).
```
