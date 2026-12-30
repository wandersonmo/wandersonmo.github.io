# Draw the rest

The [agent page](../../draw-the-rest/for-agents.html) takes one topic or question. Select a format and download the task to give an agent the prompt and the relevant image. Automatic selection includes all three images. Over file URLs the download is the full kit. The page is static and builds the personalized ZIP in the browser.

## Edit once

[llms.txt](../../llms.txt) holds the shared direction, two formats, six shared verdicts and nine checks. Change it here. The guide shell lives in [guide.html](guide.html), the separate reviewer assignment in [review.txt](review.txt) and the approved images in [references](../../draw-the-rest/references/). These images were captured from the published lessons at `07d1404`. Keep the comparison fixed during a trial.

From the repository root with Python 3.10+ and Node 20+ on PATH, run

```sh
python -X utf8 tools/draw-the-rest/factory.py build
python -X utf8 tools/draw-the-rest/test_factory.py
```

Commit the generated article, guide, text, Markdown and ZIP alongside the edits. Only the single embedded prompt library is replaced in the existing article. If a highlighted phrase changes, update the matching article annotation. The build checks all anchors. The test command also checks for stale generated files. The read-only workflow runs these tests without model calls, publishing or executing submitted lessons.

## Test a change

1. Keep the previous run. Add unfamiliar questions to a copy of [cases.json](cases.json) for a blind evaluation. Include at least two per format. Change one thing at a time and record the model, effort, version and whether each case is fresh or a revision.
2. Run `python -X utf8 tools/draw-the-rest/factory.py prepare ../trial-01`. To use other cases, add `--cases ../trial-cases.json` to this and both review commands. The destination must be new. Each folder has the exact request, one reference and a fingerprint of the inputs.
3. Give a fresh agent just that folder. Save the standalone lesson as `index.html` and its evidence as `handoff.md`. Keep versions separate. Repeated questions become regression cases. Use new ones to measure transfer.
4. Inspect the result alongside the reference at the same size. Capture real JPEGs as `desktop.jpg` and `phone.jpg`. Also inspect a 360 px layout, interactions and the difficult intermediate states. A second agent can use the [review assignment](review.txt) on a copy before seeing the builder’s verdict. Record the reviewer, version, repairs and any unresolved gaps.
5. The reviewer supplies `assessment.json` in each case folder. Include the nine numbered observations in the order in [llms.txt](../../llms.txt). Each status must be `pass`, `fail` or `unverified`. Use the same scale for the overall visual comparison. An example with one entry follows. A partial record will be rejected.

```json
{
  "reviewer": "Independent reviewer",
  "comparison": "fail",
  "reason": "At maximum fill the water rises above the closed gate.",
  "checks": {
    "4": ["fail", "At 37 seconds the water surface sits 75 drawing units above the gate."]
  }
}
```

Bind the assessment to the exact files after each review. Replace `lock` with the relevant case name. Then check the whole batch.

```sh
python -X utf8 tools/draw-the-rest/review.py ../trial-01 --record lock
python -X utf8 tools/draw-the-rest/review.py ../trial-01
```

An incomplete, failing, stale or unverified review leaves the run in draft. The checker validates recorded evidence and file identity. Reviewers still have to inspect the art and play the lessons. The owner chooses what to publish and which feedback belongs in the verdict log. Keep raw test folders outside the blog.
