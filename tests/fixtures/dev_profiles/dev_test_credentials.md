# Dev/test profile credentials — DEV / TEST ONLY

> **DEV / TEST ONLY — FAKE PASSWORDS — NEVER USE IN PRODUCTION.**
>
> **SAFE TO COMMIT BECAUSE THESE ARE TEST FIXTURES ONLY.**
>
> Every email below uses a reserved/example domain (`example.test`). Every
> password is an obvious, clearly-fake test string following the
> `TestOnly!<Theme><Number>` convention. None of these accounts exist, none of
> these people are real, and none of this data should ever be reused outside
> `tests/fixtures/dev_profiles/`.

These credentials back the horizontal, non-tech fixtures in
[`dev_test_profiles.json`](dev_test_profiles.json), loaded via
`tests.fixtures.dev_profiles.load_dev_test_profiles()` /
`get_dev_test_profile(profile_id)`. They exist purely so tests and manual QA
can exercise the product across a *horizontal* set of professions — see
[`AGENTS.md`](../../../AGENTS.md) "strict genericity rules" and the
INIT-0154 series of tracking items for why this matters commercially.

## Index

| profile_id | display name | email (fake) | password (fake) |
| --- | --- | --- | --- |
| `restaurant_service_lyon` | Restaurant Service (Lyon) | `serveur.lyon@example.test` | `TestOnly!Restaurant123` |
| `administrative_assistant_nantes` | Administrative Assistant (Nantes) | `assistante.admin.nantes@example.test` | `TestOnly!Admin123` |
| `healthcare_support_bordeaux` | Healthcare Support (Bordeaux) | `aide.soignant.bordeaux@example.test` | `TestOnly!Healthcare123` |
| `construction_worker_rennes` | Construction / Bâtiment (Rennes) | `ouvrier.batiment.rennes@example.test` | `TestOnly!Construction123` |
| `education_support_grenoble` | Teaching / Education Support (Grenoble) | `soutien.scolaire.grenoble@example.test` | `TestOnly!Education123` |
| `student_job_paris` | Student Job (Paris) | `job.etudiant.paris@example.test` | `TestOnly!Student123` |
| `career_change_retail_to_admin` | Career Change: Retail → Admin Support | `reconversion.retail.admin@example.test` | `TestOnly!Reconversion123` |
| `international_remote_support` | International Remote Support | `remote.support.intl@example.test` | `TestOnly!RemoteIntl123` |

## Legacy / explicit-opt-in fixture (separate file)

`demo_tech_toulouse_profile` is **not** part of `dev_test_profiles.json` and is
**not** returned by `load_dev_test_profiles()` / `get_dev_test_profile()` /
`list_dev_test_profile_ids()`. It lives in its own
[`legacy_demo_profiles.json`](legacy_demo_profiles.json) file and is reachable
*only* through `get_explicit_legacy_demo_profile(profile_id)`:

| profile_id | display name | email (fake) | password (fake) |
| --- | --- | --- | --- |
| `demo_tech_toulouse_profile` | **Explicit legacy demo fixture** — Software Developer (Toulouse) | `demo.tech.toulouse@example.test` | `TestOnly!DemoTech123` |

## Rules for using this fixture set

1. **Fake everything.** No real names, employers, emails, tokens, diplomas,
   or passwords. Every employer string in these fixture files is suffixed
   `(fictif)` / `(fictif)` to make this unmistakable in generated output too.
2. **Reserved domains only.** All emails resolve under `example.test`
   ([RFC 2606](https://www.rfc-editor.org/rfc/rfc2606) reserved for
   documentation/testing — never routable).
3. **`demo_tech_toulouse_profile` is physically separated and opt-in only.**
   It is the *only* fixture profile that carries Toulouse/Python/AI/Data
   vocabulary, and it exists solely to prove that legacy tech-demo behavior
   still works *when asked for by name* via
   `get_explicit_legacy_demo_profile("demo_tech_toulouse_profile")`. It is not
   merely marked opt-in — it is kept in a separate file
   (`legacy_demo_profiles.json`) so it cannot be returned by any
   "give me a profile"-style default lookup over the horizontal dataset — see
   `tests/test_application_materials_dev_profiles.py`
   `LegacyDemoProfileIsPhysicallySeparatedTests`.
4. **Horizontal by design.** The eight profiles in `dev_test_profiles.json`
   deliberately span restauration, administration, healthcare, construction,
   education, student jobs, career change and international remote work —
   none of them is named `default_profile` and none of them assumes Toulouse,
   AI/Data/DevOps skills, higher education, a linear career, numeric metrics,
   or office work.
5. **Loaders are dev/test-only.** `load_dev_test_profiles()` /
   `get_dev_test_profile()` / `get_explicit_legacy_demo_profile()` live under
   `tests/fixtures/dev_profiles/` — they must never be imported from
   `src/app` production code paths.
