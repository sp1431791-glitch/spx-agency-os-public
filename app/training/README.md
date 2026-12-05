# Role training (no model weights are trained)
"Training" here = better role prompts, playbooks, example libraries, evaluation checklists, and test tasks run through worker.py.
Rules: a test task's verdict (pass/fail + reason) is written to learning.jsonl only after a real worker run and a real review. No invented scores.
Per role: roles/<role>.md (prompt), training/<role>/checklist.md (pass criteria), training/<role>/tests.json (test tasks), training/results.jsonl (real verdicts).
Status: structure only. 0 test tasks run, 0 verdicts recorded.
