# Do2 row 6: cut choice (decided on the learning half, rounds 1-100)
Change: predict and revive_stale targets are eligible only if cos(bge target text, run topic) >= 0.45 (TargetChooser).
Why 0.45 (learning half, R): predict off-topic 18/110 -> 4/50 kept (.164 -> .080), keeping 45% of targets;
0.50 drops to 1/35 but keeps 32%, which risks more predict dead-ends; 0.40 keeps 8/76 (.105). 0.45 is close to the
low/mid tercile edge (.452). revive_stale learn R: 5/42 -> 4/36.
Held-out (rounds 101-200), reported, not used for the choice: R predict 13/107 -> 0/39; R revive_stale 2/18 -> 0/12;
D2 predict 4/50 -> 2/20; D2 revive_stale 0/47 -> 0/43.
Disclosure: the learn and held tables were printed in one run (row6_cut_split.log); the cut was taken from the learn rows.
Applies to both arms (shared TargetChooser). Targets below the cut are not eligible, so a kind with none left is dead-ended (existing veto).
