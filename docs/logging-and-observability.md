# Logging and observability

## SDK hooks

`AgentTraceHooks` implements Strands `HookProvider` and registers callbacks for
`BeforeInvocationEvent`, `AfterInvocationEvent`, `BeforeModelCallEvent`,
`AfterModelCallEvent`, `BeforeToolCallEvent` and `AfterToolCallEvent`.
Specialist agents, supervisors, teachers, graph nodes and swarm nodes receive
the same provider instance. Graph nodes additionally run inside the SDK graph;
the graph wrapper records its actual `execution_order`, and the swarm wrapper
records the SDK's `node_history`.

## Events and correlation

Each invocation gets a request ID in its invocation state. Model calls within
that invocation get unique call IDs. Tool call pairs use Strands' actual
`toolUseId`. A lock protects timing queues so overlapping invocations and calls
do not overwrite one another. Model request payloads come from the agent's
current system prompt and messages; response, exception and tool result data
come from the corresponding SDK hook events. The SDK's `AfterToolCallEvent`
duration is used where available.

Tool-event `invocation_state` is the actual tool argument mapping, so the hook
does not inject trace metadata into tool arguments. Tool correlation uses the
SDK invocation context and `toolUseId` instead.

Model calls expose their failure exception and attempt count. Invocation
completion records whether a result was supplied and its stop reason; the
SDK's `AfterInvocationEvent` does not expose a general exception field. No
unsupported event is invented.

Pattern-level logs include supervisor/teacher start and finish, graph condition
decisions and execution order, and swarm history/count/time. They do not claim
to measure internal routing data that the SDK does not return.

## File management

By default, the logger writes to
`~/.strands/logs/ai-engineering-multi-agent.log`. `AGENT_TRACE_FILE` overrides
the file. A UTF-8 `RotatingFileHandler` uses a 10,000,000-byte limit and three
backups. Logger setup is idempotent for a path. If file setup fails, a
diagnostic is emitted and the logger falls back to stderr; a write failure is
diagnosed without interrupting agent execution.

## Redaction and content control

`redaction.py` recursively handles mapping/list payloads, configured credential
values, sensitive field names, authorization assignments, bearer tokens and
common provider-key prefixes. HTTP authorization headers are not sourced from
the model/tool lifecycle events. Exception text is redacted before logging.

`AGENT_TRACE_INCLUDE_CONTENT=true` logs prompts, responses, tool input and
output after redaction. Set it to `false` to replace content with an omission
marker. Event names, agent/provider/model identifiers, timing, statuses, tool
names and correlation metadata remain useful without payloads.

Detailed traces can contain sensitive user and business information even
after credential redaction. Restrict access, retain only as long as needed, and
do not commit generated logs. `.gitignore` excludes log files and `.env` files.
