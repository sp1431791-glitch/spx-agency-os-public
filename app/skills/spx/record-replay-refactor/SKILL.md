# record-replay-refactor
Use before changing or rewriting working code (code refactor debug review test).
Rules: record what the current code does on real cases, change it on a copy, replay every case, ship only when outputs match, keep a rollback copy. Source: erkamyaman/rust-anything (Apache-2.0), idea only.
