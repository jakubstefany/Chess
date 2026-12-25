# Chess

## Project Overview

Chess is a local two-player chess application written in Python. It uses a custom implementation of chess rules and a Tkinter graphical interface. Both players take turns at the same computer.

## Features

- Standard piece movement and captures
- Turn management
- Check detection and king safety validation
- Pawn promotion to queen, rook, bishop, or knight
- En passant
- Kingside and queenside castling
- Checkmate and stalemate detection
- Automatic draw conditions and game result management
- New game functionality

## Installation and Usage

The application uses Python's standard library and Tkinter; it has no third-party runtime dependencies. Tkinter must be available in the local Python installation. On some Linux distributions it is packaged separately as `python3-tk`.

Clone the repository and run the graphical application from its root directory:

```bash
git clone <repository-url>
cd Chess
python3 chess_frontend.py
```

Run the permanent application tests with:

```bash
python3 -m unittest discover -s tests -v
```

The optional differential script uses `python-chess` only as a testing reference. It is not required by the application or its permanent tests. Create a separate environment, install the reference package, and run:

```bash
python3 -m venv .venv-differential
source .venv-differential/bin/activate
```

On Windows, activate with `.venv-differential\\Scripts\\activate` instead. Then run:

```bash
python -m pip install python-chess
python scripts/verify_differential.py
```

The script imports the installed reference package separately from this project's `chess.py` module.

## Technical Architecture

`chess.py` contains the `StavHry` backend and owns the board, turn, castling and en passant state, promotion state, counters, position history, and game result. `chess_frontend.py` handles mouse input, renders backend state with Tkinter, and loads piece images from `assets/`.

The board is an 8-by-8 list of rows. Each occupied square contains a short color and piece code, such as `wK`; an empty square contains `--`. The backend stores each king's current coordinates so attack checks do not need to search for the king first.

Check detection scans outward from the king along eight directions for sliding attacks, and checks knight and pawn attack locations separately. Move-safety validation temporarily applies a move, checks the king, and restores affected squares and cached king coordinates in a `finally` block. Castling and en passant use their own temporary board simulations and restore their affected state.

Checkmate detection checks for check and searches for legal escapes, including king moves, captures, blocks, and en passant. Stalemate detection searches for legal moves while accounting for pins and en passant. Position repetition uses a dictionary keyed by the complete board, player to move, castling rights, and an en passant target only when a legal capture exists. Irreversible moves clear older position history.

## Chess Piece Artwork

The piece images are raster exports of the Cburnett chess-piece artwork by Colin M. L. Burnett. Lichess lists the `public/piece/cburnett` source set under GPL version 2 or later. The release preserves the existing 60 × 60 PNGs and includes the corresponding upstream SVG sources. See [assets/ATTRIBUTION.md](assets/ATTRIBUTION.md) and [THIRD_PARTY_LICENSES/GPL-2.0.txt](THIRD_PARTY_LICENSES/GPL-2.0.txt).

## License

The Chess application code and its tests are licensed under the MIT License in [`LICENSE`](LICENSE). The third-party chess-piece artwork is separately licensed under GPL version 2 or later and remains subject to its own attribution and source-distribution terms. The piece images and their SVG source files are separate asset files; the application does not incorporate GPL-licensed code. The included artwork/source, attribution notice, and GPL text preserve the artwork's independent license. The MIT license applies only to the application code and does not relicense these assets.

## Testing and Verification

In the full development repository, 169/169 tests passed, including chess, frontend, and CrewAI workflow tests. The public release contains only application tests; its result is reported separately from those full-repository results.

An independent differential run compared 1,000 distinct randomized legal chess positions against `python-chess` 1.11.2. It compared 29,054 reference legal moves, checked 1,003 board states and player transitions after committed random moves, and checked 16 targeted chess positions. That run found zero unexpected mismatches. `python-chess` was used only as a testing reference, not as the application's chess rules implementation.

## Known Limitations

- Threefold repetition automatically ends the game in a draw; there is no claim procedure.
- The 50-move rule automatically ends the game after 100 half-moves, without a claim procedure.
- Insufficient-material detection covers the implemented common cases, not every possible dead position.
- The application is a local two-player game without networking, a chess clock, saved games, or computer opponents.
- This project does not claim complete FIDE rule compliance.

## Project Motivation

After completing Harvard's free CS50's Introduction to Programming with Python course, I wanted to apply my newly acquired programming skills to a real project.

I was looking for something beginner-friendly that I could build from scratch, and as I was searching, I thought chess might be an interesting option.

## Project Evolution

I started the project by writing every line of code by hand. I implemented the basic movement rules for every chess piece, board rendering and updates, player turn management, and new game functionality.

When the school year started, I temporarily stepped away from the project. By the time I returned, I had seen a few people on the internet using AI agents very efficiently and describing it as the new era of software engineering. My interest in AI agents grew a lot, and I wanted to learn how I could integrate them into my own software development process.

I therefore expanded the project into an experiment with multi-agent software development.

I wanted to stay responsible for designing the algorithms, making architectural decisions, and reasoning about time and space complexity. I used AI agents to assist with implementation, code review, and testing.

## Engineering Philosophy

I wanted to remain responsible for the algorithmic decisions because problem-solving is what I enjoy most about programming. It is also very important practice for competitive programming, and I believe these skills will be useful later in my career.

Even though nobody really knows what the world of software engineering will look like in a few years, I believe that problem-solving skills will still be needed, whether in traditional coding, orchestrating AI agents, or something slightly different.

Understanding time and space complexity is also important to me. When working on larger projects with massive amounts of data, choosing an inefficient algorithm can significantly increase computational costs. I want to be able to understand these costs and make better decisions when designing software.

By designing the algorithms and architecture myself, I also get a better understanding of my own code. This helps me understand how different functions work together and how I can reuse them when adding new features.

I personally think AI is an amazing tool for software engineering because developers do not have to spend as much time writing repetitive code. Instead, they can spend more time thinking about the actual problem and how to solve it efficiently.

I know that some of the algorithms in this project might not be the best possible solutions. However, this is my first substantial programming project, and I believe that by designing these solutions myself, I will get better with every project I work on.

## AI Agent Architecture

I initially created a sequential team of three AI agents: a Developer, a Reviewer, and a Tester.

I then changed the workflow so that the Reviewer could send the code back to the Developer whenever it found a problem. Otherwise, I did not see much point in having a Reviewer if the problems it found were not going to be corrected.

I set a maximum of three developer iterations because I did not want the agents to get stuck in a loop and generate unnecessary API costs.

I also decided to implement checkpoints between agents because, when connection failures happened and I had to pay for API calls out of my own pocket, I realized there had to be a better way to preserve the work that had already been done without restarting the whole workflow.

The agents worked in an isolated environment because I wanted to control which files they could access, where they could make changes, and what they were allowed to do. I wanted to stay in control of the project rather than let the agents do whatever they wanted.

I kept the existing regression tests throughout development so that I could check whether adding new functionality broke anything that had previously worked. I also required human approval before running newly generated tests and integrating changes into the main codebase.

The agent system itself is not included in this public repository, as I wanted this release to focus on the chess application.

## Lessons Learned and Future Improvements

For my next project, I would like to build my own agent orchestration system rather than use CrewAI. I am not saying that CrewAI was a bad choice, but I would like to understand how these systems work in more depth and have more control over the workflow.

I would also spend more time thinking about what information each agent actually needs, so that I could reduce unnecessary token usage and API costs. Another improvement would be to run existing regression tests automatically through Python instead of using AI agents for tasks that do not require any reasoning.

However, I still want to be responsible for designing the software architecture and making the algorithmic decisions.

A few months before completing this project, I could not fully comprehend how the programming syntax I had learned could be used to create a working piece of software. I understood even less about how AI agents could contribute to software development in practice.

Through this project, I got to experience both approaches. I coded the first half of the application by hand and developed the second half with the assistance of my own agent system.

I also learned how important it is to split a bigger problem into smaller ones. Designing the checkmate detection algorithm was a particularly good example of this.

This project helped me understand both traditional programming and AI-assisted software development, and I am looking forward to building on what I have learned in my next projects.

## Author

Jakub Štefány
