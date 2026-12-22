# Tools by Stage

Nothing is installed without a yes that names the program, its source and its size. Versions below were the ones checked in
December 2026; confirm the current one at install and pin it.

`scripts/get_tools.py` does the work. Without options it shows what is here, what is missing, the official source and the
size, and downloads nothing. After the yes, `--install core` gets the three gate programs and `--install zap` (or another
name) the rest. It keeps a file only when it matches its published SHA-256 (Procmon: Microsoft's signature), needs no
administrator rights and never starts an app. `semgrep` and `mitmproxy` come from PyPI and need `uv` or `pipx`; `ZAP` needs
Java 17 or newer, which the script does not install. An antivirus may warn about `System Informer`: the user decides.

## In the commit gate
| Program | Job | Check it is there | Licence |
|---|---|---|---|
| `gitleaks` 8.30.1 | keys and passwords in files and history | `gitleaks version` | MIT |
| `semgrep` 1.186.0 | risky code, SQL injection included | `semgrep --version` | LGPL-2.1 (engine); rule packs have their own licence and are downloaded, not shipped here |
| `osv-scanner` 2.7.0 | packages with published holes | `osv-scanner --version` | Apache-2.0 |

Without one of them the gate says DID NOT RUN and blocks. `gitleaks` now receives security patches only; it still works.
Watch `betterleaks`, from the same maintainer, as its successor.

Comments that tell a scanner to look away do not work in this gate. A finding that is really harmless is accepted by a
person in `scan-gate.json`, by file and rule, with a reason. The same goes for a file the scanner cannot read.

How the gate reads them (a plain exit code misleads):
| Program | Clean | Finding | Did not run |
|---|---|---|---|
| `gitleaks --exit-code=10` | 0 | 10 | anything else, 1 included |
| `semgrep --error` | 0, and it scanned the code files | 1 | anything else, or nothing scanned |
| `osv-scanner` | 0 | 1 | 127 and the rest; 128 (no packages) unless the settings say the project has none |

## Outside the gate, on our own app or with its owner's permission only
| Program | Job | When | Applies to |
|---|---|---|---|
| `ZAP` 2.17 | tests the running app | end of each phase | web apps |
| `mitmproxy` 12.3 | shows whether keys leave in traffic | before delivery | apps that call a server |
| `Procmon` | shows what the app writes on the machine | before delivery | installed Windows apps |
| `System Informer` | watches the running app | before delivery | installed Windows apps |

Without them: do the matching check in `RISK-CHECKLIST.md` by hand and label the result ASSUMED if you could not.

## Plugins (optional)
| Plugin | Job | Know before installing |
|---|---|---|
| `security-guidance` | warns on each edit, reviews at the end of a turn and on the agent's commits | It never blocks, and commits typed in your own shell are not reviewed. It installs a Python package on first run, spends model usage and defaults to a large model; set `SECURITY_REVIEW_MODEL` and `SG_AGENTIC_MODEL` |
| `claude-security` | deep scan at the end of a phase | Results vary between runs; it spends model usage |
| `reverse-engineer-anything` | what could be pulled out of our own build | Our own build only. Its companion server is not needed |

No plugin replaces the gate.
