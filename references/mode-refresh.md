# Refresh research

The new run starts as a copy of the earlier one, so only change what is out of date.

1. `new-run <client_dir> refresh --from <run_id>`. Every series is marked `carried_over`.
2. List what is stale: search data older than 28 days, AI tests older than 30 days, facts tied to a date, year or season, competitor pages older than 90 days.
   Provider results have their own age limits. `fetch.py plan` reuses everything still valid and prices only what is missing, so plan the full list you need and let it cut the repeats.
3. Import the new period under a **new** series id with `--role primary`. Import the earlier period with `--role previous`, equal in length and for the same country. Old series stay for the record.
4. Run `review.py diff <old_run> <new_run>`. Say so if the periods overlap or the data hasn't changed.
5. Classify only the new queries, and recheck `claimed_new` labels.
6. Re-test only the AI prompts that matter to the current opportunities, with the same wording. Add new test records next to the old ones instead of editing them. Move old records out of `ai_tests` into `ai_tests_history` so counts describe one round.
7. Recheck known issues on the live site and update their status.
   Run `dataquality.py` and `prioritize.py` again.
8. Keep the current opportunities unless the evidence changed. If you replace one, say why.
9. Fill in `changes` with topic and detail, then build and release.

Don't rewrite approved content just because a refresh ran.
