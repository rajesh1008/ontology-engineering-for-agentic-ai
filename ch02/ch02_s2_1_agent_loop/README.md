# Section 2.1 lab: tokens and a bounded agent loop (fictional Saffron data)

Run (from this folder):

    python tokens_demo.py   > tokens_output.txt
    python agent_loop.py    > run_output.txt

Executed on the box 2026-12-01 22:29 IST (UTC+5:30) with Python 3.13.5,
tiktoken 0.14.0, jsonschema 4.25.1, rdflib 7.6.0. No language model is called:
agent_loop.py replays scripted tool-call proposals so that the checks around a
model are visible. tokens_demo.py needs network access the first time tiktoken
downloads an encoding file.
Re-run 2026-12-02 (IST) after Chapter 2 tickets were renumbered (ticket_201 = FL340-2290,
ticket_202 = FL340-2291 stale-serial case; the Part VIII domain pack uses 103/104 for other
situations). Output unchanged apart from those ids.
