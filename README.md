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

After completing Harvard's free CS50's Introduction to Programming with Python course, I wanted to apply my newly acquired programming skills to a real project. I was looking for something beginner-friendly that I could build from scratch. While exploring different project ideas, chess stood out as a good choice.

## Project Evolution

I initially wrote every line of code by hand, implementing the basic movement rules for each chess piece, board rendering and updates, player turn management, and new game functionality.

When the school year started, I temporarily stepped away from the project. By the time I returned, I had developed a growing interest in AI engineering and wanted to understand how AI agents could be integrated into software development.

I therefore expanded the project into an experiment with multi-agent software development. I took responsibility for designing the algorithms, making architectural decisions, and reasoning about correctness and computational complexity, while using AI agents to assist with implementation, code review, and testing.

## Engineering Philosophy

I wanted to remain responsible for the algorithmic decisions because problem-solving is what I enjoy most about programming. It is also a fundamental skill that I practice through competitive programming.

Understanding time and space complexity is particularly important to me. When working on larger projects that process massive amounts of data, inefficient algorithmic decisions can significantly increase computational costs. I want to develop the ability to recognize these trade-offs and make informed engineering decisions.

By designing the algorithms and architecture myself, I also gain a deeper understanding of the codebase. This allows me to reuse existing functions, understand how different components interact, and build new functionality on top of them.

I personally believe that AI is an amazing tool for software engineering. Instead of spending time manually writing every line of code and performing repetitive tasks, developers can dedicate more time to problem-solving, architecture, and efficiency.

I recognize that the algorithms in this project may not always be the most optimal solutions. However, this is my first substantial software engineering project, and by taking responsibility for these decisions, I expect my engineering skills to improve with every project I build.

## AI Agent Architecture

I initially created a sequential team of three AI agents: a Developer, a Reviewer, and a Tester.

I then redesigned the workflow to allow the Reviewer to send the implementation back to the Developer whenever an issue was identified. Without a feedback mechanism, identifying problems would not necessarily lead to their correction.

I introduced a maximum of three developer iterations to prevent uncontrolled loops and unnecessary API costs. I also implemented checkpoints between agent stages so that, in case of connection failures, completed work could be preserved without restarting the entire workflow.

The agents operated in an isolated working environment, allowing me to control which files they could access, where they could make changes, and what actions they were permitted to perform. I wanted to remain in control of the project rather than give the agents unrestricted autonomy.

Existing regression tests were preserved throughout development to ensure that new functionality did not break previously implemented features. I also maintained human approval before executing generated tests and integrating changes into the main codebase.

The agent orchestration implementation is not included in this public release, which focuses on the chess application itself.

## Lessons Learned and Future Improvements

For my next project, I would like to build my own agent orchestration system rather than rely on CrewAI. This is not because CrewAI was a bad choice, but because I want to gain a deeper understanding of agent architecture and have greater control over the entire workflow.

I would focus more on context engineering to reduce unnecessary token consumption and API costs. I would also automate deterministic tasks, such as running existing regression tests, directly through Python instead of relying on AI agents for operations that do not require reasoning.

Nevertheless, I want to remain responsible for the software architecture and algorithmic decisions.

A few months before completing this project, I could not fully comprehend how the programming syntax I had learned could be combined into an entire working application. I also did not understand how AI agents could contribute to software development in practice.

This project allowed me to explore both approaches. I manually coded the first half of the application and developed the second half with the assistance of my multi-agent system.

Another important lesson was learning to decompose complex problems into smaller, manageable ones. Designing the checkmate detection algorithm was a particularly good example of this approach.

This project gave me a practical foundation in both traditional software engineering and AI-assisted development, which I intend to build upon in my future projects.

## Author

Jakub Štefány
