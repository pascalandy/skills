# Demo task

Read this file when you do the demo of a wave. Get your card from the Coordinator: the output of `plan_graph.py show WNN-DEMO`. The demo tells the PM what to watch: what the wave changed for a user, or that it changed nothing that a user can see. The demo tests nothing.

1. Read the card and the `## Demo` section of `plan/qa.md`
2. If the card's demo has `none`, go to step 4
3. On the default branch, make one file for each line of `after`, in its order, with the recipe of `qa.md`:
   - For a journey: its guided video, in the video format of `qa.md`
   - For a screen that no journey shows: a capture of the screen. Report the missing journey to the Coordinator as a discovery
   - Name each file `WNN-NN-<journey or screen>.<extension>`, where `NN` is the viewing order from `01`, in the demo folder of the wave. Read back each file: it opens, and a video has the format of `qa.md`
4. Write the demo record from the template of `qa.md`:
   - The first line: "Demo ready: watch it" with the folder path, or "No demo" with what the wave did instead, in plain words
   - The date and the commit of the render
   - For each file: what a user can do now, in plain words, and the verdict of the QA task that tested the change, or `pending`
   - The limits of the demo, such as invented data or a fake engine
5. Add the line of the wave to the demo index that `qa.md` names, outside `plan/`, and open the PR with the record and the index line
6. When the PR is merged, send the Coordinator the first line of the record and its path. The Coordinator logs `done` for the demo and relays the line to the PM
