"""Token bucket shared by many servers. The Lua script runs as one step, so two servers cannot both take the last token."""

from __future__ import annotations

SCRIPT = """
local rate, burst, cost = tonumber(ARGV[1]), tonumber(ARGV[2]), tonumber(ARGV[3])
local t = redis.call('TIME')                -- the server's clock, so clients need not agree on the time
local now = tonumber(t[1]) + tonumber(t[2]) / 1000000
local saved = redis.call('HMGET', KEYS[1], 'level', 'updated')
local level = tonumber(saved[1]) or burst
local updated = tonumber(saved[2]) or now
level = math.min(burst, level + math.max(0, now - updated) * rate)
local allowed = 0
if level >= cost then
  level = level - cost
  allowed = 1
end
redis.call('HSET', KEYS[1], 'level', tostring(level), 'updated', string.format('%.6f', now))
redis.call('EXPIRE', KEYS[1], math.ceil(burst / rate) + 1)   -- a full bucket needs no record
local wait = 0
if allowed == 0 then wait = (cost - level) / rate end
return {allowed, tostring(wait)}
"""


class RedisTokenBucket:
    def __init__(self, client, limit: float, window: float, burst: float | None = None, prefix: str = "ratelimit") -> None:
        self.rate, self.burst, self.prefix = limit / window, limit if burst is None else burst, prefix
        self._script = client.register_script(SCRIPT)

    def allow(self, user: str, cost: float = 1) -> tuple[bool, float]:
        """(allowed, seconds to wait)"""
        if cost > self.burst:
            return False, float("inf")
        allowed, wait = self._script(keys=[f"{self.prefix}:{user}"], args=[self.rate, self.burst, cost])
        return bool(allowed), float(wait)
