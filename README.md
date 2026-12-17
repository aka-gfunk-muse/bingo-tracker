# Bingo Tracker

A small Python command-line tool for tracking many bingo cards at once.
It was built for a school staff bingo game where one person managed
10 cards for a whole kitchen crew while numbers were called over Zoom.

## Features

- Validates cards against standard B/I/N/G/O number ranges
- Marks called numbers across every card at once
- Reports bingos and one-away cards, including every winning "out"
- Renders all cards as ASCII boards with called numbers marked
- Supports line, four corners, blackout, X, and plus patterns
- Switches patterns mid-game (for a blackout final round)
- One-time locked random assignment of names to cards, for fairness
- No dependencies beyond the Python standard library

## Usage

Cards live in `bingo_state.json` next to the script. A sample state
with fictional players is included as `bingo_state.example.json`;
copy it to `bingo_state.json` to try the tool.

```bash
cp bingo_state.example.json bingo_state.json
python3 bingo_tracker.py validate
python3 bingo_tracker.py call B12 I22 N35
python3 bingo_tracker.py boards
python3 bingo_tracker.py status
python3 bingo_tracker.py pattern blackout
python3 bingo_tracker.py reset-calls
```

## How it went

In live use the tracker called three bingos for the crew, including
the card manager's own win, and never missed a one-away.
