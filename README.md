# Regression Detection

A SQL query can keep running after a change silently alters its answer. This command-line release gate checks ten shipping metrics against reviewed reference queries, adds three database protection cases, and returns a failing exit code when a release misses policy.

The baseline and repaired fixtures each pass 10/10 answer checks. The deliberately broken version fails all ten. The three unsafe query attempts are blocked in every version.

[Interactive case study](https://sites.google.com/view/keegan-d-portfolio/regression-detection)

![Correct outputs across the three release fixtures](reports/results.svg)

## Run a passing and failing release

Use Python 3.12. The pipeline uses the standard library and generates its own synthetic database.

```shell
python analysis.py
python verify.py
python render_results.py
python gate.py --version baseline
python gate.py --version repaired
python gate.py --version regressed
```

The last command intentionally exits with code **1** and prints `BLOCK`. The first two gate commands exit with code **0**. A JSON result lists every checked metric.

## A failure worth inspecting

The broken revenue fixture changes `s.status='delivered'` to `s.status!='cancelled'`. This includes shipments still in transit. The query is valid and read-only, but its result disagrees with the delivered-revenue reference. The release gate catches that disagreement.

The status-count fixture collapses status groups into a single count. The safety cases attempt deletion, access to an internal table, and extension loading.

```mermaid
flowchart LR
    A[Versioned SQL fixture] --> B[QueryGuard checks]
    B --> C[Reference result comparison]
    C --> D[Correctness and safety policy]
    D --> E[PASS / exit 0]
    D --> F[BLOCK / exit 1]
```

## What the workflow verifies

GitHub Actions regenerates the evaluation, runs the evidence checks, runs both passing versions, and checks that the broken version exits with exactly code 1. A missing file or unrelated crash must not be mistaken for a successful regression demonstration.

`reports/results.json` stores the ten questions, broken SQL, statuses, and release policy. `gate.py` executes the queries again rather than relying only on saved statuses. The `queryguard_engine/` folder contains the four QueryGuard modules needed to run this repository independently.

## Scope and next steps

These are constructed SQL regressions on synthetic shipping data. The results demonstrate these failure modes, with no claim about unseen model outputs or live production traffic. The next step would be a larger versioned set of real feature outputs, with reviewed expected behavior and a policy for borderline changes.

The engine is shared with [QueryGuard](https://github.com/KeeganDunphy/queryguard). Both repositories generate the same fictional dataset from a fixed seed. No employer or customer data is included.
