# Configuration

Copy `.env.example` to `.env` and set values for the chosen integrations.
Existing process environment variables take precedence over `.env`.

| Variable | Default | Meaning |
|---|---|---|
| `LLM_PROVIDER` | `groq` | `groq` or `openai` |
| `GROQ_API_KEY` | unset | Required when Groq is selected |
| `GROQ_MODEL_ID` | `openai/gpt-oss-120b` | Groq model name |
| `GROQ_BASE_URL` | `https://api.groq.com/openai/v1` | Groq-compatible endpoint |
| `OPENAI_API_KEY` | unset | Required when OpenAI is selected |
| `OPENAI_MODEL_ID` | `gpt-4o-mini` | OpenAI model name |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible endpoint |
| `TAVILY_API_KEY` | unset | Optional web search; tool returns an availability message if unset |
| `ALPHA_VANTAGE_API_KEY` | unset | Optional secondary stock quote source |
| `AGENT_TRACE_ENABLED` | `true` | Enables shared Strands lifecycle hooks |
| `AGENT_TRACE_FILE` | `~/.strands/logs/ai-engineering-multi-agent.log` | Optional trace destination |
| `AGENT_TRACE_INCLUDE_CONTENT` | `true` | Include redacted content or omit it |
| `LOG_LEVEL` | `INFO` | Standard Python logging level |

Provider selection is validated while loading settings. The selected model key
is required when `create_model()` constructs a provider client; optional tool
keys are checked only when those tools are used. Missing optional keys do not
prevent package import or use of other tools.

Never commit `.env` or real API credentials. Keep `.env.example` limited to
empty placeholders and safe defaults.
