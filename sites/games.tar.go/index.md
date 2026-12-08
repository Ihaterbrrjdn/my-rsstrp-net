# Tic-Tac-Toe Arena

A clean, distraction-free Tic-Tac-Toe setup built purely in Markdown with zero emojis. Play by editing the board cells directly or using coordinate notation in your notes or pull requests.

---

## Quick Navigation

* [How to Play](#how-to-play)
* [Coordinate Grid](#coordinate-grid)
* [Active Board](#active-board)
* [Winning Lines](#winning-lines)
* [Match Log](#match-log)

---

## How to Play

1. **Player X** goes first, followed by **Player O**, alternating turns.
2. Pick an open cell using row-column coordinates (`A1` through `C3`).
3. Replace the open dot (`.`) with `X` or `O` in the [Active Board](#active-board) table.
4. The first player to align three matching marks horizontally, vertically, or diagonally wins.
5. If all nine cells fill with no three-in-a-row, the game ends in a draw.

---

## Coordinate Grid

Use these coordinates when calling moves or tracking a match:

|   | Col 1 | Col 2 | Col 3 |
| :-: | :-: | :-: | :-: |
| **Row A** | `A1` | `A2` | `A3` |
| **Row B** | `B1` | `B2` | `B3` |
| **Row C** | `C1` | `C2` | `C3` |

---

## Active Board

Current status: **In Progress — X to move**

|   | 1 | 2 | 3 |
| :-: | :-: | :-: | :-: |
| **A** | `X` | `.` | `O` |
| **B** | `.` | `X` | `.` |
| **C** | `O` | `.` | `.` |

<details>
<summary>Blank Reset Board (Copy to start fresh)</summary>

|   | 1 | 2 | 3 |
| :-: | :-: | :-: | :-: |
| **A** | `.` | `.` | `.` |
| **B** | `.` | `.` | `.` |
| **C** | `.` | `.` | `.` |

</details>

---

## Winning Lines

There are **8** total ways to win:

* **Rows:** `A1-A2-A3`, `B1-B2-B3`, `C1-C2-C3`
* **Columns:** `A1-B1-C1`, `A2-B2-C2`, `A3-B3-C3`
* **Diagonals:** `A1-B2-C3`, `C1-B2-A3`

---

## Match Log

| Turn | Player | Move | Notes |
| :-: | :-: | :-: | :-: |
| 1 | `X` | `B2` | Center control |
| 2 | `O` | `A3` | Corner response |
| 3 | `X` | `A1` | Diagonal setup |
| 4 | `O` | `C1` | Blocks diagonal threat |
