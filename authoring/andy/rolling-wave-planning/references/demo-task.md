# Demo task

For an opted-in project use [Planning with Beads](beads.md) for every read, claim, update and publication. Apply the content and verification rules here. All GitHub issue operations and direct Markdown edits below are legacy only.

Read this file when you do a demo task. The demo tells the PM what to watch: what the wave changed for a user, or that it changed nothing that a user can see. The demo tests nothing.

1. Read the demo brief, the wave file and the `## Demo` section of `plan/qa.md`
2. Run each `check` of the `needs` in the brief. If one fails, stop, comment the command and its output on the issue, and add the label `0-impediment`
3. If `After` starts with "No demo", go to step 6
4. On the default branch, make one file for each line of `After`, in its order, with the recipe of `qa.md`:
   - For a journey: its guided video, in the video format of `qa.md`
   - For a screen that no journey shows: a capture of the screen. Open one issue for the missing journey, with the label `discovery` and the label of the active wave, that names the task that changed the screen
5. Name each file `WNN-NN-<journey or screen>.<extension>`, where `NN` is the viewing order from `01`. Put the files in the demo folder of the wave, `WNN-<slug>/`. Read back each file in the folder: it opens, and a video has the codec, the width and the height of the video format
6. Write the demo record from the template of `qa.md`:
   - The first line: "Demo ready: watch it" with the folder path, or "No demo" with what the wave did instead, in plain words
   - The date and the commit of the render
   - For each file: what a user can do now, in plain words, and the QA task that tested the change with its verdict, or `pending`
   - The limits of the demo, such as invented data or a fake engine
7. Add the line of the wave to the index of `qa.md`
8. Open the PR with the record and the index line. Its description is the record
9. When the PR is merged, send the first line of the record and the record path to the PM, through the coordinator when there is one

For a wave that is already done, do the same steps on the current default branch. The record gives the date when the wave closed and the commit of the render.
