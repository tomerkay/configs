# A `claude` call from the shell names the API host

**A `claude -p` call run from the session's own shell lists
`api.anthropic.com` among the hosts the command may reach, from the first
call**, where the sandbox takes such a list for each command. Without it
the sandbox refuses the connection and the CLI retries without printing
anything: the command never fails, it sits silent until its timeout, and
the refusals show only once it is stopped. The other hosts the CLI is
refused, its telemetry among them, cost nothing: the call answers without
them.

**Any program that retries a refused connection hangs the same way.** A
command that sits silent inside the sandbox is stopped and its refusals
read before it is given more time.

The workaround expires when a plain `claude -p` call answers inside the
sandbox with no host listed.

**A `claude -p` call is rated a read only with both of its tool surfaces
off**: `--tools ""` takes away the built-in tools, and `--disallowedTools
'mcp__*'` the connectors. Any other call is rated a write, since the
session it starts can edit files and post, and whatever holds a write
back holds that call back too. A call that needs only the model's answer,
or what a hook is shown, carries both flags from the first try.
