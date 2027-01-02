# Making a level

This walks through building a small level with the editor that is in the cartridge, trying it, and sharing it
with the PC editor. It takes about ten minutes. Everything here is done with the controller; on the web page
the keyboard and the on-screen buttons do the same.

| Controller | Keyboard (player 1) |
|---|---|
| d-pad | arrow keys |
| A | X |
| B | Z |
| START | Enter |
| SELECT | Shift |

## 1. Open the editor

On the title, press down twice to reach **MAKE A LEVEL** and press START.

![The title with MAKE A LEVEL chosen](img/01_title.png)

A new cartridge has an empty level: 192 cells wide, 27 high, with two rows of ground along the bottom.

![The empty level](img/02_empty.png)

The two lines at the top are the editor's status:

- the **brush** you are holding: its picture and its name (here `GROUND`),
- the **cell** the cursor is on, across and down (`0002 0024`),
- a reminder of the buttons.

The white corners are the cursor. The d-pad moves it; hold a direction to keep going. The picture scrolls when
the cursor nears an edge.

## 2. Pick a brush and put it down

- **A** puts the brush on the cell under the cursor. Hold A and move to draw a row.
- **B** rubs the cell out.
- **SELECT** takes the next of the brushes you need most: `START` (until the level has one), `GROUND`, `BRICK`,
  `WALKER`, `TURTLE`, `PIPE UP` and `GOAL POLE`. They are enough for a whole level.
- Hold SELECT and press **down** or **up** to step forward and back through all the brushes; there are 88, listed
  at the end of this page. While you hold SELECT the reminder at the top says what goes with it.

Step to `BRICK`, move the cursor four cells above the ground and put one down; then `? MUSHROOM` beside it and
another `BRICK`. A `? COIN` four cells higher gives the player something to jump for.

![Bricks and question blocks](img/03_blocks.png)

A block four cells above the floor can be hit from the floor. Five is out of reach without something to stand
on (the numbers are under "What the player can do" below).

## 3. Dig a pit

Move to the ground and press **B** on the cells you want gone. Rub out both rows, or the pit has a floor.

![A pit three cells wide](img/04_pit.png)

Three cells is a comfortable pit: it can be jumped at a walk.

## 4. Add creatures and something to climb

`WALKER` and `TURTLE` come up with SELECT alone. The other creatures are near the end of the full list (hold
SELECT and press up from `GROUND` to get there quickly: the list wraps round). Put a `WALKER` and a `TURTLE` on
the ground, then build a stair with `HARD BLOCK`.

![Creatures and a stair](img/05_creatures.png)

A creature stays asleep where you put it. It wakes when it scrolls into view in play, so what you see in the
editor is where it starts.

## 5. Pipes and doors join themselves

Put a `PIPE UP` down. It **waits**: a mark shows on it.

![The first pipe waits](img/06_pipe_waits.png)

Put a second pipe (or a door) anywhere else. The two are now joined **both ways**: going down one comes out of
the other. The next pipe you put down waits again, and so on in pairs.

![The goal, with the second pipe behind](img/08_goal.png)

- Rubbing out a pipe or a door removes its way in as well; the other end becomes an ordinary pipe.
- `PIPE UP` is entered with down, `PIPE SIDEWAYS` by walking into it, `PIPE DOWN` (it hangs from a ceiling) and
  `DOOR` with up.
- For anything else there is the brush `LINK PIPE DOOR`, right after `DOOR`: press A on a pipe mouth or a
  door, then A on the place it should lead: another pipe, a door, or any empty spot. Use it for a one-way
  pipe, or to make three pipes lead to the same room.
- A level holds up to 24 ways in.

In a two-player game a pipe or door is also where a lost player comes back, so a level with a few of them is
kinder to play together.

## 6. Start and goal

- `START` marks where the players begin. There is one: putting it somewhere else moves it.
- `GOAL POLE` ends the level. Put its top cell where the top of the pole should be; it reaches down to the
  ground (see the picture above).
- `AXE` ends a level too, when a player touches it. In a level that has pipes or doors, touching the axe
  removes it and any `BOSS` on the screen instead, and play goes on: put it at the end of a bridge with the
  way out behind it.
- `CHECKPOINT` is where the players begin again after losing a life.

## 7. Change the backdrop

Hold **SELECT** and press **right** for the next backdrop. There are 30, from the city to caves, castles, snow,
desert and storm; each brings its own colours and its own tune. `UNDERWATER` also puts the whole level under
water: A swims.

Hold SELECT and press **left** for another tune. It plays while you choose and stops when you go on building; the
last choice is `NONE`. A tune you chose stays when you change the backdrop.

![The same level with the castle backdrop](img/09_backdrop.png)

## 8. Try it

Press **START**. The level begins at the `START` mark, with everything awake.

![Trying the level](img/11_play.png)

To come back to the editor press START (pause) and then SELECT. The cursor is where you left it. Go round this
loop as often as you like: nothing needs saving. The level is kept in the cartridge's battery memory as you
work, and it is still there after the console is switched off. **PLAY MY LEVEL** on the title plays it as a
game, with lives.

**SELECT + START** in the editor goes back to the title.

## 9. Share it

On the web page:

- **Take my level out** downloads the level in the editor as a `.json` file. That is the PC editor's own
  format: put it in the PC editor's `Level/` folder and it opens there.
- **Bring a level** takes `.json` files from the PC editor. *Put on the cartridge* adds them to the levels the
  title offers; *Open in the editor* makes one the level you are editing (it replaces what was there).
- **Download the .nes** gives the cartridge with the levels you added, for an emulator or a flash cartridge;
  **Download the save (.sav)** gives the battery memory, which is your level.

Only what this game has comes across. The converter says what it left out when a PC level uses something
else (a kind of object, a tile with no counterpart here).

On a real console, or an emulator, the level travels as the `.sav` file.

## What the player can do

Design to these and a level stays fair. Heights and widths are in cells.

| | High | Across |
|---|---|---|
| Jump from standing or at a walk | 4 | 4 |
| Jump at a run (hold B) | 5 | 8 |
| Shortest hop (tap A) | 2 | |

- A pit of 3 is easy, 4 needs a clean walking jump, 5 to 7 need a run-up of a few cells.
- A ledge 4 above the floor can be reached from the floor; 5 needs a run.
- A player who has a mushroom is two cells tall: leave gaps of 2 where he should walk, 1 where he should have
  to duck or be small.

## The brushes

In the order SELECT with down steps through them.

| Brushes | What they are |
|---|---|
| `GROUND`, `TERRAIN 1` to `TERRAIN 14` | Solid ground and the pieces of the tileset the bundled levels use most. The status line shows each one's picture. |
| `HARD BLOCK`, `BRICK`, `BLUE BRICK` | Solid blocks. Bricks break when a big player hits them from below. |
| `? COIN`, `? MUSHROOM`, `? FLOWER`, `? STAR`, `? 1UP`, `? 10 COINS`, `? VINE` | Question blocks with that inside. |
| `BRICK 10 COINS`, `BRICK STAR`, `BRICK 1UP` | Bricks with something inside. |
| `HIDDEN COIN`, `HIDDEN 1UP` | Blocks that cannot be seen until they are hit from below. |
| `COIN` | A coin to collect. |
| `PLATFORM`, `CLOUD` | Can be jumped up through and stood on. |
| `BRIDGE`, `ICE`, `BOUNCE BLOCK`, `SPRING` | A bridge; slippery ground; a block and a spring that throw the player up. |
| `SPIKE`, `LAVA` | Hurt, and kill. |
| `VINE` | Can be climbed (up and down). |
| `PIPE UP`, `PIPE SIDEWAYS`, `PIPE DOWN`, `DOOR`, `LINK PIPE DOOR` | Ways in and out: section 5. |
| `CHECKPOINT`, `GOAL POLE`, `AXE`, `START` | Section 6. |
| `CANNON`, `CASTLE BLOCK` | Solid blocks with their own look. |
| `BUSH`, `CLOUD PICTURE`, `TREE TOP`, `TREE TRUNK`, `GRASS`, `FLOWERS`, `FENCE`, `PINE`, `CACTUS`, `SIGN`, `WALL PICTURE`, `BATTLEMENT` | Scenery: nothing touches it. Seven of these have no picture on the console yet (`BUSH`, `CACTUS`, `PINE`, `SIGN`, `TREE TOP`, `TREE TRUNK` and the mushroom scenery of PC levels); they are kept in the level and show in the PC editor. |
| `DARK WALL` | Plain dark: fill a closed room with it and the backdrop does not show, not even where a coin was taken. Good for cellars (`TOWER AND HALL` has one). Put the wall in first, then the coins: a coin under it gets the same dark behind it. |
| `WALKER`, `TURTLE`, `RED TURTLE`, `HOPPER`, `HOP TURTLE`, `FLY TURTLE`, `CRAB`, `SPIKY` | Creatures that walk, hop or fly. A turtle leaves a shell that can be kicked; the red one turns round at an edge; the crab's shell does not burn; the spiky one cannot be jumped on. |
| `PIPE PLANT` | Put it on a pipe's mouth. It stays down while a player stands on or beside the pipe. |
| `FISH`, `SQUID` | For water. |
| `BULLETS`, `LAVA BALL`, `FIRE BAR`, `FIRE BAR BACK`, `THROWER`, `CRUSHER`, `GHOST`, `BOSS` | Hazards: a bullet launcher, a ball that leaps out of lava, a turning bar of fire (and one turning the other way), a creature that throws hammers, a block that drops, a ghost that follows when it is not looked at, and the boss. |
| `LIFT SIDEWAYS`, `LIFT UP DOWN`, `LIFT FALLING` | Moving platforms. The last falls when stood on. |
| `MUSHROOM`, `1UP` | Items lying in the open. |

## Good habits

- Put `START` and the goal down first, then walk the level from one to the other after every few changes.
- Show a new danger once where it cannot hurt before using it where it can.
- Give a pit something on the far side to aim at: a coin, a block, a ledge.
- If two will play, add a pipe or a door now and then: it is where a lost partner comes back.
