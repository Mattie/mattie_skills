---
name: goal-map
description: Maintain and show an evolving work goal with required subgoals, competing approaches, branch assignments, evidence, and decisions. Use for navigating or resuming a branching project with multiple agents or reviewers.
---

# Goal map

Start from the user's intended outcome. Add the work you can identify today. Grow the map when a discovery changes what someone should work on or what counts as success. For a pilot, a root and one real first step are enough.

Keep one map per goal in a project-private working directory, for example `local/goal-maps/<goal>/map.sqlite` when the project uses an ignored `local/` folder. If there is no established private directory, use `~/.goal-maps/<project>/<goal>/map.sqlite`. Give every participating agent the **same absolute map path** (including across worktrees), its **node ID**, and the work scope. SQLite coordinates agents on the same host. The map records assignments made in the conversation.

## Use

Run `python "<skill directory>/scripts/goal_map.py" "<map.sqlite>" COMMAND` with Python 3.10+. The root ID is `goal`. Commands print revisions, which protect a branch from stale updates. If the revision changed, read context and reconcile the latest result. Use short stable IDs.

| Command | Use |
|---|---|
| `init "Outcome to achieve"` | Start a map. |
| `context [ID]` | Read the assignment, ancestors, sibling goals, and branch history before starting or resuming. |
| `add PARENT needs ID "Deliverable"` | Add a required subgoal. Use `routes` for an alternative approach. |
| `link PARENT needs EXISTING_ID` | Share a prerequisite. Use `routes` for a shared alternative. |
| `work ID active "What is being tried" --owner NAME --rev N` | Record actual work. Use `waiting` with the person or authority whose input is needed. Use `blocked`, `set-aside`, or `open` with a reason. |
| `report ID obstruction "Finding and its impact" --source PATH --rev N` | Finish an investigation and leave evidence. Outcomes are `supports`, `rules-out`, `obstruction`, `mixed`, and `inconclusive`. |
| `accept ID "What established success" --source PATH --rev N` | Mark this goal met on the strength of a test, decision, review, or other suitable evidence. Required children must be met. When relying on an alternative, add `--via ROUTE_ID` to record the dependency. |
| `next ID` | Mark the branch recommended for the next authorized step. |
| `show --html` | Refresh the expandable HTML view beside the database. Use `show` alone for text. |
| `show --html --inline PATH` | Also write the same compact tree as a Codex visualization fragment to a separate `.html` path. |

Evidence paths refer to local files, absolute or relative to the map directory. For chat decisions, cite a local handoff note with the decision, its author, and the source chat link. A completed investigation can leave the underlying deliverable open. Keep that distinction in the node labels and only accept the outcome the evidence actually establishes. A reopened requirement or selected route reopens dependent accepted goals.

When showing a map or handing off work, refresh it with `show --html`. In Codex with the Visualize skill available, use that skill and add `--inline PATH` to the same command. Choose a fresh file in the thread's visualization directory and display the generated fragment directly in the conversation. On hosts with `html_preview` and `html_render`, use those tools on the standalone page. Otherwise link the standalone page. Include the database path and node ID for resumption at handoff.

The left margin shows a muted history icon for the last result and a blue arrow for the recommended next step. When a branch closes, its markers move to the visible parent. Expand the status to see children and the title to see history when both controls appear. The standalone page includes local evidence links. The inline view keeps the evidence references in the history.

Keep the overview about the goal, active work, and decisions awaited. Side conversations belong in the map when they change the work.

The script uses only the Python standard library. Keep the database and snapshots private. Run `context ID` against the database to check the latest revision before editing.
