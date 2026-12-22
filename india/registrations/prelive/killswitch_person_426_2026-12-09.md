# Flag 426: only a person at the Mac turns the live kill switch off (Wed 9 Dec 2026)

**Built switched off on live-path, tested.** Before: `switches.turn_off(by="Madhav")` checked only the word "Madhav", which any script could write.

Now `turn_off` also needs a terminal a person is typing in (stdin and stdout are a terminal) and the words **TURN OFF** typed at its prompt. Otherwise it refuses and the switch stays on. The record keeps the Mac's user, the terminal and the time.

- No launchd job, app service or agent shell here has a terminal: checked today from the agent's own shell on the Mac (stdin and stdout are not a terminal).
- Said plainly: it is a guard against a job or an agent turning it off, not a proof of identity. Anyone at the Mac's keyboard can type the words.
- Tests: `tests/test_live_path_killswitch_person_426.py` (4): a script's piped words are refused and the switch stays on; wrong words are refused; only Madhav's name; a person typing TURN OFF turns it off and the terminal is recorded. The rest of the suite stands in for the person (`tests/conftest.py`).
- On the live day (the live-day sheet), Madhav turns it off himself in Terminal: `cd ~/code/ananta-records && ~/ananta_venvs/lake/bin/python -c "from india.live import switches; switches.turn_off(by='Madhav')"`, then types TURN OFF.
