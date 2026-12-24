# Scripts Specifications -- SDLC



## Functional

- When possible script needs to act like a Unix utility. Being able to accept standard input and push standard output. Simple reporting that can be parsed easily by other tools. 
  - It's okay to have a human readable by default, yet `--json` or `-csv` output formating as an option.



- Use the `curses` terminal control library for Unix-like text-based user interfaces (TUIs), status indicators, and error reports. 
  - Make sure that all script can run from SSH and terminal sessions. Many users will have WSL and Kubernetes command line interfaces (CLI).
  - Focus primarily on a CLI, however use TUI approach to activity under the command, while errors and status scroll the activity indicator down.
  - Keep the screen clean for individual tools. Later if a central interface, then it can operate like Claws or Claude working sessions.

## Technical