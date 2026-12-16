# Change of coding agent

- Antigravity CLI 1.5.31 (Gemini 4 Hydrogen, High, auto mode) wrote the application, tests, Dockerfile and README up to commit `2336524`.
- On 2026-12-15 at about 23:13 it stopped while creating `feature/report-all-rejections`, with this message: `Individual quota reached. Please upgrade your subscription to increase your limits. Resets in 167h5m53s.`
- According to the student, the teacher allowed Claude to be used if the Antigravity quota ran out.
- From that point, Claude wrote the code changes and the student reviewed the results and approved the merges.
- Before that point, Claude had already helped the student to write the requirements, the plan, the prompts for Antigravity and the extra checks.
- All commits carry the student's name because he owns the repository. The commits after `933bbdc` on `feature/report-all-rejections`, the commits after `f57be5c` on `feature/docker` and the later work were written with Claude; the earlier application commits were written with Antigravity.
