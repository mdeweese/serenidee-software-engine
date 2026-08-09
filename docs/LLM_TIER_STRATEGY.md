# LLM Tier Strategy

## Philosophy

> "Designed with GLM 5.2, executed by local models or cost-effective models. The system is carried by code." -- Lissa, 2026-08-03

## The Four Tiers

### Tier 0: No LLM (Pure Code)
Most workflows use zero LLM calls. Code does everything. This is the ideal state.
- File operations, data transforms, scheduling, health checks
- Template rendering, format conversion, email assembly
- All deterministic logic

### Tier 1: Local LLM (Ollama on GX10)
Free, runs on local hardware. 30-60s cold start for first call.
- Models: gemma3:27b, qwen3:32b, qwen2.5:72b, deepseek-r1:14b, llama3
- Use for: structured text generation, data formatting, summarization
- MoE benchmark: qwen3.6:35b-a3b at 75 tokens/sec vs gemma3:27b dense at 12 t/s (6.3x)

### Tier 2: Cost-Effective Cloud (GLM 5.2 on OpenRouter)
~$0.15/M tokens. The "designer + executor" model Lissa specified.
- Use for: creative writing, persona voice, novel judgment
- Model: z-ai/glm-5.2

### Tier 3: Frontier Cloud (RESERVED -- Not Used)
$15/M tokens. Expensive. All frontier usage replaced with Tier 1+2 as of 2026-08-03.
- Reserved for: future use only if Tier 1+2 prove insufficient

## Fallback Chain

```
Tier 0 (code) -> Tier 1 (local Ollama) -> Tier 2 (GLM 5.2) -> Tier 3 (reserved)
```

If a lower tier fails, the system auto-escalates to the next tier. But the goal is to stay as low as possible. Most workflows never leave Tier 0.
