# Security policy

## Reporting a vulnerability

Please do not open a public issue. Use GitHub's private vulnerability reporting ("Report a vulnerability" on the Security tab). You should get a reply within 7 days.

## What the inspector does on the network

- It fetches the URLs you give it and every wrapper URL in the chain, using GET over http(s) only. Other schemes are refused. The chain is capped at 40 requests, the wrapper depth limit is enforced, and each response is capped at 2 MB with a timeout.
- XML is parsed with `defusedxml`. DTDs and entities are refused, so entity-expansion and XXE payloads in an ad response cannot do harm.
- Tracking pixels are **only** fired with `--fire-trackers` / `fire_trackers=true`, and error pixels never are. Firing pixels may count a real impression with the ad server.
- Emulated device IDs are random UUIDs unless you pass one, and IFAs are masked in output.
- SpringServe credentials come only from environment variables or a git-ignored `.env`, and are sent only to the SpringServe API. Use a read-only API user.
- There is no telemetry.

Because the inspector follows URLs found inside ad responses, it refuses `localhost` and literal private, loopback, link-local and reserved IPs (such as cloud metadata at 169.254.169.254) unless you pass `--allow-private`. A public hostname that resolves to an internal address is not caught, so run it somewhere that cannot reach sensitive internal services, or give it only tags you trust.
